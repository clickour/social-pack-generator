# Dashboard Acceptance Evidence — Phase 5F

This document freezes the local dashboard end state for the Phase 5A → 5F chain.

## Completed phases

- 5A localhost backend shell — FastAPI shell with `/health`, `/api/registries`, `/api/campaigns/draft`, `/api/packs/generate`, and `/api/packs/{campaign_id}/status`.
- 5B static dashboard UI polish — interactive local prototype with navigation, endpoint cards, status timeline, QA cards, and copyable commands.
- 5C live local operation wiring — form controls call the localhost backend and render registry/status results.
- 5D browser smoke evidence — Playwright script performs Draft campaign, Generate pack, Refresh status, screenshot, and evidence JSON.
- 5E operator runbook — `docs/DASHBOARD_OPERATOR_RUNBOOK.md` documents install, launch, browser smoke, and troubleshooting.

## Gate baseline

Before Phase 5D–5F endgame the dashboard chain had already reached:

```text
106 passed
```

Final Phase 5F gates reran successfully after adding the endgame checks:

```text
110 passed
```

Full local gate result: pytest, campaign validate, adapter validate, registry validate, prompt listing, template validator, py_compile, and `git diff --check` all passed.

## Phase 5D live smoke result

Last local browser smoke command:

```bash
python3 scripts/dashboard_browser_smoke.py --port 8765 --evidence-dir outputs/dashboard-browser-smoke
```

Observed result:

```text
ok: true
campaign_id: dashboard-final-smoke-001
workflow_state_visible: true
prompt_evidence_packet_count: 1
screenshot: outputs/dashboard-browser-smoke/dashboard-phase-5d-smoke.png
screenshot_sha256: 0489fa48e1b3f353eda2677c985a47ef1e12b18502ffa370dbdfd8f196a40e60
pack_manifest_sha256: 08885bac71a582586dd532a571b94d178a38f7c90b32ac55b278539507ed0819
```

## Expected smoke evidence fields

The Phase 5D smoke JSON records:

```text
screenshot_sha256
pack_manifest_sha256
prompt_evidence_packet_count
workflow_state_visible
manifest_non_actions
```

Default smoke pack:

```text
outputs/dashboard-final-smoke-001
```

## Git and archive evidence

Final response must record:

```text
origin/main
4TSSD
Mac Pro M5 archive path
archive SHA256
```

## Non-actions

No provider calls
No social platform publishing
No credential storage
No public hosting or DNS changes
No production service changes

## Phase 12 connected-dashboard acceptance freeze

Phase 12 extends this evidence file after Phase 10A→10E connected local dashboard controls and Phase 11 full dashboard handoff smoke.

## Phase 11 full dashboard handoff smoke

Command:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877 --evidence-dir outputs/dashboard-browser-smoke-phase11
```

Use a dedicated smoke port such as `8877` when the persistent dashboard service already occupies `127.0.0.1:8765`.

Expected evidence artifact:

```text
outputs/dashboard-browser-smoke-phase11/phase11-dashboard-full-smoke.json
outputs/dashboard-browser-smoke-phase11/phase11-dashboard-full-smoke.png
```

Evidence fields include:

```text
zip_sha256
contact_sheet_sha256
manifest_sha256
generated_image_sha256
handoff_ready_visible
artifact_links_visible
```

Phase 12 final gate baseline after the connected dashboard work:

```text
134 passed
```

Observed Phase 11 smoke result:

```text
ok: true
campaign_id: dashboard-phase11-smoke-001
workflow_state_visible: true
handoff_ready_visible: true
artifact_links_visible: true
phase11-dashboard-full-smoke.json
phase11-dashboard-full-smoke.png
screenshot_sha256: 4285ad59ed9377b26f3eb2389b9d89c96fb2d1c0a035d10321d5de18420373e8
manifest_sha256: 33fd9dcb4f9dd64bd22f6e9b288e53de5217289be06c3a82d0fec884cab29d0e
contact_sheet_sha256: c24229edb6a0d214beb5e8ec6392be80580e27193c5651a88a5431cacf4777a8
zip_sha256: 1fb0abe5b3250993432379550b3583a91ae28d4a72981e4bbf64c9dabfa6779b
generated_image_sha256: 7cc25ec1721268977a0fb8d5c3e0f2103699763803c221e63100d6ae08ec6019
Mac 4TSSD archive: /Volumes/4TSSD/AI/social-pack-generator/evaluations/20260525-phase11-dashboard-full-handoff/phase11-dashboard-full-handoff.tgz
Mac 4TSSD archive SHA256: 14827599766e8cea8e3d2b9638aeaca904d37c5aee2660021f150c89cc6b19b9
```

Latest bundle-first revalidation after `social-pack bundle` / `/api/packs/bundle` adoption:

```text
ok: true
campaign_id: dashboard-phase11-smoke-001
workflow_state_visible: true
handoff_ready_visible: true
artifact_links_visible: true
phase11-dashboard-full-smoke.json
phase11-dashboard-full-smoke.png
screenshot_sha256: d3e57717fa1ccaaa4df67d1cea3b3f91e6c37498528ce28c9d034b793c019847
manifest_sha256: 02ce4f8adb3c1cdd9841a2cfb8f02938f445a84895a600c67e16f114fff430ee
contact_sheet_sha256: c24229edb6a0d214beb5e8ec6392be80580e27193c5651a88a5431cacf4777a8
zip_sha256: 80d64e3e5186688c81a1215098506812130715024320ea1ae859bfb72bbffc88
generated_image_sha256: 7cc25ec1721268977a0fb8d5c3e0f2103699763803c221e63100d6ae08ec6019
repo_head: 9d7fd23
```

The Phase 11/12 chain remains local-only: No provider calls, No social platform publishing, No credential storage, No public hosting or DNS changes, and No production service changes.

## Phase 14 reference-lock dashboard smoke

Command:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 14 --port 8878 --evidence-dir outputs/dashboard-browser-smoke-phase14
```

