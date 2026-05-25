# Phase 7 Premium Visual Runbook

This runbook covers the approved `Phase 7A → 7B → 7C → 7D` chain: moving the Phase 6 local acceptance pack from placeholder/manual stand-in imagery into a premium visual review package.

## Scope

- **Phase 7A** — write platform-native visual prompts and visual QA criteria.
- **Phase 7B** — import platform-native generated assets for Instagram carousel, Instagram story, and X thread using `attach-generated-image`.
- **Phase 7C** — regenerate contact sheet, export ZIP, and prepare Discord review delivery with `MEDIA:/absolute/path` files.
- **Phase 7D** — final gates, evidence, Mac Pro M5 4TSSD backup, commit, push.

## Visual requirements

- Every platform must use a platform-native canvas: 1080×1350, 1080×1920, or 1600×900.
- Final outputs must use **no blur padding**.
- Subject must be complete and dominant; no empty-sky, head-top, wall-only, prop-only, or background-only crops.
- Readable text/logos must not be generated into the raster image. HTML/CSS templates control exact copy.
- Visual style is premium hand-painted Taiwanese travel editorial watercolor, not SVG line art, corporate vector, or sterile map-grid art.

## Dry run

```bash
python3 scripts/phase7_premium_visual_pack.py \
  --output-root outputs/phase7-premium-visual-pack \
  --dry-run
```

## Generated image staging

Put exact-dimension PNGs here before running the assembly script:

```text
outputs/phase7-generated-assets/
├── instagram_carousel.png  # 1080x1350
├── instagram_story.png     # 1080x1920
└── x_thread.png            # 1600x900
```

These images may come from DCimageBot, Hero4090AI, or another approved image agent. The local assembly script does not publish to social platforms and does not store credentials.

## Assembly command

```bash
python3 scripts/phase7_premium_visual_pack.py \
  --output-root outputs/phase7-premium-visual-pack \
  --generated-assets-dir outputs/phase7-generated-assets \
  --force
```

The script copies the Phase 6 pack, writes platform-native visual prompt handoff files, writes `QA/visual-qa-criteria.md`, imports generated assets with `social-pack attach-generated-image`, regenerates contact sheet QA, exports ZIP, and runs `social-pack inspect`.

## Discord review delivery

Attach these, not only paths:

```text
MEDIA:/absolute/path/to/QA/contact-sheet.png
MEDIA:/absolute/path/to/phase6-ez2fun-tainan-slow-travel-001.zip
```

Include the ZIP SHA256, contact-sheet PNG SHA256, `handoff_ready`, generated asset count, and Mac 4TSSD backup path in the message.

## Safety boundaries

- No automatic publishing
- No platform credential storage
- No production service changes
- No public hosting
- No social-platform API execution
