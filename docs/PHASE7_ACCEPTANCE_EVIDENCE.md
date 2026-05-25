# Phase 7 Acceptance Evidence

This document records the acceptance evidence for the approved `Phase 7A → 7B → 7C → 7D` premium visual review pack.

## Acceptance target

```text
Premium visual review pack: platform-native generated assets imported for all selected platforms.
Campaign: phase6-ez2fun-tainan-slow-travel-001
Platforms: instagram_carousel, instagram_story, x_thread
```

## Required evidence

- platform-native visual prompts written for all platforms;
- `QA/visual-qa-criteria.md` written;
- exact-dimension generated PNG assets imported with `attach-generated-image`;
- regenerated contact sheet includes generated asset cards;
- `social-pack export-zip` succeeds;
- `social-pack inspect` reports `handoff_ready: true`;
- Contact sheet PNG SHA256 recorded;
- ZIP SHA256 recorded;
- Mac Pro M5 4TSSD backup path and SHA256SUMS hash recorded;
- Discord review delivery includes `MEDIA:/absolute/path` attachment references.

## Final evidence snapshot

Live Phase 7 run completed on `2026-05-25T13:58:01Z`.

```text
Status: PASS
Premium visual review pack: PASS
platform-native generated assets: PASS
Visual QA review: PASS
Contact sheet PNG SHA256: b585a47ee73e04fd6e21d65cf4d135e8bdf9c4a2397fbf5b198459a871d835f5
ZIP SHA256: c90ee5921a776e9a54e43f5950de98ed709b961fb2d48e4a95453f55dd3a0191
Mac Pro M5 4TSSD backup: PASS
Mac SHA256SUMS SHA256: 546f4ac87c0c440416f15e8cb516df5fa033e38c58ac61af8d5f4bcd42f15852
```

Artifacts:

```text
Generated asset staging: /data/projects/social-pack-generator/outputs/phase7-generated-assets
Pack directory: /data/projects/social-pack-generator/outputs/phase7-premium-visual-pack/packs/phase6-ez2fun-tainan-slow-travel-001
Contact sheet HTML: /data/projects/social-pack-generator/outputs/phase7-premium-visual-pack/packs/phase6-ez2fun-tainan-slow-travel-001/QA/contact-sheet.html
Contact sheet PNG: /data/projects/social-pack-generator/outputs/phase7-premium-visual-pack/packs/phase6-ez2fun-tainan-slow-travel-001/QA/contact-sheet.png
ZIP: /data/projects/social-pack-generator/outputs/phase7-premium-visual-pack/packs/phase6-ez2fun-tainan-slow-travel-001.zip
Summary JSON: /data/projects/social-pack-generator/outputs/phase7-premium-visual-pack/phase7-acceptance-summary.json
Mac Pro M5 4TSSD backup: /Volumes/4TSSD/AI/social-pack-generator/evaluations/20260525-135801-UTC-phase7-premium-visual-pack
```

Generation/import evidence:

```text
Image provider used by operator: Hermes image_generate / openai-codex gpt-image-2-medium
Generated asset dimensions: instagram_carousel 1080x1350, instagram_story 1080x1920, x_thread 1600x900
Generated asset count in inspect: 3
inspect handoff_ready: true
Vision QA observation: generated assets are platform-native, no blur padding observed, subject/travel scene visible, no obvious failures detected.
```

## Non-actions

- No automatic publishing
- No platform credential storage
- No production service changes
- No public hosting
