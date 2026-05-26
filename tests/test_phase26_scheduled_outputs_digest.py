from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "outputs_maintenance_digest.py"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"


def make_old(path: Path) -> None:
    old = time.time() - 45 * 24 * 3600
    os.utime(path, (old, old))
    if path.is_dir():
        for child in path.rglob("*"):
            os.utime(child, (old, old))


def test_outputs_maintenance_digest_script_has_quiet_ok_and_evidence_markers() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    required = [
        "outputs_maintenance_digest",
        "--quiet-ok",
        "cleanup_candidates",
        "recent_cleanup_evidence",
        "recent_deleted_items",
        "digest_window_hours",
        "No public hosting",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for marker in required:
        assert marker in text


def test_outputs_maintenance_digest_quiet_ok_is_silent_when_nothing_to_report(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-root", str(tmp_path), "--max-age-days", "30", "--quiet-ok"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == ""


def test_outputs_maintenance_digest_reports_candidates_and_recent_cleanup_evidence(tmp_path: Path) -> None:
    pack = tmp_path / "digest-pack"
    pack.mkdir()
    (pack / "manifest.json").write_text('{"campaign_id":"digest-pack"}\n', encoding="utf-8")
    archive = tmp_path / "digest-pack.zip"
    archive.write_bytes(b"zip")
    make_old(pack)
    make_old(archive)
    cleanup_dir = tmp_path / "_cleanup"
    cleanup_dir.mkdir()
    evidence = cleanup_dir / "cleanup-evidence.json"
    evidence.write_text(
        json.dumps(
            {
                "mode": "apply",
                "deleted_items": [{"candidate_id": "candidate-001", "path": "digest-pack.zip"}],
                "rollback_notes": ["restore from backup"],
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-root", str(tmp_path), "--max-age-days", "30", "--json"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["tool"] == "outputs_maintenance_digest"
    assert payload["cleanup_candidates"] >= 1
    assert payload["recent_cleanup_evidence"] >= 1
    assert payload["recent_deleted_items"] >= 1
    assert payload["should_notify"] is True


def test_runbook_documents_phase26_scheduled_outputs_digest() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "## Phase 26 scheduled outputs maintenance digest",
        "python3 scripts/outputs_maintenance_digest.py --output-root outputs --max-age-days 30 --quiet-ok",
        "recent_cleanup_evidence",
        "should_notify",
        "quiet-ok",
        "No provider calls",
    ]
    for marker in required:
        assert marker in text
