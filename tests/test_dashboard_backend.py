from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_app_factory_is_localhost_only_and_health_reports_non_actions() -> None:
    from social_pack_dashboard.app import create_app, dashboard_health

    app = create_app()
    assert getattr(app.state, "bind_host") == "127.0.0.1"
    assert getattr(app.state, "public_exposure_enabled") is False

    health = dashboard_health()
    assert health["ok"] is True
    assert health["service"] == "social-pack-dashboard"
    assert health["bind_host"] == "127.0.0.1"
    assert health["public_exposure_enabled"] is False
    assert health["repo_head"]
    assert health["non_actions"] == [
        "no provider calls",
        "no social platform publishing",
        "no credential storage",
        "no production service changes",
        "no public hosting or DNS changes",
    ]


def test_dashboard_registries_endpoint_reads_source_registries_without_hardcoded_platform_constants() -> None:
    from social_pack_dashboard.app import create_app

    client = TestClient(create_app())
    response = client.get("/api/registries")

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["source"] == "repo registries"
    assert "campaign_presets" in payload
    assert "platform_aliases" in payload
    assert "template_registry" in payload
    assert "prompt_presets" in payload
    assert "platform_adapters" in payload
    assert any(item["alias"] == "ig-carousel" for item in payload["platform_aliases"]["aliases"])
    adapters = {item["id"]: item for item in payload["platform_adapters"]["adapters"]}
    assert adapters["instagram"]["media_requirements"]["instagram_story"]["canvas"]["height"] == 1920
    assert payload["non_actions"]


