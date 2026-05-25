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


def make_campaign(tmp_path: Path, campaign_id: str, *, preset: str = "travel_tourism") -> Path:
    campaign_path = tmp_path / f"{campaign_id}.json"
    result = run_cli(
        "new-campaign",
        "--campaign-id",
        campaign_id,
        "--brand-name",
        "Phase 15 Batch Brand",
        "--topic",
        f"Batch smoke {campaign_id}",
        "--preset",
        preset,
        "--platforms",
        "ig-carousel,x-thread",
        "--output",
        str(campaign_path),
    )
    assert result.returncode == 0, result.stderr or result.stdout
    return campaign_path


def test_phase15_batch_generate_cli_creates_multiple_packs_and_summary_report(tmp_path: Path) -> None:
    campaign_a = make_campaign(tmp_path, "phase15-batch-a-001")
    campaign_b = make_campaign(tmp_path, "phase15-batch-b-001")
    batch_file = tmp_path / "batch.json"
    output_root = tmp_path / "outputs"
    batch_file.write_text(
        json.dumps(
            {
                "schema_version": "0.1.0",
                "batch_id": "phase15-batch-smoke-001",
                "campaigns": [
                    {"campaign_path": str(campaign_a)},
                    {"campaign_path": str(campaign_b)},
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = run_cli(
        "batch-generate",
        str(batch_file),
        "--output-root",
        str(output_root),
        "--dry-run",
        "--render-html",
    )

    assert result.returncode == 0, result.stderr or result.stdout
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["batch_id"] == "phase15-batch-smoke-001"
    assert payload["summary"]["total"] == 2
    assert payload["summary"]["succeeded"] == 2
    assert payload["summary"]["failed"] == 0
    assert payload["batch_status"] == "complete"
    assert payload["report_path"].endswith("_batches/phase15-batch-smoke-001/batch-summary.json")
    assert "no paid image/video generation" in payload["non_actions"]
    assert "no social platform publishing" in payload["non_actions"]

    for campaign_id in ["phase15-batch-a-001", "phase15-batch-b-001"]:
        pack_manifest = output_root / campaign_id / "manifest.json"
        assert pack_manifest.exists()
        manifest = json.loads(pack_manifest.read_text(encoding="utf-8"))
        assert manifest["render_html"] is True
        assert manifest["batch"]["batch_id"] == "phase15-batch-smoke-001"

    report = json.loads(Path(payload["report_path"]).read_text(encoding="utf-8"))
    assert report["batch_id"] == "phase15-batch-smoke-001"
    assert report["summary"] == payload["summary"]
    assert len(report["items"]) == 2
    assert all(item["status"] == "succeeded" for item in report["items"])


def test_phase15_batch_generate_records_failed_items_without_provider_or_publish_side_effects(tmp_path: Path) -> None:
    campaign_a = make_campaign(tmp_path, "phase15-batch-ok-001")
    missing_campaign = tmp_path / "missing.json"
    batch_file = tmp_path / "batch-with-failure.json"
    output_root = tmp_path / "outputs"
    batch_file.write_text(
        json.dumps(
            {
                "schema_version": "0.1.0",
                "batch_id": "phase15-batch-failure-001",
                "campaigns": [
                    {"campaign_path": str(campaign_a)},
                    {"campaign_path": str(missing_campaign)},
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = run_cli("batch-generate", str(batch_file), "--output-root", str(output_root), "--dry-run", "--render-html")

    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["ok"] is False
    assert payload["summary"] == {"total": 2, "succeeded": 1, "failed": 1}
    assert payload["batch_status"] == "failed"
    assert payload["items"][1]["status"] == "failed"
    assert "missing.json" in payload["items"][1]["error"]
    assert payload["execution_policy"] == "local_batch_generate_only"
    assert payload["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]
    assert Path(payload["report_path"]).exists()


def test_phase15_dashboard_exposes_batch_generate_endpoint_and_status(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    campaign_a = make_campaign(tmp_path, "phase15-dashboard-batch-a-001")
    campaign_b = make_campaign(tmp_path, "phase15-dashboard-batch-b-001")
    batch_file = tmp_path / "dashboard-batch.json"
    output_root = tmp_path / "outputs"
    batch_file.write_text(
        json.dumps(
            {
                "schema_version": "0.1.0",
                "batch_id": "phase15-dashboard-batch-001",
                "campaigns": [
                    {"campaign_path": str(campaign_a)},
                    {"campaign_path": str(campaign_b)},
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    client = TestClient(create_app())
    response = client.post(
        "/api/batches/generate",
        json={"batch_path": str(batch_file), "output_root": str(output_root), "render_html": True, "dry_run": True},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["cli_result"]["batch_status"] == "complete"
    assert payload["cli_result"]["summary"] == {"total": 2, "succeeded": 2, "failed": 0}
    assert "batch-generate" in payload["cli_args"]
    assert "no provider calls" in payload["non_actions"]

    status_response = client.get(
        "/api/batches/phase15-dashboard-batch-001/status",
        params={"output_root": str(output_root)},
    )
    assert status_response.status_code == 200, status_response.text
    status_payload = status_response.json()
    assert status_payload["ok"] is True
    assert status_payload["batch_id"] == "phase15-dashboard-batch-001"
    assert status_payload["summary"] == {"total": 2, "succeeded": 2, "failed": 0}
    assert status_payload["batch_status"] == "complete"
    assert status_payload["report"]["exists"] is True


def test_phase15_batch_operations_are_documented_in_dashboard_runbook_and_roadmap() -> None:
    runbook = (ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    dashboard_doc = (ROOT / "docs" / "WEB_DASHBOARD.md").read_text(encoding="utf-8")
    prototype = (ROOT / "web" / "dashboard-prototype.html").read_text(encoding="utf-8")

    for text in [runbook, roadmap, dashboard_doc, prototype]:
        assert "Phase 15A" in text
        assert "batch-generate" in text
        assert "local_batch_generate_only" in text
        assert "No provider calls" in text or "no provider calls" in text
        assert (
            "No social platform publishing" in text
            or "no social platform publishing" in text
            or "No social platform posting" in text
            or "no social platform posting" in text
        )

    assert "data-step=\"batch-generate\"" in prototype
    assert "fetch('/api/batches/generate'" in prototype
