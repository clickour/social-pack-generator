from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WATCHDOG = ROOT / "scripts" / "dashboard_health_watchdog.py"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"


def test_watchdog_script_has_quiet_ok_and_failure_markers() -> None:
    text = WATCHDOG.read_text(encoding="utf-8")
    required = [
        "--quiet-ok",
        "dashboard_health_watchdog",
        "social-pack-dashboard.service",
        "127.0.0.1:8765",
        "public_exposure_enabled",
        "supported_ui_languages",
        "supported_prompt_languages",
        "故障",
    ]
    for marker in required:
        assert marker in text
    forbidden = ["0.0.0.0", "tailscale serve", "tailscale funnel", "provider call", "publish"]
    for marker in forbidden:
        assert marker not in text.lower()


def test_watchdog_quiet_ok_is_silent_when_current_service_healthy() -> None:
    result = subprocess.run(
        [sys.executable, str(WATCHDOG), "--quiet-ok"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == ""


def test_watchdog_reports_failure_for_bad_port() -> None:
    result = subprocess.run(
        [sys.executable, str(WATCHDOG), "--base-url", "http://127.0.0.1:9"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 1
    assert "Social Pack Dashboard 故障" in result.stdout
    assert "127.0.0.1:9" in result.stdout


def test_runbook_documents_watchdog_cron_policy() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "## Phase 21 internal health monitoring",
        "python3 scripts/dashboard_health_watchdog.py --quiet-ok",
        "quiet-ok",
        "Hermes cron",
        "no_agent",
        "only on failure",
        "No public hosting",
    ]
    for marker in required:
        assert marker in text
