# Roadmap

## Step 1 — Open Campaign Schema v0.1

Status: completed.

Deliverables:

- Rename from brand-specific framing to generic Social Pack Generator.
- Define campaign schema for many industries.
- Define prompt taxonomy with 5+ content categories and 5+ visual styles.
- Define highest-quality media standards for image/video generation.
- Define platform adapter contract in a reasonable, future-proof scope.
- Add reserved v0.2 adapter metadata for Instagram, X, LinkedIn, and TikTok as contract-only stubs with no endpoints, credentials, outbound calls, or publish implementation.
- Add `contracts/platform-adapters.schema.json` and `social-pack validate-adapters` to enforce schema and semantic adapter safety gates.
- Add reserved adapter `media_requirements` metadata for every supported campaign adapter, including platform-native canvas, accepted formats, crop strategy, max asset size, and local QA gates such as safe-area preservation and no blur-padding final output.

## Step 2 — Template Extraction

Status: completed for the first starter family.

- Extract reusable platform templates from prior proof-of-concept work.
- Keep templates brand-neutral and configurable via campaign data.
- Establish layout token system: canvas, safe area, typography, palette, CTA zones.
- Add `templates/template-registry.json` and `templates/template-registry.schema.json`.
- Add first reusable HTML/CSS family: X thread card, Instagram carousel card, Instagram story frame.

## Step 3 — Local CLI Skeleton

Status: completed for installable local pack scaffolding.

- Implement `social-pack generate`.
- Validate campaign brief against schema.
- Generate deterministic output directory structure.
- Write manifest and SHA256 files.
- Add `validate`, `validate-adapters`, `list-templates`, and `generate` commands.
- Add `presets/campaign-presets.json` and schema validation for data-backed starter presets; current starter coverage includes b2b_saas, custom, education_courses, events_community, food_beverage, health_wellness, local_services, real_estate, retail_ecommerce, and travel_tourism.
- Add `presets/platform-aliases.json` and schema validation so `new-campaign --platforms` resolves aliases from data rather than Python constants.
- Add preset `recommended_platforms` metadata so omitted `--platforms` resolves per preset; users can still override with explicit platform aliases.
- Add second-wave local template/canvas support for `linkedin_document_carousel`, `facebook_post`, and `pinterest_pin` with HTML preview and placeholder PNG rendering.
- Make HTML preview and PNG render metadata registry-driven from `templates/template-registry.json` instead of hard-coded Python adapter/canvas tables.
- Add `list-platforms` to inspect aliases, template ids, canvas sizes, and local render support.
- Add `validate-registries` and static cross-registry hardening for template adapter uniqueness, template↔alias coverage, and preset `recommended_platforms` resolution.
- Add `.github/workflows/ci.yml` for local-only quality gates on push and pull request.
- Add `docs/REGISTRIES.md` registry authoring guide with extension rules and checklist.
- Record remote CI follow-through evidence and the exact required check-run name `Local quality gates` in `.github/BRANCH_PROTECTION.md`.
- Add `.github/branch-protection-main.json` policy-as-file because GitHub branch protection API returned the private-repo plan blocker.
- Add `scripts/apply_branch_protection.py` as a dry-run-first helper for later branch protection apply retries, and add `docs/CI.md` plus a README CI badge for troubleshooting the final local quality gate.
- Add the first client-data Taichung weekend travel review campaign example and upgrade the shared editorial template toward a hand-painted travel review pack for IG carousel, X thread, and Facebook post review.
- Add `list-presets` and `new-campaign` to create schema-valid starter campaign JSON without overwriting unless `--force` is supplied; includes starter presets and platform alias selection.
- Add `pyproject.toml` packaging and `social-pack` console script.
- Verify installed `social-pack` can run the full local MVP pipeline through ZIP export.
- Add `social-pack inspect` to report handoff readiness from manifest, previews, PNGs, contact sheet, ZIP hash, non-actions, and local-only safety checks.
- Generate `QA/prompt-evidence.json` during local pack generation so every selected platform has image prompt, negative prompt, alt text, must-show/must-avoid, and source metadata before any paid generation.
- Add `prompts/prompt-presets.json` and `social-pack list-prompts` so prompt evidence uses data-backed, brand-neutral industry presets instead of hidden code defaults.
- Add `social-pack inspect-evidence` to validate `QA/prompt-evidence.json` traceability, placeholder replacement, prompt preset resolution, must-show/must-avoid lists, and local-only non-actions before downstream image/render agents consume it.
- Add `social-pack export-image-prompt` to convert a verified prompt evidence packet into either a DCimage Bot `!imagine` line or a structured JSON image API handoff without calling paid providers.
- Add `social-pack export-image-prompts` to batch-export verified prompt evidence packets as a multi-platform JSON handoff bundle or a DCimage command folder, with optional platform filtering and no provider calls.
- Add `social-pack attach-generated-image` to import reviewed DCimage/image-agent returned PNGs back into `assets/generated/<platform>.png`, verify template-registry canvas dimensions before copying, update manifest/SHA256, include generated asset cards in contact-sheet QA, and validate file presence/dimensions/SHA256/non-actions in `inspect` with no provider or publishing side effects.
- Add `social-pack attach-master-image` to copy an approved master/reference image into a pack, write `QA/reference-lock.json`, update prompt evidence with reference-lock metadata, and generate same-source product/SKU crop-plan policy without calling providers.
- Make `social-pack export-image-prompt(s)` reference-lock aware so JSON payloads include the approved master image and per-platform crop plan, while DCimage text handoff includes a reference note and still performs no provider calls.
- Add `social-pack render-reference-crops` to execute the recorded reference crop plan locally with Pillow, producing dimension-checked `assets/reference-crops/*.png` previews from the approved master image with `no_blur_padding: true` and no provider calls.
- Formalize `QA/reference-lock.schema.json` and validate reference locks before local crop rendering so corrupted same-source policies fail before artifact mutation.
- Extend `social-pack inspect` to validate reference-lock schema plus manifest-recorded reference crop dimensions and SHA256 hashes, blocking handoff readiness on tampered or missing crops.
- Extend `social-pack gen-contact-sheet` to include manifest-recorded reference crop thumbnails and hash/dimension QA so manual review sees same-source crop previews alongside normal renders.
- Guard publishing-like delivery modes behind `--allow-publish` acknowledgement.

