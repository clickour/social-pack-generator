from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE_SCRIPT = ROOT / "scripts" / "dashboard_browser_smoke.py"
RUNBOOK = ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md"
EVIDENCE = ROOT / "docs" / "DASHBOARD_ACCEPTANCE_EVIDENCE.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"


def test_phase14_reference_lock_browser_smoke_script_drives_master_image_workflow() -> None:
    source = SMOKE_SCRIPT.read_text(encoding="utf-8")
    required = [
        "phase_14_reference_lock_dashboard_smoke",
        "dashboard-phase14-reference-lock-001",
        "phase14-master-reference.png",
        "#attachMasterImage",
        "#renderReferenceCrops",
        "reference_locked_visible",
        "reference_crops_ready_visible",
        "reference_lock_sha256",
        "reference_crop_count",
        "phase14-reference-lock-dashboard-smoke.png",
        "phase14-reference-lock-dashboard-smoke.json",
    ]
    for marker in required:
        assert marker in source
    forbidden = ["0.0.0.0", "https://", "cdn.", "analytics", "api" + "_key", "secret"]
    lowered = source.lower()
    for token in forbidden:
        assert token not in lowered


def test_phase14_smoke_cli_flag_is_added_without_replacing_previous_smokes() -> None:
    source = SMOKE_SCRIPT.read_text(encoding="utf-8")
    required = [
        "--phase",
        "choices=[\"5d\", \"11\", \"14\", \"16\", \"27\"]",
        "phase_5d_browser_smoke",
        "phase_11_full_dashboard_handoff_smoke",
        "phase_14_reference_lock_dashboard_smoke",
        "Run Phase 5D, Phase 11, Phase 14, Phase 16, or Phase 27 localhost dashboard browser smoke.",
    ]
    for marker in required:
        assert marker in source


def test_phase14_docs_freeze_reference_lock_dashboard_smoke_usage() -> None:
    runbook = RUNBOOK.read_text(encoding="utf-8")
    evidence = EVIDENCE.read_text(encoding="utf-8")
    roadmap = ROADMAP.read_text(encoding="utf-8")
    required_runbook = [
        "Phase 14 reference-lock dashboard smoke",
        "python3 scripts/dashboard_browser_smoke.py --phase 14",
        "Attach master image",
        "Render reference crops",
        "reference_locked",
        "reference_crops_ready",
    ]
    for marker in required_runbook:
        assert marker in runbook
    required_evidence = [
        "Phase 14",
        "reference-lock dashboard smoke",
        "phase14-reference-lock-dashboard-smoke.json",
        "reference_lock_sha256",
        "reference_crop_count",
        "reference_crops_ready_visible",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for marker in required_evidence:
        assert marker in evidence
    assert "Step 14" in roadmap
    assert "Phase 14" in roadmap
    assert "dashboard_browser_smoke.py --phase 14" in roadmap
