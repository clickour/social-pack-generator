# PR: Bundle-first Dashboard Milestone

## Summary
This PR completes the bundle-first operator path for Social Pack Generator across the CLI, dashboard UI, API contract, acceptance evidence, and operator documentation.

The project now exposes a single direct-output path for normal pack creation while preserving lower-level stage commands for debugging and inspection.

## What changed

### CLI / API / UI
- Added `social-pack bundle` as the primary direct-output CLI command.
- Added `POST /api/packs/bundle` dashboard endpoint.
- Updated dashboard primary action to `Bundle pack / 一鍵直出 / パック直出`.
- Standardized the direct-output chain to:
  - `generate`
  - `render-png`
  - `gen-contact-sheet`
  - `export-zip`
  - `inspect`

### Documentation
Updated:
- `README.md`
- `docs/USAGE.md`
- `docs/DASHBOARD_OPERATOR_RUNBOOK.md`
- `docs/DASHBOARD_ACCEPTANCE_EVIDENCE.md`
- `docs/BUNDLE_FIRST_MILESTONE_SUMMARY.md`
- `CHANGELOG.md`

### Acceptance evidence
Refreshed and documented passing dashboard smoke evidence for:
- Phase 11 — bundle-first handoff
- Phase 14 — reference lock
- Phase 16 — batch handoff
- Phase 27 — cleanup apply

## Key fixes / decisions

### API contract alignment
The bundle path now has an explicit route contract:
- endpoint: `POST /api/packs/bundle`
- parameters: `campaign_path`, `output_root`, `renderer`, `force`
- no `render_html` drift

### Dedicated smoke ports
To avoid collisions with the persistent local dashboard service on `127.0.0.1:8765`, smoke validation uses:
- Phase 11 → `8877`
- Phase 14 → `8878`
- Phase 16 → `8879`
- Phase 27 → `8880`

### Reliable smoke verification
- Hidden inputs are set with `page.evaluate(...)` instead of `page.fill()`.
- Phase 14 verifies payload fields (`reference_lock.exists`, `reference_lock.crop_count`) instead of depending on workflow-state label transitions.

## Validation

### Regression
- CLI tests: `91/91` passing
- Dashboard / bundle tests: `118/118` passing

### Browser smoke
- Phase 11: PASS
- Phase 14: PASS
- Phase 16: PASS
- Phase 27: PASS

## Constraints / boundaries
This milestone remains intentionally local-only:
- no provider calls
- no auto-publishing to social platforms
- no credential storage changes
- no public hosting or DNS rollout

## Operator notes
Recommended smoke commands:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877
python3 scripts/dashboard_browser_smoke.py --phase 14 --port 8878
python3 scripts/dashboard_browser_smoke.py --phase 16 --port 8879
python3 scripts/dashboard_browser_smoke.py --phase 27 --port 8880
```

## Follow-ups
1. Validate a second campaign/topic to prove template reuse under the bundle-first flow.
2. Keep acceptance evidence refreshed whenever smoke logic or dashboard contracts change.
3. Preserve local verification as the pre-publish gate if external delivery is added later.
