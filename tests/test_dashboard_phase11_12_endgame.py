from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE_SCRIPT = ROOT / "scripts" / "dashboard_browser_smoke.py"
RUNBOOK = ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md"
EVIDENCE = ROOT / "docs" / "DASHBOARD_ACCEPTANCE_EVIDENCE.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"
README = ROOT / "README.md"


def test_phase11_full_browser_smoke_script_drives_complete_dashboard_handoff_workflow() -> None:
    source = SMOKE_SCRIPT.read_text(encoding="utf-8")
    required = [
        "phase_11_full_dashboard_handoff_smoke",
        "dashboard-phase11-smoke-001",
        "#inspectEvidence",
        "#exportPrompts",
        "#attachGeneratedImage",
        "#prepareRasterPreviews",
        "#renderPng",
        "#generateContactSheet",
        "#exportZip",
        "#inspectPack",
        "handoff_ready_visible",
        "zip_sha256",
        "contact_sheet_sha256",
        "manifest_sha256",
        "generated_image_sha256",
        "artifact_links_visible",
        "phase11-dashboard-full-smoke.png",
        "phase11-dashboard-full-smoke.json",
    ]
    for marker in required:
        assert marker in source
    forbidden = ["0.0.0.0", "https://", "cdn.", "analytics", "api" + "_key", "secret"]
    lowered = source.lower()
    for token in forbidden:
        assert token not in lowered


def test_phase11_full_smoke_is_exposed_by_cli_flag_without_replacing_phase5d() -> None:
    source = SMOKE_SCRIPT.read_text(encoding="utf-8")
    required = [
        "--phase",
        "choices=[\"5d\", \"11\", \"14\", \"16\", \"27\"]",
        "phase_5d_browser_smoke",
        "phase_11_full_dashboard_handoff_smoke",
        "Run Phase 5D, Phase 11, Phase 14, Phase 16, or Phase 27 localhost dashboard browser smoke.",
    ]
    for marker in required:
        assert marker in source


def test_phase12_docs_freeze_dashboard_full_handoff_evidence_and_usage() -> None:
    runbook = RUNBOOK.read_text(encoding="utf-8")
    evidence = EVIDENCE.read_text(encoding="utf-8")
    required_runbook = [
        "Phase 11 full dashboard handoff smoke",
        "python3 scripts/dashboard_browser_smoke.py --phase 11",
        "Inspect evidence",
        "Export prompts",
        "Attach generated image",
        "Prepare raster previews",
        "Render PNG",
        "Generate contact sheet",
        "Export ZIP",
        "Inspect pack",
    ]
    for marker in required_runbook:
        assert marker in runbook
    required_evidence = [
        "Phase 12",
        "Phase 11 full dashboard handoff smoke",
        "134 passed",
        "phase11-dashboard-full-smoke.json",
        "zip_sha256",
        "contact_sheet_sha256",
        "handoff_ready_visible",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for marker in required_evidence:
        assert marker in evidence


def test_phase12_readme_and_roadmap_link_full_dashboard_handoff_gate() -> None:
    readme = README.read_text(encoding="utf-8")
    roadmap = ROADMAP.read_text(encoding="utf-8")
    for text in (readme, roadmap):
        assert "Phase 11" in text
        assert "Phase 12" in text
        assert "dashboard_browser_smoke.py --phase 11" in text
        assert "full dashboard handoff" in text