Use a dedicated smoke port such as `8878` when `8765` is already used by the persistent dashboard service.

Expected evidence artifact:

```text
outputs/dashboard-browser-smoke-phase14/phase14-reference-lock-dashboard-smoke.json
outputs/dashboard-browser-smoke-phase14/phase14-reference-lock-dashboard-smoke.png
```

Evidence fields include:

```text
reference_lock_sha256
reference_crop_count
reference_crops_no_blur_padding
reference_locked_visible
reference_crops_ready_visible
manifest_sha256
contact_sheet_sha256
zip_sha256
handoff_ready_visible
```

Phase 14 preserves the reference-lock/product-SKU safety boundary: No provider calls, No social platform publishing, No credential storage, No public hosting or DNS changes, and No production service changes.

Phase 14 final gate baseline:

```text
140 passed
```

Observed Phase 14 smoke result:

```text
ok: true
campaign_id: dashboard-phase14-reference-lock-001
reference_locked_visible: true
reference_crops_ready_visible: true
handoff_ready_visible: true
reference_crop_count: 2
phase14-reference-lock-dashboard-smoke.json
phase14-reference-lock-dashboard-smoke.png
screenshot_sha256: 5b505bf0b563a949de414fb0a7dee7150ef79728bf0f65eef561b4a209362ff5
manifest_sha256: 655865ed51da593d7c00360dce5804f359fa091b0ef3b3a02aa3880d0f793a60
reference_lock_sha256: 98f1c0864696137752a23776df0c915cfa57c2e2a4e9f6f30f7b7d92311dac94
contact_sheet_sha256: 218a6e20fa87c923fccdaad42906d97aac88673eb79dae5c08104c0b13f1a19d
zip_sha256: 3bc10ee743f5dc00c6df973cdb6be6d773051b4bfdb6b1cab7dfcc48e887a13c
master_reference_sha256: f56df955a1e5809aba0ff0fa0bb49b94dbb793175f9b40d48e1534c9e9724280
```

Latest bundle-first revalidation:

```text
ok: true
campaign_id: dashboard-phase14-reference-lock-001
reference_locked_visible: true
reference_crops_ready_visible: true
handoff_ready_visible: true
reference_crop_count: 2
phase14-reference-lock-dashboard-smoke.json
phase14-reference-lock-dashboard-smoke.png
screenshot_sha256: a5e974e53d849e09858ab7f50076d1b659541a6b9a1bd514217704d14a9bfb7e
manifest_sha256: 0c2c914b41cdd047f47f096c1c9655529b313d03b5d150cdea69b8c747ca503a
reference_lock_sha256: 98f1c0864696137752a23776df0c915cfa57c2e2a4e9f6f30f7b7d92311dac94
contact_sheet_sha256: 218a6e20fa87c923fccdaad42906d97aac88673eb79dae5c08104c0b13f1a19d
zip_sha256: 47b204cd3dfc6f72c03ecf795df649fcb98bc2944deb85fc7cb7d77a2c02e118
master_reference_sha256: f56df955a1e5809aba0ff0fa0bb49b94dbb793175f9b40d48e1534c9e9724280
repo_head: 9d7fd23
```

