from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import urlopen

SERVICE_NAME = "social-pack-dashboard.service"
DEFAULT_BASE_URL = "http://127.0.0.1:8765"
EXPECTED_BIND = "127.0.0.1:8765"
REQUIRED_LANGUAGES = ["zh-TW", "ja", "en"]


def run(command: list[str]) -> dict[str, object]:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return {"command": " ".join(command), "returncode": result.returncode, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def fetch_health(base_url: str) -> dict[str, object]:
    try:
        with urlopen(f"{base_url.rstrip('/')}/health", timeout=3) as response:
            return json.loads(response.read().decode("utf-8"))
    except (OSError, URLError) as exc:
        return {"ok": False, "error": str(exc), "base_url": base_url}


def collect(base_url: str) -> tuple[bool, list[dict[str, object]], dict[str, object]]:
    active = run(["systemctl", "--user", "is-active", SERVICE_NAME])
    enabled = run(["systemctl", "--user", "is-enabled", SERVICE_NAME])
    health = fetch_health(base_url)
    checks = [
        {"id": "service_active", "pass": active["stdout"] == "active", "detail": active},
        {"id": "service_enabled", "pass": enabled["stdout"] == "enabled", "detail": enabled},
        {"id": "health_ok", "pass": health.get("ok") is True, "detail": health},
        {"id": "loopback_bind", "pass": health.get("bind_host") == "127.0.0.1", "detail": health.get("bind_host")},
        {"id": "public_exposure_disabled", "pass": health.get("public_exposure_enabled") is False, "detail": health.get("public_exposure_enabled")},
        {"id": "supported_ui_languages", "pass": health.get("supported_ui_languages") == REQUIRED_LANGUAGES, "detail": health.get("supported_ui_languages")},
        {"id": "supported_prompt_languages", "pass": health.get("supported_prompt_languages") == REQUIRED_LANGUAGES, "detail": health.get("supported_prompt_languages")},
    ]
    ok = all(item["pass"] for item in checks)
    return ok, checks, health


def render_failure(base_url: str, checks: list[dict[str, object]], health: dict[str, object]) -> str:
    failed = [item for item in checks if not item["pass"]]
    payload = {
        "watchdog": "dashboard_health_watchdog",
        "status": "Social Pack Dashboard 故障",
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "service": SERVICE_NAME,
        "expected_bind": EXPECTED_BIND,
        "base_url": base_url,
        "failed_checks": failed,
        "health": health,
        "public_exposure_enabled": health.get("public_exposure_enabled", "unknown"),
        "supported_ui_languages": health.get("supported_ui_languages"),
        "supported_prompt_languages": health.get("supported_prompt_languages"),
        "suggested_commands": [
            "systemctl --user status social-pack-dashboard.service --no-pager",
            "journalctl --user -u social-pack-dashboard.service -n 100 --no-pager",
            "cd /data/projects/social-pack-generator && python3 scripts/dashboard_service_status.py --json",
        ],
    }
    return "🚨 Social Pack Dashboard 故障\n```json\n" + json.dumps(payload, ensure_ascii=False, indent=2) + "\n```"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Quiet-ok internal health watchdog for the Social Pack Dashboard.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--quiet-ok", action="store_true", help="Print nothing when healthy; designed for Hermes cron no_agent.")
    args = parser.parse_args(argv)
    if not args.base_url.startswith("http://127.0.0.1:"):
        print("🚨 Social Pack Dashboard 故障: base_url must be localhost-only")
        return 1
    ok, checks, health = collect(args.base_url)
    if ok:
        if not args.quiet_ok:
            print(json.dumps({"ok": True, "watchdog": "dashboard_health_watchdog", "service": SERVICE_NAME, "base_url": args.base_url}, ensure_ascii=False, indent=2))
        return 0
    print(render_failure(args.base_url, checks, health))
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
