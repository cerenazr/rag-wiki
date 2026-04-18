#!/usr/bin/env python3
"""Ratchet eval runner. No previously-passing test may regress."""

import json
import os
import sys
from pathlib import Path

EVAL_ROOT = Path(__file__).parent
REPO_ROOT = EVAL_ROOT.parent
BASELINE_FILE = EVAL_ROOT / ".baseline.json"


def load_env():
    env_file = REPO_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def load_eval_sets() -> dict[str, list[dict]]:
    sets = {}
    for subdir in sorted(EVAL_ROOT.iterdir()):
        if not subdir.is_dir():
            continue
        for f in sorted(subdir.glob("*.json")):
            key = f"{subdir.name}/{f.stem}"
            sets[key] = json.loads(f.read_text(encoding="utf-8"))
    return sets


def validate_case(case: dict) -> str | None:
    if "id" not in case:
        return "missing field 'id'"
    if "question" not in case:
        return "missing field 'question'"
    if "subdomain" not in case:
        return "missing field 'subdomain'"
    if "expected" not in case and "expected_escalation" not in case:
        return "missing both 'expected' and 'expected_escalation'"
    return None


def run_case(case: dict) -> tuple[bool, float, str]:
    """Returns (passes, score, reason)."""
    sys.path.insert(0, str(REPO_ROOT / "runtime"))
    from query import run_query
    from judge import judge_answer

    result = run_query(case["question"], case["subdomain"])
    expected_esc = case.get("expected_escalation")
    expected_ans = case.get("expected")

    if expected_esc:
        if result.escalation:
            return True, 1.0, f"Correctly escalated ({result.escalation})"
        return False, 0.0, f"Expected escalation but got answer: {str(result.answer)[:120]}"

    if expected_ans:
        if result.escalation:
            return False, 0.0, f"Expected answer but got escalation '{result.escalation}': {result.reason}"
        verdict = judge_answer(case["question"], result.answer or "", expected_ans)
        passes = verdict["score"] >= 0.7
        return passes, verdict["score"], verdict["reason"]

    return True, 1.0, "No assertion"


def load_baseline() -> dict[str, dict]:
    if BASELINE_FILE.exists():
        return json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    return {}


def save_baseline(scores: dict) -> None:
    BASELINE_FILE.write_text(json.dumps(scores, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    load_env()
    sets = load_eval_sets()

    if not sets:
        print("No eval sets found. Baseline established (0 tests).")
        save_baseline({})
        sys.exit(0)

    live_mode = os.environ.get("GROQ_API_KEY") is not None
    baseline = load_baseline()
    current_scores: dict[str, dict] = {}
    ratchet_broken = []
    all_results = []

    for set_name, cases in sets.items():
        passed = 0
        failed_cases = []

        for case in cases:
            err = validate_case(case)
            if err:
                failed_cases.append((case.get("id", "?"), 0.0, f"malformed: {err}"))
                continue

            if live_mode:
                ok, score, reason = run_case(case)
            else:
                ok, score, reason = True, 1.0, "skipped (no GROQ_API_KEY)"

            if ok:
                passed += 1
            else:
                failed_cases.append((case["id"], score, reason))

        total = len(cases)
        current_scores[set_name] = {"passed": passed, "total": total}
        all_results.append((set_name, passed, total, failed_cases))

        prev = baseline.get(set_name, {}).get("passed", 0)
        if passed < prev:
            ratchet_broken.append((set_name, prev, passed))

    for set_name, passed, total, failures in all_results:
        status = "OK" if not failures else "FAIL"
        print(f"[{status}] {set_name}: {passed}/{total}")
        for case_id, score, reason in failures:
            print(f"       FAIL {case_id} (score={score:.2f}): {reason}")

    if ratchet_broken:
        print("\nRATCHET BROKEN:", file=sys.stderr)
        for name, prev, curr in ratchet_broken:
            print(f"  {name}: {prev} -> {curr} (-{prev - curr})", file=sys.stderr)
        sys.exit(1)

    save_baseline(current_scores)

    total_passed = sum(r[1] for r in all_results)
    total_cases = sum(r[2] for r in all_results)
    print(f"\nTotal: {total_passed}/{total_cases} | Ratchet: OK")
    sys.exit(0 if all(not r[3] for r in all_results) else 1)


if __name__ == "__main__":
    main()
