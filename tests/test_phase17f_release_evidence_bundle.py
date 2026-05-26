from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "release_evidence_bundle.py"


def test_phase17f_release_evidence_script_markers() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    required = [
        "Phase 17F release evidence bundle",
        "--phase",
        "--output-dir",
        "git_head",
        "pytest_command",
        "validate_adapters_command",
        "validate_registries_command",
        "batch_scale_evidence",
        "archive_sha256",
        "no_provider_calls",
        "no_social_platform_publishing",
    ]
    for marker in required:
        assert marker in text


def test_phase17f_release_evidence_bundle_runs(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--phase",
            "17F-test",
            "--output-dir",
            str(tmp_path / "bundle"),
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["phase"] == "17F-test"
    assert Path(payload["manifest"]).exists()
    assert Path(payload["archive"]).exists()
    assert len(payload["archive_sha256"]) == 64
    manifest = json.loads(Path(payload["manifest"]).read_text(encoding="utf-8"))
    assert manifest["git_head"]
    assert manifest["pytest_command"] == "python3 -m pytest -q"
    assert manifest["validate_adapters_command"]
    assert manifest["validate_registries_command"]
    assert manifest["batch_scale_evidence"]
    assert "no_provider_calls" in manifest["non_actions"]


def test_phase17f_docs_record_release_bundle() -> None:
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    handoff = (ROOT / "docs" / "OPERATOR_HANDOFF.md").read_text(encoding="utf-8")
    for text in [roadmap, handoff]:
        assert "Phase 17F" in text
        assert "release_evidence_bundle.py" in text
        assert "archive_sha256" in text