## Step 4 — Render Pipeline

Status: partially completed for deterministic HTML previews, dimensioned PNG placeholder renders, and opt-in browser-accurate Playwright screenshots.

- HTML/CSS source of truth.
- Local `--render-html` preview generation.
- Local `render-png --renderer pillow-placeholder` output for dimension/hash pipeline validation.
- Optional `render-png --renderer playwright` screenshots from generated HTML previews.
- Real-environment Playwright smoke verified with optional `[render]` install and Chromium.
- FFmpeg for short videos.
- Optional generator adapters for image/video models.

## Step 5 — QA and Delivery

Status: partially completed for local QA and handoff artifacts; contact sheet, PNG dimension QA, local ZIP export, and handoff readiness inspection are implemented.

- QA checklist artifact.
- Manifest and SHA256 artifact.
- Dimension checks for rendered PNGs.
- HTML contact sheet with safe-area overlay and SHA256 snippets.
- Local handoff ZIP archive with final SHA256 recorded in manifest.
- Handoff readiness inspection for manifest, previews, PNGs, contact sheet, ZIP hash, non-actions, and absence of publish/credential side-effect artifacts.
- Video codec and duration checks.
- Vision QA notes.
- Discord/Telegram file delivery.
- Remote archive copy.

## Step 6 — Web Dashboard

Status: completed through Phase 5F end-state freeze: contract-first local UI plan, static prototype, localhost-only FastAPI backend shell, Phase 5B interactive static dashboard polish, Phase 5C live local operation wiring, Phase 5D browser smoke evidence, Phase 5E operator runbook, and Phase 5F acceptance evidence.

- Add `docs/WEB_DASHBOARD.md` to define the Phase 4/5 dashboard workflow, safety boundaries, and implementation gates.
- Add `web/dashboard-prototype.html` as a local-only static review artifact mapping the existing CLI workflow into dashboard panels.
- Upgrade the prototype with Phase 5B workspace navigation, backend endpoint cards, status timeline, copyable commands, mock pack cards, QA cards, and relative localhost health/registry checks.
- Wire the prototype's form controls to the localhost backend for draft campaign, generate pack, refresh status, and registry-driven preset/platform controls; the FastAPI shell serves the prototype at `GET /`.
- Add `social_pack_dashboard` with `social-pack-dashboard --host 127.0.0.1 --port 8765` for local health, registry inspection, campaign draft generation, pack generation, and pack status reads.
- Add `scripts/dashboard_browser_smoke.py` for Phase 5D browser smoke and screenshot/hash evidence.
- Add `docs/DASHBOARD_OPERATOR_RUNBOOK.md` and `docs/DASHBOARD_ACCEPTANCE_EVIDENCE.md` for Phase 5E/Phase 5F local operator handoff and end-state evidence.
- Cover campaign brief form, registry-backed platform selection, prompt evidence preview, reference-lock workflow, QA contact sheet viewer, and export handoff controls.
- Preserve local-only non-actions: no provider calls, no social platform publishing, no credential storage, no production service changes, and no public hosting or DNS changes.
- Keep the CLI and JSON registries as the source of truth before any public server/dashboard implementation.

