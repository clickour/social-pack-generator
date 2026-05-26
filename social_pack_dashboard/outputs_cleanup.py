from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from social_pack_dashboard.outputs_maintenance import build_report

CLEANUP_NON_ACTIONS = [
    "No public hosting",
    "No provider calls",
    "No social platform publishing",
    "No credential storage",
    "no production service changes",
]


def candidate_id(index: int) -> str:
    return f"candidate-{index:03d}"


def plan_cleanup(output_root: Path, max_age_days: int) -> dict[str, Any]:
    report = build_report(output_root, max_age_days)
    candidates = []
    for index, item in enumerate(report.get("cleanup_candidates", []), start=1):
        candidates.append({**item, "candidate_id": candidate_id(index)})
    return {
        "ok": True,
        "tool": "internal_outputs_cleanup",
        "mode": "dry-run",
        "output_root": report["output_root"],
        "retention_policy": {
            **report["retention_policy"],
            "action": "explicit approval required",
        },
        "delete_candidates": candidates,
        "deleted_items": [],
        "rollback_notes": [
            "Restore from operator-approved backup/archive if deletion was unintended.",
            "Review delete evidence JSON for path, bytes, and sha256 before any manual restore.",
        ],
        "non_actions": [
            "explicit approval required",
            *CLEANUP_NON_ACTIONS,
        ],
    }


def apply_cleanup(output_root: Path, max_age_days: int, selected_ids: list[str], evidence_output: Path) -> dict[str, Any]:
    plan = plan_cleanup(output_root, max_age_days)
    candidates = {item["candidate_id"]: item for item in plan["delete_candidates"]}
    missing = [item for item in selected_ids if item not in candidates]
    if missing:
        raise ValueError(f"unknown candidate ids: {','.join(missing)}")
    deleted_items = []
    for candidate_id_value in selected_ids:
        item = candidates[candidate_id_value]
        target = Path(plan["output_root"]) / item["path"]
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
        deleted_items.append(item)

    payload = {
        **plan,
        "mode": "apply",
        "deleted_items": deleted_items,
        "delete_candidates": plan["delete_candidates"],
    }
    evidence_output.parent.mkdir(parents=True, exist_ok=True)
    evidence_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    payload["evidence_output"] = str(evidence_output)
    return payload
