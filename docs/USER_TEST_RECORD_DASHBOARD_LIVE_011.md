# User Test Record — `dashboard-live-011`

## Scope
Manual operator test of the localhost dashboard flow for:
- campaign draft
- bundle-first direct output
- status / handoff readiness
- contact sheet artifact behavior

## User-observed path
1. Opened dashboard at `http://127.0.0.1:8765/`
2. Filled campaign fields for `dashboard-live-011`
3. Created draft
4. Ran `一鍵直出`
5. Switched to `05 · 交付`
6. Observed bundle output and contact-sheet download prompt

## Root-cause findings
### Issue A — stale hidden `campaign_path`
Previously, the UI kept sending `outputs/dashboard-live-001.campaign.json` even after the user changed `campaign_id`.

**Status:** fixed.

### Issue B — persistent service route drift
`POST /api/packs/bundle` returned `404 Not Found` because the long-running user service had not been restarted after the route was added.

**Status:** diagnosed and fixed in source; persistent service restart still requires explicit operator approval.

### Issue C — contact sheet forced download
The contact-sheet artifact endpoint returned:
- `content-type: text/html`
- `content-disposition: attachment`

This caused the browser to show a save dialog instead of inline preview.

**Status:** fixed in source and verified on a temporary local process.

## Evidence for `dashboard-live-011`
### Draft artifact exists
- `outputs/dashboard-live-011.campaign.json`
- campaign id: `dashboard-live-011`
- brand: `風林火山`
- preset/industry: `food_beverage`
- topic: `大阪週末美食路線`

### Bundle/status evidence
Status endpoint summary:
- `ok: true`
- `campaign_id: dashboard-live-011`
- `workflow_state: handoff_ready`
- `readiness.handoff_ready: true`
- `prompt_evidence.packet_count: 2`

Pack artifacts confirmed on disk:
- `outputs/dashboard-live-011/manifest.json`
- `outputs/dashboard-live-011/QA/prompt-evidence.json`
- `outputs/dashboard-live-011/QA/contact-sheet.html`
- `outputs/dashboard-live-011.zip`

### Bundle result interpretation
Observed bundle payload includes:
- `bundle_status: handoff_ready`
- `pipeline: ["generate", "render-png", "gen-contact-sheet", "export-zip", "inspect"]`
- `final_artifact.sha256_match: true`
- `execution_policy: local_direct_output_only`

## PASS grade
## PASS-BLOCKER-CLEARED / OPERATOR PASS
The user-level workflow successfully reached handoff-ready output for `dashboard-live-011`.

Why not just "smoke pass":
- real manual operator interaction happened
- real draft file was created
- real bundle/zip artifacts were produced
- final status reached `handoff_ready`

Why not full UX perfect pass:
- the user did hit a real UX defect (`contact_sheet` forced download)
- that defect is now fixed in source, but the persistent `8765` service needs restart approval before the live page reflects the new artifact header behavior

## Verification of the contact-sheet fix
Verified on a temporary localhost process at port `8877` after source patch:
- `GET /api/packs/dashboard-live-011/artifact?output_root=outputs&kind=contact_sheet`
- response: `200`
- header present: `content-type: text/html; charset=utf-8`
- header absent: `content-disposition: attachment`

This confirms the browser should inline-render the contact sheet after the persistent service is restarted.

## Regression coverage added
- UI regression for deriving `campaign_path` from live `campaign_id`
- backend regression for serving `contact_sheet` inline while keeping ZIP as attachment

## Test suite state after fix
- `pytest -q` → `233 passed`

## Remaining operator action
To make the contact-sheet inline fix live on the persistent dashboard at `127.0.0.1:8765`, restart:

```bash
systemctl --user restart social-pack-dashboard.service
```

This restart was not executed in this record because explicit approval is required for modifying the running user service.
