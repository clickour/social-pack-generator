from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phase6_real_campaign_trial.py"
RUNBOOK = ROOT / "docs" / "PHASE6_REAL_CAMPAIGN_RUNBOOK.md"
EVIDENCE = ROOT / "docs" / "PHASE6_ACCEPTANCE_EVIDENCE.md"


def test_phase6_trial_script_exists_and_defaults_to_local_only_dry_run() -> None:
    assert SCRIPT.exists()
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-root", str(ROOT / "outputs" / "phase6-test-smoke"), "--dry-run"],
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
    assert payload["campaign_id"] == "phase6-ez2fun-tainan-slow-travel-001"
    assert payload["platforms"] == ["instagram_carousel", "instagram_story", "x_thread"]
    assert payload["planned_steps"] == [
        "new_campaign",
        "validate_campaign",
        "generate_pack",
        "render_png",
        "gen_contact_sheet",
        "inspect_evidence",
        "export_image_prompts",
        "attach_generated_image_trial",
        "regen_contact_sheet",
        "export_zip",
        "inspect_pack",
        "write_acceptance_summary",
    ]
    assert payload["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no public hosting",
    ]


def test_phase6_runbook_and_acceptance_docs_are_linked_from_readme() -> None:
    assert RUNBOOK.exists()
    assert EVIDENCE.exists()
    runbook = RUNBOOK.read_text(encoding="utf-8")
    evidence = EVIDENCE.read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    for snippet in [
        "Phase 6A",
        "Phase 6B",
        "Phase 6C",
        "social-pack new-campaign",
        "social-pack export-image-prompts",
        "social-pack attach-generated-image",
        "MEDIA:/absolute/path",
        "No automatic publishing",
    ]:
        assert snippet in runbook
    for snippet in [
        "Phase 6A → 6B → 6C",
        "Real campaign trial pack",
        "Image handoff trial",
        "Discord review delivery package",
        "Mac Pro M5 4TSSD backup",
        "No paid provider calls",
    ]:
        assert snippet in evidence
    assert "docs/PHASE6_REAL_CAMPAIGN_RUNBOOK.md" in readme
    assert "docs/PHASE6_ACCEPTANCE_EVIDENCE.md" in readme
    assert "Phase 6A → 6B → 6C" in roadmap


def test_phase6_trial_script_source_has_no_external_provider_or_publish_calls() -> None:
    assert SCRIPT.exists()
    source = SCRIPT.read_text(encoding="utf-8").lower()
    forbidden = [
        "requests.post",
        "httpx.post",
        "openai.",
        "anthropic.",
        "instagram graph",
        "x api publish",
        "scheduled_post",
        "publish_requires_approval",
    ]
    for token in forbidden:
        assert token not in source
