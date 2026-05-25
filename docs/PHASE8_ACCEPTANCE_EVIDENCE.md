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

To be updated after the live Phase 8 run:

```text
Status: pending live run
Raster-backed template review pack: pending
Rendered platform PNG SHA256: pending
Vision QA: pending
ZIP SHA256: pending
Mac Pro M5 4TSSD backup: pending
```

## Non-actions

- No image generation
- No automatic publishing
- No platform credential storage
- No production service changes
- No public hosting
