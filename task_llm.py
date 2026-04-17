from __future__ import annotations

import json
import os
import re
from typing import Any

import yaml
from openai import OpenAI

from task_workflows import get_mode_definition, get_stage_definition


def _load_config(config_path: str) -> dict[str, Any]:
    if not os.path.exists(config_path):
        return {}
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def require_api_key(config_path: str = "config.yaml") -> str:
    config = _load_config(config_path)
    api_key = str(config.get("api", {}).get("api_key", "")).strip()
    if api_key:
        return api_key

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("API key is required in OPENAI_API_KEY or config.yaml api.api_key")
    return api_key


def load_api_defaults(config_path: str = "config.yaml") -> dict[str, Any]:
    config = _load_config(config_path)
    if not config:
        return {
            "base_url": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            "default_model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            "mode_models": {},
            "mode_stage_models": {},
            "data_dir": os.environ.get("TASK_PLATFORM_DATA_DIR", "data"),
            "allow_reasoning_stream": False,
            "temperature": 0.3,
            "max_tokens": 600,
        }
    api_config = config.get("api", {})
    advanced = config.get("advanced", {})
    modes_config = config.get("modes", {})
    platform = config.get("platform", {})
    mode_models = {
        mode_name: str(mode_payload.get("model", "")).strip()
        for mode_name, mode_payload in modes_config.items()
        if isinstance(mode_payload, dict) and str(mode_payload.get("model", "")).strip()
    }
    mode_stage_models: dict[str, dict[str, str]] = {}
    for mode_name, mode_payload in modes_config.items():
        if not isinstance(mode_payload, dict):
            continue
        stage_overrides: dict[str, str] = {}
        for stage_name, stage_payload in (mode_payload.get("stages") or {}).items():
            if isinstance(stage_payload, dict) and str(stage_payload.get("model", "")).strip():
                stage_overrides[stage_name] = str(stage_payload.get("model", "")).strip()
        if stage_overrides:
            mode_stage_models[mode_name] = stage_overrides
    return {
        "base_url": api_config.get("base_url") or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        "default_model": api_config.get("default_model") or os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "mode_models": mode_models,
        "mode_stage_models": mode_stage_models,
        "data_dir": os.environ.get("TASK_PLATFORM_DATA_DIR") or platform.get("data_dir", "data"),
        "allow_reasoning_stream": bool(platform.get("allow_reasoning_stream", False)),
        "temperature": advanced.get("temperature", 0.3),
        "max_tokens": advanced.get("max_tokens", 600),
    }


def build_llm_client(base_url: str, api_key: str) -> OpenAI:
    return OpenAI(base_url=base_url, api_key=api_key)


