# Internal Operator Runbook

This runbook is for the **internal** Social Pack Generator dashboard on hero4090Ai. It is a localhost-only operator tool, not an external website.

## Safety boundaries

- localhost-only bind: `127.0.0.1:8765`
- No public hosting
- No provider calls
- No social platform publishing
- No credential storage
- No DNS changes
- No Tailscale Serve/Funnel by default

## Start as foreground process

```bash
cd /data/projects/social-pack-generator
social-pack-dashboard --host 127.0.0.1 --port 8765
```

## Install/start as systemd user service

```bash
mkdir -p ~/.config/systemd/user
cp /data/projects/social-pack-generator/deploy/systemd/social-pack-dashboard.service ~/.config/systemd/user/social-pack-dashboard.service
systemctl --user daemon-reload
systemctl --user enable --now social-pack-dashboard.service
systemctl --user status social-pack-dashboard.service
```

Logs:

```bash
journalctl --user -u social-pack-dashboard.service -n 100 --no-pager
```

Stop:
```bash
systemctl --user stop social-pack-dashboard.service
```

## Access from your own computer

Use SSH tunnel. This can run over Tailscale SSH/routing while keeping the dashboard itself private.

```bash
ssh -L 8765:127.0.0.1:8765 hero4090Ai
# or via Tailscale IP
ssh -L 8765:127.0.0.1:8765 hermes@100.74.78.13
```

Then open:

```text
http://127.0.0.1:8765
```

## Smoke test

```bash
cd /data/projects/social-pack-generator
python3 scripts/internal_dashboard_smoke.py
```

Expected:

- health `ok: true`
- `public_exposure_enabled: false`
- supported UI languages: `zh-TW`, `ja`, `en`
- supported prompt languages: `zh-TW`, `ja`, `en`
- dashboard HTML includes `phase-18-dashboard-i18n` and `phase-19-internal-ops`

## Common fixes

### `social-pack-dashboard: command not found`

```bash
cd /data/projects/social-pack-generator
python3 -m pip install -e '.[dashboard]'
command -v social-pack-dashboard
```

### SSH tunnel says connection refused

Verify the remote listener:

```bash
ss -ltnp | grep -E ':8765\\b'
curl -sS http://127.0.0.1:8765/health
```

If missing, start the dashboard or user service.

## Internal workflow

1. Draft campaign in dashboard.
2. Generate pack locally.
3. Inspect prompt evidence.
4. Render PNG/contact sheet.
5. Export ZIP.
6. Inspect handoff readiness.
7. Manually deliver after human review.

## Do not do in internal mode

- Do not bind to `0.0.0.0`.
- Do not expose with public URL.
- Do not store provider/API credentials.
- Do not enable real social publishing.
- Do not accept untrusted public uploads.

## Phase 20 persistent internal service

Use these commands after the repo has passed local tests and the owner has approved a persistent internal service.

Dry-run the service plan first:
```bash
cd /data/projects/social-pack-generator
python3 scripts/install_internal_dashboard_service.py --dry-run
```

Apply the localhost-only user service:

```bash
cd /data/projects/social-pack-generator
python3 scripts/install_internal_dashboard_service.py --apply
```

Check status as JSON:

```bash
python3 scripts/dashboard_service_status.py --json
```

Restart after code updates:

```bash
systemctl --user restart social-pack-dashboard.service
python3 scripts/internal_dashboard_smoke.py
```

Inspect logs:

```bash
journalctl --user -u social-pack-dashboard.service -n 100 --no-pager
```

Rollback commands are also emitted as `rollback_commands` by the dry-run/apply script. Manual rollback:

```bash
systemctl --user stop social-pack-dashboard.service
systemctl --user disable social-pack-dashboard.service
rm -f ~/.config/systemd/user/social-pack-dashboard.service
systemctl --user daemon-reload
```

Persistent mode keeps the same boundaries:

- localhost-only bind `127.0.0.1:8765`
- No public hosting
- No provider calls
- No social platform publishing
- No credential storage
- No Tailscale Serve/Funnel

## Phase 21 internal health monitoring

Use the quiet-ok watchdog for internal monitoring. It prints nothing when the service is healthy and prints a Discord-friendly alert only on failure.

Manual check:

```bash
cd /data/projects/social-pack-generator
python3 scripts/dashboard_health_watchdog.py --quiet-ok
```

Verbose healthy check:

```bash
python3 scripts/dashboard_health_watchdog.py
```

Hermes cron policy:

- Run as `no_agent` so stdout is delivered directly.
- Use `--quiet-ok` so normal healthy checks are silent.
- Deliver only on failure / only on failure output.
- Keep monitoring localhost-only `http://127.0.0.1:8765`.
- No public hosting.
- No provider calls.
- No social platform publishing.
- No credential storage.

Suggested cron prompt/name:

