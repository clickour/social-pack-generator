# Dashboard Operator Runbook — Phase 5E

This runbook is the local operator handoff for the Social Pack Generator dashboard after Phase 5A through Phase 5D.

## Scope

The dashboard is a localhost-only operator shell. It wraps the existing CLI and registries; it is not a hosted SaaS app and does not publish to social platforms.

## Start the dashboard

```bash
python3 -m pip install -e '.[dashboard,render]'
social-pack-dashboard --host 127.0.0.1 --port 8765
```

Open:

```text
http://127.0.0.1:8765/
```

## Core workflow

1. Fill the campaign form.
2. Click **Draft campaign**.
3. Confirm `draftResult` shows a local campaign path.
4. Click **Bundle pack / 一鍵直出**.
5. Confirm `generateResult` shows local CLI success.
6. Click **Refresh status**.
7. Confirm `packStatus` shows `workflow_state: prompt_evidence_ready` and a prompt evidence packet count.

## One-step effect image workflow

When you want the dashboard to orchestrate effect-image generation end-to-end instead of stopping at prompt handoff:

1. Create the draft and bundle first.
2. Go to **03 · Evidence**.
3. Set **Effect image provider**:
   - `mock` for deterministic local demo / test generation
   - `comfyui` for the repo's built-in bridge defaults
   - `command` only when you need a custom local bridge script or bot wrapper
4. For the native `comfyui` provider, configure environment variables before launching the dashboard/CLI:

```bash
export SOCIAL_PACK_COMFYUI_PROVIDER_MODE=comfyui
export SOCIAL_PACK_COMFYUI_ENDPOINT=127.0.0.1:8188
export SOCIAL_PACK_COMFYUI_CHECKPOINT=v1-5-pruned-emaonly.safetensors
# optional
export SOCIAL_PACK_COMFYUI_WORKFLOW_JSON=/absolute/path/to/workflow-api.json
export SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT=tools/generate_effect_image.py
export SOCIAL_PACK_COMFYUI_TIMEOUT=120
export SOCIAL_PACK_COMFYUI_POLL_INTERVAL=0.5
```

For deterministic smoke without a live ComfyUI server:

```bash
export SOCIAL_PACK_COMFYUI_PROVIDER_MODE=mock
```

5. If using `command`, fill **Effect command template**, for example:

```bash
python3 tools/generate_effect_image.py --handoff {handoff_json} --output {output_path} --provider comfyui --comfyui-endpoint 127.0.0.1:8188 --checkpoint v1-5-pruned-emaonly.safetensors
```

The repo bridge script supports:
- `--provider mock` → local placeholder PNG with the exact platform canvas
- `--provider comfyui` → submit a local ComfyUI workflow over REST, wait for `/history/<prompt_id>`, download `/view?...` into `{output_path}`, then normalize back to the requested platform canvas if ComfyUI returns an 8px-aligned size
- `--workflow-json /absolute/path/to/workflow-api.json` → optional custom ComfyUI API-format workflow template
- native ComfyUI runs now generate a fresh sampler seed for each invocation so rerunning the same handoff does not get stuck in `execution_cached` with no output images exposed in `/history`

Supported placeholders for `command` mode:
- `{handoff_json}`
- `{output_path}`
- `{platform}`
- `{pack_dir}`
- `{campaign_id}`

6. Click **Generate effect images / 一鍵生成效果圖**.
7. The orchestration path will:
   - export prompt handoff JSON
   - run the provider adapter
   - attach generated PNGs back into the pack
   - prepare raster previews
   - render PNG via Playwright
   - generate the contact sheet
   - export ZIP
   - run final inspect

CLI source of truth:

```bash
social-pack generate-effect-images outputs/<campaign-id> \
  --provider mock|comfyui|command \
  --platforms instagram_carousel,instagram_story \
  --handoff-output handoff \
  --generated-output generated \
  --renderer playwright \
  [--command-template 'python3 tools/generate_effect_image.py --handoff {handoff_json} --output {output_path}'] \
  --force
```

Default Phase 5D smoke output:

```text
outputs/dashboard-final-smoke-001
outputs/dashboard-final-smoke-001.campaign.json
```

## Browser smoke evidence

Run the original Phase 5D draft/generate/status smoke:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 5d --port 8877 --evidence-dir outputs/dashboard-browser-smoke
```

The smoke starts a localhost backend, opens the browser, clicks Draft campaign / Bundle pack / Refresh status, writes a screenshot, and records JSON evidence with `screenshot_sha256`, `pack_manifest_sha256`, and `prompt_evidence_packet_count`. Use a dedicated smoke port such as `8877` when the persistent dashboard service is already running on `8765`.

## Phase 11 full dashboard handoff smoke

Run the full Phase 10/11 local handoff smoke:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877 --evidence-dir outputs/dashboard-browser-smoke-phase11
```