## End-state interpretation

This is a local MVP end state, not a production-hosted dashboard. The system is ready for local operator testing and later UI/application work, but publishing adapters and provider calls remain out of scope until explicitly approved in a later gate.

## Phase 16 — Batch handoff dashboard smoke

Operator command:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 16 --port 8879 --evidence-dir outputs/dashboard-browser-smoke-phase16
```

Use a dedicated smoke port such as `8879` when `8765` is already occupied by the persistent dashboard service.

Expected evidence: `phase16-batch-handoff-dashboard-smoke.json`, screenshot PNG, `batch_summary_sha256`, per-ZIP hashes, `batch-run` pipeline, and `local_batch_handoff_only`. No provider calls, No social platform publishing, no credential storage, and no public hosting remain required.

Latest observed Phase 16 smoke result:

```text
ok: true
batch_id: dashboard-phase16-batch-handoff-001
execution_policy: local_batch_handoff_only
batch_handoff_ready_visible: true
local_batch_handoff_visible: true
summary.total: 2
summary.succeeded: 2
summary.handoff_ready: 2
zip_count: 2
phase16-batch-handoff-dashboard-smoke.json
phase16-batch-handoff-dashboard-smoke.png
screenshot_sha256: 4c55f342894ae96e9c6c562d2486509c3073409c6defe629007c967d94d47726
batch_file_sha256: 7a5669852fcddca8a422d5902fa99c48fe3876cd88624463277803b69f2216d6
batch_summary_sha256: 9042500df8887f0a8a7a8428315c391f51311590cfb4f1f0c0d2933617319277
dashboard_status_summary_sha256: 9042500df8887f0a8a7a8428315c391f51311590cfb4f1f0c0d2933617319277
dashboard-phase16-batch-a-001.zip: 8387dbecff4bddef98b97990c2926bead8b8e8017382e8d6e6ed1487e3e44922
dashboard-phase16-batch-b-001.zip: 05420e352b21641b70177ff441adf543b85c5d64fbf336886d13200d2461fa3d
repo_head: 8a66222
```

## Phase 27 cleanup apply dashboard smoke

Command:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 27 --port 8880 --evidence-dir outputs/dashboard-browser-smoke-phase27
```

Use a dedicated smoke port such as `8880` when `8765` is already occupied by the persistent dashboard service.

Expected evidence artifact:

```text
outputs/dashboard-browser-smoke-phase27/phase27-cleanup-dashboard-smoke.json
outputs/dashboard-browser-smoke-phase27/phase27-cleanup-dashboard-smoke.png
```

Evidence fields include:

```text
cleanup_evidence_sha256
cleanup_candidates_visible
deleted_items_visible
archive_deleted
pack_preserved
manifest_non_actions
```

Latest observed Phase 27 smoke result:

```text
ok: true
campaign_id: dashboard-phase27-cleanup-001
cleanup_candidates_visible: true
deleted_items_visible: true
archive_deleted: true
pack_preserved: true
phase27-cleanup-dashboard-smoke.json
phase27-cleanup-dashboard-smoke.png
screenshot_sha256: bbe165bdacba1cda27a70c8985eddd28055c7f597fa77bb1c1309167c315aab6
cleanup_evidence_sha256: e4da80180ba17b7930e31ff8129a6546ed772253b0c5f2be8aa5e4af543cb7fc
repo_head: 7d108ee
```

The Phase 27 smoke freezes the dashboard cleanup apply gate while preserving explicit approval semantics and local-only non-actions.

## Cross-campaign bundle-first reuse validation

To verify that the bundle-first direct-output path is reusable beyond the original smoke fixtures, two additional destination campaigns were run locally with `social-pack bundle`.

### Second validation — Taipei weekend route

Command:

```bash
social-pack bundle outputs/dashboard-second-validation-taipei-001.campaign.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
```

Observed result:

