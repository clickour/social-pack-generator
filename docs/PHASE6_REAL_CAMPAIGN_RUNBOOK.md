# Phase 6 Real Campaign Runbook

This runbook executes the approved `Phase 6A → 6B → 6C` chain after the localhost dashboard end-state freeze.

## Scope

- **Phase 6A** — create a real campaign trial pack from a structured brief.
- **Phase 6B** — export image handoff artifacts and import one manually returned/generated image trial.
- **Phase 6C** — export a human-review package with contact sheet, ZIP, manifest hashes, and Discord-ready attachment paths.

## Canonical trial campaign

```text
Campaign ID: phase6-ez2fun-tainan-slow-travel-001
Brand data: EZ2Fun
Topic: Tainan slow travel weekend route
Preset: travel_tourism
Platforms: instagram_carousel, instagram_story, x_thread
Locale: zh-TW
Quality tier: premium
```

Brand data remains campaign data only; product code, templates, validation, and registries stay brand-neutral.

## One-command local run

Dry-run plan:

```bash
python3 scripts/phase6_real_campaign_trial.py \
  --output-root outputs/phase6-real-campaign-trial \
  --dry-run
```

Execute the local acceptance trial:

```bash
python3 scripts/phase6_real_campaign_trial.py \
  --output-root outputs/phase6-real-campaign-trial \
  --force
```

The script is an operator wrapper around existing CLI commands; it does not add provider calls or publishing behavior.

## Underlying CLI sequence

```bash
social-pack new-campaign \
  --campaign-id phase6-ez2fun-tainan-slow-travel-001 \
  --brand-name EZ2Fun \
  --topic "Tainan slow travel weekend route" \
  --preset travel_tourism \
  --platforms ig-carousel,ig-story,x-thread \
  --output outputs/phase6-real-campaign-trial/inputs/phase6-ez2fun-tainan-slow-travel-001.json \
  --force

social-pack validate outputs/phase6-real-campaign-trial/inputs/phase6-ez2fun-tainan-slow-travel-001.json
social-pack generate outputs/phase6-real-campaign-trial/inputs/phase6-ez2fun-tainan-slow-travel-001.json \
  --output-root outputs/phase6-real-campaign-trial/packs \
  --render-html \
  --force
social-pack render-png outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001 \
  --renderer pillow-placeholder
social-pack gen-contact-sheet outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001
social-pack inspect-evidence outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001
social-pack export-image-prompts outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001 \
  --format json \
  --output outputs/phase6-real-campaign-trial/handoff/phase6-ez2fun-tainan-slow-travel-001
social-pack attach-generated-image outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001 \
  --platform x_thread \
  --source outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001/renders/x_thread.png \
  --provider manual \
  --handoff-json outputs/phase6-real-campaign-trial/handoff/phase6-ez2fun-tainan-slow-travel-001/x_thread.handoff.json \
  --force
social-pack gen-contact-sheet outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001
social-pack export-zip outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001
social-pack inspect outputs/phase6-real-campaign-trial/packs/phase6-ez2fun-tainan-slow-travel-001
```

The `attach-generated-image` step uses the existing `x_thread` render as a local/manual stand-in for a reviewed image-agent return. It validates the import path and manifest/contact-sheet behavior without calling DCimage Bot or any paid provider.

## Expected outputs

```text
outputs/phase6-real-campaign-trial/
├── inputs/phase6-ez2fun-tainan-slow-travel-001.json
├── packs/
│   ├── phase6-ez2fun-tainan-slow-travel-001/
│   │   ├── QA/contact-sheet.html
│   │   ├── QA/prompt-evidence.json
│   │   ├── assets/generated/x_thread.png
│   │   ├── renders/*.png
│   │   ├── manifest.json
│   │   └── sha256.txt
│   └── phase6-ez2fun-tainan-slow-travel-001.zip
├── handoff/phase6-ez2fun-tainan-slow-travel-001/*.handoff.json
└── phase6-acceptance-summary.json
```

## Phase 6C Discord review delivery

When delivering in Discord, attach real files rather than only pasting paths:

```text
MEDIA:/absolute/path/to/contact-sheet-screenshot-or-png
MEDIA:/absolute/path/to/phase6-ez2fun-tainan-slow-travel-001.zip
```

The summary should include:

- `campaign_id`
- platforms
- prompt evidence packet count
- generated asset count
- ZIP SHA256
- `handoff_ready`
- `evidence_ready`
- non-actions
- Mac Pro M5 4TSSD backup path, once copied and verified

## Safety boundaries

- No automatic publishing
- No paid image/video generation
- No platform credential storage
- No production service changes
- No public hosting or DNS changes
- No social-platform API execution
