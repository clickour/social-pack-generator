from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "internal_outputs_cleanup.py"
RUNBOOK = ROOT / "docs" / "INTERNAL_OPERATOR_RUNBOOK.md"


def make_old_candidate(path: Path) -> None:
    old = time.time() - 45 * 24 * 3600
    os.utime(path, (old, old))
    if path.is_dir():
        for child in path.rglob("*"):
            os.utime(child, (old, old))


def test_cleanup_apply_script_has_explicit_approval_markers() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    required = [
        "internal_outputs_cleanup",
        "--dry-run",
        "--apply",
        "--candidate-ids",
        "--evidence-output",
        "rollback_notes",
        "deleted_items",
        "delete_candidates",
        "sha256",
        "explicit approval",
        "No public hosting",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for marker in required:
        assert marker in text


def test_cleanup_requires_explicit_apply_and_candidate_ids(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-root", str(tmp_path), "--apply"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "candidate ids" in payload["error"].lower()


def test_cleanup_dry_run_assigns_candidate_ids_and_preserves_files(tmp_path: Path) -> None:
    pack = tmp_path / "cleanup-pack-001"
    pack.mkdir()
    (pack / "manifest.json").write_text('{"campaign_id":"cleanup-pack-001"}\n', encoding="utf-8")
    archive = tmp_path / "cleanup-pack-001.zip"
    archive.write_bytes(b"archive")
    make_old_candidate(pack)
    make_old_candidate(archive)

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-root", str(tmp_path), "--max-age-days", "30", "--dry-run", "--json"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["mode"] == "dry-run"
    assert len(payload["delete_candidates"]) == 2
    assert all(item["candidate_id"].startswith("candidate-") for item in payload["delete_candidates"])
    assert all("sha256" in item for item in payload["delete_candidates"])
    assert payload["deleted_items"] == []
    assert pack.exists()
    assert archive.exists()


def test_cleanup_apply_deletes_only_selected_candidates_and_writes_evidence(tmp_path: Path) -> None:
    pack = tmp_path / "cleanup-pack-002"
    pack.mkdir()
    (pack / "manifest.json").write_text('{"campaign_id":"cleanup-pack-002"}\n', encoding="utf-8")
    archive = tmp_path / "cleanup-pack-002.zip"
    archive.write_bytes(b"archive-two")
    evidence = tmp_path / "cleanup-evidence.json"
    make_old_candidate(pack)
    make_old_candidate(archive)

    dry = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-root", str(tmp_path), "--max-age-days", "30", "--dry-run", "--json"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    candidates = json.loads(dry.stdout)["delete_candidates"]
    archive_candidate = next(item for item in candidates if item["type"] == "archive")

    apply = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--output-root",
            str(tmp_path),
            "--max-age-days",
            "30",
            "--apply",
            "--candidate-ids",
            archive_candidate["candidate_id"],
            "--evidence-output",
            str(evidence),
            "--json",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert apply.returncode == 0, apply.stderr
    payload = json.loads(apply.stdout)
    assert payload["mode"] == "apply"
    assert len(payload["deleted_items"]) == 1
    assert payload["deleted_items"][0]["candidate_id"] == archive_candidate["candidate_id"]
    assert not archive.exists()
    assert pack.exists()
    assert evidence.exists()
    evidence_payload = json.loads(evidence.read_text(encoding="utf-8"))
    assert evidence_payload["deleted_items"][0]["path"] == archive_candidate["path"]
    assert "rollback_notes" in evidence_payload


def test_runbook_documents_phase24_cleanup_apply_gate() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        "## Phase 24 explicit outputs cleanup apply gate",
        "python3 scripts/internal_outputs_cleanup.py --output-root outputs --max-age-days 30 --dry-run --json",
        "--candidate-ids",
        "--evidence-output",
        "explicit approval",
        "rollback_notes",
        "No public hosting",
    ]
    for marker in required:
        assert marker in text
