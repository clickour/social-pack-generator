#!/usr/bin/env python3
from __future__ import annotations

"""outputs_maintenance_digest: scheduled maintenance/report evidence digest.

- --quiet-ok
- cleanup_candidates
- recent_cleanup_evidence
- recent_deleted_items
- digest_window_hours
- No public hosting
- No provider calls
- No social platform publishing
- No credential storage
"""

import argparse
import json
import time
from pathlib import Path
from typing import Any

from social_pack_dashboard.outputs_maintenance import build_report

NON_ACTIONS = [
    "No public hosting",
    "No provider calls",
    "No social platform publishing",
    "No credential storage",
    "no production service changes",
]


def collect_recent_cleanup_evidence(output_root: Path, digest_window_hours: int) -> tuple[list[dict[str, Any]], int]:
    cleanup_dir = output_root / '_cleanup'
    recent: list[dict[str, Any]] = []
    deleted_count = 0
    if not cleanup_dir.exists():
        return recent, deleted_count
    cutoff = time.time() - digest_window_hours * 3600
    for path in sorted(cleanup_dir.glob('*.json')):
        try:
            stat = path.stat()
        except OSError:
            continue
        if stat.st_mtime < cutoff:
            continue
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except Exception:
            payload = {}
        deleted_items = payload.get('deleted_items', []) if isinstance(payload, dict) else []
        deleted_count += len(deleted_items)
        recent.append({
            'path': str(path),
            'mtime': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(stat.st_mtime)),
            'deleted_items': len(deleted_items),
        })
    return recent, deleted_count


def build_digest(output_root: Path, max_age_days: int, digest_window_hours: int) -> dict[str, Any]:
    report = build_report(output_root, max_age_days)
    recent_evidence, recent_deleted_items = collect_recent_cleanup_evidence(Path(report['output_root']), digest_window_hours)
    cleanup_candidates = len(report.get('cleanup_candidates', []))
    should_notify = cleanup_candidates > 0 or recent_deleted_items > 0 or len(recent_evidence) > 0
    return {
        'ok': True,
        'tool': 'outputs_maintenance_digest',
        'output_root': report['output_root'],
        'max_age_days': max_age_days,
        'digest_window_hours': digest_window_hours,
        'cleanup_candidates': cleanup_candidates,
        'recent_cleanup_evidence': len(recent_evidence),
        'recent_deleted_items': recent_deleted_items,
        'recent_evidence_files': recent_evidence,
        'totals': report['totals'],
        'should_notify': should_notify,
        'non_actions': NON_ACTIONS,
    }


def human(payload: dict[str, Any]) -> str:
    lines = [
        'Social Pack Outputs Maintenance Digest',
        f"cleanup_candidates: {payload['cleanup_candidates']}",
        f"recent_cleanup_evidence: {payload['recent_cleanup_evidence']}",
        f"recent_deleted_items: {payload['recent_deleted_items']}",
        f"should_notify: {payload['should_notify']}",
    ]
    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description='Scheduled digest for outputs maintenance and cleanup evidence.')
    parser.add_argument('--output-root', default='outputs')
    parser.add_argument('--max-age-days', type=int, default=30)
    parser.add_argument('--digest-window-hours', type=int, default=24)
    parser.add_argument('--quiet-ok', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()

    payload = build_digest(Path(args.output_root), args.max_age_days, args.digest_window_hours)
    if args.quiet_ok and not payload['should_notify']:
        return 0
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(human(payload))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