## Step 7 — Phase 6A → 6B → 6C Real Campaign Acceptance

Status: completed for the first real local review pack after the Phase 5F dashboard freeze.

- Phase 6A: run a real Tainan slow-travel campaign pack through campaign creation, validation, local generation, PNG rendering, contact sheet QA, and prompt-evidence inspection.
- Phase 6B: export image prompt handoff JSON files and import one manual image-agent return trial with `attach-generated-image`, preserving no-provider-call boundaries.
- Phase 6C: export a ZIP review package, inspect handoff readiness, prepare Discord `MEDIA:/absolute/path` attachments, and copy/verify a Mac Pro M5 4TSSD backup.
- Canonical operator script: `scripts/phase6_real_campaign_trial.py`.
- Runbook/evidence: `docs/PHASE6_REAL_CAMPAIGN_RUNBOOK.md` and `docs/PHASE6_ACCEPTANCE_EVIDENCE.md`.

## Step 8 — Phase 7A → 7B → 7C → 7D Premium Visual Review Pack

Status: completed for platform-native premium visual assets after Phase 6 pipeline acceptance.

- Phase 7A: write platform-native visual prompt handoff files and visual QA criteria for Instagram carousel, Instagram story, and X thread.
- Phase 7B: import real/generated platform-native PNG assets with `attach-generated-image`, validating exact canvas dimensions and no publishing side effects.
- Phase 7C: regenerate contact sheet, export ZIP, prepare Discord `MEDIA:/absolute/path` review artifacts, and archive to Mac Pro M5 4TSSD.
- Phase 7D: run final gates, record evidence, commit, push, and update reusable workflow memory.
- Canonical operator script: `scripts/phase7_premium_visual_pack.py`.
- Runbook/evidence: `docs/PHASE7_PREMIUM_VISUAL_RUNBOOK.md` and `docs/PHASE7_ACCEPTANCE_EVIDENCE.md`.

## Step 9 — Phase 8A → 8B → 8C → 8D Raster-backed Template Review

Status: completed for recomposing generated rasters into deterministic HTML/CSS template renders.

- Phase 8A: add raster-backed template review harness, runbook, and acceptance evidence docs.
- Phase 8B: rewrite preview payloads to use `assets/generated/<platform>.png`, run `render-png --renderer playwright`, and validate rendered platform PNGs.
- Phase 8C: regenerate contact sheet, export ZIP, prepare Discord `MEDIA:/absolute/path` artifacts, and archive to Mac Pro M5 4TSSD.
- Phase 8D: run final gates, record evidence, commit, push, and update reusable workflow memory.
- Canonical operator script: `scripts/phase8_raster_template_review.py`.
- Runbook/evidence: `docs/PHASE8_RASTER_TEMPLATE_RUNBOOK.md` and `docs/PHASE8_ACCEPTANCE_EVIDENCE.md`.

## Step 10 — Phase 9 Productized Raster Preview CLI

Status: completed for generic raster-preview preparation.

- Promote the Phase 8 campaign-specific preview rewrite pattern into `social-pack prepare-raster-previews`.
- Command rewrites preview sample-data to use attached `assets/generated/<platform>.png` rasters, optionally shortens headline/body/tag copy, records `raster_preview_preparation` in the manifest, and preserves no-generation/no-publish boundaries.
- TDD coverage creates a temporary pack, attaches generated assets, runs `prepare-raster-previews`, verifies preview payloads and manifest state, and checks README/USAGE documentation.
- Recommended next command remains `social-pack render-png <pack> --renderer playwright` for browser-backed final PNGs.

## Step 11 — Phase 10A → 10B → 10C → 10D → 10E Connected Local Dashboard

Status: completed for the localhost-only dashboard workflow expansion.

