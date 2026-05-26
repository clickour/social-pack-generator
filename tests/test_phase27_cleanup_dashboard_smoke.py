from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ROOT / "scripts" / "dashboard_browser_smoke.py"
RUNBOOK = ROOT / "docs" / "DASHBOARD_OPERATOR_RUNBOOK.md"
ACCEPTANCE = ROOT / "docs" / "DASHBOARD_ACCEPTANCE_EVIDENCE.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"


def test_phase27_dashboard_smoke_script_contains_cleanup_apply_flow_markers() -> None:
    text = SMOKE.read_text(encoding="utf-8")
    required = [
        'def phase_27_cleanup_dashboard_smoke(',
        'dashboard-phase27-cleanup-001',
        'phase27-cleanup-dashboard-smoke.png',
        'phase27-cleanup-dashboard-smoke.json',
        'refreshOutputsMaintenance',
        'applyOutputsCleanup',
        '/api/maintenance/outputs',
        '/api/maintenance/outputs/apply',
        'cleanup_candidates_visible',
        'deleted_items_visible',
        'cleanup_evidence_sha256',
        'archive_deleted',
        'pack_preserved',
    ]
    for marker in required:
        assert marker in text


def test_phase27_runbook_documents_cleanup_dashboard_smoke() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    required = [
        '## Phase 27 — Cleanup apply dashboard browser smoke',
        'python3 scripts/dashboard_browser_smoke.py --phase 27',
        'Refresh outputs maintenance',
        'Apply outputs cleanup',
        'cleanup evidence',
        'archive_deleted',
        'pack_preserved',
    ]
    for marker in required:
        assert marker in text


def test_phase27_acceptance_evidence_documents_expected_artifacts() -> None:
    text = ACCEPTANCE.read_text(encoding="utf-8")
    required = [
        '## Phase 27 cleanup apply dashboard smoke',
        'phase27-cleanup-dashboard-smoke.json',
        'phase27-cleanup-dashboard-smoke.png',
        'cleanup_evidence_sha256',
        'archive_deleted',
        'pack_preserved',
        'deleted_items_visible',
    ]
    for marker in required:
        assert marker in text


def test_phase27_roadmap_records_cleanup_dashboard_smoke_phase() -> None:
    text = ROADMAP.read_text(encoding="utf-8")
    required = [
        '## Step 27 — Cleanup apply dashboard smoke evidence',
        'Phase 27 freezes the dashboard cleanup apply gate',
        'phase27-cleanup-dashboard-smoke.json',
        'cleanup_evidence_sha256',
        'No provider calls',
        'No social platform publishing',
    ]
    for marker in required:
        assert marker in text
