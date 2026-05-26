from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ROOT / "scripts" / "dashboard_browser_smoke.py"


def test_phase16_dashboard_batch_smoke_has_cli_flag_and_function() -> None:
    text = SMOKE.read_text(encoding="utf-8")
    assert "phase_16_batch_handoff_dashboard_smoke" in text
    assert 'choices=["5d", "11", "14", "16", "27"]' in text
    assert "Phase 16 batch handoff dashboard smoke" in text
    assert "batch_summary_sha256" in text
    assert "batch_handoff_ready_visible" in text


def test_phase16_dashboard_batch_smoke_docs_record_operator_command() -> None:
    runbook = (ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md").read_text(encoding="utf-8")
    evidence = (ROOT / "docs" / "DASHBOARD_ACCEPTANCE_EVIDENCE.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    for text in [runbook, evidence, roadmap]:
        assert "Phase 16" in text
        assert "dashboard_browser_smoke.py --phase 16" in text
        assert "batch-run" in text
        assert "local_batch_handoff_only" in text
        assert "No provider calls" in text or "no provider calls" in text


def test_phase16_dashboard_batch_smoke_keeps_older_phase_modes() -> None:
    text = SMOKE.read_text(encoding="utf-8")
    for marker in ["phase_5d_browser_smoke", "phase_11_full_dashboard_handoff_smoke", "phase_14_reference_lock_dashboard_smoke", "phase_27_cleanup_dashboard_smoke"]:
        assert marker in text
    assert 'if args.phase == "27"' in text
    assert 'elif args.phase == "16"' in text
    assert 'elif args.phase == "14"' in text
