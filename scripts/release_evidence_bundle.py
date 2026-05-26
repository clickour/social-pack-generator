from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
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


def run_text(command: list[str]) -> str:
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    return result.stdout.strip()


def copy_if_exists(source: Path, target: Path) -> str | None:
    if not source.exists():
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)
    else:
        shutil.copy2(source, target)
    return str(target)


def build_release_evidence_bundle(phase: str, output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir = output_dir / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    git_head = run_text(["git", "rev-parse", "HEAD"])
    git_status = run_text(["git", "status", "--short"])
    included: dict[str, str | None] = {
        "operator_handoff": copy_if_exists(ROOT / "docs" / "OPERATOR_HANDOFF.md", evidence_dir / "docs" / "OPERATOR_HANDOFF.md"),
        "production_prep": copy_if_exists(ROOT / "docs" / "PRODUCTION_DEPLOYMENT_PREP.md", evidence_dir / "docs" / "PRODUCTION_DEPLOYMENT_PREP.md"),
        "roadmap": copy_if_exists(ROOT / "docs" / "ROADMAP.md", evidence_dir / "docs" / "ROADMAP.md"),
        "batch_scale_evidence": copy_if_exists(ROOT / "outputs" / "phase17c-batch-scale-evidence" / "phase17c-batch-scale-smoke.json", evidence_dir / "phase17c-batch-scale-smoke.json"),
        "phase16_dashboard_evidence": copy_if_exists(ROOT / "outputs" / "dashboard-browser-smoke-phase16" / "phase16-batch-handoff-dashboard-smoke.json", evidence_dir / "phase16-batch-handoff-dashboard-smoke.json"),
    }
    manifest = {
        "ok": True,
        "phase": phase,
        "title": "Phase 17F release evidence bundle",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "git_head": git_head,
        "git_status_short": git_status,
        "pytest_command": "python3 -m pytest -q",
        "validate_adapters_command": "python3 social_pack/cli.py validate-adapters contracts/platform-adapters.json",
        "validate_registries_command": "python3 social_pack/cli.py validate-registries --json",
        "template_validation_command": "python3 scripts/validate_templates.py",
        "batch_scale_evidence": included["batch_scale_evidence"],
        "included": included,
        "non_actions": NON_ACTIONS,
    }
    manifest_path = output_dir / "release-evidence-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    archive = output_dir / f"{phase}-release-evidence.tgz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(manifest_path, arcname=manifest_path.name)
        if evidence_dir.exists():
            tar.add(evidence_dir, arcname="evidence")
    archive_sha256 = sha256_file(archive)
    manifest["archive"] = str(archive)
    manifest["archive_sha256"] = archive_sha256
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "phase": phase,
        "manifest": str(manifest_path),
        "archive": str(archive),
        "archive_sha256": archive_sha256,
        "git_head": git_head,
        "non_actions": NON_ACTIONS,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Phase 17F release evidence bundle.")
    parser.add_argument("--phase", default="phase17f")
    parser.add_argument("--output-dir", default="outputs/phase17f-release-evidence")
    args = parser.parse_args()
    payload = build_release_evidence_bundle(args.phase, Path(args.output_dir))
    print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
