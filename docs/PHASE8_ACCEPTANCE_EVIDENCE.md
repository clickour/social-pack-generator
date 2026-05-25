# Phase 8 Acceptance Evidence

This document records acceptance evidence for `Phase 8A → 8B → 8C → 8D` raster-backed deterministic template review.

## Acceptance target

```text
Raster-backed template review pack: generated platform rasters are visible inside deterministic HTML/CSS template renders.
Campaign: phase6-ez2fun-tainan-slow-travel-001
Platforms: instagram_carousel, instagram_story, x_thread
Renderer: Playwright
```

## Required evidence

- preview payloads rewritten to pack-local generated rasters;
- `social-pack render-png --renderer playwright` renders 3 platform PNGs;
- rendered platform PNG SHA256 values recorded;
- contact sheet HTML and PNG created;
- Vision QA checks raster visibility and crop quality;
- ZIP SHA256 recorded;
- `social-pack inspect` reports `handoff_ready: true`;
- Mac Pro M5 4TSSD backup path and SHA256SUMS hash recorded;
- Discord review delivery includes `MEDIA:/absolute/path` attachment references.

## Final evidence snapshot

Live Phase 8 run completed on `2026-05-25T14:24:50Z`.

```text
Status: PASS
Raster-backed template review pack: PASS
Rendered platform PNG SHA256:
- instagram_carousel: cef23eb22b7b973d0c96ef185009b8f066ff2d4237873dc03881e16c38f83586
- instagram_story: c2c0165a74fdd94a7903a10aa0c8b07388a04a5caf2654d173541c8b5fb10133
- x_thread: c648def5b01d177b2823465dbe34ed510af428d99c8fb21af5534e57a0038a65
Vision QA: PASS
Contact sheet PNG SHA256: 1a1730f06622c50be8c58b3600b61cc266e88324e74fcbefa5635850555995dd
ZIP SHA256: 1b85fe7b8c4668285390c562c8f0b581646def2a6d3ef67ae4e46feead41620a
Mac Pro M5 4TSSD backup: PASS
Mac SHA256SUMS SHA256: 0490e66fc33202d1b59abf1f9540f2d3fa0cd905bfee8b9ee92b8863897ab10d
```

Artifacts:

```text
Pack directory: /data/projects/social-pack-generator/outputs/phase8-raster-template-review/packs/phase6-ez2fun-tainan-slow-travel-001
Contact sheet HTML: /data/projects/social-pack-generator/outputs/phase8-raster-template-review/packs/phase6-ez2fun-tainan-slow-travel-001/QA/contact-sheet.html
Contact sheet PNG: /data/projects/social-pack-generator/outputs/phase8-raster-template-review/packs/phase6-ez2fun-tainan-slow-travel-001/QA/contact-sheet.png
ZIP: /data/projects/social-pack-generator/outputs/phase8-raster-template-review/packs/phase6-ez2fun-tainan-slow-travel-001.zip
Summary JSON: /data/projects/social-pack-generator/outputs/phase8-raster-template-review/phase8-acceptance-summary.json
Mac Pro M5 4TSSD backup: /Volumes/4TSSD/AI/social-pack-generator/evaluations/20260525-142450-UTC-phase8-raster-template-review
```

Vision QA observation:

```text
Rendered platform PNGs visibly include generated raster artwork behind deterministic text; no placeholder-only/background-only failure; no blur padding visible; template text readable.
```

## Non-actions

- No image generation
- No automatic publishing
- No platform credential storage
- No production service changes
- No public hosting
