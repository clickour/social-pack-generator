from __future__ import annotations

import json
import os
import time
from pathlib import Path

from fastapi.testclient import TestClient

from social_pack_dashboard.app import create_app

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"


def make_old(path: Path) -> None:
    old = time.time() - 45 * 24 * 3600
    os.utime(path, (old, old))
    if path.is_dir():
        for child in path.rglob("*"):
            os.utime(child, (old, old))


def test_dashboard_cleanup_endpoints_require_explicit_candidate_ids_and_evidence(tmp_path: Path) -> None:
    client = TestClient(create_app())
    response = client.post(
        "/api/maintenance/outputs/apply",
        json={"output_root": str(tmp_path), "max_age_days": 30, "apply": True},
    )
    assert response.status_code == 400
    payload = response.json()["detail"]
    assert payload["ok"] is False
    assert "candidate_ids" in payload["error"]
    assert "evidence_output" in payload["error"]


def test_dashboard_cleanup_dry_run_and_apply_workflow(tmp_path: Path) -> None:
    pack = tmp_path / "dash-cleanup-pack"
    pack.mkdir()
    (pack / "manifest.json").write_text('{"campaign_id":"dash-cleanup-pack"}\n', encoding="utf-8")
    archive = tmp_path / "dash-cleanup-pack.zip"
    archive.write_bytes(b"zip")
    make_old(pack)
    make_old(archive)
    evidence = tmp_path / "dash-cleanup-evidence.json"

    client = TestClient(create_app())
    report = client.get(
        "/api/maintenance/outputs",
        params={"output_root": str(tmp_path), "max_age_days": 30},
    )
    assert report.status_code == 200
    candidates = report.json()["cleanup_candidates"]
    archive_candidate = next(item for item in candidates if item["type"] == "archive")

    apply = client.post(
        "/api/maintenance/outputs/apply",
        json={
            "output_root": str(tmp_path),
            "max_age_days": 30,
            "apply": True,
            "candidate_ids": [archive_candidate["candidate_id"]],
            "evidence_output": str(evidence),
        },
    )
    assert apply.status_code == 200
    payload = apply.json()
    assert payload["ok"] is True
    assert payload["mode"] == "apply"
    assert len(payload["deleted_items"]) == 1
    assert not archive.exists()
    assert pack.exists()
    assert evidence.exists()


def test_dashboard_prototype_exposes_cleanup_apply_controls() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-step="phase-25-dashboard-cleanup-apply"',
        'data-endpoint="POST /api/maintenance/outputs/apply"',
        'id="applyOutputsCleanup"',
        'name="cleanup_candidate_ids"',
        'name="cleanup_evidence_output"',
        'runOutputsCleanupApply',
        'explicit approval',
        'rollback_notes',
    ]
    for marker in required:
        assert marker in text


def test_runbook_documents_phase25_dashboard_cleanup_apply() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "## Phase 25 dashboard cleanup apply gate",
        "POST /api/maintenance/outputs/apply",
        "candidate_ids",
        "evidence_output",
        "explicit approval",
        "rollback_notes",
        "No social platform publishing",
    ]
    for marker in required:
        assert marker in text
