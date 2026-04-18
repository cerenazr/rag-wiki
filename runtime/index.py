#!/usr/bin/env python3
"""Build or update chromadb index from compiled wiki pages."""

import argparse
import os
import sys
from pathlib import Path

import chromadb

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


def index_subdomain(subdomain: str) -> int:
    wiki_dir = REPO_ROOT / "substrate" / "wiki" / subdomain
    if not wiki_dir.exists():
        print(f"No wiki pages for subdomain: {subdomain}", file=sys.stderr)
        return 0

    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    collection = client.get_or_create_collection(
        name=subdomain,
        metadata={"hnsw:space": "cosine"},
    )

    ids, documents, metadatas = [], [], []
    for page in sorted(wiki_dir.glob("*.md")):
        text = page.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(text)
        title = meta.get("title", page.stem)
        ids.append(page.stem)
        documents.append(f"{title}\n\n{body}")
        metadatas.append({
            "title": title,
            "page_type": meta.get("page_type", "unknown"),
            "source": meta.get("source", ""),
            "slug": page.stem,
            "has_conflicts": meta.get("has_conflicts", "false"),
        })

    if ids:
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    return len(ids)


def main():
    load_env()
    parser = argparse.ArgumentParser(description="Index wiki pages into chromadb")
    parser.add_argument("--subdomain", required=True)
    args = parser.parse_args()

    count = index_subdomain(args.subdomain)
    print(f"Indexed {count} pages for subdomain '{args.subdomain}'")


if __name__ == "__main__":
    main()
