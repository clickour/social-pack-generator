from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "social_pack" / "cli.py"
EXPECTED_EXECUTION_POLICY = "local_batch_handoff_only"
NON_ACTIONS = [
    "no_provider_calls",
    "no_social_platform_publishing",
    "no_credential_storage",
    "no_public_hosting_or_dns_changes",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cli(args: list[str]) -> dict[str, Any]:
    result = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)


def phase17c_batch_scale_smoke(count: int, min_count: int, output_root: Path, evidence_dir: Path) -> dict[str, Any]:
    if count < min_count:
        raise ValueError(f"count {count} is below min-count {min_count}")
    output_root.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    batch_id = f"phase17c-batch-scale-smoke-{count:03d}"
    presets = ["travel_tourism", "food_beverage", "local_services"]
    platform_sets = ["ig-carousel,x-thread", "ig-carousel", "x-thread"]
    campaigns: list[dict[str, str]] = []
    for index in range(count):
        campaign_id = f"{batch_id}-{index + 1:03d}"
        campaign_path = output_root / f"{campaign_id}.campaign.json"
        run_cli([
            "new-campaign",
            "--campaign-id",
            campaign_id,
            "--brand-name",
            "Phase 17C Scale Brand",
            "--topic",
            f"Batch scale smoke campaign {index + 1}",
            "--preset",
            presets[index % len(presets)],
            "--platforms",
            platform_sets[index % len(platform_sets)],
            "--output",
            str(campaign_path),
            "--force",
        ])
        campaigns.append({"campaign_path": str(campaign_path)})
    batch_file = output_root / f"{batch_id}.json"
    batch_file.write_text(json.dumps({
        "schema_version": "0.1.0",
        "batch_id": batch_id,
        "campaigns": campaigns,
    }, indent=2) + "\n", encoding="utf-8")

    started = time.perf_counter()
    batch_payload = run_cli([
        "batch-run",
        str(batch_file),
        "--output-root",
        str(output_root),
        "--renderer",
        "pillow-placeholder",
        "--force",
    ])
    elapsed = time.perf_counter() - started
    summary = batch_payload.get("summary", {})
    zip_sha256 = {
        Path(item["zip_path"]).name: sha256_file(ROOT / item["zip_path"] if not Path(item["zip_path"]).is_absolute() else Path(item["zip_path"]))
        for item in batch_payload.get("items", [])
        if item.get("zip_path")
    }
    result = {
        "ok": summary.get("failed") == 0 and summary.get("handoff_ready") == count,
        "phase": "Phase 17C batch scale smoke",
        "batch_id": batch_id,
        "count": count,
        "min_count": min_count,
        "elapsed_seconds": round(elapsed, 6),
        "campaigns_per_second": round(count / elapsed, 6) if elapsed > 0 else 0,
        "summary": summary,
        "execution_policy": batch_payload.get("execution_policy", EXPECTED_EXECUTION_POLICY),
        "pipeline": batch_payload.get("pipeline"),
        "zip_count": len(zip_sha256),
        "zip_sha256": zip_sha256,
        "batch_file": str(batch_file),
        "batch_file_sha256": sha256_file(batch_file),
        "batch_summary": batch_payload.get("report_path"),
        "non_actions": NON_ACTIONS,
    }
    evidence_json = evidence_dir / "phase17c-batch-scale-smoke.json"
    evidence_json.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    result["evidence_json"] = str(evidence_json)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 17C batch scale smoke for local batch-run performance evidence.")
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--min-count", type=int, default=10)
    parser.add_argument("--output-root", default="outputs/phase17c-batch-scale")
    parser.add_argument("--evidence-dir", default="outputs/phase17c-batch-scale-evidence")
    args = parser.parse_args()
    result = phase17c_batch_scale_smoke(args.count, args.min_count, Path(args.output_root), Path(args.evidence_dir))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
