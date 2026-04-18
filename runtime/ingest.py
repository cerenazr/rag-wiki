#!/usr/bin/env python3
import argparse
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

from groq import Groq

REPO_ROOT = Path(__file__).parent.parent


def load_env():
    env_file = REPO_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


WIKI_PAGE_TOOL = {
    "type": "function",
    "function": {
        "name": "write_wiki_pages",
        "description": "Output compiled wiki pages extracted from source material",
        "parameters": {
            "type": "object",
            "properties": {
                "pages": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "slug": {
                                "type": "string",
                                "description": "Lowercase-hyphenated filename without extension",
                            },
                            "page_type": {
                                "type": "string",
                                "enum": ["entity", "concept", "procedure", "index"],
                            },
                            "content": {
                                "type": "string",
                                "description": (
                                    "Full markdown body. "
                                    "Prefix contradictions with CONFLICT: <description>. "
                                    "Use [[PageName]] for cross-references."
                                ),
                            },
                            "cross_refs": {"type": "array", "items": {"type": "string"}},
                            "has_conflicts": {"type": "boolean"},
                            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                        },
                        "required": [
                            "title", "slug", "page_type", "content",
                            "cross_refs", "has_conflicts", "confidence",
                        ],
                    },
                }
            },
            "required": ["pages"],
        },
    },
}

SYSTEM_PROMPT = """\
You are a wiki compiler. Transform raw source material into structured wiki pages.

Rules:
1. Extract distinct entities, concepts, and procedures into separate pages.
2. Do NOT add information absent from the source. If unsure, omit.
3. If the source contains contradictions, prefix the relevant section with CONFLICT: <description>.
4. Use [[PageName]] syntax for cross-references between pages.
5. Keep content faithful to source terminology and tone.
6. page_type guide:
   - entity: person, organization, product, system
   - concept: definition, rule, principle
   - procedure: step-by-step process
   - index: overview or table of contents"""

USER_PROMPT = """\
Subdomain: {subdomain}
Source file: {source_path}

---
{content}
---

Compile this into wiki pages using the write_wiki_pages tool."""


CHUNK_CHARS = 2500  # conservative: leaves room for system prompt + tool schema


def read_source(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            print("pypdf not installed. Run: pip install pypdf", file=sys.stderr)
            sys.exit(1)
        reader = PdfReader(path)
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    return path.read_text(encoding="utf-8")


def chunk_text(text: str, size: int = CHUNK_CHARS) -> list[str]:
    """Split text into chunks at line boundaries, respecting size limit."""
    lines = text.splitlines()
    chunks, current = [], ""
    for line in lines:
        if len(current) + len(line) + 1 > size and current:
            chunks.append(current.strip())
            current = line
        else:
            current += "\n" + line
    if current.strip():
        chunks.append(current.strip())
    return [c for c in chunks if c]


def compile_chunk(content: str, subdomain: str, source_path: str) -> list[dict]:
    """Compile a single content chunk into wiki pages."""
    from _retry import chat_with_retry
    client = Groq()
    response = chat_with_retry(
        client,
        model="qwen/qwen3-32b",
        max_tokens=4096,
        tools=[WIKI_PAGE_TOOL],
        tool_choice={"type": "function", "function": {"name": "write_wiki_pages"}},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": USER_PROMPT.format(
                    subdomain=subdomain,
                    source_path=source_path,
                    content=content,
                ),
            },
        ],
    )
    msg = response.choices[0].message
    if msg.tool_calls:
        return json.loads(msg.tool_calls[0].function.arguments)["pages"]
    return []


