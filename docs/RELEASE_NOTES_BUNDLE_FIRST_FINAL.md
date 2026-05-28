# Release Notes — Bundle-first Dashboard Milestone (Final)

## Release status
Shipped to `main`

## Summary
This release completes the bundle-first operator path for Social Pack Generator across the CLI, dashboard UI, API contract, operator runbook, acceptance evidence, and milestone communication docs.

The result is a single local-first direct-output flow for pack creation:

`generate → render-png → gen-contact-sheet → export-zip → inspect`

## Added
- `social-pack bundle` as the primary direct-output CLI command.
- `POST /api/packs/bundle` dashboard API route.
- Bundle-first primary dashboard action: `Bundle pack / 一鍵直出 / パック直出`.
- Dedicated milestone communication artifacts for:
  - PR body
  - Discord announcements
  - milestone summary
  - release notes
- Cross-campaign reuse evidence on additional destination samples.

## Changed
- Dashboard wording now reflects bundle-first semantics instead of older generate-first phrasing.
- Operator guidance now recommends dedicated smoke ports instead of reusing the persistent dashboard service port.
- Milestone documentation now reflects current full-regression status and additional reuse validations.

## Fixed
- Hidden-input browser smoke failures caused by `page.fill()` on non-visible controls; smoke scripts now use `page.evaluate(...)` assignment where appropriate.
- Phase 14 smoke instability caused by relying on workflow-state label transitions; verification now checks payload fields such as `reference_lock.exists` and `reference_lock.crop_count`.
- Smoke/environment collisions caused by reusing `127.0.0.1:8765` while the persistent dashboard service is already running.
- Runbook/test wording drift left behind after bundle-first terminology updates.

## Validation
### Full regression
- `pytest -q` → `231 passed`

### Dashboard smoke
- Phase 11 — PASS
- Phase 14 — PASS
- Phase 16 — PASS
- Phase 27 — PASS

### Cross-campaign reuse
Additional local bundle-first runs passed on:
- Taipei weekend route
- Tainan food and old-town weekend route
- Kyoto slow-travel weekend route
- Osaka food and city-energy weekend route

Each extra run produced:
- valid manifest
- preview HTML
- rendered PNG
- contact sheet
- ZIP artifact

without introducing provider calls, publishing side effects, credential artifacts, or production service changes.

## Operator guidance
### Primary local service
- `127.0.0.1:8765`

### Recommended smoke ports
- Phase 11 → `8877`
- Phase 14 → `8878`
- Phase 16 → `8879`
- Phase 27 → `8880`

## Local-only boundary
This release remains intentionally local-only:
- no provider calls
- no social platform publishing
- no credential storage changes
- no public hosting
- no production DNS changes
- no external service rollout beyond the existing localhost dashboard service

## Recommended next steps
1. Keep acceptance evidence current whenever smoke scripts, hashes, or dashboard contracts change.
2. If external delivery is added later, keep bundle-first local verification as the pre-publish gate.
3. If broader template confidence is desired, continue building a reusable destination validation matrix.
