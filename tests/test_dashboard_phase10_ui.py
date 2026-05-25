from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"
DOC = ROOT / "docs" / "WEB_DASHBOARD.md"


def test_phase10a_dashboard_workflow_map_documents_10a_to_10e() -> None:
    doc = DOC.read_text(encoding="utf-8")
    required = [
        "Phase 10A — workflow map",
        "Phase 10B — backend endpoints",
        "Phase 10C — connected frontend controls",
        "Phase 10D — QA viewer",
        "Phase 10E — ZIP handoff",
        "prepare-raster-previews",
        "export-zip",
        "inspect",
        "no provider calls",
        "no social platform publishing",
    ]
    for marker in required:
        assert marker in doc


def test_phase10c_ui_exposes_connected_operator_controls_without_external_networks() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-dashboard-prototype="phase-10-local"',
        'data-step="phase-10a-workflow-map"',
        'data-step="phase-10b-backend-endpoints"',
        'data-step="phase-10c-connected-controls"',
        'data-step="phase-10d-qa-viewer"',
        'data-step="phase-10e-zip-handoff"',
        'id="inspectEvidence"',
        'id="exportPrompts"',
        'id="attachGeneratedImage"',
        'id="prepareRasterPreviews"',
        'id="renderPng"',
        'id="generateContactSheet"',
        'id="exportZip"',
        'id="inspectPack"',
        'name="generated_image_source"',
        'name="generated_image_platform"',
        'name="render_renderer"',
        'name="handoff_output"',
    ]
    for marker in required:
        assert marker in html
    forbidden = ["https://", "http://", "cdn.", "analytics", "api" + "_key", "secret"]
    lowered = html.lower()
    for token in forbidden:
        assert token not in lowered


def test_phase10c_ui_calls_relative_backend_endpoints_for_full_workflow() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        "fetch('/api/packs/inspect-evidence'",
        "fetch('/api/packs/export-image-prompts'",
        "fetch('/api/packs/attach-generated-image'",
        "fetch('/api/packs/prepare-raster-previews'",
        "fetch('/api/packs/render-png'",
        "fetch('/api/packs/contact-sheet'",
        "fetch('/api/packs/export-zip'",
        "fetch('/api/packs/inspect'",
        "runPackAction",
        "renderActionResult",
        "renderPackStatus",
        "documentFieldValue",
    ]
    for marker in required:
        assert marker in html


def test_phase10d_ui_has_qa_viewer_and_artifact_download_links() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'id="qaViewer"',
        'id="manifestViewer"',
        'id="inspectViewer"',
        'id="contactSheetFrame"',
        'data-artifact-link="contact_sheet"',
        'data-artifact-link="manifest"',
        'data-artifact-link="zip"',
        "artifactUrl('contact_sheet')",
        "artifactUrl('manifest')",
        "artifactUrl('zip')",
    ]
    for marker in required:
        assert marker in html


def test_phase10e_docs_and_readme_explain_local_dashboard_handoff() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    usage = (ROOT / "docs" / "USAGE.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    for text in (readme, usage, roadmap):
        assert "Phase 10" in text
        assert "social-pack-dashboard --host 127.0.0.1" in text
    assert "ZIP download" in usage
    assert "localhost-only" in readme