The Phase 11 smoke clicks the complete dashboard path:

1. Draft campaign
2. Bundle pack
3. Inspect evidence
4. Export prompts
5. Attach generated image
6. Prepare raster previews
7. Render PNG
8. Generate contact sheet
9. Export ZIP
10. Inspect pack

It writes `phase11-dashboard-full-smoke.png` and `phase11-dashboard-full-smoke.json`, including `zip_sha256`, `contact_sheet_sha256`, `manifest_sha256`, `generated_image_sha256`, `handoff_ready_visible`, and `artifact_links_visible`.

## Phase 14 reference-lock dashboard smoke

Run the product/SKU same-source reference-lock dashboard smoke:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 14 --port 8878 --evidence-dir outputs/dashboard-browser-smoke-phase14
```

The Phase 14 smoke clicks the reference-lock path:

1. Draft campaign
2. Bundle pack
3. Attach master image
4. Confirm `reference_locked`
5. Render reference crops
6. Confirm `reference_crops_ready`
7. Render PNG
8. Generate contact sheet
9. Export ZIP
10. Inspect pack

It writes `phase14-reference-lock-dashboard-smoke.png` and `phase14-reference-lock-dashboard-smoke.json`, including `reference_lock_sha256`, `reference_crop_count`, `reference_locked_visible`, `reference_crops_ready_visible`, `zip_sha256`, and `handoff_ready_visible`.

## Safety boundary

This dashboard preserves the same non-actions as the CLI handoff pipeline:

- no provider calls
- no social platform publishing
- no credential storage
- no public hosting or DNS changes
- no production service changes

## Troubleshooting

- If the browser smoke fails before navigation, verify Playwright Chromium is installed with `python3 -m playwright install chromium`.
- If `Draft campaign` fails, remove any stale `outputs/<campaign-id>.campaign.json` or choose a new campaign id.
- If `Bundle pack` fails, run the CLI command shown in the dashboard command card directly to see the underlying CLI error.
- If `POST /api/packs/bundle` returns `404 Not Found` on the persistent service, restart `social-pack-dashboard.service`; a long-running localhost-only process can keep an older route table loaded after dashboard code changes.
- If a smoke command returns 404 or appears to hit stale routes, make sure the smoke is not reusing port `8765` while the persistent dashboard service is already running. Re-run with a dedicated port such as `--port 8877`.
- If status is missing, verify `outputs/<campaign-id>/manifest.json` and `outputs/<campaign-id>/QA/prompt-evidence.json` exist.
- If native `comfyui` fails immediately, check `SOCIAL_PACK_COMFYUI_PROVIDER_MODE` (`mock|comfyui`), verify `SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT` exists, and confirm `SOCIAL_PACK_COMFYUI_TIMEOUT` / `SOCIAL_PACK_COMFYUI_POLL_INTERVAL` are positive numbers.
- If native `comfyui` returns `HTTP Error 400` on `/prompt`, verify the selected checkpoint exists in the local ComfyUI inventory. On hero4090Ai the known-good local default is `v1-5-pruned-emaonly.safetensors`.
- If native `comfyui` returns a near-match canvas such as `1080x1344` or `1080x1352` for an `1080x1350` handoff, update to a build that normalizes 8px-aligned ComfyUI outputs back to the requested platform canvas before attachment.
- If native `comfyui` reports success but `history/<prompt_id>` exposes no images and status shows `execution_cached`, rerun with a build that injects a fresh sampler seed per invocation instead of reusing a fixed seed.

## Phase 15A — Batch campaign operations

Use this slice when an operator needs to generate multiple local packs from reviewed campaign JSON files in one pass. The CLI source of truth is:

```bash
social-pack batch-generate batch.json \
  --output-root outputs \
  --dry-run \
  --render-html
```

Batch file shape:

```json
{
  "schema_version": "0.1.0",
  "batch_id": "phase15-local-batch-001",
  "campaigns": [
    {"campaign_path": "campaigns/one.json"},
    {"campaign_path": "campaigns/two.json"}
  ]
}
```

Dashboard endpoints:

- `POST /api/batches/generate` wraps `social-pack batch-generate`.
- `GET /api/batches/{batch_id}/status` reads `outputs/_batches/<batch-id>/batch-summary.json`.

Execution policy: `local_batch_generate_only`. No provider calls. No social platform publishing. No credential storage. No production service changes.

## Phase 15B — Batch full handoff pipeline

Phase 15B extends batch operations from scaffold generation to full local handoff readiness. Use:

```bash
social-pack batch-run batch.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
```

Pipeline: `generate → render-png → gen-contact-sheet → export-zip → inspect`.

Dashboard endpoint: `POST /api/batches/run`. Batch status continues to use `GET /api/batches/{batch_id}/status`.

Execution policy: `local_batch_handoff_only`. No provider calls. No social platform publishing. No credential storage. No production service changes.

## Phase 16 — Batch-run dashboard browser smoke

Freeze the Phase 15B dashboard path with a real browser smoke:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 16 \
  --port 8879 \
  --evidence-dir outputs/dashboard-browser-smoke-phase16
```