```text
ok: true
campaign_id: dashboard-second-validation-taipei-001
handoff_ready: true
execution_policy: local_direct_output_only
selected_platforms: instagram_carousel
manifest: outputs/dashboard-second-validation-taipei-001/manifest.json
prompt_evidence_sha256: f0873561ed3f1276e086d1cfa3ff9bd2380384a475dba536e039defaa2ac7333
contact_sheet_sha256: 59301cabc3503b6360100075fff8e2ed7278d039b309f9a23aa46de0e3a4b9a2
render_png_sha256: 00930c92b48ac5e058467746a60061b0cb408bfbf2e1333c1f0895de3313e1cf
zip_sha256: 9188ba5b47bcf87d1edd7370ebe22f77f6d7a847b4299cbbc08773a8de4b8bb6
non_actions: no paid image/video generation / no social platform publishing / no platform credential storage / no production service changes / no archive copy
```

### Third validation — Tainan weekend route

Command:

```bash
social-pack bundle outputs/dashboard-third-validation-tainan-001.campaign.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
```

Observed result:

```text
ok: true
campaign_id: dashboard-third-validation-tainan-001
handoff_ready: true
execution_policy: local_direct_output_only
selected_platforms: instagram_carousel
manifest: outputs/dashboard-third-validation-tainan-001/manifest.json
prompt_evidence_sha256: 80019ab798a540e334403a82f5b957b05e93c38c2049e7eeef1b285dd81a6711
contact_sheet_sha256: 800d68712e313a6d367904a69beee26b11d8f1049dea32eeda1d708f77f8d2bb
render_png_sha256: 00930c92b48ac5e058467746a60061b0cb408bfbf2e1333c1f0895de3313e1cf
zip_sha256: 65aa4d3654cd2657c873750a56c4331ee8b1712a4ef99662e38abced2528cdc2
non_actions: no paid image/video generation / no social platform publishing / no platform credential storage / no production service changes / no archive copy
```

### Fourth validation — Kyoto slow-travel weekend route

Command:

```bash
social-pack bundle outputs/dashboard-fourth-validation-kyoto-001.campaign.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
```

Observed result:

```text
ok: true
campaign_id: dashboard-fourth-validation-kyoto-001
handoff_ready: true
execution_policy: local_direct_output_only
selected_platforms: instagram_carousel
manifest: outputs/dashboard-fourth-validation-kyoto-001/manifest.json
prompt_evidence_sha256: b4371bac73b4aa720c9e902988eb3543eb11c77aa841151f0d822b9f1d123c5c
contact_sheet_sha256: 86aaf5bbe486920403aede7c35e4c4bfd7ba0ad072e90748df55f5b7be1da6fd
render_png_sha256: 00930c92b48ac5e058467746a60061b0cb408bfbf2e1333c1f0895de3313e1cf
zip_sha256: b492924b4aa49e3be6ee767f5b879e3506ca0bc052b8122a760acb780a4b2810
non_actions: no paid image/video generation / no social platform publishing / no platform credential storage / no production service changes / no archive copy
```

### Fifth validation — Osaka food and city-energy weekend route

Command:

```bash
social-pack bundle outputs/dashboard-fifth-validation-osaka-001.campaign.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
```

Observed result:

```text
ok: true
campaign_id: dashboard-fifth-validation-osaka-001
handoff_ready: true
execution_policy: local_direct_output_only
selected_platforms: instagram_carousel
manifest: outputs/dashboard-fifth-validation-osaka-001/manifest.json
prompt_evidence_sha256: 41cd04457d0b078606f1c570b9e4f430c53617c05249117c5ee772aa030c7ab0
contact_sheet_sha256: 87112cefd5700f4e18fa2763c37246d704a43573c2080b6ab9212d5185bfdd6e
render_png_sha256: 00930c92b48ac5e058467746a60061b0cb408bfbf2e1333c1f0895de3313e1cf
zip_sha256: b337191a4058df4b51e4425d153692b0ccdba7b4c900f7787ac4b73156470ea0
non_actions: no paid image/video generation / no social platform publishing / no platform credential storage / no production service changes / no archive copy
```

Interpretation: the same bundle-first chain can be reused on additional destination/topic inputs and still produce a valid manifest, preview HTML, rendered PNG, contact sheet, and ZIP without introducing provider, publishing, or credential side effects. At this point the reuse evidence covers four extra destination samples: Taipei, Tainan, Kyoto, and Osaka.
