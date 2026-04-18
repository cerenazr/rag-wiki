#!/usr/bin/env python3
"""Query pipeline: retrieve → generate → verify → gate."""

import argparse
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import chromadb
from groq import Groq

from verify import verify
from _retry import chat_with_retry, strip_think

REPO_ROOT = Path(__file__).parent.parent
CHROMA_PATH = Path(__file__).parent / ".chroma"


def load_env():
    env_file = REPO_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def load_guidelines(subdomain: str) -> str:
    path = REPO_ROOT / "substrate" / "guidelines" / f"{subdomain}.md"
    return path.read_text(encoding="utf-8") if path.exists() else "No guidelines defined."


def load_schema(subdomain: str) -> dict:
    path = REPO_ROOT / "schema" / f"{subdomain}.yaml"
    if not path.exists():
        return {"escalation_threshold": "0.75"}
    schema = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and ": " in line:
            k, v = line.split(": ", 1)
            schema[k.strip()] = v.strip()
    return schema


def retrieve_pages(question: str, subdomain: str, top_k: int = 8) -> list[dict]:
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    try:
        collection = client.get_collection(subdomain)
    except Exception:
        return []
    count = collection.count()
    if count == 0:
        return []
    results = collection.query(query_texts=[question], n_results=min(top_k, count))
    pages = []
    for i, doc in enumerate(results["documents"][0]):
        meta = results["metadatas"][0][i]
        pages.append({"title": meta["title"], "content": doc, "slug": meta["slug"]})
    return pages


GENERATE_SYSTEM = (
    "You are a domain-specific assistant. "
    "Answer questions based ONLY on the provided wiki pages. "
    "If the pages don't contain enough information, say so clearly — do not guess."
)

GENERATE_PROMPT = """\
Question: {question}

Wiki pages:
{pages}

Answer completely — include all key facts from the pages above. Cite sources using [PageTitle] notation."""


def generate_answer(question: str, pages: list[dict]) -> str:
    client = Groq()
    pages_text = "\n\n---\n\n".join(f"[{p['title']}]\n{p['content']}" for p in pages)
    response = chat_with_retry(
        client,
        model="qwen/qwen3-32b",
        max_tokens=2048,
        temperature=0,
        messages=[
            {"role": "system", "content": GENERATE_SYSTEM},
            {"role": "user", "content": GENERATE_PROMPT.format(
                question=question, pages=pages_text
            )},
        ],
    )
    return strip_think(response.choices[0].message.content or "")


SCOPE_SYSTEM = (
    "You are a domain scope classifier. "
    "Answer with exactly one word: IN_SCOPE or OUT_OF_SCOPE."
)

SCOPE_PROMPT = """\
Domain guidelines:
{guidelines}

Question: {question}

Is this question within the domain described by the guidelines?
Reply with exactly one word: IN_SCOPE or OUT_OF_SCOPE."""


def is_in_scope(question: str, guidelines: str) -> bool:
    client = Groq()
    response = chat_with_retry(
        client,
        model="qwen/qwen3-32b",
        max_tokens=16,
        temperature=0,
        messages=[
            {"role": "system", "content": SCOPE_SYSTEM},
            {"role": "user", "content": SCOPE_PROMPT.format(
                guidelines=guidelines, question=question
            )},
        ],
    )
    verdict = strip_think(response.choices[0].message.content or "").strip().upper()
    return "OUT_OF_SCOPE" not in verdict


@dataclass
class QueryResult:
    answer: str | None
    sources: list[str] = field(default_factory=list)
    confidence: float = 0.0
    escalation: str | None = None
    reason: str | None = None


def run_query(question: str, subdomain: str) -> QueryResult:
    guidelines = load_guidelines(subdomain)
    schema = load_schema(subdomain)
    threshold = float(schema.get("escalation_threshold", 0.75))

    if not is_in_scope(question, guidelines):
        return QueryResult(
            answer=None,
            escalation="out_of_scope",
            reason="Bu soru bu subdomain'in kapsamı dışında.",
        )

    pages = retrieve_pages(question, subdomain)
    if not pages:
        return QueryResult(
            answer=None,
            escalation="uncertain",
            reason="Wiki'de bu soru için ilgili sayfa bulunamadı. Önce `index.py` çalıştırın.",
        )

    draft = generate_answer(question, pages)
    result = verify(question, draft, pages, guidelines)

    if result["passes"] and result["confidence"] >= threshold:
        return QueryResult(
            answer=draft,
            sources=[p["title"] for p in pages],
            confidence=result["confidence"],
        )

    return QueryResult(
        answer=None,
        confidence=result["confidence"],
        escalation=result["escalation_type"],
        reason=result["reason"],
    )


def main():
    load_env()
    parser = argparse.ArgumentParser(description="Query the rag-wiki")
    parser.add_argument("question", help="Question to ask")
    parser.add_argument("--subdomain", required=True)
    args = parser.parse_args()

    if not os.environ.get("GROQ_API_KEY"):
        print("GROQ_API_KEY not set.", file=sys.stderr)
        sys.exit(1)

    result = run_query(args.question, args.subdomain)

    if result.answer:
        print(f"\n{result.answer}")
        print(f"\nSources: {', '.join(result.sources)}")
        print(f"Confidence: {result.confidence:.0%}")
    else:
        print(f"\n[ESCALATION: {result.escalation}]")
        print(f"Neden: {result.reason}")
        sys.exit(2)


if __name__ == "__main__":
    main()
