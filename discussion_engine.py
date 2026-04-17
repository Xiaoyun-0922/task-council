#!/usr/bin/env python3
"""
多AI讨论系统 v2 - 核心引擎
支持裁判主持、智能发言顺序、精炼输出
"""

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

import yaml
from openai import OpenAI


class Participant:
    """讨论参与者"""
    def __init__(self, name: str, model: str, system_prompt: str, expertise: str = "", color: str = "#666"):
        self.name = name
        self.model = model
        self.system_prompt = system_prompt
        self.expertise = expertise
        self.color = color


class DiscussionEngine:
    """讨论引擎 v2"""

    def __init__(self, config_path: str = "config.yaml"):
        self.config = self._load_config(config_path)
        self.client = self._init_client()
        self.participants = self._init_participants()
        self.moderator = self._init_moderator()

        # 对话历史（只存储精炼的发言，不存思考过程）
        self.conversation_history: list[dict] = []
        # 完整日志（包含思考过程，用于保存）
        self.full_log: list[dict] = []

        self.current_round = 0
        self.current_speaker: Optional[Participant] = None
        self.output_path: Optional[Path] = None
        self.topic = ""
        self.start_time: Optional[datetime] = None
        self.is_running = False
        self.is_paused = False

        # 事件回调
        self.on_moderator: Optional[Callable] = None    # 主持人决策
        self.on_thinking: Optional[Callable] = None     # 开始思考
        self.on_reasoning: Optional[Callable] = None    # 思考过程（流式）
        self.on_speaking: Optional[Callable] = None     # 发言内容（流式）
        self.on_message: Optional[Callable] = None      # 完成发言
        self.on_round_start: Optional[Callable] = None  # 新一轮开始
        self.on_system: Optional[Callable] = None       # 系统消息
        self.on_save: Optional[Callable] = None         # 保存事件
        self.on_closing: Optional[Callable] = None      # 总结陈词

    def _load_config(self, config_path: str) -> dict:
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _init_client(self) -> OpenAI:
        api_config = self.config["api"]
        return OpenAI(
            base_url=api_config["base_url"],
            api_key=api_config["api_key"]
        )

    def _init_participants(self) -> list[Participant]:
        colors = ["#00f5d4", "#ffc300", "#9b5de5", "#f15bb5", "#00bbf9",
                  "#fee440", "#7209b7", "#3a0ca3", "#4361ee", "#4cc9f0"]
        return [
            Participant(
                name=p["name"],
                model=p["model"],
                system_prompt=p["system_prompt"],
                expertise=p.get("expertise", ""),
                color=colors[i % len(colors)]
            )
            for i, p in enumerate(self.config["participants"])
        ]

    def _init_moderator(self) -> Participant:
        mod_config = self.config["moderator"]
        return Participant(
            name=mod_config["name"],
            model=mod_config["model"],
            system_prompt=mod_config.get("routing_prompt", ""),
            color="#ff6b6b"
        )

    def _build_context_for_participant(self, participant: Participant, guidance: str = "") -> list[dict]:
        """为参与者构建上下文（只包含精炼的发言历史）"""
        context_window = self.config["advanced"]["context_window"]
        recent_history = self.conversation_history[-context_window:]

        messages = [{"role": "system", "content": participant.system_prompt}]

        # 添加对话历史（只有精炼的发言）
        for entry in recent_history:
            content = f"【{entry['speaker']}】: {entry['content']}"
            messages.append({"role": "user", "content": content})

        # 添加主持人的引导
        if guidance:
            messages.append({
                "role": "user",
                "content": f"[主持人引导] {guidance}\n\n请根据以上讨论，发表你的观点。"
            })

        return messages

    def _build_context_for_moderator(self) -> list[dict]:
        """为主持人构建上下文（决定发言顺序）"""
        context_window = self.config["advanced"]["context_window"]
        recent_history = self.conversation_history[-context_window:]

        routing_prompt = self.config["moderator"].get("routing_prompt", "")
        messages = [{"role": "system", "content": routing_prompt}]

        if not recent_history:
            messages.append({
                "role": "user",
                "content": f"讨论话题：{self.topic}\n\n这是讨论的开始，请选择第一个发言者。"
            })
        else:
            history_text = "\n\n".join([
                f"【{entry['speaker']}】: {entry['content']}"
                for entry in recent_history
            ])
            messages.append({
                "role": "user",
                "content": f"讨论话题：{self.topic}\n\n目前的讨论：\n{history_text}\n\n请决定下一个发言者。"
            })

        return messages

    def _build_context_for_closing(self) -> list[dict]:
        """为主持人构建总结陈词上下文"""
        closing_prompt = self.config["moderator"].get("closing_prompt", "")
        messages = [{"role": "system", "content": closing_prompt}]

        # 收集所有发言历史
        history_text = "\n\n".join([
            f"【{entry['speaker']}】: {entry['content']}"
            for entry in self.conversation_history
        ])

        messages.append({
            "role": "user",
            "content": f"讨论话题：{self.topic}\n\n完整讨论记录：\n{history_text}\n\n请做总结陈词。"
        })

        return messages

    def _do_closing_summary(self):
        """执行总结陈词"""
        if self.on_system:
            self.on_system("讨论时间已到，主持人正在做总结陈词...")

        self.current_speaker = self.moderator

        if self.on_thinking:
            self.on_thinking(self.moderator)

        messages = self._build_context_for_closing()
        # 总结陈词需要更多 token
        original_max_tokens = self.config["advanced"]["max_tokens"]
        self.config["advanced"]["max_tokens"] = 1000
        result = self._call_api(self.moderator.model, messages, stream_speech=True)
        self.config["advanced"]["max_tokens"] = original_max_tokens

        # 记录总结陈词
        entry = {
            "round": self.current_round,
            "speaker": self.moderator.name,
            "content": result["content"],
            "model": self.moderator.model,
            "timestamp": datetime.now().isoformat(),
            "type": "closing"
        }
        self.conversation_history.append(entry)

        full_entry = entry.copy()
        full_entry["reasoning"] = result.get("reasoning", "")
        self.full_log.append(full_entry)

        if self.on_closing:
            self.on_closing(self.moderator, entry, result.get("reasoning", ""))

        return result

    def _call_api(self, model: str, messages: list[dict], parse_json: bool = False, stream_speech: bool = False) -> dict:
        """调用 API，返回内容和思考过程

        Args:
            model: 模型名称
            messages: 消息列表
            parse_json: 是否解析JSON
            stream_speech: 是否流式输出发言内容
        """
        advanced = self.config["advanced"]
        max_retries = advanced["max_retries"]
        retry_delay = advanced["retry_delay"]

        for attempt in range(max_retries):
            try:
                # 使用流式输出获取思考过程
                stream = self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=advanced["temperature"],
                    max_tokens=advanced["max_tokens"],
                    stream=True
                )

                reasoning_content = ""
                message_content = ""

                for chunk in stream:
                    if not self.is_running:
                        break

                    delta = chunk.choices[0].delta if chunk.choices else None
                    if not delta:
                        continue

                    # 思考过程（reasoning_content）
                    if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                        reasoning_content += delta.reasoning_content
                        if self.on_reasoning:
                            self.on_reasoning(self.current_speaker, delta.reasoning_content, reasoning_content)

                    # 最终输出（流式发言）
                    if delta.content:
                        message_content += delta.content
                        # 流式输出发言内容到前端
                        if stream_speech and self.on_speaking:
                            self.on_speaking(self.current_speaker, delta.content, message_content)

                result = {
                    "reasoning": reasoning_content,
                    "content": message_content.strip()
                }

                # 如果需要解析 JSON
                if parse_json:
                    try:
                        # 尝试从内容中提取 JSON
                        json_match = re.search(r'\{[^{}]*\}', message_content, re.DOTALL)
                        if json_match:
                            result["json"] = json.loads(json_match.group())
                        else:
                            result["json"] = json.loads(message_content)
                    except json.JSONDecodeError:
                        result["json"] = None

                return result

            except Exception as e:
                if attempt < max_retries - 1:
                    if self.on_system:
                        self.on_system(f"重试 {attempt + 1}/{max_retries}: {str(e)}")
                    time.sleep(retry_delay)
                else:
                    raise e

    def _ask_moderator(self) -> dict:
        """询问主持人决定下一个发言者"""
        messages = self._build_context_for_moderator()
        result = self._call_api(self.moderator.model, messages, parse_json=True)

        if result.get("json"):
            return result["json"]
        else:
            # 如果解析失败，随机选一个
            import random
            participant = random.choice(self.participants)
            return {
                "next_speaker": participant.name,
                "reason": "随机选择",
                "guidance": "请发表你的观点"
            }

    def _get_participant_by_name(self, name: str) -> Optional[Participant]:
        """根据名字获取参与者"""
        for p in self.participants:
            if p.name == name:
                return p
        return None

    def _save_markdown(self):
        """保存为 Markdown 文件"""
        if not self.output_path:
            return

        lines = [
            f"# AI 多方讨论记录",
            f"",
            f"**话题**: {self.topic}",
            f"",
            f"**参与者**: {', '.join(p.name for p in self.participants)}",
            f"",
            f"**主持人**: {self.moderator.name}",
            f"",
            f"**开始时间**: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"",
            f"**轮数**: {self.current_round}",
            f"",
            f"---",
            f""
        ]

        current_round = 0
        for entry in self.full_log:
            if entry.get("round", 0) != current_round:
                current_round = entry["round"]
                lines.append(f"## 第 {current_round} 轮")
                lines.append("")

            if entry.get("type") == "moderator":
                lines.append(f"**🎯 主持人**: {entry.get('transition', '')}")
                lines.append(f"")
                lines.append(f"> → **{entry.get('next_speaker', '')}**")
                lines.append(f"> 问题: {entry.get('question', '')}")
                lines.append("")
            elif entry.get("type") == "closing":
                lines.append(f"## 📋 总结陈词")
                lines.append("")
                lines.append(f"**{entry['speaker']}**:")
                lines.append("")
                lines.append(entry['content'])
                lines.append("")
            elif entry.get("type") == "system":
                lines.append(f"> **[系统]** {entry['content']}")
                lines.append("")
            else:
                lines.append(f"### {entry['speaker']}")
                lines.append("")
                lines.append(entry['content'])
                lines.append("")

                # 如果有思考过程，折叠显示
                if entry.get("reasoning"):
                    lines.append("<details>")
                    lines.append("<summary>💭 思考过程</summary>")
                    lines.append("")
                    lines.append("```")
                    lines.append(entry["reasoning"])
                    lines.append("```")
                    lines.append("")
                    lines.append("</details>")
                    lines.append("")

        content = "\n".join(lines)

        # 确保目录存在
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(self.output_path, "w", encoding="utf-8") as f:
            f.write(content)

        if self.on_save:
            self.on_save(str(self.output_path))

    def get_participants_info(self) -> list[dict]:
        """获取参与者信息"""
        return [
            {"name": p.name, "model": p.model, "color": p.color, "expertise": p.expertise}
            for p in self.participants
        ]

    def get_moderator_info(self) -> dict:
        """获取主持人信息"""
        return {"name": self.moderator.name, "model": self.moderator.model, "color": self.moderator.color}

    def stop(self):
        self.is_running = False

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def run(self, topic: Optional[str] = None, time_limit_minutes: int = 0):
        """运行讨论

        Args:
            topic: 讨论话题
            time_limit_minutes: 讨论时间限制（分钟），0 表示无限制
        """
        self.topic = topic or self.config["discussion"]["initial_topic"]
        self.start_time = datetime.now()
        self.is_running = True
        self.is_paused = False
        self.conversation_history = []
        self.full_log = []

        # 创建输出文件
        output_config = self.config["output"]
        output_dir = Path(output_config["directory"])
        output_dir.mkdir(parents=True, exist_ok=True)

        filename = output_config["filename_prefix"]
        if output_config["include_timestamp"]:
            filename += f"_{self.start_time.strftime('%Y%m%d_%H%M%S')}"
        filename += ".md"
        self.output_path = output_dir / filename

        discussion_config = self.config["discussion"]
        max_rounds = discussion_config["max_rounds"]
        speakers_per_round = discussion_config.get("speakers_per_round", 3)
        delay = discussion_config["delay_between_calls"]
        auto_save = discussion_config["auto_save_interval"]
        summary_interval = discussion_config.get("summary_interval", 5)

        if self.on_system:
            time_info = f"（限时 {time_limit_minutes} 分钟）" if time_limit_minutes > 0 else ""
            self.on_system(f"讨论开始！{time_info}话题：{self.topic[:100]}...")

        # 是否需要总结（时间到了触发）
        need_closing = False

        while self.is_running and (max_rounds == 0 or self.current_round < max_rounds):
            # 暂停检查
            while self.is_paused and self.is_running:
                time.sleep(0.5)

            if not self.is_running:
                break

            self.current_round += 1

            if self.on_round_start:
                self.on_round_start(self.current_round)

            # 每轮让多个人发言
            for speaker_idx in range(speakers_per_round):
                if not self.is_running:
                    break

                while self.is_paused and self.is_running:
                    time.sleep(0.5)

                # 1. 主持人决定谁发言
                if self.on_system:
                    self.on_system("主持人正在思考...")

                moderator_decision = self._ask_moderator()
                next_speaker_name = moderator_decision.get("next_speaker", "")
                transition = moderator_decision.get("transition", "")
                question = moderator_decision.get("question", "请发表你的观点")

                # 记录主持人决策
                mod_entry = {
                    "round": self.current_round,
                    "type": "moderator",
                    "next_speaker": next_speaker_name,
                    "transition": transition,
                    "question": question,
                    "timestamp": datetime.now().isoformat()
                }
                self.full_log.append(mod_entry)

                if self.on_moderator:
                    self.on_moderator(moderator_decision)

                # 2. 找到对应的参与者
                participant = self._get_participant_by_name(next_speaker_name)
                if not participant:
                    participant = self.participants[speaker_idx % len(self.participants)]

                self.current_speaker = participant

                # 3. 通知开始思考
                if self.on_thinking:
                    self.on_thinking(participant)

                # 4. 参与者发言（启用流式输出）
                messages = self._build_context_for_participant(participant, question)
                result = self._call_api(participant.model, messages, stream_speech=True)

                # 5. 记录发言（精炼内容进入对话历史）
                entry = {
                    "round": self.current_round,
                    "speaker": participant.name,
                    "content": result["content"],
                    "model": participant.model,
                    "timestamp": datetime.now().isoformat()
                }
                self.conversation_history.append(entry)

                # 完整日志包含思考过程
                full_entry = entry.copy()
                full_entry["reasoning"] = result.get("reasoning", "")
                self.full_log.append(full_entry)

                # 6. 通知完成发言
                if self.on_message:
                    self.on_message(participant, entry, result.get("reasoning", ""))

                # 7. 检查时间限制（发言结束后检查）
                if time_limit_minutes > 0:
                    elapsed_minutes = (datetime.now() - self.start_time).total_seconds() / 60
                    if elapsed_minutes >= time_limit_minutes:
                        if self.on_system:
                            self.on_system(f"已达到 {time_limit_minutes} 分钟时间限制")
                        need_closing = True
                        break

                time.sleep(delay)

            # 如果需要总结，跳出循环
            if need_closing:
                break

            # 自动保存
            if self.current_round % auto_save == 0:
                self._save_markdown()

            # 阶段性总结
            if self.current_round % summary_interval == 0 and self.on_system:
                self.on_system(f"已完成 {self.current_round} 轮讨论")

            time.sleep(delay)

        # 执行总结陈词（如果时间到了）
        if need_closing and self.is_running:
            self._do_closing_summary()

        # 最终保存
        self._save_markdown()
        self.is_running = False

        if self.on_system:
            self.on_system(f"讨论结束，共进行 {self.current_round} 轮，记录已保存到 {self.output_path}")

        return self.output_path
