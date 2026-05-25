from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE_SCRIPT = ROOT / "scripts" / "dashboard_browser_smoke.py"
RUNBOOK = ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md"
EVIDENCE = ROOT / "docs" / "DASHBOARD_ACCEPTANCE_EVIDENCE.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"
README = ROOT / "README.md"


def test_phase_5d_browser_smoke_script_exists_and_is_local_only() -> None:
    source = SMOKE_SCRIPT.read_text(encoding="utf-8")
    required = [
        "phase_5d_browser_smoke",
        "127.0.0.1",
        "social_pack_dashboard.app:create_app",
        "async_playwright",
        "page.goto(base_url)",
        "#draftCampaign",
        "#generatePack",
        "#refreshStatus",
        "dashboard-final-smoke-001",
        "screenshot_sha256",
        "pack_manifest_sha256",
        "prompt_evidence_packet_count",
        "no_provider_calls",
        "no_social_platform_publishing",
        "no_credential_storage",
    ]
    for marker in required:
        assert marker in source
    forbidden = ["0.0.0.0", "https://", "cdn.", "analytics", "api" + "_key", "secret"]
    lowered = source.lower()
    for token in forbidden:
        assert token not in lowered


def test_phase_5e_runbook_documents_local_dashboard_end_to_end_usage() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "Phase 5E",
        "social-pack-dashboard --host 127.0.0.1 --port 8765",
        "http://127.0.0.1:8765/",
        "Draft campaign",
        "Generate pack",
        "Refresh status",
        "scripts/dashboard_browser_smoke.py",
        "outputs/dashboard-final-smoke-001",
        "no provider calls",
        "no social platform publishing",
        "no credential storage",
        "no public hosting or DNS changes",
    ]
    for marker in required:
        assert marker in text


def test_phase_5f_acceptance_evidence_freezes_end_state_without_publish_scope() -> None:
    text = EVIDENCE.read_text(encoding="utf-8")
    required = [
        "Phase 5F",
        "5A localhost backend shell",
        "5B static dashboard UI polish",
        "5C live local operation wiring",
        "5D browser smoke evidence",
        "5E operator runbook",
        "106 passed",
        "screenshot_sha256",
        "pack_manifest_sha256",
        "origin/main",
        "4TSSD",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for marker in required:
        assert marker in text


def test_readme_and_roadmap_link_dashboard_endgame_docs() -> None:
    readme = README.read_text(encoding="utf-8")
    roadmap = ROADMAP.read_text(encoding="utf-8")
    for text in (readme, roadmap):
        assert "DASHBOARD_OPERATOR_RUNBOOK.md" in text
        assert "DASHBOARD_ACCEPTANCE_EVIDENCE.md" in text
        assert "Phase 5D" in text
        assert "Phase 5F" in text
