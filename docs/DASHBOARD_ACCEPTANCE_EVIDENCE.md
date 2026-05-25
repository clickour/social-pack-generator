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

## End-state interpretation

This is a local MVP end state, not a production-hosted dashboard. The system is ready for local operator testing and later UI/application work, but publishing adapters and provider calls remain out of scope until explicitly approved in a later gate.
