# Platform Adapter Contracts

`contracts/platform-adapters.json` defines reserved platform adapter metadata for v0.2 planning. The schema lives at `contracts/platform-adapters.schema.json`.

This is intentionally **contract-only**:

- no social platform publishing
- no platform credential storage
- no outbound platform API calls
- no production service changes

## Current reserved adapters

- `instagram`
- `x`
- `linkedin`
- `tiktok`

Each adapter is marked:

```json
{
  "status": "reserved",
  "implementation": "not_implemented",
  "publish_enabled": false,
  "requires_explicit_approval": true,
  "credential_policy": "do_not_store_in_repo_or_campaign"
}
```

## Stable interface shape

Every adapter reserves the same methods:

| Method | Current behavior | Side effects |
| --- | --- | --- |
| `validate_pack` | validate local artifacts against future adapter preconditions | none |
| `prepare_payload` | map local artifacts to a draft payload | none |
| `dry_run` | describe required approvals/runtime setup | none |
| `publish` | reserved future method; not implemented in local MVP | `platform_publish` only after a future explicit approval gate |

## Credential boundary

Adapter contracts do not list endpoint URLs or credential fields. Future implementations must keep runtime credentials outside repo files and campaign briefs.

## Validation command

Run the contract gate with:

```bash
social-pack validate-adapters contracts/platform-adapters.json
```

The command returns JSON with per-check `pass` / `fail` status and exits nonzero when publishing is enabled, endpoints or credential fields appear, read-only methods declare side effects, required adapters are missing, or non-actions drift.

## Implementation gate

A future adapter implementation must add tests before code proving:

1. publishing is disabled by default,
2. dry-run performs no outbound calls,
3. credentials are loaded only from approved external runtime material,
4. platform-specific outputs validate before any publish attempt,
5. publish requires explicit user approval and records evidence.
