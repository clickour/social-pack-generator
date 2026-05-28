# Bundle-first Dashboard Milestone Summary

## Status
Accepted / shipped to `main`

## Date
2026-05-28

## Scope
This milestone completes the bundle-first operator path for the Social Pack Generator dashboard and CLI. The project now exposes a single direct-output flow for pack creation that is aligned across CLI, dashboard UI, API contracts, operator documentation, and smoke validation evidence.

## What shipped

### Product / operator-facing changes
- Added `social-pack bundle` as the primary direct-output CLI command.
- Added dashboard API endpoint `POST /api/packs/bundle`.
- Updated dashboard primary action to **Bundle pack / 一鍵直出 / パック直出**.
- Standardized the direct-output chain as:
  - `generate`
  - `render-png`
  - `gen-contact-sheet`
  - `export-zip`
  - `inspect`
- Preserved low-level stage commands for debugging while exposing bundle-first operation for normal use.

### Documentation updates
- `README.md`
- `docs/USAGE.md`
- `docs/DASHBOARD_OPERATOR_RUNBOOK.md`
- `docs/DASHBOARD_ACCEPTANCE_EVIDENCE.md`
- `CHANGELOG.md`

### Acceptance evidence updates
Documented fresh passing evidence for:
- Phase 11: bundle-first handoff smoke
- Phase 14: reference-lock smoke
- Phase 16: batch handoff smoke
- Phase 27: cleanup apply smoke
- Cross-campaign reuse: Taipei / Tainan / Kyoto / Osaka additional bundle-first validations

## Key implementation decisions

### 1. Bundle as a wrapper, not a replacement
The `bundle` command wraps the existing stage pipeline instead of replacing it with a new opaque code path. This keeps debugging visibility intact and avoids duplicating logic.

### 2. Explicit bundle endpoint naming
The dashboard route uses `POST /api/packs/bundle` rather than overloading older generate semantics. This makes operator intent and API behavior match.

### 3. Dedicated smoke ports
The persistent dashboard service remains on `127.0.0.1:8765`. Smoke validation now uses dedicated ports to avoid false failures caused by port collisions:
- Phase 11 → `8877`
- Phase 14 → `8878`
- Phase 16 → `8879`
- Phase 27 → `8880`

### 4. Payload-driven verification where UI labels are unstable
Phase 14 smoke now validates status payload fields:
- `reference_lock.exists`
- `reference_lock.crop_count`

This is more reliable than relying on `workflow_state` text labels, which do not always advance under the bundle flow.

### 5. Hidden input handling in browser smoke
For hidden form controls, smoke scripts now use JavaScript assignment via `page.evaluate(...)` instead of Playwright `page.fill()`. This prevents timeouts on invisible inputs.

## Validation summary

### Automated regression
- Full regression: `231/231` passing

### Browser smoke status
- Phase 11: **PASS**
- Phase 14: **PASS**
- Phase 16: **PASS**
- Phase 27: **PASS**

### Verified outcomes
- Bundle flow reaches handoff-ready state.
- Reference lock existence and crop generation are visible in status payloads.
- Batch handoff completes and produces ZIP artifacts.
- Cleanup apply correctly exposes deletion results while preserving pack outputs.

### Cross-campaign reuse checks
- Taipei weekend route validation: **PASS**
- Tainan weekend route validation: **PASS**
- Kyoto weekend route validation: **PASS**
- Osaka weekend route validation: **PASS**

The same bundle-first chain was re-run on additional destination/topic inputs beyond the original smoke fixtures. All four extra runs produced a valid manifest, preview HTML, rendered PNG, contact sheet, and ZIP artifact while preserving the local-only non-actions.

## Current operating boundary
This milestone remains intentionally local-only:
- no provider calls
- no social platform publishing
- no credential storage changes
- no public hosting
- no production DNS changes
- no external service rollout beyond the existing localhost dashboard service

## Operator guidance

### Primary local service
- Persistent dashboard service: `127.0.0.1:8765`

### Recommended smoke commands
```bash
python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877
python3 scripts/dashboard_browser_smoke.py --phase 14 --port 8878
python3 scripts/dashboard_browser_smoke.py --phase 16 --port 8879
python3 scripts/dashboard_browser_smoke.py --phase 27 --port 8880
```

## Git status for the milestone
- Latest remote commit at completion time: `c2b6b45`
- Branch: `main`

## Discord-ready summary
> Social Pack Generator 的 bundle-first dashboard 里程碑已完成。CLI `social-pack bundle`、Dashboard `Bundle pack / 一鍵直出`、API `POST /api/packs/bundle` 已對齊；文件與驗證鏈也已同步更新。Phase 11 / 14 / 16 / 27 dashboard smoke 全數 PASS，並已改用 dedicated ports（8877–8880）避免與常駐 `8765` service 衝突。整體流程維持 local-only：無 provider calls、無自動發布、無 public hosting。

> 補充驗證：bundle-first 流程已在 Taipei / Tainan / Kyoto / Osaka 額外 campaign 上再次跑通，確認不是只對 smoke fixtures 成立，而是可在多個 destination/topic 上重用。

## PR-ready summary
### Summary
This milestone completes the bundle-first operator path across CLI, dashboard UI, API, documentation, and acceptance evidence.

### Includes
- `social-pack bundle` as the primary direct-output CLI entrypoint
- `POST /api/packs/bundle` dashboard route
- bundle-first UI wording and i18n updates
- refreshed acceptance evidence for phases 11, 14, 16, and 27
- cross-campaign reuse validation on Taipei, Tainan, Kyoto, and Osaka sample campaigns
- dedicated smoke-port guidance to avoid localhost service collisions
- smoke-script reliability fixes for hidden inputs and payload-driven verification

### Validation
- `231/231` tests passing
- dashboard smoke phases 11 / 14 / 16 / 27 all PASS
- additional bundle-first reuse validations on Taipei, Tainan, Kyoto, and Osaka PASS

### Constraints
Local-only milestone. No provider calls, auto-publishing, or public deployment.

## Release-notes summary
### Added
- Bundle-first direct-output path via CLI and dashboard
- `/api/packs/bundle` endpoint
- operator guidance for dedicated smoke ports

### Changed
- Dashboard primary action wording now reflects bundle-first flow
- Documentation now describes the direct-output chain explicitly

### Fixed
- Hidden-input smoke failures caused by `page.fill()` on non-visible controls
- Phase 14 smoke instability caused by relying on workflow-state labels
- Smoke port collisions with the persistent dashboard service on `8765`

## Recommended next steps
1. Add a sixth destination/topic validation sample for broader reuse confidence.
2. Keep acceptance evidence current whenever smoke scripts or dashboard contracts change.
3. If external delivery is added later, preserve bundle-first local verification as the pre-publish gate.
