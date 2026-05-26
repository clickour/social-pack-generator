from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "scripts" / "internal_outputs_report.py"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"


def test_outputs_report_script_is_report_only_and_local_safe() -> None:
    text = REPORT.read_text(encoding="utf-8")
    required = [
        "internal_outputs_report",
        "--output-root",
        "--max-age-days",
        "report-only",
        "cleanup_candidates",
        "sha256",
        "no deletion performed",
        "No public hosting",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for marker in required:
        assert marker in text
    forbidden = ["shutil.rmtree", ".unlink(", "os.remove", "Tailscale Serve", "Tailscale Funnel"]
    for marker in forbidden:
        assert marker not in text


def test_outputs_report_json_summarizes_artifacts_without_deleting(tmp_path: Path) -> None:
    pack = tmp_path / "campaign-001"
    pack.mkdir()
    manifest = pack / "manifest.json"
    manifest.write_text('{"campaign_id":"campaign-001"}\n', encoding="utf-8")
    archive = tmp_path / "campaign-001.zip"
    archive.write_bytes(b"fake zip bytes")
    evidence = tmp_path / "phase-release-evidence" / "release-evidence-manifest.json"
    evidence.parent.mkdir()
    evidence.write_text('{"release":"phase"}\n', encoding="utf-8")

    old = time.time() - 40 * 24 * 3600
    for path in [pack, manifest, archive, evidence.parent, evidence]:
        os.utime(path, (old, old))

    result = subprocess.run(
        [sys.executable, str(REPORT), "--output-root", str(tmp_path), "--max-age-days", "30", "--json"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["tool"] == "internal_outputs_report"
    assert payload["mode"] == "report-only"
    assert payload["output_root"] == str(tmp_path)
    assert payload["totals"]["pack_dirs"] == 1
    assert payload["totals"]["archives"] == 1
    assert payload["totals"]["release_evidence_dirs"] == 1
    assert payload["totals"]["total_bytes"] >= archive.stat().st_size
    assert payload["retention_policy"]["max_age_days"] == 30
    assert len(payload["cleanup_candidates"]) >= 2
    assert all("sha256" in item for item in payload["cleanup_candidates"] if item["type"] == "archive")
    assert "no deletion performed" in payload["non_actions"]
    assert pack.exists()
    assert archive.exists()
    assert evidence.exists()


def test_outputs_report_human_mode_is_operator_readable(tmp_path: Path) -> None:
    (tmp_path / "campaign-002").mkdir()
    result = subprocess.run(
        [sys.executable, str(REPORT), "--output-root", str(tmp_path), "--max-age-days", "7"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0
    assert "Social Pack Outputs Maintenance Report" in result.stdout
    assert "Mode: report-only" in result.stdout
    assert "No files were deleted" in result.stdout


def test_runbook_documents_phase22_outputs_maintenance_policy() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "## Phase 22 internal outputs maintenance",
        "python3 scripts/internal_outputs_report.py --output-root outputs --max-age-days 30 --json",
        "report-only",
        "cleanup candidates",
        "No files are deleted",
        "No public hosting",
    ]
    for marker in required:
        assert marker in text
