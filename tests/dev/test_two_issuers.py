import runpy
from pathlib import Path


def test_two_issuer_cli_snapshot_contracts():
    check = Path(__file__).resolve().parents[2] / "evaluation" / "two-issuers-v1" / "check.py"
    report = runpy.run_path(str(check))["run"]()
    assert report["per_issuer"] == {"Tesla, Inc.": 4, "Microsoft Corporation": 2}
