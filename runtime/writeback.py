#!/usr/bin/env python3
"""Writeback: closes the loop by writing approved answers back into the wiki.

Two modes:
  human   — directly written to wiki (high confidence, permanent)
  system  — written as candidate (lower confidence, needs lint review)
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

from groq import Groq

from _retry import chat_with_retry, strip_think

REPO_ROOT = Path(__file__).parent.parent
WIKI_ROOT = REPO_ROOT / "substrate" / "wiki"
LOG_FILE = REPO_ROOT / "substrate" / "writeback.log"


def load_env():
    env_file = REPO_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    try:
        end = text.index("---", 3)
    except ValueError:
        return {}, text
    meta = {}
    for line in text[3:end].strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[end + 3:].strip()


def load_wiki_pages(subdomain: str) -> list[dict]:
    wiki_dir = WIKI_ROOT / subdomain
    if not wiki_dir.exists():
        return []
    pages = []
    for f in sorted(wiki_dir.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(text)
        pages.append({"slug": f.stem, "title": meta.get("title", f.stem), "body": body[:400]})
    return pages


DECIDE_TOOL = {
    "type": "function",
    "function": {
        "name": "writeback_decision",
        "description": "Decide where to write back the new Q&A into the wiki",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["update_existing", "create_new"],
                },
                "target_slug": {
                    "type": "string",
                    "description": "Slug of existing page to update, or new slug to create",
                },
                "title": {
                    "type": "string",
                    "description": "Title for new page (ignored if update_existing)",
                },
                "page_type": {
                    "type": "string",
                    "enum": ["entity", "concept", "procedure", "index"],
                },
                "section_header": {
                    "type": "string",
                    "description": "Markdown h2 header under which to insert the new content",
                },
            },
            "required": ["action", "target_slug", "title", "page_type", "section_header"],
        },
    },
}

MERGE_TOOL = {
    "type": "function",
    "function": {
        "name": "merged_page_content",
        "description": "Return the full updated markdown body of the wiki page",
        "parameters": {
            "type": "object",
            "properties": {
                "content": {"type": "string"},
            },
            "required": ["content"],
        },
    },
}

DECIDE_SYSTEM = (
    "You are a wiki editor. Given a Q&A pair and the existing wiki pages, "
    "decide whether to add this content to an existing page or create a new one. "
    "Prefer updating an existing page if the topic clearly fits. "
    "Create a new page only if no existing page covers this topic."
)

DECIDE_PROMPT = """\
Question: {question}
Answer: {answer}

Existing wiki pages in subdomain '{subdomain}':
{pages}

Decide where to write back this Q&A. Use the writeback_decision tool."""

MERGE_SYSTEM = (
    "You are a wiki editor. Integrate new Q&A content into an existing wiki page body. "
    "Preserve all existing content. Add a new section with the provided header. "
    "Do not duplicate existing information."
)

MERGE_PROMPT = """\
Existing page body:
{body}

Add this content under the header '{header}':
Q: {question}
A: {answer}

