from __future__ import annotations

import argparse
import json
import subprocess
import sys
from urllib.error import URLError
from urllib.request import urlopen

SERVICE_NAME = "social-pack-dashboard.service"
EXPECTED_BIND = "127.0.0.1:8765"
HEALTH_URL = "http://127.0.0.1:8765/health"


def run(command: list[str]) -> dict[str, object]:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return {"command": " ".join(command), "returncode": result.returncode, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def fetch_health() -> dict[str, object]:
    try:
        with urlopen(HEALTH_URL, timeout=3) as response:
            return json.loads(response.read().decode("utf-8"))
    except (OSError, URLError) as exc:
        return {"ok": False, "error": str(exc)}


def status_payload() -> dict[str, object]:
    active = run(["systemctl", "--user", "is-active", SERVICE_NAME])
    enabled = run(["systemctl", "--user", "is-enabled", SERVICE_NAME])
    status = run(["systemctl", "--user", "status", SERVICE_NAME, "--no-pager"])
    health = fetch_health()
    return {
        "service_name": SERVICE_NAME,
        "expected_bind": EXPECTED_BIND,
        "public_exposure_enabled": False,
        "active": active["stdout"] or "unknown",
        "enabled": enabled["stdout"] or "unknown",
        "systemd": {"active": active, "enabled": enabled, "status": status},
        "health": health,
        "ok": active["stdout"] == "active" and health.get("ok") is True and health.get("bind_host") == "127.0.0.1",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report internal Social Pack dashboard user-service status.")
    parser.add_argument("--json", action="store_true", help="Emit JSON status.")
    parser.add_argument("--allow-inactive", action="store_true", help="Exit 0 even when service is inactive.")
    args = parser.parse_args(argv)
    payload = status_payload()
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        health = payload.get("health", {})
        health_ok = health.get("ok") if isinstance(health, dict) else False
        print(f"{payload['service_name']}: active={payload['active']} enabled={payload['enabled']} health_ok={health_ok}")
    return 0 if payload["ok"] or args.allow_inactive else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
