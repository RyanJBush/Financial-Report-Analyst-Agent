"""Check first-party source pins and the six frozen questions through the public CLI."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def run(pdf_dir=None):
    records = []
    for case in json.loads((HERE / "questions.json").read_text(encoding="utf-8")):
        folder = ROOT / "examples" / case["root"]
        snapshot = json.loads((folder / "data/reviewed_snapshot.json").read_text(encoding="utf-8"))
        raw_table = (folder / "output/fact_table.json").read_bytes()
        assert hashlib.sha256(raw_table).hexdigest() == snapshot["fact_table_sha256"]
        cmd = [sys.executable, "-m", "finreport", "--root", str(folder), "answer", case["q"], "--json"]
        reply = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                               env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=30)
        assert reply.returncode == (0 if case["status"] == "answered" else 1), (case["id"], reply.stderr)
        result = json.loads(reply.stdout)["answer"]
        assert result["status"] == case["status"], case["id"]
        source, value = result["source"], result["value"]
        assert source["accession"] == snapshot["accession"]
        refs = result["evidence"]
        assert [f["period_label"] for f in refs] == case.get("years", [])
        for ref in refs:
            assert ref["source_url"] == source["url"] and ref["accession"] == source["accession"]
            assert ref["source_checksum"] == ref["locator"]["source_checksum"] == snapshot["sha256"]
            assert ref["raw_amount_text"] in ref["amount_excerpt"]
            if case["root"] == "tsla_fy2024":
                assert ref["locator"]["pdf_page"] == 52 and ref["locator"]["printed_page"] == 49
                assert ref["locator"]["row"] == "Total revenues"
        if "change" in case:
            calc = result["calculation"]
            prior, current = (Decimal(r["normalized_value"]) for r in refs)
            assert Decimal(case["change"]) == current-prior == Decimal(calc["absolute_change_usd"])
            assert calc["percent_change_display"] == f"{100*(current-prior)/prior:.2f}%"
            assert value["absolute_change_display"] == case["display"]
        elif "value" in case:
            assert Decimal(value["normalized_usd"]) == Decimal(case["value"])
            assert value["display"] == case["display"]
        else:
            assert value is None and result["calculation"] is None and not refs and result["reason_code"]
        records.append(dict(id=case["id"], issuer=source["company"], status=result["status"],
                            accession=source["accession"], evidence_ids=[r["evidence_id"] for r in refs],
                            value=value, reason=result["reason_code"]))
    source = json.loads((ROOT / "examples/tsla_fy2024/data/reviewed_snapshot.json").read_text())
    pins = {}
    if pdf_dir:
        for key in ("original", "amendment"):
            item = source[key]
            path = pdf_dir / item["url"].rsplit("/", 1)[1]
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert digest == item["sha256"]
            pins[item["accession"]] = digest
    return {"per_issuer": dict(Counter(r["issuer"] for r in records)),
            "cases": records, "source_pdfs_verified": pins}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-dir", type=Path)
    print(json.dumps(run(parser.parse_args().pdf_dir), indent=2))
