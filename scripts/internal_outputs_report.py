#!/usr/bin/env python3
from __future__ import annotations

"""internal_outputs_report: report-only Social Pack outputs maintenance.

Phase 22 safety stance:
- report-only
- no deletion performed
- No public hosting
- No provider calls
- No social platform publishing
- No credential storage
"""

import argparse
import hashlib
import json
import time
from pathlib import Path
from typing import Any

NON_ACTIONS = [
    "no deletion performed",
    "No public hosting",
    "No provider calls",
    "No social platform publishing",
    "No credential storage",
    "no production service changes",
]

ARCHIVE_SUFFIXES = {".zip", ".tgz", ".gz"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def tree_size(path: Path) -> int:
    if path.is_file():
        return file_size(path)
    total = 0
    for child in path.rglob("*"):
        if child.is_file():
            total += file_size(child)
    return total


def newest_mtime(path: Path) -> float:
    try:
        newest = path.stat().st_mtime
    except OSError:
        return 0.0
    if path.is_dir():
        for child in path.rglob("*"):
            try:
                newest = max(newest, child.stat().st_mtime)
            except OSError:
                continue
    return newest


def dir_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for child in sorted(p for p in path.rglob("*") if p.is_file()):
        rel = child.relative_to(path).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(sha256_file(child).encode("ascii"))
        digest.update(b"\0")
    return digest.hexdigest()


def classify_outputs(output_root: Path) -> dict[str, list[Path]]:
    pack_dirs: list[Path] = []
    release_evidence_dirs: list[Path] = []
    archives: list[Path] = []
    if not output_root.exists():
        return {"pack_dirs": pack_dirs, "release_evidence_dirs": release_evidence_dirs, "archives": archives}

    for child in sorted(output_root.iterdir()):
        if child.is_dir():
            if (child / "manifest.json").exists():
                pack_dirs.append(child)
            if (child / "release-evidence-manifest.json").exists():
                release_evidence_dirs.append(child)
        elif child.is_file() and (child.suffix in ARCHIVE_SUFFIXES or child.name.endswith(".tar.gz")):
            archives.append(child)
    return {"pack_dirs": pack_dirs, "release_evidence_dirs": release_evidence_dirs, "archives": archives}


def artifact_entry(path: Path, root: Path, kind: str) -> dict[str, Any]:
    mtime = newest_mtime(path)
    entry: dict[str, Any] = {
        "type": kind,
        "path": path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path),
        "bytes": tree_size(path),
        "mtime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(mtime)),
    }
    if path.is_file():
        entry["sha256"] = sha256_file(path)
    else:
        entry["sha256"] = dir_digest(path)
    return entry


def build_report(output_root: Path, max_age_days: int) -> dict[str, Any]:
    output_root = output_root.resolve()
    classified = classify_outputs(output_root)
    now = time.time()
    cutoff = now - max_age_days * 24 * 3600

    total_bytes = 0
    artifacts: list[dict[str, Any]] = []
    cleanup_candidates: list[dict[str, Any]] = []
    for kind, paths in classified.items():
        item_type = {
            "pack_dirs": "pack_dir",
            "release_evidence_dirs": "release_evidence_dir",
            "archives": "archive",
        }[kind]
        for path in paths:
            entry = artifact_entry(path, output_root, item_type)
            total_bytes += entry["bytes"]
            artifacts.append(entry)
            if newest_mtime(path) < cutoff:
                cleanup_candidates.append(entry | {"reason": f"older than {max_age_days} days"})

    return {
        "ok": True,
        "tool": "internal_outputs_report",
        "mode": "report-only",
        "output_root": str(output_root),
        "retention_policy": {
            "max_age_days": max_age_days,
            "action": "report-only",
            "cleanup_candidates_are_recommendations": True,
        },
        "totals": {
            "pack_dirs": len(classified["pack_dirs"]),
            "archives": len(classified["archives"]),
            "release_evidence_dirs": len(classified["release_evidence_dirs"]),
            "total_bytes": total_bytes,
        },
        "artifacts": artifacts,
        "cleanup_candidates": cleanup_candidates,
        "non_actions": NON_ACTIONS,
    }


def print_human(report: dict[str, Any]) -> None:
    totals = report["totals"]
    print("Social Pack Outputs Maintenance Report")
    print(f"Mode: {report['mode']}")
    print(f"Output root: {report['output_root']}")
    print(f"Retention: report cleanup candidates older than {report['retention_policy']['max_age_days']} days")
    print(f"Pack dirs: {totals['pack_dirs']}")
    print(f"Archives: {totals['archives']}")
    print(f"Release evidence dirs: {totals['release_evidence_dirs']}")
    print(f"Total bytes: {totals['total_bytes']}")
    print(f"Cleanup candidates: {len(report['cleanup_candidates'])}")
    for item in report["cleanup_candidates"][:20]:
        print(f"- {item['type']} {item['path']} {item['bytes']} bytes {item['reason']}")
    print("No files were deleted. This command is report-only.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Report-only maintenance summary for local Social Pack outputs.")
    parser.add_argument("--output-root", default="outputs")
    parser.add_argument("--max-age-days", type=int, default=30)
    parser.add_argument("--json", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    report = build_report(Path(args.output_root), args.max_age_days)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_human(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
