from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phase28_operator_acceptance.py"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"
HANDOFF = ROOT / "docs" / "OPERATOR_HANDOFF.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"


def test_phase28_operator_acceptance_script_has_service_smoke_markers() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    required = [
        "phase28_operator_acceptance",
        "dashboard_service_status.py",
        "internal_dashboard_smoke.py",
        "dashboard_health_watchdog.py",
        "outputs_maintenance_digest.py",
        "service_status",
        "localhost_smoke",
        "watchdog_quiet_ok",
        "outputs_digest",
        "acceptance_ready",
        "No public hosting",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for marker in required:
        assert marker in text


def test_phase28_runbook_documents_operator_acceptance_command() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "## Phase 28 operator acceptance and service-level smoke",
        "python3 scripts/phase28_operator_acceptance.py --json",
        "dashboard_service_status.py --json",
        "internal_dashboard_smoke.py",
        "dashboard_health_watchdog.py --quiet-ok",
        "outputs_maintenance_digest.py --quiet-ok",
        "acceptance_ready",
    ]
    for marker in required:
        assert marker in text


def test_phase28_operator_handoff_documents_closing_workflow() -> None:
    text = HANDOFF.read_text(encoding="utf-8")
    required = [
        "Phase 28",
        "operator acceptance",
        "service-level smoke",
        "phase28_operator_acceptance.py",
        "acceptance_ready",
        "No provider calls",
        "No social platform publishing",
    ]
    for marker in required:
        assert marker in text


def test_phase28_roadmap_records_operator_acceptance_phase() -> None:
    text = ROADMAP.read_text(encoding="utf-8")
    required = [
        "## Step 28 — Operator acceptance and service-level smoke",
        "Phase 28 closes the internal operator loop",
        "dashboard service status",
        "localhost smoke",
        "watchdog quiet-ok",
        "outputs maintenance digest",
        "acceptance_ready",
    ]
    for marker in required:
        assert marker in text
