#!/usr/bin/env python3
"""Lint pass: surface candidate wiki pages for human review.

Candidate pages (status: candidate) are written by the system via writeback.
This pass lets a human promote them to confirmed or reject them.
Also flags: broken cross-references, low confidence, unresolved conflicts.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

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


def write_frontmatter(meta: dict, body: str) -> str:
    lines = ["---"]
    for k, v in meta.items():
        lines.append(f"{k}: {v}")
    lines.append("---\n")
    return "\n".join(lines) + body


def find_candidates(subdomain: str | None) -> list[Path]:
    if subdomain:
        dirs = [WIKI_ROOT / subdomain] if (WIKI_ROOT / subdomain).exists() else []
    else:
        dirs = [d for d in WIKI_ROOT.iterdir() if d.is_dir()]

    candidates = []
    for d in sorted(dirs):
        for f in sorted(d.glob("*.md")):
            text = f.read_text(encoding="utf-8")
            meta, _ = parse_frontmatter(text)
            if meta.get("status") == "candidate":
                candidates.append(f)
    return candidates


def find_issues(path: Path) -> list[str]:
    """Return a list of lint warnings for a wiki page."""
    text = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(text)
    issues = []

    if meta.get("has_conflicts", "false") == "true":
        issues.append("has unresolved CONFLICT markers")

    try:
        conf = float(meta.get("confidence", "1.0"))
        if conf < 0.7:
            issues.append(f"low confidence ({conf})")
    except ValueError:
        pass

    cross_refs = re.findall(r"\[\[(.+?)\]\]", body)
    wiki_dir = path.parent
    for ref in cross_refs:
        slug = ref.lower().replace(" ", "-")
        if not (wiki_dir / f"{slug}.md").exists():
            issues.append(f"broken cross-ref [[{ref}]]")

    return issues


def approve_page(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(text)
    meta["status"] = "confirmed"
    meta["last_updated"] = date.today().isoformat()
    path.write_text(write_frontmatter(meta, body), encoding="utf-8")


def reject_page(path: Path) -> None:
    path.unlink()


def run_index(subdomain: str) -> None:
    index_script = Path(__file__).parent / "index.py"
    subprocess.run([sys.executable, str(index_script), "--subdomain", subdomain],
                   capture_output=True)


def run_eval() -> int:
    eval_script = REPO_ROOT / "eval" / "run.py"
    if not eval_script.exists():
        return 0
    result = subprocess.run([sys.executable, str(eval_script)])
    return result.returncode


def append_log(entry: dict) -> None:
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


DIVIDER = "-" * 60


def review_interactive(candidates: list[Path]) -> dict[str, int]:
    counts = {"approved": 0, "rejected": 0, "skipped": 0}
    reindex_subdomains: set[str] = set()

    for i, path in enumerate(candidates, 1):
        text = path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(text)
        issues = find_issues(path)
        subdomain = meta.get("subdomain", path.parent.name)

        print(f"\n{DIVIDER}")
        print(f"[{i}/{len(candidates)}] {path.relative_to(REPO_ROOT)}")
        print(f"  title     : {meta.get('title', '?')}")
        print(f"  source    : {meta.get('writeback_source', '?')}")
        print(f"  confidence: {meta.get('confidence', '?')}")
        print(f"  updated   : {meta.get('last_updated', '?')}")
        if issues:
            print(f"  warnings  : {' | '.join(issues)}")
        print(f"\n{body[:600]}{'...' if len(body) > 600 else ''}")
        print()

        while True:
            choice = input("  [a]pprove / [r]eject / [s]kip / [q]uit: ").strip().lower()
            if choice in ("a", "r", "s", "q"):
                break

        if choice == "q":
            print("Lint pass aborted.")
            break

        if choice == "a":
            approve_page(path)
            reindex_subdomains.add(subdomain)
            counts["approved"] += 1
            append_log({"date": date.today().isoformat(), "action": "approved",
                        "slug": path.stem, "subdomain": subdomain})
            print(f"  approved → {path.stem}")

        elif choice == "r":
            reject_page(path)
            reindex_subdomains.add(subdomain)
            counts["rejected"] += 1
            append_log({"date": date.today().isoformat(), "action": "rejected",
                        "slug": path.stem, "subdomain": subdomain})
            print(f"  rejected → {path.stem} deleted")

        else:
            counts["skipped"] += 1
            print(f"  skipped")

    for sd in reindex_subdomains:
        print(f"\nRe-indexing '{sd}' ...")
        run_index(sd)

    return counts


def review_report(candidates: list[Path]) -> None:
    """Non-interactive: just report issues without modifying anything."""
    if not candidates:
        print("No candidate pages found.")
        return

    for path in candidates:
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        issues = find_issues(path)
        rel = path.relative_to(REPO_ROOT)
        issue_str = f"  [{', '.join(issues)}]" if issues else ""
        print(f"  candidate  {rel}{issue_str}")


def main():
    load_env()
    parser = argparse.ArgumentParser(description="Lint wiki pages — review candidates and flag issues")
    parser.add_argument("--subdomain", help="Limit to one subdomain (default: all)")
    parser.add_argument("--report", action="store_true",
                        help="Non-interactive: list candidates and issues, exit")
    parser.add_argument("--skip-eval", action="store_true")
    args = parser.parse_args()

    candidates = find_candidates(args.subdomain)

    if args.report:
        label = f"subdomain '{args.subdomain}'" if args.subdomain else "all subdomains"
        print(f"Lint report — {label}")
        print(f"  {len(candidates)} candidate page(s)\n")
        review_report(candidates)
        sys.exit(0)

    if not candidates:
        print("No candidate pages. Nothing to lint.")
        sys.exit(0)

    print(f"Lint pass — {len(candidates)} candidate page(s) to review")
    counts = review_interactive(candidates)

    print(f"\n{DIVIDER}")
    print(f"Done: {counts['approved']} approved, {counts['rejected']} rejected, "
          f"{counts['skipped']} skipped")

    if not args.skip_eval and (counts["approved"] or counts["rejected"]):
        print("\nRunning ratchet eval ...")
        rc = run_eval()
        if rc != 0:
            print("EVAL FAILED — review before proceeding.", file=sys.stderr)
            sys.exit(rc)
        print("Eval passed.")


if __name__ == "__main__":
    main()