```text
Name: Social Pack Dashboard internal watchdog
Schedule: every 5m
Script: /data/projects/social-pack-generator/scripts/dashboard_health_watchdog.py --quiet-ok
Mode: no_agent
```

## Phase 22 internal outputs maintenance

Use the report-only maintenance script to understand local `outputs/` disk usage before approving any cleanup. It lists generated pack directories, ZIP/TGZ archives, release evidence directories, SHA256 values, and cleanup candidates older than the selected retention window.

JSON report:

```bash
cd /data/projects/social-pack-generator
python3 scripts/internal_outputs_report.py --output-root outputs --max-age-days 30 --json
```

Human-readable report:

```bash
python3 scripts/internal_outputs_report.py --output-root outputs --max-age-days 30
```

Policy:

- Mode is `report-only`.
- Cleanup candidates are recommendations only.
- No files are deleted by this command.
- No public hosting.
- No provider calls.
- No social platform publishing.
- No credential storage.

If cleanup is later approved, create a separate explicit apply phase with backup/hash evidence first. Do not add deletion behavior to the report command.

## Phase 23 dashboard outputs maintenance view

The localhost dashboard exposes the Phase 22 report through a read-only API and a dashboard card. Use it to refresh outputs maintenance status from the browser without leaving the internal dashboard.

API:

```text
GET /api/maintenance/outputs?output_root=outputs&max_age_days=30
```

Dashboard action:

```text
refresh outputs maintenance
```

Policy:

- The endpoint is `report-only`.
- Cleanup candidates are displayed for operator review only.
- No files are deleted.
- No public hosting.
- No provider calls.
- No social platform publishing.
- No credential storage.
- Delete/apply-like query parameters are rejected.

## Phase 24 explicit outputs cleanup apply gate

Use a separate explicit approval command for real deletion. Do not add deletion behavior to the report-only command.

Dry-run candidates first:

```bash
cd /data/projects/social-pack-generator
python3 scripts/internal_outputs_cleanup.py --output-root outputs --max-age-days 30 --dry-run --json
```

Apply only with explicit approval, explicit `--candidate-ids`, and evidence output:

```bash
python3 scripts/internal_outputs_cleanup.py --output-root outputs --max-age-days 30 --apply --candidate-ids candidate-001 --evidence-output outputs/_cleanup/cleanup-evidence.json --json
```

Policy:

- explicit approval is required
- `--candidate-ids` must come from dry-run output
- `--evidence-output` is required
- `rollback_notes` must be recorded with the delete evidence
- No public hosting
- No provider calls
- No social platform publishing
- No credential storage

## Phase 25 dashboard cleanup apply gate

The localhost dashboard can trigger the explicit cleanup apply gate after dry-run candidate review.

API:

```text
POST /api/maintenance/outputs/apply
```

Required fields:

```text
apply=true
candidate_ids
evidence_output
```

Policy:

- explicit approval remains required
- `candidate_ids` must come from the report/dry-run response
- `evidence_output` is required
- `rollback_notes` are returned with the result/evidence
- No social platform publishing
- No provider calls
- No credential storage

## Phase 26 scheduled outputs maintenance digest

Use a scheduled digest to summarize report-only maintenance state plus recent cleanup evidence. This is suitable for cron/no_agent delivery and stays quiet when there is nothing actionable.

```bash
cd /data/projects/social-pack-generator
python3 scripts/outputs_maintenance_digest.py --output-root outputs --max-age-days 30 --quiet-ok
```

Optional JSON mode:

```bash
python3 scripts/outputs_maintenance_digest.py --output-root outputs --max-age-days 30 --digest-window-hours 24 --json
```

Digest fields:

- `cleanup_candidates`
- `recent_cleanup_evidence`
- `recent_deleted_items`
- `should_notify`
- `quiet-ok`
- No provider calls
- No social platform publishing
- No credential storage

## Phase 28 operator acceptance and service-level smoke

Run the closing internal acceptance bundle after service persistence, watchdog, cleanup apply, and maintenance digest are all in place:

```bash
cd /data/projects/social-pack-generator
python3 scripts/phase28_operator_acceptance.py --json
```

This wrapper calls:

- `python3 scripts/dashboard_service_status.py --json`
- `python3 scripts/internal_dashboard_smoke.py`
- `python3 scripts/dashboard_health_watchdog.py --quiet-ok`
- `python3 scripts/outputs_maintenance_digest.py --quiet-ok`
- `python3 scripts/outputs_maintenance_digest.py --output-root outputs --max-age-days 30 --json`

Expected bundle fields:

- `service_status`
- `localhost_smoke`
- `watchdog_quiet_ok`
- `outputs_digest`
- `acceptance_ready`

Policy remains local-only: No public hosting, No provider calls, No social platform publishing, No credential storage, and no production service changes.
