from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "social_pack" / "cli.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def write_pack(tmp_path: Path, name: str, sha: str, identity_key: str = "hero-sku") -> Path:
    pack = tmp_path / name
    pack.mkdir()
    manifest = {
        "campaign_id": name,
        "selected_platforms": ["instagram_carousel"],
        "reference_lock": {
            "identity_lock": "product-sku",
            "identity_key": identity_key,
            "path": "QA/reference-lock.json",
            "master_asset": {"path": "assets/master.png", "sha256": sha, "size": 123},
            "crop_plan_count": 1,
        },
    }
    (pack / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return pack


def test_phase17b_single_sku_consistency_passes_when_master_sha_matches(tmp_path: Path) -> None:
    a = write_pack(tmp_path, "pack-a", "a" * 64)
    b = write_pack(tmp_path, "pack-b", "a" * 64)
    result = run_cli("validate-sku-consistency", str(a), str(b), "--mode", "single-sku")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["mode"] == "single-sku"
    assert payload["consistent"] is True
    assert payload["product_identity_ready"] is True
    assert payload["checks"][0]["id"] == "reference_locks_present"
    assert payload["checks"][1]["id"] == "single_sku_same_master_sha256"


def test_phase17b_single_sku_consistency_blocks_mismatched_master_sha(tmp_path: Path) -> None:
    a = write_pack(tmp_path, "pack-a", "a" * 64)
    b = write_pack(tmp_path, "pack-b", "b" * 64)
    result = run_cli("validate-sku-consistency", str(a), str(b), "--mode", "single-sku")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["ok"] is False
    assert payload["consistent"] is False
    assert payload["product_identity_ready"] is False
    failed = [check for check in payload["checks"] if check["status"] == "fail"]
    assert failed[0]["id"] == "single_sku_same_master_sha256"
    assert "pack-a" in failed[0]["detail"]
    assert "pack-b" in failed[0]["detail"]


def test_phase17b_multi_sku_groups_by_identity_key(tmp_path: Path) -> None:
    a = write_pack(tmp_path, "sku-a-pack-1", "a" * 64, identity_key="sku-a")
    b = write_pack(tmp_path, "sku-a-pack-2", "a" * 64, identity_key="sku-a")
    c = write_pack(tmp_path, "sku-b-pack-1", "b" * 64, identity_key="sku-b")
    result = run_cli("validate-sku-consistency", str(a), str(b), str(c), "--mode", "multi-sku")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["mode"] == "multi-sku"
    assert sorted(payload["identity_groups"]) == ["sku-a", "sku-b"]


def test_phase17b_docs_record_product_identity_gate() -> None:
    runbook = (ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    for text in [runbook, roadmap]:
        assert "Phase 17B" in text
        assert "validate-sku-consistency" in text
        assert "single-sku" in text
        assert "multi-sku" in text
        assert "product_identity_ready" in text
