import json
import re
import time
from dataclasses import dataclass
from typing import Any

import groq


# --- Fallback response types to mimic Groq's response structure ---

@dataclass
class _FakeFunction:
    name: str
    arguments: str


@dataclass
class _FakeToolCall:
    function: _FakeFunction


@dataclass
class _FakeMessage:
    tool_calls: list[_FakeToolCall]
    content: str = ""


@dataclass
class _FakeChoice:
    message: _FakeMessage


@dataclass
class _FakeResponse:
    choices: list[_FakeChoice]


def _parse_tool_call_xml(failed_generation: str) -> _FakeResponse | None:
    """Parse <tool_call>{...}</tool_call> format that qwen3 sometimes emits."""
    match = re.search(r"<tool_call>\s*(\{.*\})\s*</tool_call>", failed_generation, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(1))
        name = data.get("name", "")
        args = data.get("arguments", {})
        tool_call = _FakeToolCall(function=_FakeFunction(
            name=name,
            arguments=json.dumps(args, ensure_ascii=False),
        ))
        return _FakeResponse(choices=[_FakeChoice(message=_FakeMessage(tool_calls=[tool_call]))])
    except (json.JSONDecodeError, KeyError):
        return None


def strip_think(text: str) -> str:
    """Remove <think>...</think> blocks emitted by reasoning models."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def chat_with_retry(client: groq.Groq, max_retries: int = 6, **kwargs) -> Any:
    for attempt in range(max_retries):
        try:
            return client.chat.completions.create(**kwargs)
        except groq.RateLimitError as e:
            msg = str(e)
            if "tokens per day" in msg or "TPD" in msg:
                # Parse "Please try again in Xm Y.Zs." — retry if wait < 10 min
                m = re.search(r"try again in (?:(\d+)m\s*)?(\d+(?:\.\d+)?)s", msg)
                if m:
                    wait_secs = int(m.group(1) or 0) * 60 + float(m.group(2)) + 2
                    if wait_secs < 900:
                        print(f"  [TPD rolling window] retrying in {wait_secs:.0f}s ...")
                        time.sleep(wait_secs)
                        continue
                raise
            wait = min(2 ** attempt, 60)
            print(f"  [rate limit] retrying in {wait}s ...")
            time.sleep(wait)
        except groq.BadRequestError as e:
            # qwen3-32b sometimes emits <tool_call> XML — parse it as fallback
            body = e.response.json() if hasattr(e, "response") else {}
            failed = body.get("error", {}).get("failed_generation", "")
            if failed and "tool_call" in failed:
                result = _parse_tool_call_xml(failed)
                if result:
                    return result
            # Empty failed_generation = transient model failure; retry with backoff
            if not failed:
                wait = min(2 ** attempt, 60)
                print(f"  [bad request / empty generation] retrying in {wait}s ...")
                time.sleep(wait)
                continue
            raise
    return client.chat.completions.create(**kwargs)
