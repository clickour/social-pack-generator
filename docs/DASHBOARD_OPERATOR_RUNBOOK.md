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
4. Click **Generate pack**.
5. Confirm `generateResult` shows local CLI success.
6. Click **Refresh status**.
7. Confirm `packStatus` shows `workflow_state: prompt_evidence_ready` and a prompt evidence packet count.

Default Phase 5D smoke output:

```text
outputs/dashboard-final-smoke-001
outputs/dashboard-final-smoke-001.campaign.json
```

## Browser smoke evidence

Run:

```bash
python3 scripts/dashboard_browser_smoke.py --port 8765 --evidence-dir outputs/dashboard-browser-smoke
```

The smoke starts a localhost backend, opens the browser, clicks Draft campaign / Generate pack / Refresh status, writes a screenshot, and records JSON evidence with `screenshot_sha256`, `pack_manifest_sha256`, and `prompt_evidence_packet_count`.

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
- If `Generate pack` fails, run the CLI command shown in the dashboard command card directly to see the underlying CLI error.
- If status is missing, verify `outputs/<campaign-id>/manifest.json` and `outputs/<campaign-id>/QA/prompt-evidence.json` exist.
