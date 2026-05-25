#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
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
PREVIEW_FILES = {
    "instagram_carousel": "instagram_carousel.html",
    "instagram_story": "instagram_story.html",
    "x_thread": "x_thread.html",
}
PLANNED_STEPS = [
    "copy_phase7_pack",
    "rewrite_preview_payloads_to_generated_assets",
    "render_playwright_pngs",
    "gen_contact_sheet",
    "export_zip",
    "inspect_pack",
    "write_acceptance_summary",
]
NON_ACTIONS = [
    "no image generation",
    "no social platform publishing",
    "no platform credential storage",
    "no production service changes",
    "no public hosting",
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
        raise SystemExit(json.dumps({
            "ok": False,
            "command": ["social-pack", *args],
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }, ensure_ascii=False, indent=2))
    return json.loads(result.stdout)


def plan(output_root: Path, *, dry_run: bool) -> dict[str, Any]:
    return {
        "ok": True,
        "dry_run": dry_run,
        "phase": "Phase 8A → 8B → 8C → 8D",
        "campaign_id": CAMPAIGN_ID,
        "platforms": PLATFORMS,
        "output_root": str(output_root),
        "planned_steps": PLANNED_STEPS,
        "non_actions": NON_ACTIONS,
    }


def rewrite_preview_payload(preview_path: Path, platform: str) -> dict[str, Any]:
    html = preview_path.read_text(encoding="utf-8")
    match = re.search(r'(<script type="application/json" id="sample-data">\n)(.*?)(\n\s*</script>)', html, re.S)
    if not match:
        raise SystemExit(json.dumps({"ok": False, "error": f"missing sample-data payload in {preview_path}"}, indent=2))
    payload = json.loads(match.group(2))
    payload.update({
        "image": f"../assets/generated/{platform}.png",
        "visual_style": "watercolor_illustration",
        "headline": "Tainan slow route",
        "body": "Old lanes, snack stops, and sunset pace in one saveable weekend.",
        "tag": "Save / Comment Tainan",
        "brand_context": "Slow Travel Guide",
    })
    compact = json.dumps(payload, ensure_ascii=False)
    preview_path.write_text(html[:match.start(2)] + compact + html[match.end(2):], encoding="utf-8")
    return payload


def run_phase8(output_root: Path, *, force: bool) -> dict[str, Any]:
    output_root = output_root.resolve()
    source_pack = ROOT / "outputs" / "phase7-premium-visual-pack" / "packs" / CAMPAIGN_ID
    if not source_pack.exists():
        raise SystemExit(json.dumps({"ok": False, "error": f"missing Phase 7 pack: {source_pack}"}, indent=2))
    pack_dir = output_root / "packs" / CAMPAIGN_ID
    summary_path = output_root / "phase8-acceptance-summary.json"
    if force and output_root.exists():
        shutil.rmtree(output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    pack_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_pack, pack_dir, dirs_exist_ok=True)

    rewritten: list[dict[str, Any]] = []
    for platform, filename in PREVIEW_FILES.items():
        preview = pack_dir / "previews" / filename
        asset = pack_dir / "assets" / "generated" / f"{platform}.png"
        if not asset.exists():
            raise SystemExit(json.dumps({"ok": False, "error": f"missing generated asset: {asset}"}, indent=2))
        payload = rewrite_preview_payload(preview, platform)
        rewritten.append({"platform": platform, "preview": str(preview), "image": payload["image"]})

    steps: dict[str, Any] = {
        "copy_phase7_pack": {"ok": True, "source": str(source_pack), "pack_dir": str(pack_dir)},
        "rewrite_preview_payloads_to_generated_assets": {"ok": True, "rewritten": rewritten},
    }
    steps["render_playwright_pngs"] = run_cli("render-png", str(pack_dir), "--renderer", "playwright")
    steps["gen_contact_sheet"] = run_cli("gen-contact-sheet", str(pack_dir))
    steps["export_zip"] = run_cli("export-zip", str(pack_dir))
    steps["inspect_pack"] = run_cli("inspect", str(pack_dir))

    rendered = steps["render_playwright_pngs"].get("rendered_pngs", [])
    payload = {
        "ok": True,
        "dry_run": False,
        "phase": "Phase 8A → 8B → 8C → 8D",
        "campaign_id": CAMPAIGN_ID,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "platforms": PLATFORMS,
        "output_root": str(output_root),
        "pack_dir": str(pack_dir),
        "summary_path": str(summary_path),
        "contact_sheet": str(pack_dir / "QA" / "contact-sheet.html"),
        "zip_path": steps["export_zip"].get("zip_path"),
        "zip_sha256": steps["export_zip"].get("final_artifact_hash"),
        "handoff_ready": steps["inspect_pack"].get("handoff_ready"),
        "rendered_png_count": len(rendered),
        "rendered_pngs": rendered,
        "non_actions": NON_ACTIONS,
        "steps": steps,
    }
    summary_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase 8 raster-backed deterministic template review pack assembly.")
    parser.add_argument("--output-root", default=str(ROOT / "outputs" / "phase8-raster-template-review"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = Path(args.output_root)
    if args.dry_run:
        emit(plan(output_root, dry_run=True))
        return 0
    emit(run_phase8(output_root, force=args.force))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
