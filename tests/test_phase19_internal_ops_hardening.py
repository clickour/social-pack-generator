from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVICE = ROOT / "deploy" / "systemd" / "social-pack-dashboard.service"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"
SMOKE = ROOT / "scripts" / "internal_dashboard_smoke.py"
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"


def test_localhost_only_systemd_user_service_template_exists() -> None:
    text = SERVICE.read_text(encoding="utf-8")
    assert "social-pack-dashboard --host 127.0.0.1 --port 8765" in text
    assert "Restart=always" in text
    assert "WorkingDirectory=/data/projects/social-pack-generator" in text
    assert "WantedBy=default.target" in text
    forbidden = ["--host 0.0.0.0", "--host 100.", "tailscale serve", "funnel"]
    for marker in forbidden:
        assert marker not in text.lower()


def test_internal_operator_runbook_documents_safe_usage() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "# Internal Operator Runbook",
        "localhost-only",
        "SSH tunnel",
        "Tailscale SSH",
        "systemctl --user enable --now social-pack-dashboard.service",
        "journalctl --user -u social-pack-dashboard.service",
        "python3 scripts/internal_dashboard_smoke.py",
        "No public hosting",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for marker in required:
        assert marker in text


def test_internal_dashboard_smoke_script_is_localhost_only() -> None:
    text = SMOKE.read_text(encoding="utf-8")
    required = [
        "127.0.0.1",
        "8765",
        "supported_ui_languages",
        "supported_prompt_languages",
        "phase-18-dashboard-i18n",
        "phase-19-internal-ops",
        "public_exposure_enabled",
    ]
    for marker in required:
        assert marker in text
    assert "0.0.0.0" not in text
    assert "https://" not in text


def test_internal_dashboard_smoke_script_static_fixture() -> None:
    result = subprocess.run(
        [sys.executable, str(SMOKE), "--base-url", "http://127.0.0.1:9", "--allow-down"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0
    assert "dashboard_unreachable_allowed" in result.stdout


def test_dashboard_internal_ops_status_panel_exists() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-step="phase-19-internal-ops"',
        'id="internalOpsStatus"',
        'id="copyTunnelCommand"',
        'ssh -L 8765:127.0.0.1:8765 hero4090Ai',
        'systemctl --user status social-pack-dashboard.service',
        'localhost-only',
    ]
    for marker in required:
        assert marker in text