def compile_to_pages(content: str, subdomain: str, source_path: str) -> list[dict]:
    """Auto-chunk large content and merge results, deduplicating by slug."""
    chunks = chunk_text(content)
    if len(chunks) == 1:
        return compile_chunk(chunks[0], subdomain, source_path)

    print(f"  chunked into {len(chunks)} parts")
    seen_slugs: set[str] = set()
    all_pages: list[dict] = []
    for i, chunk in enumerate(chunks, 1):
        print(f"  compiling chunk {i}/{len(chunks)} ...")
        pages = compile_chunk(chunk, subdomain, source_path)
        for page in pages:
            if page["slug"] not in seen_slugs:
                seen_slugs.add(page["slug"])
                all_pages.append(page)
            else:
                # Merge content into existing page
                for existing in all_pages:
                    if existing["slug"] == page["slug"]:
                        existing["content"] += "\n\n" + page["content"]
                        existing["cross_refs"] = list(set(
                            existing["cross_refs"] + page["cross_refs"]
                        ))
                        existing["has_conflicts"] = existing["has_conflicts"] or page["has_conflicts"]
                        break
    return all_pages


def write_wiki_page(page: dict, subdomain: str, source_path: str, wiki_root: Path) -> Path:
    out_dir = wiki_root / subdomain
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{page['slug']}.md"
    frontmatter = (
        f"---\n"
        f"title: {page['title']}\n"
        f"page_type: {page['page_type']}\n"
        f"subdomain: {subdomain}\n"
        f"source: {source_path}\n"
        f"last_updated: {date.today().isoformat()}\n"
        f"confidence: {page['confidence']}\n"
        f"has_conflicts: {str(page['has_conflicts']).lower()}\n"
        f"cross_refs: {json.dumps(page['cross_refs'])}\n"
        f"---\n\n"
    )
    out_path.write_text(frontmatter + page["content"], encoding="utf-8")
    return out_path


def run_index(subdomain: str) -> int:
    index_script = Path(__file__).parent / "index.py"
    result = subprocess.run([sys.executable, str(index_script), "--subdomain", subdomain])
    return result.returncode


def run_eval() -> int:
    eval_script = REPO_ROOT / "eval" / "run.py"
    if not eval_script.exists():
        return 0
    result = subprocess.run([sys.executable, str(eval_script)])
    return result.returncode


def main():
    load_env()

    parser = argparse.ArgumentParser(description="Ingest a source file into the wiki")
    parser.add_argument("source", type=Path, help="Path to source file (MD/TXT/PDF)")
    parser.add_argument("--subdomain", required=True, help="Target subdomain name")
    parser.add_argument("--skip-eval", action="store_true", help="Skip ratchet eval after ingest")
    args = parser.parse_args()

    if not args.source.exists():
        print(f"Source not found: {args.source}", file=sys.stderr)
        sys.exit(1)

    if not os.environ.get("GROQ_API_KEY"):
        print("GROQ_API_KEY not set. Add it to .env or export it.", file=sys.stderr)
        sys.exit(1)

    wiki_root = REPO_ROOT / "substrate" / "wiki"

    print(f"Reading {args.source} ...")
    content = read_source(args.source)
    print(f"  {len(content):,} chars")

    print("Compiling to wiki pages ...")
    pages = compile_to_pages(content, args.subdomain, str(args.source))
    print(f"  {len(pages)} pages")

    conflicts = 0
    for page in pages:
        out_path = write_wiki_page(page, args.subdomain, str(args.source), wiki_root)
        flag = " [CONFLICT]" if page["has_conflicts"] else ""
        rel = out_path.relative_to(REPO_ROOT)
        print(f"  wrote {rel}{flag}")
        if page["has_conflicts"]:
            conflicts += 1

    print(f"\nDone: {len(pages)} pages, {conflicts} conflict(s) flagged.")

    print("\nIndexing into chromadb ...")
    run_index(args.subdomain)

    if not args.skip_eval:
        print("\nRunning ratchet eval ...")
        rc = run_eval()
        if rc != 0:
            print("EVAL FAILED — ratchet broken. Review before proceeding.", file=sys.stderr)
            sys.exit(rc)
        print("Eval passed.")


if __name__ == "__main__":
    main()
