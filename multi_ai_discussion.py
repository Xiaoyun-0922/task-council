#!/usr/bin/env python3
"""
多AI讨论系统 - Multi-AI Discussion System
让多个AI角色围绕一个话题展开深度讨论
"""

import os
import sys
import time
import random
import argparse
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml
from openai import OpenAI


class Participant:
    """讨论参与者"""
    def __init__(self, name: str, model: str, system_prompt: str):
        self.name = name
        self.model = model
        self.system_prompt = system_prompt


class DiscussionManager:
    """讨论管理器"""

    def __init__(self, config_path: str = "config.yaml"):
        self.config = self._load_config(config_path)
        self.client = self._init_client()
        self.participants = self._init_participants()
        self.conversation_history: list[dict] = []
        self.current_round = 0
        self.output_path: Optional[Path] = None

    def _load_config(self, config_path: str) -> dict:
        """加载配置文件"""
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _init_client(self) -> OpenAI:
        """初始化 OpenAI 客户端"""
        api_config = self.config["api"]
        return OpenAI(
            base_url=api_config["base_url"],
            api_key=api_config["api_key"]
        )

    def _init_participants(self) -> list[Participant]:
        """初始化参与者"""
        return [
            Participant(
                name=p["name"],
                model=p["model"],
                system_prompt=p["system_prompt"]
            )
            for p in self.config["participants"]
        ]

    def _get_context_messages(self, participant: Participant) -> list[dict]:
        """获取上下文消息"""
        context_window = self.config["advanced"]["context_window"]
        recent_history = self.conversation_history[-context_window:]

        messages = [{"role": "system", "content": participant.system_prompt}]

        for entry in recent_history:
            if entry["speaker"] == participant.name:
                messages.append({"role": "assistant", "content": entry["content"]})
            else:
                messages.append({
                    "role": "user",
                    "content": f"【{entry['speaker']}】: {entry['content']}"
                })

        return messages

    def _call_api(self, participant: Participant, context: str = "") -> str:
        """调用 API 获取回复"""
        messages = self._get_context_messages(participant)

        if context:
            messages.append({"role": "user", "content": context})

        advanced = self.config["advanced"]
        max_retries = advanced["max_retries"]
        retry_delay = advanced["retry_delay"]

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=participant.model,
                    messages=messages,
                    temperature=advanced["temperature"],
                    max_tokens=advanced["max_tokens"]
                )
                return response.choices[0].message.content
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"  [重试 {attempt + 1}/{max_retries}] 错误: {e}")
                    time.sleep(retry_delay)
                else:
                    raise e

    def _save_markdown(self):
        """保存为 Markdown 文件"""
        if not self.output_path:
            return

        content = self._generate_markdown()
        with open(self.output_path, "w", encoding="utf-8") as f:
            f.write(content)

    def _generate_markdown(self) -> str:
        """生成 Markdown 内容"""
        lines = [
            f"# AI 多方讨论记录",
            f"",
            f"**话题**: {self.topic}",
            f"",
            f"**参与者**: {', '.join(p.name for p in self.participants)}",
            f"",
            f"**开始时间**: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"",
            f"**轮数**: {self.current_round}",
            f"",
            f"---",
            f""
        ]

        current_round = 0
        for entry in self.conversation_history:
            if entry.get("round", 0) != current_round:
                current_round = entry["round"]
                lines.append(f"## 第 {current_round} 轮")
                lines.append("")

            if entry.get("type") == "system":
                lines.append(f"> **[系统提示]** {entry['content']}")
            else:
                lines.append(f"### {entry['speaker']}")
                lines.append("")
                lines.append(entry['content'])

            lines.append("")

        return "\n".join(lines)

    def _print_entry(self, speaker: str, content: str, is_system: bool = False):
        """打印对话条目"""
        if not self.config["output"]["console_output"]:
            return

        if is_system:
            print(f"\n{'='*60}")
            print(f"[系统] {content}")
            print(f"{'='*60}\n")
        else:
            print(f"\n{'-'*60}")
            print(f"【{speaker}】")
            print(f"{'-'*60}")
            print(content)
            print()

    def run(self, topic: Optional[str] = None):
        """运行讨论"""
        self.topic = topic or self.config["discussion"]["initial_topic"]
        self.start_time = datetime.now()

        # 创建输出目录和文件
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
        delay = discussion_config["delay_between_calls"]
        turn_order = discussion_config["turn_order"]
        auto_save = discussion_config["auto_save_interval"]
        deepen_interval = discussion_config["deepen_interval"]
        deepen_prompt = discussion_config["deepen_prompt"]

        print(f"\n{'='*60}")
        print(f"多AI讨论系统启动")
        print(f"{'='*60}")
        print(f"话题: {self.topic}")
        print(f"参与者: {', '.join(p.name for p in self.participants)}")
        print(f"输出文件: {self.output_path}")
        print(f"按 Ctrl+C 可随时停止讨论")
        print(f"{'='*60}\n")

        # 开场：让第一个参与者发起讨论
        initial_prompt = f"我们今天讨论的话题是：{self.topic}\n\n请发表你的看法，开启这场讨论。"

        try:
            while max_rounds == 0 or self.current_round < max_rounds:
                self.current_round += 1

                print(f"\n{'#'*60}")
                print(f"# 第 {self.current_round} 轮")
                print(f"{'#'*60}")

                # 决定发言顺序
                if turn_order == "random":
                    speakers = random.sample(self.participants, len(self.participants))
                else:
                    speakers = self.participants

                # 每位参与者发言
                for i, participant in enumerate(speakers):
                    # 构建上下文提示
                    if self.current_round == 1 and i == 0:
                        context = initial_prompt
                    elif self.current_round % deepen_interval == 0 and i == 0:
                        context = deepen_prompt
                        self.conversation_history.append({
                            "round": self.current_round,
                            "type": "system",
                            "speaker": "系统",
                            "content": deepen_prompt
                        })
                        self._print_entry("系统", deepen_prompt, is_system=True)
                    else:
                        context = "请基于以上讨论继续发表你的看法。"

                    # 获取回复
                    print(f"\n[{participant.name} 正在思考...]")
                    response = self._call_api(participant, context)

                    # 记录对话
                    self.conversation_history.append({
                        "round": self.current_round,
                        "speaker": participant.name,
                        "content": response,
                        "model": participant.model,
                        "timestamp": datetime.now().isoformat()
                    })

                    self._print_entry(participant.name, response)

                    # API 调用间隔
                    if i < len(speakers) - 1:
                        time.sleep(delay)

                # 自动保存
                if self.current_round % auto_save == 0:
                    self._save_markdown()
                    print(f"[自动保存] 已保存到 {self.output_path}")

                # 轮次间隔
                time.sleep(delay)

        except KeyboardInterrupt:
            print(f"\n\n{'='*60}")
            print("讨论被用户中断")
            print(f"{'='*60}")

        # 最终保存
        self._save_markdown()
        print(f"\n讨论记录已保存到: {self.output_path}")
        print(f"共进行 {self.current_round} 轮讨论")

        return self.output_path


def main():
    parser = argparse.ArgumentParser(description="多AI讨论系统")
    parser.add_argument("-c", "--config", default="config.yaml", help="配置文件路径")
    parser.add_argument("-t", "--topic", help="讨论话题（覆盖配置文件中的话题）")
    args = parser.parse_args()

    if not os.path.exists(args.config):
        print(f"错误: 配置文件不存在: {args.config}")
        print("请先创建 config.yaml 配置文件")
        sys.exit(1)

    manager = DiscussionManager(args.config)
    manager.run(args.topic)


if __name__ == "__main__":
    main()
