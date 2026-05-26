from __future__ import annotations

import argparse
import json
import sys
from urllib.error import URLError
from urllib.request import urlopen


REQUIRED_HEALTH_FIELDS = [
    "ok",
    "service",
    "bind_host",
    "public_exposure_enabled",
    "supported_ui_languages",
    "supported_prompt_languages",
]
REQUIRED_HTML_MARKERS = [
    "phase-18-dashboard-i18n",
    "phase-19-internal-ops",
    "id=\"uiLanguageSelect\"",
    "id=\"promptLanguageSelect\"",
]


def fetch_json(url: str) -> dict:
    with urlopen(url, timeout=3) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_text(url: str) -> str:
    with urlopen(url, timeout=3) as response:
        return response.read().decode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smoke test the internal localhost-only Social Pack dashboard.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--allow-down", action="store_true", help="Return success with a diagnostic if dashboard is unreachable.")
    args = parser.parse_args(argv)

    if not args.base_url.startswith("http://127.0.0.1:"):
        print(json.dumps({"ok": False, "error": "base_url_must_be_loopback", "base_url": args.base_url}, indent=2))
        return 2

    try:
        health = fetch_json(f"{args.base_url}/health")
        html = fetch_text(args.base_url)
    except (OSError, URLError) as exc:
        payload = {"ok": False, "status": "dashboard_unreachable_allowed" if args.allow_down else "dashboard_unreachable", "error": str(exc)}
        print(json.dumps(payload, indent=2))
        return 0 if args.allow_down else 1

    checks = []
    checks.append({"id": "health_fields", "status": "pass" if all(field in health for field in REQUIRED_HEALTH_FIELDS) else "fail"})
    checks.append({"id": "localhost_bind", "status": "pass" if health.get("bind_host") == "127.0.0.1" else "fail"})
    checks.append({"id": "public_exposure_disabled", "status": "pass" if health.get("public_exposure_enabled") is False else "fail"})
    checks.append({"id": "ui_languages", "status": "pass" if health.get("supported_ui_languages") == ["zh-TW", "ja", "en"] else "fail"})
    checks.append({"id": "prompt_languages", "status": "pass" if health.get("supported_prompt_languages") == ["zh-TW", "ja", "en"] else "fail"})
    checks.append({"id": "html_markers", "status": "pass" if all(marker in html for marker in REQUIRED_HTML_MARKERS) else "fail"})
    ok = all(check["status"] == "pass" for check in checks)
    print(json.dumps({"ok": ok, "base_url": args.base_url, "checks": checks, "health": health}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