def test_dashboard_draft_endpoint_creates_schema_valid_campaign_without_writing_credentials(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    client = TestClient(create_app())
    response = client.post(
        "/api/campaigns/draft",
        json={
            "campaign_id": "dashboard-draft-001",
            "brand_name": "Dashboard Brand",
            "topic": "Launch a local social pack dashboard",
            "preset": "b2b_saas",
            "platforms": ["ig-carousel", "x-thread"],
            "output": str(tmp_path / "dashboard-draft-001.json"),
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    output = Path(payload["campaign_path"])
    assert output.exists()
    campaign = json.loads(output.read_text(encoding="utf-8"))
    assert campaign["campaign_id"] == "dashboard-draft-001"
    assert campaign["workspace"]["brand_name"] == "Dashboard Brand"
    assert [item["adapter"] for item in campaign["platforms"]] == ["instagram_carousel", "x_thread"]
    forbidden = ["credential", "publish", "api" + "_key", "secret"]
    lowered = output.read_text(encoding="utf-8").lower()
    for token in forbidden:
        assert token not in lowered


def test_dashboard_status_endpoint_reads_pack_manifest_and_prompt_evidence(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    campaign_path = tmp_path / "status-campaign.json"
    new_campaign = subprocess.run(
        [
            sys.executable,
            str(ROOT / "social_pack" / "cli.py"),
            "new-campaign",
            "--campaign-id",
            "dashboard-status-001",
            "--brand-name",
            "Dashboard Brand",
            "--topic",
            "Dashboard status pack",
            "--preset",
            "travel_tourism",
            "--platforms",
            "ig-carousel,x-thread",
            "--output",
            str(campaign_path),
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert new_campaign.returncode == 0, new_campaign.stderr
    generate = subprocess.run(
        [
            sys.executable,
            str(ROOT / "social_pack" / "cli.py"),
            "generate",
            str(campaign_path),
            "--output-root",
            str(tmp_path / "outputs"),
            "--dry-run",
            "--render-html",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert generate.returncode == 0, generate.stderr

    client = TestClient(create_app())
    response = client.get("/api/packs/dashboard-status-001/status", params={"output_root": str(tmp_path / "outputs")})

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["campaign_id"] == "dashboard-status-001"
    assert payload["manifest"]["campaign_id"] == "dashboard-status-001"
    assert payload["prompt_evidence"]["packet_count"] == 2
    assert payload["workflow_state"] == "prompt_evidence_ready"


def test_dashboard_artifact_endpoint_serves_contact_sheet_inline_and_zip_as_attachment(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    campaign_path = tmp_path / "artifact-campaign.json"
    output_root = tmp_path / "outputs"
    new_campaign = subprocess.run(
        [
            sys.executable,
            str(ROOT / "social_pack" / "cli.py"),
            "new-campaign",
            "--campaign-id",
            "dashboard-artifact-001",
            "--brand-name",
            "Artifact Brand",
            "--topic",
            "Artifact delivery verification",
            "--preset",
            "travel_tourism",
            "--platforms",
            "ig-carousel,ig-story",
            "--output",
            str(campaign_path),
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert new_campaign.returncode == 0, new_campaign.stderr

    bundle = subprocess.run(
        [
            sys.executable,
            str(ROOT / "social_pack" / "cli.py"),
            "bundle",
            str(campaign_path),
            "--output-root",
            str(output_root),
            "--renderer",
            "pillow-placeholder",
            "--force",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert bundle.returncode == 0, bundle.stderr

    client = TestClient(create_app())

    contact_sheet = client.get(
        "/api/packs/dashboard-artifact-001/artifact",
        params={"output_root": str(output_root), "kind": "contact_sheet"},
    )
    assert contact_sheet.status_code == 200
    assert "text/html" in contact_sheet.headers["content-type"]
    assert "attachment" not in contact_sheet.headers.get("content-disposition", "").lower()

    zip_artifact = client.get(
        "/api/packs/dashboard-artifact-001/artifact",
        params={"output_root": str(output_root), "kind": "zip"},
    )
    assert zip_artifact.status_code == 200
    assert "application/zip" in zip_artifact.headers["content-type"]
    assert "attachment" in zip_artifact.headers.get("content-disposition", "").lower()


def test_dashboard_generate_effect_images_endpoint_runs_mock_provider_pipeline(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app

    campaign_path = tmp_path / "effect-campaign.json"
    output_root = tmp_path / "outputs"
    new_campaign = subprocess.run(
        [
            sys.executable,
            str(ROOT / "social_pack" / "cli.py"),
            "new-campaign",
            "--campaign-id",
            "dashboard-effect-001",
            "--brand-name",
            "Effect Brand",
            "--topic",
            "One-step effect image generation",
            "--preset",
            "travel_tourism",
            "--platforms",
            "ig-carousel,ig-story",
            "--output",
            str(campaign_path),
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert new_campaign.returncode == 0, new_campaign.stderr

    bundle = subprocess.run(
        [
            sys.executable,
            str(ROOT / "social_pack" / "cli.py"),
            "bundle",
            str(campaign_path),
            "--output-root",
            str(output_root),
            "--renderer",
            "pillow-placeholder",
            "--force",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert bundle.returncode == 0, bundle.stderr

    client = TestClient(create_app())
    response = client.post(
        "/api/packs/generate-effect-images",
        json={
            "pack_dir": str(output_root / "dashboard-effect-001"),
            "provider": "mock",
            "platforms": ["instagram_carousel", "instagram_story"],
            "handoff_output": "handoff",
            "generated_output": "generated",
            "renderer": "playwright",
            "force": True,
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()["cli_result"]
    assert payload["ok"] is True
    assert payload["provider"] == "mock"
    assert payload["handoff_ready"] is True
    assert payload["inspect_result"]["handoff_ready"] is True
    assert len(payload["generated_files"]) == 2
    assert (output_root / "dashboard-effect-001" / "handoff" / "image-prompt-handoff-bundle.json").exists()
    assert (output_root / "dashboard-effect-001" / "handoff" / "generated" / "instagram_carousel.png").exists()


def test_dashboard_generate_effect_images_endpoint_supports_native_comfyui_provider(tmp_path: Path) -> None:
    from social_pack_dashboard.app import create_app
    from unittest.mock import patch

    campaign_path = tmp_path / "effect-comfyui-campaign.json"
    output_root = tmp_path / "outputs"
    new_campaign = subprocess.run(
        [
            sys.executable,
            str(ROOT / "social_pack" / "cli.py"),
            "new-campaign",
            "--campaign-id",
            "dashboard-effect-comfyui-001",
            "--brand-name",
            "Effect Brand",
            "--topic",
            "Native ComfyUI provider",
            "--preset",
            "travel_tourism",
            "--platforms",
            "ig-carousel,ig-story",
            "--output",
            str(campaign_path),
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert new_campaign.returncode == 0, new_campaign.stderr

    bundle = subprocess.run(
        [
            sys.executable,
            str(ROOT / "social_pack" / "cli.py"),
            "bundle",
            str(campaign_path),
            "--output-root",
            str(output_root),
            "--renderer",
            "pillow-placeholder",
            "--force",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert bundle.returncode == 0, bundle.stderr

    env = dict(os.environ)
    env["SOCIAL_PACK_COMFYUI_PROVIDER_MODE"] = "mock"
    client = TestClient(create_app())
    with patch.dict("os.environ", env, clear=False):
        response = client.post(
            "/api/packs/generate-effect-images",
            json={
                "pack_dir": str(output_root / "dashboard-effect-comfyui-001"),
                "provider": "comfyui",
                "renderer": "pillow-placeholder",
                "force": True,
            },
        )

    assert response.status_code == 200, response.text
    payload = response.json()["cli_result"]
    assert payload["ok"] is True
    assert payload["provider"] == "comfyui"
    assert payload["handoff_ready"] is True
    assert payload["provider_config"]["provider_mode"] == "mock"


def test_dashboard_effect_image_status_endpoint_reports_live_local_comfyui_preflight() -> None:
    from social_pack_dashboard.app import create_app
    from unittest.mock import patch

    client = TestClient(create_app())
    env = dict(os.environ)
    env.update({
        "SOCIAL_PACK_COMFYUI_PROVIDER_MODE": "comfyui",
        "SOCIAL_PACK_COMFYUI_ENDPOINT": "127.0.0.1:8188",
        "SOCIAL_PACK_COMFYUI_CHECKPOINT": "v1-5-pruned-emaonly.safetensors",
    })
    with patch.dict("os.environ", env, clear=False), patch(
        "social_pack_dashboard.app._probe_comfyui_endpoint",
        return_value={"reachable": True, "status": "ok", "detail": "HTTP 200", "url": "http://127.0.0.1:8188/system_stats"},
    ):
        response = client.get("/api/providers/effect-image-status")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["recommended_provider"] == "comfyui"
    assert payload["providers"]["mock"]["available"] is True
    assert payload["providers"]["comfyui"]["configured"] is True
    assert payload["providers"]["comfyui"]["provider_mode"] == "comfyui"
    assert payload["providers"]["comfyui"]["endpoint"] == "127.0.0.1:8188"
    assert payload["providers"]["comfyui"]["checkpoint"] == "v1-5-pruned-emaonly.safetensors"
    assert payload["providers"]["comfyui"]["probe"]["reachable"] is True
    assert payload["non_actions"]


def test_dashboard_console_script_and_docs_are_registered() -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "dashboard = [\"fastapi" in pyproject
    assert "social-pack-dashboard = \"social_pack_dashboard.app:main\"" in pyproject

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    dashboard_doc = (ROOT / "docs" / "WEB_DASHBOARD.md").read_text(encoding="utf-8")
    assert "social-pack-dashboard" in readme
    assert "social-pack-dashboard --host 127.0.0.1" in dashboard_doc
    assert "localhost-only FastAPI shell" in dashboard_doc


def test_dashboard_root_serves_static_prototype_for_local_operations() -> None:
    from social_pack_dashboard.app import create_app

    client = TestClient(create_app())
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'data-dashboard-prototype="phase-5c-local"' in response.text
    assert "campaignForm" in response.text
    assert "fetch('/api/campaigns/draft'" in response.text
