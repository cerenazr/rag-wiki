import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "runtime"))

# Load .env before anything else
env_file = REPO_ROOT / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

import streamlit as st
from query import run_query
from writeback import writeback
from lint import find_candidates, find_issues, approve_page, reject_page, run_index

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="rag-wiki", page_icon="📖", layout="wide")

# ── Helpers ────────────────────────────────────────────────────────────────────

def list_subdomains() -> list[str]:
    wiki_root = REPO_ROOT / "substrate" / "wiki"
    if not wiki_root.exists():
        return []
    return sorted([d.name for d in wiki_root.iterdir() if d.is_dir()])


def list_wiki_pages(subdomain: str) -> list[dict]:
    wiki_dir = REPO_ROOT / "substrate" / "wiki" / subdomain
    if not wiki_dir.exists():
        return []
    pages = []
    for f in sorted(wiki_dir.glob("*.md")):
        text = f.read_text(encoding="utf-8")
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
        pages.append({"slug": f.stem, "meta": meta, "body": body, "path": f})
    return pages

# ── Sidebar ────────────────────────────────────────────────────────────────────
st.sidebar.title("rag-wiki")
subdomains = list_subdomains()

if not subdomains:
    st.sidebar.warning("Wiki boş. Önce bir kaynak ingest edin.")
    st.stop()

subdomain = st.sidebar.selectbox("Subdomain", subdomains)

tab_query, tab_wiki, tab_lint = st.tabs(["💬 Soru Sor", "📚 Wiki", "🔍 Lint"])

# ── TAB 1: Query ───────────────────────────────────────────────────────────────
with tab_query:
    st.header("Soru Sor")
    question = st.text_input("Sorunuzu yazın", placeholder="rag-wiki nedir?", key="question")

    if st.button("Sor", type="primary") and question:
        with st.spinner("Düşünüyor..."):
            result = run_query(question, subdomain)
        st.session_state["last_result"] = result
        st.session_state["last_question"] = question

    result = st.session_state.get("last_result")
    last_q = st.session_state.get("last_question", "")

    if result:
        if result.answer:
            st.success("Cevap")
            st.markdown(result.answer)
            col1, col2 = st.columns(2)
            with col1:
                st.caption(f"Confidence: **{result.confidence:.0%}**")
            with col2:
                if result.sources:
                    st.caption("Kaynaklar: " + " · ".join(f"`{s}`" for s in result.sources))
        else:
            st.warning(f"Eskalasyon: **{result.escalation}**")
            st.caption(result.reason or "")

            st.divider()
            st.subheader("İnsan Cevabı Yaz")
            st.caption("Bu cevap wiki'ye **confirmed** olarak yazılacak.")
            human_answer = st.text_area("Cevap", key="human_answer", height=120)
            confidence = st.slider("Confidence", 0.5, 1.0, 0.95, 0.05)

            if st.button("Wiki'ye Kaydet", type="primary") and human_answer:
                with st.spinner("Yazılıyor..."):
                    page_path = writeback(
                        question=last_q,
                        answer=human_answer,
                        subdomain=subdomain,
                        source="human",
                        confidence=confidence,
                    )
                rel = page_path.relative_to(REPO_ROOT)
                st.success(f"Kaydedildi: `{rel}`")
                st.session_state.pop("last_result", None)

# ── TAB 2: Wiki Browser ────────────────────────────────────────────────────────
with tab_wiki:
    st.header(f"Wiki — {subdomain}")
    pages = list_wiki_pages(subdomain)

    if not pages:
        st.info("Bu subdomain'de henüz wiki sayfası yok.")
    else:
        for page in pages:
            meta = page["meta"]
            status = meta.get("status", "confirmed")
            conf = meta.get("confidence", "?")
            label = f"**{meta.get('title', page['slug'])}**  `{meta.get('page_type','?')}`"
            badge = "🟡 candidate" if status == "candidate" else "🟢 confirmed"
            with st.expander(f"{label}  —  {badge}  conf: {conf}"):
                st.markdown(page["body"])
                cols = st.columns(3)
                cols[0].caption(f"source: {meta.get('source','?')}")
                cols[1].caption(f"updated: {meta.get('last_updated','?')}")
                cols[2].caption(f"slug: {page['slug']}")

# ── TAB 3: Lint ────────────────────────────────────────────────────────────────
with tab_lint:
    st.header(f"Lint — {subdomain}")
    candidates = find_candidates(subdomain)

    if not candidates:
        st.success("Onay bekleyen sayfa yok.")
    else:
        st.info(f"**{len(candidates)}** candidate sayfa inceleme bekliyor.")

        for path in candidates:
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

            issues = find_issues(path)
            title = meta.get("title", path.stem)
            rel = str(path.relative_to(REPO_ROOT))

            with st.expander(f"📄 {title}  (`{path.stem}`)"):
                if issues:
                    st.warning("Uyarılar: " + " · ".join(issues))
                st.markdown(body)
                st.caption(f"confidence: {meta.get('confidence','?')}  ·  "
                           f"source: {meta.get('writeback_source','?')}  ·  "
                           f"updated: {meta.get('last_updated','?')}")

                col_a, col_r, _ = st.columns([1, 1, 4])
                key_prefix = path.stem

                if col_a.button("✅ Onayla", key=f"approve_{key_prefix}"):
                    approve_page(path)
                    run_index(subdomain)
                    st.success(f"`{path.stem}` onaylandı.")
                    st.rerun()

                if col_r.button("❌ Reddet", key=f"reject_{key_prefix}"):
                    reject_page(path)
                    run_index(subdomain)
                    st.warning(f"`{path.stem}` silindi.")
                    st.rerun()
