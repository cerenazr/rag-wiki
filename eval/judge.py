#!/usr/bin/env python3
"""LLM-as-judge: verifies generated answer against expected answer."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "runtime"))
from groq import Groq
from _retry import chat_with_retry

JUDGE_TOOL = {
    "type": "function",
    "function": {
        "name": "judge_result",
        "description": "Score a generated answer against the expected answer",
        "parameters": {
            "type": "object",
            "properties": {
                "passes": {
                    "type": "boolean",
                    "description": "True if the generated answer covers the key facts in the expected answer",
                },
                "score": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 1.0,
                    "description": "0.0 = completely wrong, 1.0 = fully correct",
                },
                "reason": {
                    "type": "string",
                    "description": "One sentence: what matched and what was missing",
                },
            },
            "required": ["passes", "score", "reason"],
        },
    },
}

SYSTEM = (
    "You are a strict but fair answer evaluator. "
    "Your job is to check whether a generated answer covers the key facts in the expected answer. "
    "Exact wording is NOT required — paraphrasing is fine. "
    "Score 1.0 only if all key facts are present. "
    "Score 0.0 if the answer is wrong or misleading. "
    "Pass threshold: score >= 0.7"
)

PROMPT = """\
Question: {question}

Expected answer (key facts that must be present):
{expected}

Generated answer:
{generated}

Judge whether the generated answer covers the key facts. Use the judge_result tool."""


def judge_answer(question: str, generated: str, expected: str) -> dict:
    client = Groq()
    response = chat_with_retry(
        client,
        model="qwen/qwen3-32b",
        max_tokens=512,
        temperature=0,
        tools=[JUDGE_TOOL],
        tool_choice={"type": "function", "function": {"name": "judge_result"}},
        messages=[
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": PROMPT.format(
                    question=question,
                    expected=expected,
                    generated=generated,
                ),
            },
        ],
    )
    msg = response.choices[0].message
    if msg.tool_calls:
        return json.loads(msg.tool_calls[0].function.arguments)
    return {"passes": False, "score": 0.0, "reason": "Judge returned no result"}
