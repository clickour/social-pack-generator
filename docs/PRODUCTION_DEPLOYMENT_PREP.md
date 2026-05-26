# Production Deployment Prep

Phase 17E is **Preparation only**. It creates an operator checklist for a future deployment discussion but performs **No deploy** work.

## Scope boundary

Allowed in this phase:

- document localhost binding requirements
- document health check expectations
- document archive strategy
- document rollback planning
- document preflight checklist
- keep all commands local and read-only/test-only

Not allowed in this phase:

- no public hosting
- no DNS changes
- no provider calls
- no social platform publishing
- no credential storage
- no production service changes

## Localhost binding

The current dashboard must stay bound to loopback:

```bash
social-pack-dashboard --host 127.0.0.1 --port 8765
```

A future production proposal must explicitly explain why localhost-only is insufficient, what authentication boundary is used, and how generated campaign outputs remain private. Until that proposal is approved, do not expose the dashboard outside `127.0.0.1`.

## Health check

Current local health verification:

```bash
curl http://127.0.0.1:8765/health
```

Expected properties:

- service is healthy
- bind host is `127.0.0.1`
- public exposure is false
- non-actions are visible
- repository head is reported

## Preflight checklist

Run these before any future deployment design review:

```bash
python3 -m pytest -q
python3 social_pack/cli.py validate-adapters contracts/platform-adapters.json
python3 social_pack/cli.py validate-registries --json
python3 scripts/validate_templates.py
python3 -m py_compile social_pack/cli.py social_pack_dashboard/app.py scripts/dashboard_browser_smoke.py scripts/batch_scale_smoke.py
python3 scripts/batch_scale_smoke.py --count 10 --min-count 10 \
  --output-root outputs/phase17c-batch-scale \
  --evidence-dir outputs/phase17c-batch-scale-evidence
```

## Archive strategy

For evidence-bearing milestones, write a compressed archive containing:

- smoke JSON evidence
- screenshot evidence when browser smoke is involved
- batch summary JSON
- generated ZIP hashes
- command log notes

Primary archive target remains Mac Pro M5 with the 4TSSD AI archive. Suggested destination pattern:

```text
/Volumes/4TSSD/AI/social-pack-generator/evaluations/<date>-<phase-name>/
```

Record the SHA256 of the archive in the handoff note.

## Rollback plan

Before future production exposure is considered:

1. Confirm the latest pushed commit SHA.
2. Confirm the previous known-good commit SHA.
3. Ensure generated outputs are separate from source code.
4. Preserve an archive of the evidence bundle.
5. If a future service wrapper fails, stop that wrapper and return to CLI-only operation.
6. Do not delete local handoff ZIPs until the evidence archive is verified.

## Future deployment design questions

A future deployment proposal must answer:

- who can access the dashboard?
- where are campaign outputs stored?
- how are generated media artifacts retained or purged?
- how are provider integrations kept disabled by default?
- how are social-platform credentials kept outside the repo and campaign files?
- how are logs scrubbed of campaign-sensitive data?
- how is public exposure blocked until explicit approval?

## Non-action confirmation

This document is not an implementation plan for public hosting. It is a readiness checklist for a later approval gate. No deploy, no DNS changes, no provider calls, no social platform publishing, and no credential storage are performed by Phase 17E.