- Phase 10A: document a full dashboard workflow map from campaign brief through ZIP handoff, preserving `social-pack-dashboard --host 127.0.0.1` and CLI source-of-truth boundaries.
- Phase 10B: add FastAPI wrappers for `inspect-evidence`, `export-image-prompts`, `attach-generated-image`, `prepare-raster-previews`, `render-png`, `gen-contact-sheet`, `export-zip`, `inspect`, and local artifact serving.
- Phase 10C: add connected frontend controls for evidence, handoff, generated-image import, raster prep, render, contact-sheet, ZIP, and inspect actions.
- Phase 10D: add QA viewer links for contact sheet, manifest, ZIP download, and final inspect output.
- Phase 10E: keep ZIP download and handoff manual/local-only; no provider calls, no social platform publishing, no credential storage, no production service changes, and no public hosting.

## Step 12 — Phase 11 → Phase 12 Dashboard Full Handoff Smoke and Evidence Freeze

Status: completed for the full dashboard handoff browser-smoke gate.

- Phase 11: extend `scripts/dashboard_browser_smoke.py` with `--phase 11`, driving the browser through Draft campaign, Generate pack, Inspect evidence, Export prompts, Attach generated image, Prepare raster previews, Render PNG, Generate contact sheet, Export ZIP, and Inspect pack.
- Phase 11 evidence records `phase11-dashboard-full-smoke.json`, `phase11-dashboard-full-smoke.png`, `zip_sha256`, `contact_sheet_sha256`, `manifest_sha256`, `generated_image_sha256`, `handoff_ready_visible`, and local artifact link visibility.
- Phase 12: update dashboard runbook and acceptance evidence docs so operators can run the full dashboard handoff smoke with `python3 scripts/dashboard_browser_smoke.py --phase 11`.
- The full dashboard handoff remains localhost-only: no provider calls, no social platform publishing, no credential storage, no production service changes, and no public hosting.

## Step 13 — Phase 13 Reference-lock Dashboard Workflow

Status: completed for localhost dashboard reference-lock controls.

- Add dashboard endpoint wrappers for `attach-master-image` and `render-reference-crops` so product/SKU same-source workflows can be operated from the browser.
- Extend pack status with `reference-lock` state reporting, including `reference_locked` and `reference_crops_ready` before raster/template/ZIP handoff.
- Add frontend controls for approved master image path and identity lock while preserving relative localhost calls only.
- Phase 13 remains local handoff metadata/crop preview only: no provider calls, no social platform publishing, no credential storage, no production service changes, and no public hosting.

## Step 14 — Phase 14 Reference-lock Dashboard Smoke and Evidence Freeze

Status: completed for the reference-lock browser-smoke gate.

- Extend `scripts/dashboard_browser_smoke.py` with `--phase 14` so the browser drives Draft campaign, Generate pack, Attach master image, Render reference crops, Render PNG, Generate contact sheet, Export ZIP, and Inspect pack.
- Phase 14 evidence records `phase14-reference-lock-dashboard-smoke.json`, `phase14-reference-lock-dashboard-smoke.png`, `reference_lock_sha256`, `reference_crop_count`, `reference_crops_ready_visible`, and final ZIP/hash readiness.
- Operators can run `python3 scripts/dashboard_browser_smoke.py --phase 14` to verify product/SKU reference-lock controls without provider calls or publishing.

## Later — Optional Publishing Adapters

- Instagram Graph API.
- X API.
- LinkedIn API.
- YouTube/TikTok upload workflows.
- Facebook Pages.

Publishing remains disabled by default and must be explicitly configured per account/platform.

## Step 15A — Batch campaign operations

Phase 15A adds a local-only `batch-generate` gate for operators who need to scaffold several campaign packs from an explicit batch JSON file. It writes each pack under the selected `--output-root`, annotates each generated manifest with `batch.batch_id`, and writes `_batches/<batch-id>/batch-summary.json` with per-item status.

Dashboard support exposes `POST /api/batches/generate` and `GET /api/batches/{batch_id}/status` while preserving `local_batch_generate_only`, No provider calls, No social platform publishing, no credential storage, and no public hosting.

## Step 15B — Batch full handoff readiness

Phase 15B adds `batch-run`, a local-only full handoff pipeline for every campaign listed in a batch JSON file. It generates packs, renders PNGs, creates contact sheets, exports ZIPs, runs final inspect, and writes `batch-handoff-summary.json` plus `batch-summary.json` for dashboard status. Execution policy is `local_batch_handoff_only`; No provider calls and No social platform publishing remain mandatory.

