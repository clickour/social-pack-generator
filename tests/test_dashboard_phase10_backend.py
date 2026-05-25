from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
CLI = ROOT / "social_pack" / "cli.py"


def _run_cli(*args: str, cwd: Path = ROOT) -> dict:
    result = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    return json.loads(result.stdout or "{}")


def _make_pack(tmp_path: Path) -> Path:
    campaign = tmp_path / "phase10.campaign.json"
    output_root = tmp_path / "outputs"
    _run_cli(
        "new-campaign",
        "--campaign-id",
        "dashboard-phase10-001",
        "--brand-name",
        "Dashboard Phase 10 Brand",
        "--topic",
        "Dashboard complete workflow",
        "--preset",
        "travel_tourism",
        "--platforms",
        "ig-carousel,x-thread",
        "--output",
        str(campaign),
    )
    _run_cli("generate", str(campaign), "--output-root", str(output_root), "--dry-run", "--render-html")
    return output_root / "dashboard-phase10-001"


def test_phase10_backend_exposes_full_local_workflow_endpoints(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    pack_dir = _make_pack(tmp_path)
    client = TestClient(create_app())

    response = client.post("/api/packs/inspect-evidence", json={"pack_dir": str(pack_dir)})
    assert response.status_code == 200, response.text
    evidence_payload = response.json()
    assert evidence_payload["ok"] is True
    assert evidence_payload["cli_result"]["evidence_ready"] is True

    response = client.post(
        "/api/packs/export-image-prompts",
        json={"pack_dir": str(pack_dir), "format": "json", "output": str(pack_dir / "handoff")},
    )
    assert response.status_code == 200, response.text
    handoff_payload = response.json()
    assert handoff_payload["ok"] is True
    assert handoff_payload["cli_result"]["handoff_count"] == 2

    response = client.post("/api/packs/render-png", json={"pack_dir": str(pack_dir), "renderer": "pillow-placeholder"})
    assert response.status_code == 200, response.text
    assert response.json()["cli_result"]["renderer"] == "pillow-placeholder"

    response = client.post("/api/packs/contact-sheet", json={"pack_dir": str(pack_dir)})
    assert response.status_code == 200, response.text
    assert response.json()["cli_result"]["contact_sheet"].endswith("QA/contact-sheet.html")

    response = client.post("/api/packs/export-zip", json={"pack_dir": str(pack_dir), "force": True})
    assert response.status_code == 200, response.text
    zip_payload = response.json()
    assert zip_payload["cli_result"]["zip_path"].endswith("dashboard-phase10-001.zip")

    response = client.post("/api/packs/inspect", json={"pack_dir": str(pack_dir)})
    assert response.status_code == 200, response.text
    inspect_payload = response.json()
    assert inspect_payload["ok"] is True
    assert inspect_payload["cli_result"]["handoff_ready"] is True
    assert inspect_payload["non_actions"]


def test_phase10_backend_attach_and_prepare_raster_preview_endpoints_validate_generated_assets(tmp_path: Path) -> None:
    from PIL import Image
    from social_pack_dashboard.app import create_app

    pack_dir = _make_pack(tmp_path)
    client = TestClient(create_app())
    asset = tmp_path / "ig.png"
    Image.new("RGB", (1080, 1350), color=(240, 220, 190)).save(asset)

    response = client.post(
        "/api/packs/attach-generated-image",
        json={"pack_dir": str(pack_dir), "platform": "instagram_carousel", "source": str(asset), "provider": "manual"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["cli_result"]["generated_asset"]["width"] == 1080

    response = client.post(
        "/api/packs/prepare-raster-previews",
        json={"pack_dir": str(pack_dir), "platforms": ["instagram_carousel"], "headline": "Dashboard hero", "body": "Readable body", "tag": "Review"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["cli_result"]["prepared_count"] == 1

    preview = (pack_dir / "previews" / "instagram_carousel.html").read_text(encoding="utf-8")
    assert "../assets/generated/instagram_carousel.png" in preview
    assert "Dashboard hero" in preview


def test_phase10_backend_artifact_endpoint_serves_contact_sheet_manifest_and_zip(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    pack_dir = _make_pack(tmp_path)
    _run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    _run_cli("gen-contact-sheet", str(pack_dir))
    _run_cli("export-zip", str(pack_dir), "--force")

    client = TestClient(create_app())
    for kind, expected_content_type in [
        ("contact_sheet", "text/html"),
        ("manifest", "application/json"),
        ("zip", "application/zip"),
    ]:
        response = client.get(
            "/api/packs/dashboard-phase10-001/artifact",
            params={"output_root": str(tmp_path / "outputs"), "kind": kind},
        )
        assert response.status_code == 200, response.text
        assert expected_content_type in response.headers["content-type"]


def test_phase10_backend_status_reports_qa_and_handoff_artifacts(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    pack_dir = _make_pack(tmp_path)
    _run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    _run_cli("gen-contact-sheet", str(pack_dir))
    _run_cli("export-zip", str(pack_dir), "--force")

    client = TestClient(create_app())
    response = client.get(
        "/api/packs/dashboard-phase10-001/status",
        params={"output_root": str(tmp_path / "outputs")},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["workflow_state"] == "handoff_ready"
    assert payload["artifacts"]["contact_sheet"]["exists"] is True
    assert payload["artifacts"]["zip"]["exists"] is True
    assert payload["artifacts"]["manifest"]["exists"] is True
    assert payload["readiness"]["handoff_ready"] is True
