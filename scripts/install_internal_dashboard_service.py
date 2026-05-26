from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVICE_NAME = "social-pack-dashboard.service"
SERVICE_SOURCE = ROOT / "deploy" / "systemd" / SERVICE_NAME
USER_SYSTEMD_DIR = Path.home() / ".config" / "systemd" / "user"
SERVICE_TARGET = USER_SYSTEMD_DIR / SERVICE_NAME
EXPECTED_BIND = "127.0.0.1:8765"
SAFETY_NOTES = [
    "No public hosting",
    "No Tailscale Serve",
    "No provider calls",
    "No social platform publishing",
    "No credential storage",
]


def run(command: list[str]) -> dict[str, object]:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return {"command": " ".join(command), "returncode": result.returncode, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def build_plan(mode: str) -> dict[str, object]:
    return {
        "ok": True,
        "mode": mode,
        "service_name": SERVICE_NAME,
        "source": str(SERVICE_SOURCE),
        "target": str(SERVICE_TARGET),
        "bind": EXPECTED_BIND,
        "public_exposure_enabled": False,
        "safety_notes": SAFETY_NOTES,
        "install_commands": [
            f"mkdir -p {USER_SYSTEMD_DIR}",
            f"cp {SERVICE_SOURCE} {SERVICE_TARGET}",
            "systemctl --user daemon-reload",
            "systemctl --user enable --now social-pack-dashboard.service",
            "systemctl --user status social-pack-dashboard.service",
            "python3 scripts/internal_dashboard_smoke.py",
        ],
        "rollback_commands": [
            "systemctl --user stop social-pack-dashboard.service",
            "systemctl --user disable social-pack-dashboard.service",
            f"rm -f {SERVICE_TARGET}",
            "systemctl --user daemon-reload",
        ],
    }


def apply_service() -> dict[str, object]:
    USER_SYSTEMD_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SERVICE_SOURCE, SERVICE_TARGET)
    steps = [
        run(["systemctl", "--user", "daemon-reload"]),
        run(["systemctl", "--user", "enable", "--now", SERVICE_NAME]),
        run(["systemctl", "--user", "status", SERVICE_NAME, "--no-pager"]),
    ]
    ok = all(step["returncode"] == 0 for step in steps[:2])
    payload = build_plan("apply")
    payload.update({"ok": ok, "steps": steps})
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install the internal localhost-only Social Pack dashboard user service.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)

    if args.dry_run:
        print(json.dumps(build_plan("dry_run"), ensure_ascii=False, indent=2))
        return 0
    payload = apply_service()
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
