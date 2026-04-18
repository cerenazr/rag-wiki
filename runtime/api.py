#!/usr/bin/env python3
"""FastAPI — exposes the rag-wiki runtime as a REST API."""

import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).parent))

# Load .env before importing runtime modules
env_file = REPO_ROOT / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

from query import run_query
from writeback import writeback
from lint import find_candidates, find_issues, approve_page, reject_page, run_index
from ingest import read_source, compile_to_pages, write_wiki_page, run_eval

# ── App ────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="rag-wiki API",
    version="0.1.0",
    default_response_class=UnicodeJSONResponse,
)


class UnicodeJSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        import json
        return json.dumps(content, ensure_ascii=False).encode("utf-8")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Response models ────────────────────────────────────────────────────────────

class QueryResponse(BaseModel):
    answer: Optional[str]
    sources: list[str]
    confidence: float
    escalation: Optional[str]
    reason: Optional[str]


class QueryRequest(BaseModel):
    question: str
    subdomain: str


class WritebackRequest(BaseModel):
    question: str
    answer: str
    subdomain: str
    source: str = "human"
    confidence: float = 0.95


class WritebackResponse(BaseModel):
    slug: str
    status: str


class WikiPage(BaseModel):
    slug: str
    title: str
    page_type: str
    status: str
    confidence: str
    has_conflicts: bool
    body: str


class CandidatePage(BaseModel):
    slug: str
    title: str
    confidence: str
    warnings: list[str]
    body: str


class IngestResponse(BaseModel):
    subdomain: str
    pages_written: int
    conflicts: int


# ── Helpers ────────────────────────────────────────────────────────────────────

WIKI_ROOT = REPO_ROOT / "substrate" / "wiki"


def list_subdomains() -> list[str]:
    if not WIKI_ROOT.exists():
        return []
    return sorted(d.name for d in WIKI_ROOT.iterdir() if d.is_dir())


def parse_page(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        try:
            end = text.index("---", 3)
            for line in text[3:end].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = text[end + 3:].strip()
        except ValueError:
            pass
    return {"meta": meta, "body": body}


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"service": "rag-wiki", "version": "0.1.0",
            "subdomains": list_subdomains()}


@app.get("/subdomains")
def get_subdomains():
    return {"subdomains": list_subdomains()}


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    if req.subdomain not in list_subdomains():
        raise HTTPException(404, f"Subdomain '{req.subdomain}' not found")
    result = run_query(req.question, req.subdomain)
    return QueryResponse(
        answer=result.answer,
        sources=result.sources,
        confidence=result.confidence,
        escalation=result.escalation,
        reason=result.reason,
    )


@app.get("/wiki/{subdomain}", response_model=list[WikiPage])
def get_wiki(subdomain: str):
    wiki_dir = WIKI_ROOT / subdomain
    if not wiki_dir.exists():
        raise HTTPException(404, f"Subdomain '{subdomain}' not found")
    pages = []
    for f in sorted(wiki_dir.glob("*.md")):
        p = parse_page(f)
        meta = p["meta"]
        pages.append(WikiPage(
            slug=f.stem,
            title=meta.get("title", f.stem),
            page_type=meta.get("page_type", "unknown"),
            status=meta.get("status", "confirmed"),
            confidence=meta.get("confidence", "1.0"),
            has_conflicts=meta.get("has_conflicts", "false") == "true",
            body=p["body"],
        ))
    return pages


@app.get("/wiki/{subdomain}/{slug}", response_model=WikiPage)
def get_page(subdomain: str, slug: str):
    path = WIKI_ROOT / subdomain / f"{slug}.md"
    if not path.exists():
        raise HTTPException(404, f"Page '{slug}' not found")
    p = parse_page(path)
    meta = p["meta"]
    return WikiPage(
        slug=slug,
        title=meta.get("title", slug),
        page_type=meta.get("page_type", "unknown"),
        status=meta.get("status", "confirmed"),
        confidence=meta.get("confidence", "1.0"),
        has_conflicts=meta.get("has_conflicts", "false") == "true",
        body=p["body"],
    )


@app.post("/writeback", response_model=WritebackResponse)
def writeback_endpoint(req: WritebackRequest):
    if req.source not in ("human", "system"):
        raise HTTPException(400, "source must be 'human' or 'system'")
    page_path = writeback(
        question=req.question,
        answer=req.answer,
        subdomain=req.subdomain,
        source=req.source,
        confidence=req.confidence,
    )
    p = parse_page(page_path)
    return WritebackResponse(
        slug=page_path.stem,
        status=p["meta"].get("status", "confirmed"),
    )


@app.get("/lint/{subdomain}", response_model=list[CandidatePage])
def get_candidates(subdomain: str):
    candidates = find_candidates(subdomain)
    result = []
    for path in candidates:
        p = parse_page(path)
        meta = p["meta"]
        result.append(CandidatePage(
            slug=path.stem,
            title=meta.get("title", path.stem),
            confidence=meta.get("confidence", "?"),
            warnings=find_issues(path),
            body=p["body"],
        ))
    return result


@app.post("/lint/{subdomain}/{slug}/approve")
def approve(subdomain: str, slug: str):
    path = WIKI_ROOT / subdomain / f"{slug}.md"
    if not path.exists():
        raise HTTPException(404)
    approve_page(path)
    run_index(subdomain)
    return {"slug": slug, "status": "confirmed"}


@app.delete("/lint/{subdomain}/{slug}")
def reject(subdomain: str, slug: str):
    path = WIKI_ROOT / subdomain / f"{slug}.md"
    if not path.exists():
        raise HTTPException(404)
    reject_page(path)
    run_index(subdomain)
    return {"slug": slug, "status": "deleted"}


@app.post("/ingest", response_model=IngestResponse)
async def ingest(
    subdomain: str = Form(...),
    file: UploadFile = File(...),
):
    suffix = Path(file.filename or "source.md").suffix or ".md"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = Path(tmp.name)

    try:
        content = read_source(tmp_path)
        pages = compile_to_pages(content, subdomain, file.filename or "upload")
        wiki_root = REPO_ROOT / "substrate" / "wiki"
        conflicts = 0
        for page in pages:
            write_wiki_page(page, subdomain, file.filename or "upload", wiki_root)
            if page["has_conflicts"]:
                conflicts += 1

        from index import index_subdomain
        index_subdomain(subdomain)
    finally:
        tmp_path.unlink(missing_ok=True)

    return IngestResponse(
        subdomain=subdomain,
        pages_written=len(pages),
        conflicts=conflicts,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
