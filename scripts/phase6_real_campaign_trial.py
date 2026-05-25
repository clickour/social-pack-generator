#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "social_pack" / "cli.py"
CAMPAIGN_ID = "phase6-ez2fun-tainan-slow-travel-001"
PLATFORMS = ["instagram_carousel", "instagram_story", "x_thread"]
NON_ACTIONS = [
    "no paid image/video generation",
    "no social platform publishing",
    "no platform credential storage",
    "no production service changes",
    "no public hosting",
]
PLANNED_STEPS = [
    "new_campaign",
    "validate_campaign",
    "generate_pack",
    "render_png",
    "gen_contact_sheet",
    "inspect_evidence",
    "export_image_prompts",
    "attach_generated_image_trial",
    "regen_contact_sheet",
    "export_zip",
    "inspect_pack",
    "write_acceptance_summary",
]


def emit(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def run_cli(*args: str) -> dict[str, Any]:
    result = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise SystemExit(
            json.dumps(
                {
                    "ok": False,
                    "command": ["social-pack", *args],
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit(
            json.dumps(
                {"ok": False, "command": ["social-pack", *args], "stdout": result.stdout, "error": str(exc)},
                ensure_ascii=False,
                indent=2,
            )
        ) from exc


def phase6_plan(output_root: Path, *, dry_run: bool) -> dict[str, Any]:
    return {
        "ok": True,
        "dry_run": dry_run,
        "campaign_id": CAMPAIGN_ID,
        "platforms": PLATFORMS,
        "output_root": str(output_root),
        "planned_steps": PLANNED_STEPS,
        "non_actions": NON_ACTIONS,
    }


def write_summary(summary_path: Path, payload: dict[str, Any]) -> None:
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_trial(output_root: Path, *, force: bool) -> dict[str, Any]:
    output_root = output_root.resolve()
    campaign_file = output_root / "inputs" / f"{CAMPAIGN_ID}.json"
    pack_dir = output_root / "packs" / CAMPAIGN_ID
    handoff_dir = output_root / "handoff" / CAMPAIGN_ID
    summary_path = output_root / "phase6-acceptance-summary.json"

    if force and output_root.exists():
        shutil.rmtree(output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    campaign_file.parent.mkdir(parents=True, exist_ok=True)
    handoff_dir.mkdir(parents=True, exist_ok=True)

    outputs: dict[str, Any] = {}
    outputs["new_campaign"] = run_cli(
        "new-campaign",
        "--campaign-id",
        CAMPAIGN_ID,
        "--brand-name",
        "EZ2Fun",
        "--topic",
        "Tainan slow travel weekend route",
        "--output",
        str(campaign_file),
        "--preset",
        "travel_tourism",
        "--platforms",
        "ig-carousel,ig-story,x-thread",
        "--locale",
        "zh-TW",
        "--audience",
        "Western travelers visiting Taiwan",
        "--offer",
        "Two-day Tainan slow travel route",
        "--primary-cta",
        "Comment Tainan",
        "--secondary-cta",
        "DM your travel style",
        "--keywords",
        "slow travel,Tainan snacks,heritage streets,sunset route",
        "--quality-tier",
        "premium",
        "--force",
    )
    outputs["validate_campaign"] = run_cli("validate", str(campaign_file))
    outputs["generate_pack"] = run_cli(
        "generate", str(campaign_file), "--output-root", str(output_root / "packs"), "--render-html", "--force"
    )
    outputs["render_png"] = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    outputs["gen_contact_sheet"] = run_cli("gen-contact-sheet", str(pack_dir))
    outputs["inspect_evidence"] = run_cli("inspect-evidence", str(pack_dir))
    outputs["export_image_prompts"] = run_cli(
        "export-image-prompts", str(pack_dir), "--format", "json", "--output", str(handoff_dir)
    )
    outputs["attach_generated_image_trial"] = run_cli(
        "attach-generated-image",
        str(pack_dir),
        "--platform",
        "x_thread",
        "--source",
        str(pack_dir / "renders" / "x_thread.png"),
        "--provider",
        "manual",
        "--handoff-json",
        str(handoff_dir / "x_thread.handoff.json"),
        "--force",
    )
    outputs["regen_contact_sheet"] = run_cli("gen-contact-sheet", str(pack_dir))
    outputs["export_zip"] = run_cli("export-zip", str(pack_dir))
    outputs["inspect_pack"] = run_cli("inspect", str(pack_dir))

    payload = {
        "ok": True,
        "dry_run": False,
        "phase": "Phase 6A → 6B → 6C",
        "campaign_id": CAMPAIGN_ID,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "platforms": PLATFORMS,
        "output_root": str(output_root),
        "campaign_file": str(campaign_file),
        "pack_dir": str(pack_dir),
        "handoff_dir": str(handoff_dir),
        "summary_path": str(summary_path),
        "contact_sheet": str(pack_dir / "QA" / "contact-sheet.html"),
        "zip_path": outputs["export_zip"].get("zip_path"),
        "zip_sha256": outputs["export_zip"].get("final_artifact_hash"),
        "handoff_ready": outputs["inspect_pack"].get("handoff_ready"),
        "evidence_ready": outputs["inspect_evidence"].get("evidence_ready"),
        "prompt_evidence_packet_count": outputs["inspect_evidence"].get("packet_count"),
        "generated_asset_count": outputs["inspect_pack"].get("generated_assets", {}).get("asset_count"),
        "non_actions": NON_ACTIONS,
        "steps": outputs,
    }
    write_summary(summary_path, payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Phase 6A→6B→6C local campaign acceptance trial.")
    parser.add_argument("--output-root", default=str(ROOT / "outputs" / "phase6-real-campaign-trial"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    output_root = Path(args.output_root)
    if args.dry_run:
        emit(phase6_plan(output_root, dry_run=True))
        return 0
    emit(run_trial(output_root, force=args.force))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
