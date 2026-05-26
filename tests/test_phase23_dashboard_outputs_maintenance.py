from __future__ import annotations

import os
import time
from pathlib import Path

from fastapi.testclient import TestClient

from social_pack_dashboard.app import create_app

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"


def test_dashboard_outputs_maintenance_endpoint_is_report_only(tmp_path: Path) -> None:
    pack = tmp_path / "dashboard-pack-001"
    pack.mkdir()
    (pack / "manifest.json").write_text('{"campaign_id":"dashboard-pack-001"}\n', encoding="utf-8")
    archive = tmp_path / "dashboard-pack-001.zip"
    archive.write_bytes(b"dashboard archive")
    old = time.time() - 45 * 24 * 3600
    for path in [pack, pack / "manifest.json", archive]:
        os.utime(path, (old, old))

    client = TestClient(create_app())
    response = client.get(
        "/api/maintenance/outputs",
        params={"output_root": str(tmp_path), "max_age_days": 30},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["tool"] == "internal_outputs_report"
    assert payload["mode"] == "report-only"
    assert payload["output_root"] == str(tmp_path.resolve())
    assert payload["retention_policy"]["max_age_days"] == 30
    assert payload["totals"]["pack_dirs"] == 1
    assert payload["totals"]["archives"] == 1
    assert len(payload["cleanup_candidates"]) >= 2
    assert "no deletion performed" in payload["non_actions"]
    assert "No public hosting" in payload["non_actions"]
    assert pack.exists()
    assert archive.exists()


def test_dashboard_outputs_maintenance_endpoint_rejects_delete_like_params(tmp_path: Path) -> None:
    client = TestClient(create_app())
    response = client.get(
        "/api/maintenance/outputs",
        params={"output_root": str(tmp_path), "max_age_days": 30, "apply": "true"},
    )

    assert response.status_code == 400
    payload = response.json()["detail"]
    assert payload["ok"] is False
    assert "report-only" in payload["error"]
    assert "no deletion performed" in payload["non_actions"]


def test_dashboard_prototype_exposes_outputs_maintenance_panel() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-step="phase-23-dashboard-maintenance"',
        'data-endpoint="GET /api/maintenance/outputs"',
        'id="refreshOutputsMaintenance"',
        'id="outputsMaintenanceResult"',
        'fetch(`/api/maintenance/outputs?',
        'renderOutputsMaintenance',
        'report-only',
        'cleanup candidates',
        'No files are deleted',
    ]
    for marker in required:
        assert marker in text
    lower = text.lower()
    forbidden = ["shutil.rmtree", ".unlink(", "os.remove", "delete outputs", "apply cleanup"]
    for marker in forbidden:
        assert marker not in lower


def test_runbook_documents_phase23_dashboard_outputs_maintenance() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "## Phase 23 dashboard outputs maintenance view",
        "GET /api/maintenance/outputs",
        "refresh outputs maintenance",
        "report-only",
        "No files are deleted",
        "No public hosting",
        "No provider calls",
    ]
    for marker in required:
        assert marker in text