The smoke creates two deterministic campaign drafts, writes a batch JSON, drives the dashboard batch-run controls, confirms `local_batch_handoff_only`, records `batch_summary_sha256`, screenshots, ZIP hashes, and preserves No provider calls / no platform side effects.

## Phase 27 — Cleanup apply dashboard browser smoke

Freeze the Phase 24/25 cleanup apply dashboard path with a real browser smoke:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 27 \
  --port 8880 \
  --evidence-dir outputs/dashboard-browser-smoke-phase27
```

The smoke creates deterministic old local outputs, clicks:

1. Refresh outputs maintenance
2. Read cleanup candidates from the report-only view
3. Apply outputs cleanup
4. Confirm cleanup evidence is written
5. Confirm the selected archive is removed and the pack directory remains

Evidence includes `phase27-cleanup-dashboard-smoke.json`, screenshot PNG, `cleanup_evidence_sha256`, `cleanup_candidates_visible`, `deleted_items_visible`, `archive_deleted`, and `pack_preserved`. Non-actions remain: no provider calls, no social platform publishing, no credential storage, no public hosting, and no production service changes.

## Phase 29 — Full interface i18n coverage

Manual dashboard inspection found that only the top language controls, hero, guardrail, and Prompt preview were translated; framework copy such as `01 · Brief`, `02 · Platforms`, timeline labels, form/action labels, QA/handoff copy, and maintenance controls remained hard-coded.

Regression gate:

```bash
pytest tests/test_phase29_dashboard_full_i18n_coverage.py -q
```

Expected coverage:

- UI languages: `zh-TW`, `en`, `ja`.
- Prompt languages: `zh-TW`, `en`, `ja`.
- Dashboard framework copy uses `data-i18n` keys for navigation, status timeline, panel headings, descriptions, labels, action buttons, result placeholders, maintenance/handoff text, and footer.
- Copy-button feedback is language-aware.
- Prompt-language preview remains independent from UI-language switching.

Live verification can be done by opening `http://127.0.0.1:8765`, switching the interface selector to English/Japanese, and confirming nav/status/brief/buttons/footer update without reloading. Non-actions remain: no provider calls, no social platform publishing, no credential storage, no public hosting, and no production service changes.

## Phase 17A — Publishing adapter skeleton dry-run

Phase 17A introduces a publishing-adapter skeleton without enabling publishing. Operators can run:

```bash
python3 social_pack/cli.py publish-dry-run outputs/<campaign-id> --platforms instagram,x,linkedin
```

Expected result: `mode: test_mode_only`, `publish_ready: false`, reserved adapter plans, `network_calls: []`, `credential_fields: []`, `no outbound platform API calls`, and `no platform credential storage`. This is a planning/readiness contract only; it does not store credentials, contact platform APIs, schedule posts, or publish.
## Phase 17B — Product/SKU consistency validation

Before exporting or publishing product/SKU campaigns across multiple packs, run:

```bash
python3 social_pack/cli.py validate-sku-consistency outputs/pack-a outputs/pack-b --mode single-sku
python3 social_pack/cli.py validate-sku-consistency outputs/pack-a outputs/pack-b outputs/pack-c --mode multi-sku
```

`single-sku` requires every referenced pack to share the same approved master image SHA256. `multi-sku` groups packs by `reference_lock.identity_key` / `sku_id` and requires each identity group to remain stable. The gate reports `product_identity_ready: true` only when reference locks are present and product identity is consistent.
## Phase 17C — Batch scale/performance smoke

Run a deterministic local scale smoke before relying on batch handoff for larger campaign sets:

```bash
python3 scripts/batch_scale_smoke.py --count 10 --min-count 10 \
  --output-root outputs/phase17c-batch-scale \
  --evidence-dir outputs/phase17c-batch-scale-evidence
```

Evidence includes `elapsed_seconds`, `campaigns_per_second`, summary handoff counts, ZIP hashes, and `local_batch_handoff_only`. The smoke uses `batch-run` with the local Pillow renderer and preserves no provider/platform side effects.
