from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phase7_premium_visual_pack.py"
RUNBOOK = ROOT / "docs" / "PHASE7_PREMIUM_VISUAL_RUNBOOK.md"
EVIDENCE = ROOT / "docs" / "PHASE7_ACCEPTANCE_EVIDENCE.md"


def test_phase7_script_dry_run_declares_platform_native_visual_chain() -> None:
    assert SCRIPT.exists()
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-root", str(ROOT / "outputs" / "phase7-test-smoke"), "--dry-run"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["dry_run"] is True
    assert payload["phase"] == "Phase 7A → 7B → 7C → 7D"
    assert payload["campaign_id"] == "phase6-ez2fun-tainan-slow-travel-001"
    assert payload["platforms"] == ["instagram_carousel", "instagram_story", "x_thread"]
    assert payload["planned_steps"] == [
        "copy_phase6_pack",
        "write_platform_native_visual_prompts",
        "write_visual_qa_criteria",
        "import_real_generated_assets",
        "regen_contact_sheet",
        "export_zip",
        "inspect_pack",
        "write_acceptance_summary",
    ]
    assert payload["non_actions"] == [
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no public hosting",
    ]


def test_phase7_docs_are_linked_and_record_review_delivery_requirements() -> None:
    assert RUNBOOK.exists()
    assert EVIDENCE.exists()
    runbook = RUNBOOK.read_text(encoding="utf-8")
    evidence = EVIDENCE.read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    for snippet in [
        "Phase 7A",
        "Phase 7B",
        "Phase 7C",
        "Phase 7D",
        "platform-native",
        "no blur padding",
        "attach-generated-image",
        "MEDIA:/absolute/path",
    ]:
        assert snippet in runbook
    for snippet in [
        "Premium visual review pack",
        "platform-native generated assets",
        "Contact sheet PNG SHA256",
        "Mac Pro M5 4TSSD backup",
    ]:
        assert snippet in evidence
    assert "docs/PHASE7_PREMIUM_VISUAL_RUNBOOK.md" in readme
    assert "docs/PHASE7_ACCEPTANCE_EVIDENCE.md" in readme
    assert "Phase 7A → 7B → 7C → 7D" in roadmap


def test_phase7_script_source_has_no_publish_or_social_api_calls() -> None:
    assert SCRIPT.exists()
    source = SCRIPT.read_text(encoding="utf-8").lower()
    forbidden_fragments = [
        "instagram graph",
        "x api publish",
        "linkedin api",
        "scheduled_post",
        "publish_requires_approval",
        "credential_fields",
        "requests.post",
        "httpx.post",
    ]
    for token in forbidden_fragments:
        assert token not in source
