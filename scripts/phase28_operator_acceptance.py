#!/usr/bin/env python3
from __future__ import annotations

"""phase28_operator_acceptance: operator acceptance and service-level smoke.

Checks:
- dashboard_service_status.py --json
- internal_dashboard_smoke.py
- dashboard_health_watchdog.py --quiet-ok
- outputs_maintenance_digest.py --quiet-ok / --json

Outputs grouped evidence fields:
- service_status
- localhost_smoke
- watchdog_quiet_ok
- outputs_digest
- acceptance_ready

Non-actions:
- No public hosting
- No provider calls
- No social platform publishing
- No credential storage
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NON_ACTIONS = [
    "No public hosting",
    "No provider calls",
    "No social platform publishing",
    "No credential storage",
    "no production service changes",
]


def run_json(args: list[str]) -> dict:
    result = subprocess.run([sys.executable, *args], cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    payload: dict[str, object]
    try:
        payload = json.loads(result.stdout) if result.stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {"stdout": result.stdout.strip(), "stderr": result.stderr.strip()}
    payload["returncode"] = result.returncode
    payload["command"] = " ".join(args)
    return payload


def run_quiet(args: list[str]) -> dict:
    result = subprocess.run([sys.executable, *args], cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return {
        "command": " ".join(args),
        "returncode": result.returncode,
        "stdout_bytes": len(result.stdout.encode("utf-8")),
        "stderr_bytes": len(result.stderr.encode("utf-8")),
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }


def build_acceptance(output_root: str, max_age_days: int, digest_window_hours: int) -> dict:
    service_status = run_json(["scripts/dashboard_service_status.py", "--json"])
    localhost_smoke = run_json(["scripts/internal_dashboard_smoke.py"])
    watchdog_quiet_ok = run_quiet(["scripts/dashboard_health_watchdog.py", "--quiet-ok"])
    outputs_digest = run_json([
        "scripts/outputs_maintenance_digest.py",
        "--output-root",
        output_root,
        "--max-age-days",
        str(max_age_days),
        "--digest-window-hours",
        str(digest_window_hours),
        "--json",
    ])
    acceptance_ready = (
        service_status.get("ok") is True
        and localhost_smoke.get("ok") is True
        and watchdog_quiet_ok.get("returncode") == 0
        and watchdog_quiet_ok.get("stdout_bytes") == 0
        and watchdog_quiet_ok.get("stderr_bytes") == 0
        and outputs_digest.get("ok") is True
    )
    return {
        "ok": True,
        "tool": "phase28_operator_acceptance",
        "service_status": service_status,
        "localhost_smoke": localhost_smoke,
        "watchdog_quiet_ok": watchdog_quiet_ok,
        "outputs_digest": outputs_digest,
        "acceptance_ready": acceptance_ready,
        "non_actions": NON_ACTIONS,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 28 operator acceptance and service-level smoke for Social Pack dashboard.")
    parser.add_argument("--output-root", default="outputs")
    parser.add_argument("--max-age-days", type=int, default=30)
    parser.add_argument("--digest-window-hours", type=int, default=24)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    payload = build_acceptance(args.output_root, args.max_age_days, args.digest_window_hours)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({
            "acceptance_ready": payload["acceptance_ready"],
            "service_status_ok": payload["service_status"].get("ok"),
            "localhost_smoke_ok": payload["localhost_smoke"].get("ok"),
            "watchdog_quiet_ok": payload["watchdog_quiet_ok"].get("returncode") == 0,
            "outputs_digest_ok": payload["outputs_digest"].get("ok"),
        }, ensure_ascii=False, indent=2))
    return 0 if payload["acceptance_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
