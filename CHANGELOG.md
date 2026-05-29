# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- Added bridge regression coverage for ComfyUI effect-image workflows that request non-8px-aligned platform canvases.
- Added `social-pack bundle` as the one-shot direct-output command for local handoff generation.
- Added dashboard backend route `POST /api/packs/bundle` to mirror the CLI bundle flow.
- Added focused dashboard bundle endpoint tests in `tests/test_direct_output_bundle_dashboard.py`.

### Changed
- Normalized native ComfyUI effect-image generation to use provider-compatible 8px-aligned latent canvases internally, then crop the downloaded PNG back to the requested platform canvas before attachment.
- Updated effect-image operator docs/spec notes to call out ComfyUI canvas normalization behavior and troubleshooting.
- Switched the dashboard primary action from **Generate pack** to **Bundle pack / 一鍵直出**.
- Updated dashboard UI copy and i18n keys from `action.generatePack` to `action.bundlePack` across zh-TW, ja, and en.
- Updated operator docs to describe the bundle-first workflow and the direct-output chain:
  `generate → render-png → gen-contact-sheet → export-zip → inspect`.
- Updated browser smoke documentation to recommend a dedicated port such as `8877` when the persistent dashboard service already occupies `8765`.

### Fixed
- Fixed `generate-effect-images --provider comfyui` failing exact-canvas attachment checks when ComfyUI returned near-match sizes such as `1080x1344` / `1080x1352` for a `1080x1350` handoff.
- Fixed dashboard/browser smoke failures caused by hidden input handling by setting hidden values through JS instead of `page.fill()`.
- Fixed bundle dashboard route wiring so it no longer passes unsupported CLI flags.
- Fixed a dashboard API contract drift by removing the unused `render_html` field from the bundle request model and frontend payload.
- Improved Phase 11 smoke reliability by invoking draft/bundle page functions directly and waiting on bundle-compatible workflow state.
- Ensured the smoke-spawned dashboard process prepends the repo root to `PYTHONPATH` so the expected app code is loaded.

### Verification
- Regression tests: `244 passed`
- Live smoke: `SOCIAL_PACK_COMFYUI_PROVIDER_MODE=comfyui ... python -m social_pack.cli generate-effect-images outputs/comfyui-effect-smoke-001 --provider comfyui --renderer pillow-placeholder --force` → `ok: true`, `handoff_ready: true`
- Real browser smoke: `python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877` → `ok: true`, `handoff_ready_visible: true`, `artifact_links_visible: true`

### Operator Notes
- Use `social-pack bundle <campaign.json> --output-root outputs --renderer pillow-placeholder --force` for the recommended one-shot local handoff flow.
- If the persistent dashboard service is already running on `127.0.0.1:8765`, run browser smoke on a separate port such as `8877` to avoid hitting the wrong process.
