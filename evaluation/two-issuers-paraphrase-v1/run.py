"""Score the frozen paraphrase questions through the public CLI; record every outcome, never stop on a failure.

Usage: python evaluation/two-issuers-paraphrase-v1/run.py [--questions PATH] > results.json
Exit code is always 0 when the run completes; pass/fail per case is in the JSON.
"""
import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SCALE = {"billion": Decimal(10) ** 9, "million": Decimal(10) ** 6}


def displayed_usd(text, unit):
    """Return the USD amount a display string states, or None if it is not 'USD <number> <unit>'."""
    match = re.fullmatch(r"USD (-?[\d,]+(?:\.\d+)?) (billion|million)", text or "")
    if not match or match.group(2) != unit:
        return None
    try:
        return Decimal(match.group(1).replace(",", "")) * SCALE[unit]
    except InvalidOperation:
        return None


def score(case):
    folder = ROOT / "examples" / case["root"]
    snapshot = json.loads((folder / "data/reviewed_snapshot.json").read_text(encoding="utf-8"))
    raw_table = (folder / "output/fact_table.json").read_bytes()
    table_ok = hashlib.sha256(raw_table).hexdigest() == snapshot["fact_table_sha256"]
    cmd = [sys.executable, "-m", "finreport", "--root", str(folder), "answer", case["q"], "--json"]
    reply = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           env=dict(os.environ, PYTHONIOENCODING="utf-8", CUDA_VISIBLE_DEVICES="-1"),
                           timeout=60)
    failures = [] if table_ok else ["fact_table_sha256 mismatch"]
    try:
        result = json.loads(reply.stdout)["answer"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return dict(id=case["id"], q=case["q"], expected_status=case["status"], status=None,
                    exit_code=reply.returncode, reason=None, passed=False,
                    failures=failures + ["no JSON answer on stdout: " + reply.stderr.strip()[-300:]])
    status, value, refs = result.get("status"), result.get("value"), result.get("evidence") or []
    if status != case["status"]:
        failures.append(f"status {status!r} != expected {case['status']!r}")
    if case["status"] == "answered" and status == "answered":
        source = result["source"]
        if source["accession"] != snapshot["accession"]:
            failures.append("accession mismatch")
        if [r["period_label"] for r in refs] != case["years"]:
            failures.append(f"periods {[r['period_label'] for r in refs]} != {case['years']}")
        if [r["evidence_id"] for r in refs] != case["evidence_ids"]:
            failures.append(f"evidence ids {[r['evidence_id'] for r in refs]} != {case['evidence_ids']}")
        for ref in refs:
            if ref["source_url"] != source["url"] or ref["accession"] != source["accession"]:
                failures.append(f"{ref['evidence_id']}: citation source mismatch")
            if not (ref["source_checksum"] == ref["locator"]["source_checksum"] == snapshot["sha256"]):
                failures.append(f"{ref['evidence_id']}: checksum mismatch")
            if ref["raw_amount_text"] not in ref["amount_excerpt"]:
                failures.append(f"{ref['evidence_id']}: amount not in excerpt")
        if "change" in case:
            got = Decimal(value["absolute_change_usd"])
            if got != Decimal(case["change"]):
                failures.append(f"change {got} != {case['change']}")
            shown = value.get("absolute_change_display")
        else:
            got = Decimal(value["normalized_usd"])
            if got != Decimal(case["value"]):
                failures.append(f"value {got} != {case['value']}")
            shown = value.get("display")
        if "unit" in case and displayed_usd(shown, case["unit"]) != got:
            failures.append(f"display {shown!r} does not state the amount in USD {case['unit']}s")
    elif case["status"] == "unresolved" and status == "unresolved":
        if value is not None or result.get("calculation") is not None or refs or not result.get("reason_code"):
            failures.append("unresolved answer carries a value, calculation, evidence or no reason code")
    shown_value = None
    if value:
        shown_value = value.get("display") or value.get("absolute_change_display")
    return dict(id=case["id"], q=case["q"], expected_status=case["status"], status=status,
                exit_code=reply.returncode, reason=result.get("reason_code"),
                evidence_ids=[r["evidence_id"] for r in refs], display=shown_value,
                passed=not failures, failures=failures)


def run(questions):
    cases = json.loads(questions.read_text(encoding="utf-8"))
    records = [score(case) for case in cases]
    return {"questions_sha256": hashlib.sha256(questions.read_bytes()).hexdigest(),
            "summary": {"cases": len(records),
                        "passed": sum(r["passed"] for r in records),
                        "failed": sum(not r["passed"] for r in records),
                        "status_counts": dict(Counter(str(r["status"]) for r in records)),
                        "reason_counts": dict(Counter(str(r["reason"]) for r in records if r["reason"]))},
            "cases": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, default=HERE / "questions.json")
    print(json.dumps(run(parser.parse_args().questions), indent=2))
