from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "batch_scale_smoke.py"


def test_phase17c_batch_scale_smoke_script_contract_markers() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert "--count" in text
    assert "--min-count" in text
    assert "phase17c-batch-scale-smoke" in text
    assert "batch-run" in text
    assert "elapsed_seconds" in text
    assert "campaigns_per_second" in text
    assert "zip_count" in text
    assert "local_batch_handoff_only" in text
    assert "no_provider_calls" in text


def test_phase17c_batch_scale_smoke_runs_small_count(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--count",
            "3",
            "--min-count",
            "3",
            "--output-root",
            str(tmp_path / "outputs"),
            "--evidence-dir",
            str(tmp_path / "evidence"),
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
    assert payload["phase"] == "Phase 17C batch scale smoke"
    assert payload["count"] == 3
    assert payload["summary"]["handoff_ready"] == 3
    assert payload["zip_count"] == 3
    assert payload["execution_policy"] == "local_batch_handoff_only"
    assert payload["elapsed_seconds"] > 0
    assert payload["campaigns_per_second"] > 0
    evidence_json = Path(payload["evidence_json"])
    assert evidence_json.exists()
    assert json.loads(evidence_json.read_text(encoding="utf-8"))["ok"] is True


def test_phase17c_docs_record_scale_smoke_command() -> None:
    runbook = (ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    for text in [runbook, roadmap]:
        assert "Phase 17C" in text
        assert "batch_scale_smoke.py" in text
        assert "--count 10" in text
        assert "elapsed_seconds" in text
        assert "campaigns_per_second" in text