class StageLLMClient:
    def __init__(self, client: OpenAI, defaults: dict[str, Any]):
        self.client = client
        self.defaults = defaults

    def run_stage(self, *, mode, stage, task, working_memory, transcript):
        prompt = self._build_prompt(mode=mode, stage=stage, task=task, working_memory=working_memory, transcript=transcript)
        stage_def = get_stage_definition(mode, stage)
        model_name = self._resolve_model_name(mode, stage)
        response = self.client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": self._build_system_prompt(mode, stage),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=self.defaults.get("temperature", 0.3),
            max_tokens=self.defaults.get("max_tokens", 600),
        )
        content = (response.choices[0].message.content or "").strip()
        payload = self._parse_payload(content)
        if payload is None:
            payload = {
                "speaker": "Controller",
                "message": content,
                "memory_entries": [
                    {
                        "kind": "summary",
                        "content": content,
                        "source": "model",
                        "confidence": "low",
                        "speaker": "Controller",
                        "supports": [],
                        "contradicts": [],
                    }
                ],
                "artifact": None,
                "stage_control": {
                    "advance": False,
                    "confidence": "low",
                    "completion_reason": "Model output was not valid JSON for the stage contract.",
                    "blockers": ["Retry the current stage with a cleaner structured response."],
                },
            }
        payload["speaker"] = stage_def["speaker"]
        payload.setdefault("message", "")
        payload.setdefault("memory_entries", [])
        payload.setdefault("artifact", None)
        payload["stage_control"] = self._normalize_stage_control(payload.get("stage_control"))
        return payload

    def _resolve_model_name(self, mode: str, stage: str) -> str:
        stage_models = self.defaults.get("mode_stage_models", {}).get(mode, {})
        if stage in stage_models:
            return stage_models[stage]
        mode_models = self.defaults.get("mode_models", {})
        return mode_models.get(mode) or self.defaults["default_model"]

    def _build_system_prompt(self, mode: str, stage: str) -> str:
        mode_def = get_mode_definition(mode)
        stage_def = get_stage_definition(mode, stage)
        memory_focus = ", ".join(stage_def["memory_focus"])
        advance_when = "; ".join(stage_def["advance_when"])
        blockers = "; ".join(stage_def["blockers"])
        mode_policy = self._mode_policy(mode)
        return (
            f"You are {stage_def['speaker']} inside a local-first {mode_def['label'].lower()} workflow. "
            f"Stage objective: {stage_def['objective']} "
            "Return valid JSON only with keys: speaker, message, memory_entries, artifact, stage_control. "
            "Do not wrap JSON in markdown fences. "
            f'Set speaker exactly to "{stage_def["speaker"]}". '
            "Keep message under 120 words. "
            "Return at most 4 memory entries. "
            f"Only use memory kinds from: {', '.join(mode_def['memory_kinds'])}. "
            f"Prefer these memory kinds in this stage: {memory_focus}. "
            "Each memory entry must be an object with kind, content, source, confidence, speaker, supports, contradicts. "
            "Keep artifact concise and under 120 words when present. "
            f"Artifact rule: {stage_def['artifact_rule']} "
            "stage_control must be an object with advance, confidence, completion_reason, blockers. "
            f"Advance only when: {advance_when}. "
            f"If not ready, set advance to false and blockers to concise missing items. Watch for these blockers: {blockers}. "
            f"{mode_policy} "
            "Use explicit working assumptions when details are missing but meaningful progress is still possible. "
            "Only block the stage when no concrete next question, subproblem, or evaluation step can be formed from the brief. "
            "Do not jump ahead into later-stage behavior."
        )

    def _normalize_stage_control(self, payload: Any) -> dict[str, Any]:
        if not isinstance(payload, dict):
            payload = {}
        blockers = payload.get("blockers", [])
        if blockers is None:
            blockers = []
        if isinstance(blockers, str):
            blockers = [blockers]
        normalized_confidence = str(payload.get("confidence", "medium")).strip().lower() or "medium"
        if normalized_confidence not in {"low", "medium", "high", "pending"}:
            normalized_confidence = "medium"
        return {
            "advance": bool(payload.get("advance", False)),
            "confidence": normalized_confidence,
            "completion_reason": self._clean_optional_text(payload.get("completion_reason")),
            "blockers": [self._clean_optional_text(item) for item in blockers if self._clean_optional_text(item)][:3],
        }

    def _parse_payload(self, content: str) -> dict[str, Any] | None:
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass

        fenced_match = re.search(r"```json\s*(\{.*\})\s*```", content, re.DOTALL | re.IGNORECASE)
        if fenced_match:
            try:
                return json.loads(fenced_match.group(1))
            except json.JSONDecodeError:
                return None
        any_object = re.search(r"(\{.*\})", content, re.DOTALL)
        if any_object:
            try:
                return json.loads(any_object.group(1))
            except json.JSONDecodeError:
                return None
        return None

    def _build_prompt(self, *, mode, stage, task, working_memory, transcript) -> str:
        mode_def = get_mode_definition(mode)
        stage_def = get_stage_definition(mode, stage)
        recent_transcript = "\n".join(
            f"{item.speaker}: {item.message}" for item in transcript[-5:]
        ) or "(none)"
        memory_text = working_memory or "(none)"
        instructions = "\n".join(f"- {item}" for item in stage_def["instructions"])
        advance_when = "\n".join(f"- {item}" for item in stage_def["advance_when"])
        blockers = "\n".join(f"- {item}" for item in stage_def["blockers"])
        mode_policy = self._mode_policy(mode)
        return (
            f"Mode: {mode} ({mode_def['label']})\n"
            f"Stage: {stage}\n"
            f"Stage objective: {stage_def['objective']}\n"
            f"Task title: {task.title}\n"
            f"Goal: {task.goal}\n"
            f"Constraints: {', '.join(task.constraints) if task.constraints else '(none)'}\n"
            f"Deliverable: {task.deliverable_type}\n"
            f"Current stage iteration: {getattr(task, 'stage_iteration', 1)}\n"
            f"Stage instructions:\n{instructions}\n\n"
            f"Advance when:\n{advance_when}\n\n"
            f"Stay in this stage when:\n{blockers}\n\n"
            f"Working memory:\n{memory_text}\n\n"
            f"Recent transcript:\n{recent_transcript}\n\n"
            f"Mode policy: {mode_policy}\n\n"
            "Working assumption policy: treat the provided goal and constraints as enough to proceed unless a concrete next step truly cannot be formed. "
            "If details are missing, state assumptions explicitly instead of stalling.\n\n"
            "Produce a concise contribution for this stage only. "
            "If the stage is not complete, keep stage_control.advance false."
        )

    def _clean_optional_text(self, value: Any) -> str:
        text = str(value or "").strip()
        if text.lower() in {"none", "null", "n/a"}:
            return ""
        return text

    def _mode_policy(self, mode: str) -> str:
        if mode == "decision":
            return (
                "Decision mode should converge under uncertainty. Once the choice set and the main constraints are legible, "
                "advance rather than repeatedly requesting more background."
            )
        return (
            "Research mode should keep uncertainty explicit, but it should still advance when the brief is sufficient to form "
            "a discriminating next question or evidence plan."
        )
