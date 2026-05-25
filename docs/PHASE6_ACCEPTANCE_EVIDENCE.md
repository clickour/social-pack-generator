# Phase 6 Acceptance Evidence

This document records the acceptance target and final evidence for the approved `Phase 6A → 6B → 6C` chain.

## Acceptance target

### Phase 6A — Real campaign trial pack

Create a real campaign trial pack for `phase6-ez2fun-tainan-slow-travel-001` using the existing schema, registries, templates, CLI, and local renderer.

Required proof:

- campaign JSON validates;
- pack generation writes HTML previews and `QA/prompt-evidence.json`;
- PNG renders exist for Instagram carousel, Instagram story, and X thread;
- contact sheet dimension QA passes;
- `inspect-evidence` reports `evidence_ready: true`.

### Phase 6B — Image handoff trial

Export multi-platform image prompt handoff files and import one manual image-agent return trial through `attach-generated-image`.

Required proof:

- `social-pack export-image-prompts --format json` writes a bundle and per-platform handoff JSON;
- `social-pack attach-generated-image` imports a platform-native PNG for `x_thread`;
- manifest and SHA256 update;
- regenerated contact sheet includes generated asset evidence;
- No paid provider calls are made.

### Phase 6C — Discord review delivery package

Create the review package and prepare delivery attachments.

Required proof:

- `social-pack export-zip` writes a ZIP handoff archive;
- `social-pack inspect` reports `handoff_ready: true`;
- final ZIP SHA256 is recorded;
- Discord response includes `MEDIA:/absolute/path` attachment references for review artifacts;
- Mac Pro M5 4TSSD backup path is recorded after copy/verification.

## Canonical run command

```bash
python3 scripts/phase6_real_campaign_trial.py \
  --output-root outputs/phase6-real-campaign-trial \
  --force
```

## Evidence fields

The script writes `outputs/phase6-real-campaign-trial/phase6-acceptance-summary.json` with:

```text
campaign_id
platforms
pack_dir
handoff_dir
contact_sheet
zip_path
zip_sha256
handoff_ready
evidence_ready
prompt_evidence_packet_count
generated_asset_count
non_actions
steps
```

## Final evidence snapshot

To be updated after the live local run in this phase:

```text
Status: pending live run in current Phase 6 execution
Campaign: phase6-ez2fun-tainan-slow-travel-001
Real campaign trial pack: pending
Image handoff trial: pending
Discord review delivery package: pending
Mac Pro M5 4TSSD backup: pending
```

## Non-actions

- No paid provider calls
- No automatic publishing
- No platform credential storage
- No production service changes
- No public hosting
