from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "scripts" / "install_internal_dashboard_service.py"
STATUS = ROOT / "scripts" / "dashboard_service_status.py"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"
SERVICE = ROOT / "deploy" / "systemd" / "social-pack-dashboard.service"


def test_service_install_script_has_dry_run_and_safety_markers() -> None:
    text = INSTALL.read_text(encoding="utf-8")
    required = [
        "--dry-run",
        "social-pack-dashboard.service",
        "127.0.0.1:8765",
        "systemctl --user daemon-reload",
        "systemctl --user enable --now social-pack-dashboard.service",
        "public_exposure_enabled",
        "rollback_commands",
        "No Tailscale Serve",
        "No public hosting",
    ]
    for marker in required:
        assert marker in text
    forbidden = ["--host 0.0.0.0", "tailscale serve --", "tailscale funnel", "sudo systemctl"]
    for marker in forbidden:
        assert marker not in text.lower()


def test_service_install_script_dry_run_outputs_plan() -> None:
    result = subprocess.run(
        [sys.executable, str(INSTALL), "--dry-run"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["mode"] == "dry_run"
    assert payload["service_name"] == "social-pack-dashboard.service"
    assert payload["bind"] == "127.0.0.1:8765"
    assert payload["public_exposure_enabled"] is False
    assert "systemctl --user stop social-pack-dashboard.service" in payload["rollback_commands"]


def test_dashboard_service_status_script_allows_missing_service_json() -> None:
    result = subprocess.run(
        [sys.executable, str(STATUS), "--json", "--allow-inactive"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode in {0, 1}
    payload = json.loads(result.stdout)
    assert "service_name" in payload
    assert payload["service_name"] == "social-pack-dashboard.service"
    assert payload["expected_bind"] == "127.0.0.1:8765"
    assert payload["public_exposure_enabled"] is False
    assert "health" in payload


def test_internal_runbook_has_persistent_service_section() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "## Phase 20 persistent internal service",
        "python3 scripts/install_internal_dashboard_service.py --dry-run",
        "python3 scripts/install_internal_dashboard_service.py --apply",
        "python3 scripts/dashboard_service_status.py --json",
        "systemctl --user restart social-pack-dashboard.service",
        "systemctl --user stop social-pack-dashboard.service",
        "rollback_commands",
    ]
    for marker in required:
        assert marker in text


def test_service_template_remains_loopback_only() -> None:
    text = SERVICE.read_text(encoding="utf-8")
    assert "--host 127.0.0.1 --port 8765" in text
    assert "Restart=always" in text
    assert "--host 0.0.0.0" not in text
    assert "tailscale" not in text.lower()
