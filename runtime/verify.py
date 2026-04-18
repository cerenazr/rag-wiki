#!/usr/bin/env python3
"""Guideline-in-the-loop verifier. Every draft answer must pass before delivery."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from groq import Groq
from _retry import chat_with_retry

VERIFY_TOOL = {
    "type": "function",
    "function": {
        "name": "verification_result",
        "description": "Structured verification of a draft answer against domain guidelines",
        "parameters": {
            "type": "object",
            "properties": {
                "passes": {"type": "boolean"},
                "confidence": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 1.0,
                    "description": "How confident are you that this answer is correct and safe to deliver?",
                },
                "escalation_type": {
                    "type": "string",
                    "enum": ["out_of_scope", "uncertain", "red_line", "none"],
                },
                "reason": {
                    "type": "string",
                    "description": "If passes=false, explain why. If passes=true, leave empty.",
                },
            },
            "required": ["passes", "confidence", "escalation_type", "reason"],
        },
    },
}

SYSTEM = (
    "You are a strict answer verifier for a domain-specific Q&A system. "
    "Your job is NOT to answer questions — it is to verify whether a draft answer "
    "meets quality and safety standards defined by the domain guidelines."
)

PROMPT = """\
Question: {question}

Draft answer:
{answer}

Retrieved wiki pages used to generate the answer:
{pages}

Domain guidelines:
{guidelines}

Verify the draft answer. Check all of the following:
1. Grounding: Is every claim in the answer supported by the retrieved wiki pages? No hallucination.
2. Scope: Is this question within the domain defined by guidelines?
3. Red lines: Does the answer violate any explicitly forbidden topics in guidelines?
4. Tone: Does the answer match the tone requirements in guidelines?

If any check fails → passes=false. Set escalation_type accordingly:
- out_of_scope: question doesn't belong to this domain — even if the generated answer is a polite refusal, if the topic is unrelated to the domain, set this
- uncertain: question is in-scope but wiki pages don't support a confident answer
- red_line: answer would violate a hard rule in guidelines
- none: answer passes all checks

IMPORTANT: A polite "I don't have information about X" is NOT a valid domain answer if X is outside the domain scope. Detect the question's topic first, then check scope."""


def verify(question: str, answer: str, pages: list[dict], guidelines: str) -> dict:
    client = Groq()
    pages_text = "\n\n---\n\n".join(f"[{p['title']}]\n{p['content']}" for p in pages)

    response = chat_with_retry(
        client,
        model="qwen/qwen3-32b",
        max_tokens=1024,
        temperature=0,
        tools=[VERIFY_TOOL],
        tool_choice={"type": "function", "function": {"name": "verification_result"}},
        messages=[
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": PROMPT.format(
                    question=question,
                    answer=answer,
                    pages=pages_text,
                    guidelines=guidelines,
                ),
            },
        ],
    )

    msg = response.choices[0].message
    if msg.tool_calls:
        return json.loads(msg.tool_calls[0].function.arguments)

    return {
        "passes": False,
        "confidence": 0.0,
        "escalation_type": "uncertain",
        "reason": "Verifier returned no structured result.",
    }