Return the complete updated page body using the merged_page_content tool."""


def decide_placement(question: str, answer: str, subdomain: str) -> dict:
    client = Groq()
    pages = load_wiki_pages(subdomain)
    pages_summary = "\n".join(f"- [{p['slug']}] {p['title']}: {p['body'][:120]}..." for p in pages)

    response = chat_with_retry(
        client,
        model="qwen/qwen3-32b",
        max_tokens=512,
        tools=[DECIDE_TOOL],
        tool_choice={"type": "function", "function": {"name": "writeback_decision"}},
        messages=[
            {"role": "system", "content": DECIDE_SYSTEM},
            {"role": "user", "content": DECIDE_PROMPT.format(
                question=question, answer=answer,
                subdomain=subdomain, pages=pages_summary,
            )},
        ],
    )
    msg = response.choices[0].message
    if msg.tool_calls:
        return json.loads(msg.tool_calls[0].function.arguments)
    return {
        "action": "create_new",
        "target_slug": "writeback-" + date.today().isoformat(),
        "title": question[:60],
        "page_type": "concept",
        "section_header": "Q&A",
    }


def merge_into_page(existing_body: str, question: str, answer: str, header: str) -> str:
    client = Groq()
    response = chat_with_retry(
        client,
        model="qwen/qwen3-32b",
        max_tokens=2048,
        tools=[MERGE_TOOL],
        tool_choice={"type": "function", "function": {"name": "merged_page_content"}},
        messages=[
            {"role": "system", "content": MERGE_SYSTEM},
            {"role": "user", "content": MERGE_PROMPT.format(
                body=existing_body, header=header,
                question=question, answer=answer,
            )},
        ],
    )
    msg = response.choices[0].message
    if msg.tool_calls:
        return json.loads(msg.tool_calls[0].function.arguments)["content"]
    return existing_body + f"\n\n## {header}\n\nQ: {question}\n\nA: {answer}\n"


def build_frontmatter(meta: dict, source: str, confidence: float) -> str:
    status = "candidate" if source == "system" else "confirmed"
    meta["last_updated"] = date.today().isoformat()
    meta["confidence"] = str(confidence)
    meta["writeback_source"] = source
    meta["status"] = status
    lines = ["---"]
    for k, v in meta.items():
        lines.append(f"{k}: {v}")
    lines.append("---\n")
    return "\n".join(lines)


def append_log(entry: dict) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_index(subdomain: str) -> None:
    index_script = Path(__file__).parent / "index.py"
    subprocess.run([sys.executable, str(index_script), "--subdomain", subdomain], check=False)


def writeback(question: str, answer: str, subdomain: str, source: str, confidence: float) -> Path:
    decision = decide_placement(question, answer, subdomain)
    wiki_dir = WIKI_ROOT / subdomain
    wiki_dir.mkdir(parents=True, exist_ok=True)

    slug = decision["target_slug"]
    page_path = wiki_dir / f"{slug}.md"

    if decision["action"] == "update_existing" and page_path.exists():
        existing_text = page_path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(existing_text)
        new_body = merge_into_page(body, question, answer, decision["section_header"])
        new_fm = build_frontmatter(meta, source, confidence)
    else:
        meta = {
            "title": decision["title"],
            "page_type": decision["page_type"],
            "subdomain": subdomain,
            "source": "writeback",
        }
        new_body = f"## {decision['section_header']}\n\nQ: {question}\n\nA: {answer}\n"
        new_fm = build_frontmatter(meta, source, confidence)

    page_path.write_text(new_fm + new_body, encoding="utf-8")
    append_log({
        "date": date.today().isoformat(),
        "subdomain": subdomain,
        "question": question,
        "slug": slug,
        "action": decision["action"],
        "source": source,
        "confidence": confidence,
    })
    run_index(subdomain)
    return page_path


def main():
    load_env()
    parser = argparse.ArgumentParser(description="Write back an approved answer into the wiki")
    parser.add_argument("--question", required=True)
    parser.add_argument("--answer", required=True)
    parser.add_argument("--subdomain", required=True)
    parser.add_argument("--source", choices=["human", "system"], default="human",
                        help="human=confirmed, system=candidate (needs lint review)")
    parser.add_argument("--confidence", type=float, default=0.95)
    args = parser.parse_args()

    if not os.environ.get("GROQ_API_KEY"):
        print("GROQ_API_KEY not set.", file=sys.stderr)
        sys.exit(1)

    print(f"Writing back to subdomain '{args.subdomain}' (source: {args.source}) ...")
    page_path = writeback(args.question, args.answer, args.subdomain, args.source, args.confidence)
    rel = page_path.relative_to(REPO_ROOT)
    print(f"  wrote {rel}")
    status = "confirmed" if args.source == "human" else "candidate (needs lint review)"
    print(f"  status: {status}")


if __name__ == "__main__":
    main()
