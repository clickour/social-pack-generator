#!/usr/bin/env python3
from __future__ import annotations

"""internal_outputs_cleanup: explicit approval cleanup apply gate.

Phase 24 safety stance:
- explicit approval required
- dry-run by default
- --apply requires --candidate-ids and --evidence-output
- rollback_notes recorded
- deleted_items and delete_candidates emitted
- No public hosting
- No provider calls
- No social platform publishing
- No credential storage
"""

import argparse
import json
import sys
from pathlib import Path

from social_pack_dashboard.outputs_cleanup import apply_cleanup, plan_cleanup


class CleanupError(Exception):
    pass


def emit(payload: dict, *, stream=None) -> None:
    stream = stream or sys.stdout
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=stream)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Explicit approval cleanup gate for local Social Pack outputs.")
    parser.add_argument("--output-root", default="outputs")
    parser.add_argument("--max-age-days", type=int, default=30)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--candidate-ids", help="Comma-separated candidate ids from dry-run output.")
    parser.add_argument("--evidence-output", help="Path to write deletion evidence JSON during --apply.")
    parser.add_argument("--json", action="store_true")
    return parser


def human(payload: dict) -> None:
    print("Social Pack Outputs Cleanup Apply Gate")
    print(f"Mode: {payload['mode']}")
    print(f"Output root: {payload['output_root']}")
    print(f"Delete candidates: {len(payload['delete_candidates'])}")
    print(f"Deleted items: {len(payload['deleted_items'])}")
    for item in payload['delete_candidates'][:20]:
        print(f"- {item['candidate_id']} {item['type']} {item['path']} {item['bytes']} bytes {item['sha256']}")
    if payload.get('evidence_output'):
        print(f"Evidence: {payload['evidence_output']}")
    print("rollback_notes:")
    for note in payload['rollback_notes']:
        print(f"- {note}")


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.apply:
            if not args.candidate_ids:
                raise CleanupError("apply mode requires candidate ids via --candidate-ids")
            if not args.evidence_output:
                raise CleanupError("apply mode requires --evidence-output for delete evidence")
            selected = [item.strip() for item in args.candidate_ids.split(',') if item.strip()]
            if not selected:
                raise CleanupError("apply mode requires at least one candidate id")
            payload = apply_cleanup(Path(args.output_root), args.max_age_days, selected, Path(args.evidence_output))
        else:
            payload = plan_cleanup(Path(args.output_root), args.max_age_days)
            payload['mode'] = 'dry-run'
        if args.json:
            emit(payload)
        else:
            human(payload)
        return 0
    except CleanupError as exc:
        emit({"ok": False, "error": str(exc), "non_actions": ["explicit approval required", "No public hosting", "No provider calls", "No social platform publishing", "No credential storage"]}, stream=sys.stderr)
        return 2
    except ValueError as exc:
        emit({"ok": False, "error": str(exc), "non_actions": ["explicit approval required", "No public hosting", "No provider calls", "No social platform publishing", "No credential storage"]}, stream=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
