from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"


def test_dashboard_bundle_endpoint_wraps_cli_bundle_command() -> None:
    from social_pack_dashboard.app import create_app

    client = TestClient(create_app())
    with patch("social_pack_dashboard.app.run_social_pack") as run_social_pack:
        run_social_pack.return_value = {"campaign_id": "dashboard-live-001", "handoff_ready": True}
        response = client.post(
            "/api/packs/bundle",
            json={
                "campaign_path": "outputs/dashboard-live-001.campaign.json",
                "output_root": "outputs",
                "render_html": True,
                "renderer": "pillow-placeholder",
                "force": True,
            },
        )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["cli_args"] == [
        "bundle",
        "outputs/dashboard-live-001.campaign.json",
        "--output-root",
        "outputs",
        "--renderer",
        "pillow-placeholder",
        "--force",
    ]
    assert payload["cli_result"]["handoff_ready"] is True
    assert payload["non_actions"]


def test_dashboard_prototype_promotes_bundle_pack_as_primary_direct_output_action() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'id="generatePack"',
        'data-i18n="action.bundlePack"',
        'POST /api/packs/bundle',
        "fetch('/api/packs/bundle'",
        'bundle result: waiting',
    ]
    for marker in required:
        assert marker in html

    forbidden = [
        'data-endpoint="POST /api/packs/generate"',
        "fetch('/api/packs/generate'",
        'data-i18n="action.generatePack"',
    ]
    for marker in forbidden:
        assert marker not in html
