from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phase8_raster_template_review.py"
RUNBOOK = ROOT / "docs" / "PHASE8_RASTER_TEMPLATE_RUNBOOK.md"
EVIDENCE = ROOT / "docs" / "PHASE8_ACCEPTANCE_EVIDENCE.md"


def test_phase8_script_dry_run_declares_raster_template_chain() -> None:
    assert SCRIPT.exists()
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-root", str(ROOT / "outputs" / "phase8-test-smoke"), "--dry-run"],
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
    assert payload["phase"] == "Phase 8A → 8B → 8C → 8D"
    assert payload["planned_steps"] == [
        "copy_phase7_pack",
        "rewrite_preview_payloads_to_generated_assets",
        "render_playwright_pngs",
        "gen_contact_sheet",
        "export_zip",
        "inspect_pack",
        "write_acceptance_summary",
    ]
    assert payload["non_actions"] == [
        "no image generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no public hosting",
    ]


def test_phase8_docs_are_linked_and_require_media_delivery() -> None:
    assert RUNBOOK.exists()
    assert EVIDENCE.exists()
    runbook = RUNBOOK.read_text(encoding="utf-8")
    evidence = EVIDENCE.read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    for snippet in [
        "Phase 8A",
        "Phase 8B",
        "Phase 8C",
        "Phase 8D",
        "raster-backed",
        "Playwright",
        "render-png --renderer playwright",
        "MEDIA:/absolute/path",
    ]:
        assert snippet in runbook
    for snippet in [
        "Raster-backed template review pack",
        "Rendered platform PNG SHA256",
        "Vision QA",
        "Mac Pro M5 4TSSD backup",
    ]:
        assert snippet in evidence
    assert "docs/PHASE8_RASTER_TEMPLATE_RUNBOOK.md" in readme
    assert "docs/PHASE8_ACCEPTANCE_EVIDENCE.md" in readme
    assert "Phase 8A → 8B → 8C → 8D" in roadmap


def test_phase8_script_source_has_no_generation_or_publish_calls() -> None:
    assert SCRIPT.exists()
    source = SCRIPT.read_text(encoding="utf-8").lower()
    forbidden = [
        "image_generate",
        "openai.",
        "anthropic.",
        "requests.post",
        "httpx.post",
        "publish_requires_approval",
        "scheduled_post",
    ]
    for token in forbidden:
        assert token not in source
