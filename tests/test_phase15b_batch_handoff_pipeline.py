from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "social_pack" / "cli.py"


def run_cli(*args: str, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def make_campaign(tmp_path: Path, campaign_id: str) -> Path:
    campaign_path = tmp_path / f"{campaign_id}.json"
    result = run_cli(
        "new-campaign",
        "--campaign-id",
        campaign_id,
        "--brand-name",
        "Phase 15B Brand",
        "--topic",
        f"Full handoff batch smoke {campaign_id}",
        "--preset",
        "travel_tourism",
        "--platforms",
        "ig-carousel,x-thread",
        "--output",
        str(campaign_path),
    )
    assert result.returncode == 0, result.stderr or result.stdout
    return campaign_path


def make_batch(tmp_path: Path, batch_id: str, campaign_ids: list[str]) -> Path:
    campaigns = [make_campaign(tmp_path, campaign_id) for campaign_id in campaign_ids]
    batch_path = tmp_path / f"{batch_id}.json"
    batch_path.write_text(
        json.dumps(
            {
                "schema_version": "0.1.0",
                "batch_id": batch_id,
                "campaigns": [{"campaign_path": str(path)} for path in campaigns],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return batch_path


def test_phase15b_batch_run_builds_handoff_ready_zip_for_each_campaign(tmp_path: Path) -> None:
    batch_path = make_batch(tmp_path, "phase15b-handoff-batch-001", ["phase15b-a-001", "phase15b-b-001"])
    output_root = tmp_path / "outputs"

    result = run_cli(
        "batch-run",
        str(batch_path),
        "--output-root",
        str(output_root),
        "--renderer",
        "pillow-placeholder",
        "--force",
    )

    assert result.returncode == 0, result.stderr or result.stdout
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["batch_id"] == "phase15b-handoff-batch-001"
    assert payload["batch_status"] == "handoff_ready"
    assert payload["summary"] == {"total": 2, "succeeded": 2, "failed": 0, "handoff_ready": 2}
    assert payload["execution_policy"] == "local_batch_handoff_only"
    assert payload["pipeline"] == ["generate", "render-png", "gen-contact-sheet", "export-zip", "inspect"]
    assert payload["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]

    for item in payload["items"]:
        assert item["status"] == "succeeded"
        assert item["handoff_ready"] is True
        assert Path(item["zip_path"]).exists()
        assert item["final_artifact_hash"]
        manifest = json.loads(Path(item["manifest"]).read_text(encoding="utf-8"))
        assert manifest["batch"]["batch_id"] == "phase15b-handoff-batch-001"
        assert manifest["batch"]["execution_policy"] == "local_batch_handoff_only"
        assert manifest["final_artifact"]["sha256"] == item["final_artifact_hash"]

    report = json.loads(Path(payload["report_path"]).read_text(encoding="utf-8"))
    assert report["batch_status"] == "handoff_ready"
    assert report["summary"] == payload["summary"]


def test_phase15b_batch_run_records_failed_inspect_or_generation_items(tmp_path: Path) -> None:
    valid = make_campaign(tmp_path, "phase15b-ok-001")
    missing = tmp_path / "missing-campaign.json"
    batch_path = tmp_path / "phase15b-failure-batch.json"
    output_root = tmp_path / "outputs"
    batch_path.write_text(
        json.dumps(
            {
                "schema_version": "0.1.0",
                "batch_id": "phase15b-failure-batch-001",
                "campaigns": [{"campaign_path": str(valid)}, {"campaign_path": str(missing)}],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = run_cli("batch-run", str(batch_path), "--output-root", str(output_root), "--force")

    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["ok"] is False
    assert payload["batch_status"] == "failed"
    assert payload["summary"] == {"total": 2, "succeeded": 1, "failed": 1, "handoff_ready": 1}
    assert payload["items"][0]["handoff_ready"] is True
    assert payload["items"][1]["status"] == "failed"
    assert "missing-campaign.json" in payload["items"][1]["error"]
    assert Path(payload["report_path"]).exists()


def test_phase15b_dashboard_exposes_batch_run_endpoint_and_status(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    batch_path = make_batch(tmp_path, "phase15b-dashboard-batch-001", ["phase15b-dashboard-a-001", "phase15b-dashboard-b-001"])
    output_root = tmp_path / "outputs"
    client = TestClient(create_app())

    response = client.post(
        "/api/batches/run",
        json={"batch_path": str(batch_path), "output_root": str(output_root), "renderer": "pillow-placeholder", "force": True},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["cli_result"]["batch_status"] == "handoff_ready"
    assert payload["cli_result"]["summary"]["handoff_ready"] == 2
    assert "batch-run" in payload["cli_args"]

    status = client.get(
        "/api/batches/phase15b-dashboard-batch-001/status",
        params={"output_root": str(output_root)},
    )
    assert status.status_code == 200, status.text
    status_payload = status.json()
    assert status_payload["batch_status"] == "handoff_ready"
    assert status_payload["summary"] == {"total": 2, "succeeded": 2, "failed": 0, "handoff_ready": 2}


def test_phase15b_batch_run_is_documented_in_dashboard_and_roadmap() -> None:
    runbook = (ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    dashboard_doc = (ROOT / "docs" / "WEB_DASHBOARD.md").read_text(encoding="utf-8")
    prototype = (ROOT / "web" / "dashboard-prototype.html").read_text(encoding="utf-8")

    for text in [runbook, roadmap, dashboard_doc, prototype]:
        assert "Phase 15B" in text
        assert "batch-run" in text
        assert "local_batch_handoff_only" in text
        assert "No provider calls" in text or "no provider calls" in text

    assert "data-step=\"batch-run\"" in prototype
    assert "fetch('/api/batches/run'" in prototype
