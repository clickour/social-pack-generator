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


def test_phase17a_publish_dry_run_plans_without_platform_calls(tmp_path: Path) -> None:
    campaign = tmp_path / "phase17a.campaign.json"
    pack_root = tmp_path / "outputs"
    assert run_cli(
        "new-campaign",
        "--campaign-id",
        "phase17a-publish-skeleton-001",
        "--brand-name",
        "Phase 17A Brand",
        "--topic",
        "Publish adapter dry-run skeleton",
        "--preset",
        "travel_tourism",
        "--platforms",
        "ig-carousel,x-thread",
        "--output",
        str(campaign),
        "--force",
    ).returncode == 0
    for args in [
        ("generate", str(campaign), "--output-root", str(pack_root), "--render-html", "--force"),
        ("render-png", str(pack_root / "phase17a-publish-skeleton-001")),
        ("gen-contact-sheet", str(pack_root / "phase17a-publish-skeleton-001")),
        ("export-zip", str(pack_root / "phase17a-publish-skeleton-001"), "--force"),
    ]:
        result = run_cli(*args)
        assert result.returncode == 0, result.stderr

    result = run_cli(
        "publish-dry-run",
        str(pack_root / "phase17a-publish-skeleton-001"),
        "--platforms",
        "instagram,x",
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["mode"] == "test_mode_only"
    assert payload["publish_ready"] is False
    assert payload["network_calls"] == []
    assert payload["credential_fields"] == []
    assert payload["non_actions"] == [
        "no social platform publishing",
        "no platform credential storage",
        "no outbound platform API calls",
        "no production service changes",
    ]
    assert [item["adapter_id"] for item in payload["plans"]] == ["instagram", "x"]
    for plan in payload["plans"]:
        assert plan["status"] == "blocked_reserved_only"
        assert plan["publish_enabled"] is False
        assert plan["implementation"] == "not_implemented"
        assert plan["requires_explicit_approval"] is True
        assert plan["credential_source"] == "external_runtime_only"
        assert plan["would_call_endpoints"] == []
        assert plan["matched_pack_platforms"]


def test_phase17a_publish_dry_run_rejects_unknown_adapter(tmp_path: Path) -> None:
    pack_dir = tmp_path / "pack"
    pack_dir.mkdir()
    (pack_dir / "manifest.json").write_text(json.dumps({"campaign_id": "x", "platforms": []}) + "\n", encoding="utf-8")
    result = run_cli("publish-dry-run", str(pack_dir), "--platforms", "unknown")
    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "unknown publishing adapter" in payload["error"]


def test_phase17a_docs_record_test_mode_no_credentials_no_publish() -> None:
    runbook = (ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    for text in [runbook, roadmap]:
        assert "Phase 17A" in text
        assert "publish-dry-run" in text
        assert "test_mode_only" in text
        assert "no outbound platform API calls" in text
        assert "no platform credential storage" in text
