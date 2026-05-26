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
python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8765 --evidence-dir outputs/dashboard-browser-smoke-phase11
```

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

The Phase 11/12 chain remains local-only: No provider calls, No social platform publishing, No credential storage, No public hosting or DNS changes, and No production service changes.

## Phase 14 reference-lock dashboard smoke

Command:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 14 --port 8765 --evidence-dir outputs/dashboard-browser-smoke-phase14
```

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

## End-state interpretation

This is a local MVP end state, not a production-hosted dashboard. The system is ready for local operator testing and later UI/application work, but publishing adapters and provider calls remain out of scope until explicitly approved in a later gate.

## Phase 16 — Batch handoff dashboard smoke

Operator command:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 16 --port 8774 --evidence-dir outputs/dashboard-browser-smoke-phase16
```

Expected evidence: `phase16-batch-handoff-dashboard-smoke.json`, screenshot PNG, `batch_summary_sha256`, per-ZIP hashes, `batch-run` pipeline, and `local_batch_handoff_only`. No provider calls, No social platform publishing, no credential storage, and no public hosting remain required.

## Phase 27 cleanup apply dashboard smoke

Command:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 27 --port 8765 --evidence-dir outputs/dashboard-browser-smoke-phase27
```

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

The Phase 27 smoke freezes the dashboard cleanup apply gate while preserving explicit approval semantics and local-only non-actions.
