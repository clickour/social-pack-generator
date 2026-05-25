from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
CLI = ROOT / "social_pack" / "cli.py"
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"
WEB_DOC = ROOT / "docs" / "WEB_DASHBOARD.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"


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


def _make_product_pack(tmp_path: Path) -> Path:
    campaign = tmp_path / "phase13.campaign.json"
    output_root = tmp_path / "outputs"
    _run_cli(
        "new-campaign",
        "--campaign-id",
        "dashboard-phase13-reference-lock-001",
        "--brand-name",
        "Reference Lock Brand",
        "--topic",
        "Single SKU launch consistency",
        "--preset",
        "food_beverage",
        "--platforms",
        "ig-carousel,ig-story,x-thread",
        "--output",
        str(campaign),
    )
    _run_cli("generate", str(campaign), "--output-root", str(output_root), "--dry-run", "--render-html")
    return output_root / "dashboard-phase13-reference-lock-001"


def test_phase13_dashboard_exposes_reference_lock_endpoints_and_updates_status(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    pack_dir = _make_product_pack(tmp_path)
    master = tmp_path / "approved-master.png"
    Image.new("RGB", (1200, 900), color=(220, 120, 80)).save(master)
    client = TestClient(create_app())

    response = client.post(
        "/api/packs/attach-master-image",
        json={"pack_dir": str(pack_dir), "source": str(master), "identity_lock": "product-sku"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["cli_result"]["identity_lock"] == "product-sku"
    assert payload["cli_result"]["crop_plan_count"] == 3

    status = client.get(
        "/api/packs/dashboard-phase13-reference-lock-001/status",
        params={"output_root": str(tmp_path / "outputs")},
    )
    assert status.status_code == 200, status.text
    status_payload = status.json()
    assert status_payload["workflow_state"] == "reference_locked"
    assert status_payload["reference_lock"]["exists"] is True
    assert status_payload["manifest"]["reference_lock"]["identity_lock"] == "product-sku"

    response = client.post("/api/packs/render-reference-crops", json={"pack_dir": str(pack_dir)})
    assert response.status_code == 200, response.text
    crop_payload = response.json()
    assert crop_payload["ok"] is True
    assert crop_payload["cli_result"]["crop_count"] == 3

    status = client.get(
        "/api/packs/dashboard-phase13-reference-lock-001/status",
        params={"output_root": str(tmp_path / "outputs")},
    )
    assert status.status_code == 200, status.text
    status_payload = status.json()
    assert status_payload["workflow_state"] == "reference_crops_ready"
    assert status_payload["reference_lock"]["crop_count"] == 3


def test_phase13_dashboard_ui_has_reference_lock_controls_and_relative_calls() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-step="phase-13-reference-lock"',
        'id="attachMasterImage"',
        'id="renderReferenceCrops"',
        'name="master_image_source"',
        'name="identity_lock"',
        "fetch('/api/packs/attach-master-image'",
        "fetch('/api/packs/render-reference-crops'",
        "reference_lock",
        "reference_crops_ready",
    ]
    for marker in required:
        assert marker in html
    lowered = html.lower()
    for token in ["https://", "http://", "cdn.", "analytics", "api" + "_key", "secret"]:
        assert token not in lowered


def test_phase13_docs_describe_reference_lock_dashboard_gate() -> None:
    web_doc = WEB_DOC.read_text(encoding="utf-8")
    roadmap = ROADMAP.read_text(encoding="utf-8")
    for text in (web_doc, roadmap):
        assert "Phase 13" in text
        assert "attach-master-image" in text
        assert "render-reference-crops" in text
        assert "reference-lock" in text
        assert "no provider calls" in text
        assert "no social platform publishing" in text
