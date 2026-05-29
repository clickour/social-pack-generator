# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- Added bridge regression coverage for ComfyUI effect-image workflows that request non-8px-aligned platform canvases.
- Added bridge regression coverage that proves native ComfyUI workflow seeds vary per invocation instead of reusing a fixed cache-prone seed.
- Added CLI coverage for the native ComfyUI local-default contract so the default checkpoint matches the actual local inventory.
- Added `social-pack bundle` as the one-shot direct-output command for local handoff generation.
- Added dashboard backend route `POST /api/packs/bundle` to mirror the CLI bundle flow.
- Added focused dashboard bundle endpoint tests in `tests/test_direct_output_bundle_dashboard.py`.

### Changed
- Normalized native ComfyUI effect-image generation to use provider-compatible 8px-aligned latent canvases internally, then crop the downloaded PNG back to the requested platform canvas before attachment.
- Updated the native ComfyUI default checkpoint to `v1-5-pruned-emaonly.safetensors` so the repo default matches the currently installed local inventory on hero4090Ai.
- Updated native ComfyUI workflow generation to inject a fresh sampler seed per invocation so rerunning the same handoff does not collapse into `execution_cached` with no output images in `/history/<prompt_id>`.
- Updated effect-image operator docs/spec notes to call out ComfyUI canvas normalization behavior, local checkpoint defaults, and rerun anti-cache behavior.
- Switched the dashboard primary action from **Generate pack** to **Bundle pack / 一鍵直出**.
- Updated dashboard UI copy and i18n keys from `action.generatePack` to `action.bundlePack` across zh-TW, ja, and en.
- Updated operator docs to describe the bundle-first workflow and the direct-output chain:
  `generate → render-png → gen-contact-sheet → export-zip → inspect`.
- Updated browser smoke documentation to recommend a dedicated port such as `8877` when the persistent dashboard service already occupies `8765`.

### Fixed
- Fixed `generate-effect-images --provider comfyui` failing exact-canvas attachment checks when ComfyUI returned near-match sizes such as `1080x1344` / `1080x1352` for a `1080x1350` handoff.
- Fixed native ComfyUI smoke on hosts where the old default checkpoint `sd_xl_base_1.0.safetensors` is not installed by default.
- Fixed native ComfyUI reruns of identical handoffs getting marked `execution_cached` with no attachable output image surfaced in `/history/<prompt_id>`.
- Fixed dashboard/browser smoke failures caused by hidden input handling by setting hidden values through JS instead of `page.fill()`.
- Fixed bundle dashboard route wiring so it no longer passes unsupported CLI flags.
- Fixed a dashboard API contract drift by removing the unused `render_html` field from the bundle request model and frontend payload.
- Improved Phase 11 smoke reliability by invoking draft/bundle page functions directly and waiting on bundle-compatible workflow state.
- Ensured the smoke-spawned dashboard process prepends the repo root to `PYTHONPATH` so the expected app code is loaded.

### Verification
- Regression tests: `246 passed`
- Focused ComfyUI regressions: `pytest -q tests/test_effect_image_bridge.py tests/test_cli.py::test_generate_effect_images_native_comfyui_provider_uses_env_contract tests/test_cli.py::test_comfyui_provider_config_defaults_to_local_sd15_checkpoint tests/test_cli.py::test_generate_effect_images_native_comfyui_provider_rejects_invalid_env_contract` → `9 passed`
- Live smoke: `python -m social_pack.cli generate outputs/comfyui-effect-smoke-001.campaign.json --output-root outputs --render-html --force && SOCIAL_PACK_COMFYUI_PROVIDER_MODE=comfyui python -m social_pack.cli generate-effect-images outputs/comfyui-effect-smoke-001 --provider comfyui --renderer pillow-placeholder --force` → `ok: true`, `handoff_ready: true`
- Real browser smoke: `python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877` → `ok: true`, `handoff_ready_visible: true`, `artifact_links_visible: true`

### Operator Notes
- Use `social-pack bundle <campaign.json> --output-root outputs --renderer pillow-placeholder --force` for the recommended one-shot local handoff flow.
- If the persistent dashboard service is already running on `127.0.0.1:8765`, run browser smoke on a separate port such as `8877` to avoid hitting the wrong process.