## Step 16 — Batch-run browser smoke evidence

Phase 16 freezes the batch full handoff dashboard workflow with `dashboard_browser_smoke.py --phase 16`. It drives the localhost UI through `batch-run`, confirms `local_batch_handoff_only`, captures screenshot/hash evidence, records `batch_summary_sha256`, and verifies ZIP handoff artifacts without provider calls or platform publishing.

## Step 17A — Publishing adapter skeleton

Phase 17A adds `publish-dry-run`, a test-mode-only planner for reserved publishing adapters. It reads local pack manifests and `contracts/platform-adapters.json`, returns blocked plans for future Instagram/X/LinkedIn/TikTok publishing, and preserves `test_mode_only`, `publish_ready: false`, `no outbound platform API calls`, `no platform credential storage`, and no social platform publishing.
## Step 17B — Product/SKU consistency validation

Phase 17B adds `validate-sku-consistency` for product identity QA across generated packs. `single-sku` blocks when multiple packs use different approved master SHA256 values; `multi-sku` groups by identity key/SKU and verifies each group stays stable. Passing output marks `product_identity_ready: true` and preserves local-only non-actions.
## Step 17C — Batch scale/performance smoke

Phase 17C adds `scripts/batch_scale_smoke.py --count 10 --min-count 10` to generate and run 10+ deterministic campaigns through `batch-run`, recording `elapsed_seconds`, `campaigns_per_second`, handoff-ready counts, ZIP hashes, and local-only non-actions.

## Step 17D — Operator handoff finalization

Phase 17D consolidates local operator usage into `docs/OPERATOR_HANDOFF.md`, linking the localhost dashboard, single campaign handoff, reference-lock product/SKU workflow, batch handoff, `publish-dry-run`, `validate-sku-consistency`, batch scale smoke, troubleshooting, and non-actions.

## Step 17E — Production deployment prep

Phase 17E adds `docs/PRODUCTION_DEPLOYMENT_PREP.md` as a no-deploy readiness checklist for localhost binding, health check expectations, Mac Pro M5 / 4TSSD archive strategy, rollback planning, and preflight gates. It does not perform public hosting, DNS changes, provider calls, social platform publishing, or credential storage.
## Step 17F — Release evidence bundle

Phase 17F adds `scripts/release_evidence_bundle.py` to package operator docs, production prep notes, smoke evidence, git head, gate commands, and `archive_sha256` into a local release evidence archive for handoff.

## Step 27 — Cleanup apply dashboard smoke evidence

Phase 27 freezes the dashboard cleanup apply gate with a real browser smoke over the localhost-only maintenance UI.

- Add `python3 scripts/dashboard_browser_smoke.py --phase 27`.
- Create deterministic old outputs so `/api/maintenance/outputs` returns cleanup candidates.
- Drive report-only refresh, explicit apply, and evidence capture from the browser.
- Record `phase27-cleanup-dashboard-smoke.json`, screenshot PNG, `cleanup_evidence_sha256`, `cleanup_candidates_visible`, `deleted_items_visible`, `archive_deleted`, and `pack_preserved`.
- Preserve local-only boundaries: No provider calls, No social platform publishing, No credential storage, No public hosting, and no production service changes.

## Step 28 — Operator acceptance and service-level smoke

Phase 28 closes the internal operator loop with one acceptance bundle over the localhost dashboard stack.

- Add `python3 scripts/phase28_operator_acceptance.py --json`.
- Summarize dashboard service status.
- Summarize localhost smoke.
- Verify watchdog quiet-ok behavior.
- Summarize outputs maintenance digest.
- Report `acceptance_ready` when the internal operator stack is healthy.

## Step 29 — Full dashboard i18n coverage repair

Phase 29 closes the gap found during manual inspection where only the language controls, hero, guardrail, and prompt preview were translated while dashboard framework copy remained English.

- Add a regression test requiring `data-i18n` coverage for navigation, status timeline, panel headings, form labels, action buttons, result placeholders, handoff/maintenance copy, and footer text.
- Extend `web/dashboard-prototype.html` translations for `zh-TW`, `en`, and `ja` across the full operator shell.
- Keep prompt-language preview separate from interface language and preserve local-only non-actions.
- Live browser check confirms switching to Japanese and English updates nav/status/brief/buttons/footer/prompt preview.
