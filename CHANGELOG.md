# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- Added `social-pack bundle` as the one-shot direct-output command for local handoff generation.
- Added dashboard backend route `POST /api/packs/bundle` to mirror the CLI bundle flow.
- Added focused dashboard bundle endpoint tests in `tests/test_direct_output_bundle_dashboard.py`.

### Changed
- Switched the dashboard primary action from **Generate pack** to **Bundle pack / 一鍵直出**.
- Updated dashboard UI copy and i18n keys from `action.generatePack` to `action.bundlePack` across zh-TW, ja, and en.
- Updated operator docs to describe the bundle-first workflow and the direct-output chain:
  `generate → render-png → gen-contact-sheet → export-zip → inspect`.
- Updated browser smoke documentation to recommend a dedicated port such as `8877` when the persistent dashboard service already occupies `8765`.

### Fixed
- Fixed dashboard/browser smoke failures caused by hidden input handling by setting hidden values through JS instead of `page.fill()`.
- Fixed bundle dashboard route wiring so it no longer passes unsupported CLI flags.
- Fixed a dashboard API contract drift by removing the unused `render_html` field from the bundle request model and frontend payload.
- Improved Phase 11 smoke reliability by invoking draft/bundle page functions directly and waiting on bundle-compatible workflow state.
- Ensured the smoke-spawned dashboard process prepends the repo root to `PYTHONPATH` so the expected app code is loaded.

### Verification
- Regression tests: `118 passed`
- Real browser smoke: `python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877` → `ok: true`, `handoff_ready_visible: true`, `artifact_links_visible: true`

### Operator Notes
- Use `social-pack bundle <campaign.json> --output-root outputs --renderer pillow-placeholder --force` for the recommended one-shot local handoff flow.
- If the persistent dashboard service is already running on `127.0.0.1:8765`, run browser smoke on a separate port such as `8877` to avoid hitting the wrong process.
