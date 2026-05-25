# Phase 8 Raster Template Runbook

This runbook covers `Phase 8A → 8B → 8C → 8D`: taking the Phase 7 generated raster artwork and recomposing it into deterministic platform templates with browser-rendered outputs.

## Scope

- **Phase 8A** — add the raster-backed template render harness and acceptance docs.
- **Phase 8B** — rewrite preview payloads so each platform uses its own `assets/generated/<platform>.png` hero raster, then run `social-pack render-png --renderer playwright`.
- **Phase 8C** — regenerate contact sheet, export ZIP, inspect readiness, and prepare Discord `MEDIA:/absolute/path` review artifacts.
- **Phase 8D** — run final gates, record evidence, archive to Mac Pro M5 4TSSD, commit, push.

## Why this phase exists

Phase 7 proved the generated assets are platform-native and importable. Phase 8 proves the actual deterministic templates render those rasters visibly behind controlled text, instead of delivering placeholder renders plus separate generated asset cards. Renderer: Playwright.

## Dry run

```bash
python3 scripts/phase8_raster_template_review.py \
  --output-root outputs/phase8-raster-template-review \
  --dry-run
```

## Live run

```bash
python3 scripts/phase8_raster_template_review.py \
  --output-root outputs/phase8-raster-template-review \
  --force
```

The script copies the Phase 7 pack, rewrites each preview JSON payload to point to the pack-local generated raster, switches the visual style to the explicit image-backed watercolor rendering path, runs `render-png --renderer playwright`, regenerates contact sheet QA, exports ZIP, and runs `inspect`.

## Expected review artifacts

```text
outputs/phase8-raster-template-review/
├── packs/
│   ├── phase6-ez2fun-tainan-slow-travel-001/
│   │   ├── previews/*.html
│   │   ├── renders/*.png
│   │   ├── assets/generated/*.png
│   │   ├── QA/contact-sheet.html
│   │   ├── QA/contact-sheet.png
│   │   ├── manifest.json
│   │   └── sha256.txt
│   └── phase6-ez2fun-tainan-slow-travel-001.zip
└── phase8-acceptance-summary.json
```

## Discord delivery

Attach these review artifacts:

```text
MEDIA:/absolute/path/to/QA/contact-sheet.png
MEDIA:/absolute/path/to/phase6-ez2fun-tainan-slow-travel-001.zip
```

## QA expectations

- Rendered platform PNGs visibly include the generated raster artwork.
- Text remains deterministic and readable from the template.
- No blur padding final output.
- Contact sheet and `inspect` pass.
- Vision QA confirms no obvious raster-hidden/template-placeholder regression.

## Safety boundaries

- No image generation
- No automatic publishing
- No platform credential storage
- No production service changes
- No public hosting
