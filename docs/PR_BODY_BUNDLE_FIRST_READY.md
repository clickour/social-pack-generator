## Summary
This milestone completes the bundle-first operator path for Social Pack Generator across the CLI, dashboard UI, API contract, acceptance evidence, and operator documentation.

The project now exposes a single direct-output path for normal pack creation while preserving lower-level stage commands for debugging and inspection.

## What changed
- Added `social-pack bundle` as the primary direct-output CLI command.
- Added `POST /api/packs/bundle` dashboard endpoint.
- Updated dashboard primary action to `Bundle pack / 一鍵直出 / パック直出`.
- Standardized the direct-output chain to `generate → render-png → gen-contact-sheet → export-zip → inspect`.
- Refreshed operator docs, acceptance evidence, milestone summary, PR copy, and Discord announcement artifacts.

## Key fixes
- Aligned the bundle API contract and removed `render_html` drift.
- Switched browser smoke hidden-input handling from `page.fill()` to `page.evaluate(...)`.
- Stabilized Phase 14 smoke by verifying payload fields (`reference_lock.exists`, `reference_lock.crop_count`) instead of workflow-state labels.
- Moved smoke guidance to dedicated ports to avoid collision with the persistent localhost dashboard service on `127.0.0.1:8765`.

## Validation
- `pytest -q` → `231 passed`
- Dashboard smoke Phase 11 → PASS
- Dashboard smoke Phase 14 → PASS
- Dashboard smoke Phase 16 → PASS
- Dashboard smoke Phase 27 → PASS
- Additional bundle-first reuse validations → Taipei / Tainan / Kyoto / Osaka PASS

## Cross-campaign reuse
The bundle-first direct-output flow was revalidated beyond the original smoke fixtures on four additional destination/topic samples:
- Taipei weekend route
- Tainan food and old-town weekend route
- Kyoto slow-travel weekend route
- Osaka food and city-energy weekend route

Each run produced a valid manifest, preview HTML, rendered PNG, contact sheet, and ZIP artifact while preserving the local-only non-actions.

## Operator notes
Recommended smoke ports:
- Phase 11 → `8877`
- Phase 14 → `8878`
- Phase 16 → `8879`
- Phase 27 → `8880`

## Constraints
This milestone remains local-only:
- no provider calls
- no auto-publishing to social platforms
- no credential storage changes
- no public hosting or DNS rollout

## Follow-ups
1. Keep acceptance evidence refreshed whenever smoke logic, hashes, or dashboard contracts change.
2. Preserve local verification as the pre-publish gate if external delivery is added later.
3. If broader template confidence is desired, continue growing the destination validation matrix.
