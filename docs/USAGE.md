# Social Pack Generator Usage

This guide covers the current local-operable MVP. Everything runs locally: no paid generation, no platform publishing, no credential storage, and no production service changes.

## Phase 10 dashboard handoff controls

Run the local dashboard:

```bash
python3 -m pip install -e '.[dashboard]'
social-pack-dashboard --host 127.0.0.1 --port 8765
```

Phase 10 mirrors the CLI handoff workflow in the browser while staying localhost-only. The dashboard primary action is now **Bundle pack / 一鍵直出**, which calls the same direct-output CLI entry point as `social-pack bundle`:

```text
Draft campaign → Bundle pack → Inspect evidence → Export prompts → Attach generated image → Prepare raster previews → Render PNG → Contact sheet → Export ZIP → Inspect
```

The dashboard exposes ZIP download, manifest JSON, and contact-sheet artifact links from `GET /api/packs/{campaign_id}/artifact`. These are local file responses only; no provider calls, no social platform publishing, no credential storage, no production service changes, and no public hosting are performed.

## 1. Install

From the repository root:

```bash
python3 -m pip install -e .
```

For development/test validation tools:

```bash
python3 -m pip install -e '.[dev,validate]'
```

For optional browser-accurate PNG screenshots:

```bash
python3 -m pip install -e '.[render]'
python3 -m playwright install chromium
```

## 2. Validate inputs and contracts

Validate the example campaign:

```bash
social-pack validate examples/campaign.example.json
```

Validate reserved platform adapter contracts:

```bash
social-pack validate-adapters contracts/platform-adapters.json
```

Validate cross-registry consistency for campaign presets, platform aliases, and template render metadata:

```bash
social-pack validate-registries --json
```

`validate-registries` checks that template adapters are unique, every renderable template adapter has an alias, every alias adapter has a template, and every preset `recommended_platforms` entry resolves to a known alias. It exits `1` for semantic consistency failures and `2` for malformed JSON/schema input.

Registry authoring and extension rules are documented in [`docs/REGISTRIES.md`](REGISTRIES.md).

List registered templates:

```bash
social-pack list-templates --json
```

List supported platform aliases, template ids, canvas sizes, and local render support:

```bash
social-pack list-platforms --json
```

List data-backed starter campaign presets:

```bash
social-pack list-presets --json
```

Preset and platform-alias data lives in:

```text
presets/campaign-presets.json
presets/campaign-presets.schema.json
presets/platform-aliases.json
presets/platform-aliases.schema.json
```

Create a starter campaign file:

```bash
social-pack new-campaign \
  --campaign-id my-campaign-001 \
  --brand-name "My Brand" \
  --topic "My campaign topic" \
  --preset travel_tourism \
  --output /tmp/my-campaign.json
social-pack validate /tmp/my-campaign.json
```

`new-campaign` writes a schema-valid local starter with local `asset_pack` delivery modes. It refuses to overwrite existing files unless `--force` is supplied. If `--platforms` is omitted, the preset's `recommended_platforms` are used; pass `--platforms` to override them explicitly.

Useful starter presets:

```text
b2b_saas
custom
education_courses
events_community
food_beverage
health_wellness
local_services
real_estate
retail_ecommerce
travel_tourism
```

Supported v0.1 platform aliases are data-backed in `presets/platform-aliases.json`:

```text
facebook-post / fb-post / facebook_post
ig-carousel / instagram-carousel / instagram_carousel
ig-story / instagram-story / instagram_story
linkedin-document / linkedin-carousel / linkedin_document_carousel
pinterest-pin / pin / pinterest_pin
x-thread / twitter-thread / x_thread
```

Currently rendered template/canvas adapters are registry-driven from `templates/template-registry.json` (not Python constants):

```text
instagram_carousel: 1080×1350
instagram_story: 1080×1920
x_thread: 1600×900
linkedin_document_carousel: 1080×1350
facebook_post: 1200×630
pinterest_pin: 1000×1500
```

## 3. Bundle-first local handoff pack

Recommended one-shot direct-output command:

```bash
social-pack bundle examples/campaign.example.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
```

`bundle` runs the local direct-output chain in one pass:

```text
generate → render-png → gen-contact-sheet → export-zip → inspect
```

This is the same execution path used by the dashboard's **Bundle pack / 一鍵直出** action.

The lower-level scaffold command remains available for incremental/debug workflows:

```bash
social-pack generate examples/campaign.example.json \
  --output-root outputs \
  --dry-run \
  --render-html
```

This creates:

```text
outputs/local-cafe-spring-launch-001/
├── QA/qa-checklist.md
├── copy/brief-summary.md
├── previews/*.html
├── campaign.normalized.json
├── manifest.json
└── sha256.txt
```

Use `--force` only when you intentionally want to replace an existing output folder.

## 4. Attach an approved master/reference image for product consistency

For product/SKU campaigns, attach one approved master image before exporting image prompts or rendering final-quality assets. This writes `QA/reference-lock.json`, copies the source into `assets/`, updates `manifest.json`/`sha256.txt`, and injects reference-lock metadata into `QA/prompt-evidence.json`.

```bash
social-pack attach-master-image outputs/local-cafe-spring-launch-001 \
  --source /path/to/approved-master-product.png \
  --identity-lock product-sku
```

The generated crop plan is handoff metadata only. It requires same-source/reference-locked adaptation across platforms, Story-safe complete-product scaling, subject-aware crops for landscape platforms, and explicitly bans blur padding as a final output fix. It does **not** call image providers, social platforms, or archives.

After a reference lock exists, `export-image-prompt --format json` and `export-image-prompts --format json` include `reference_context`, `image_api_payload.reference_image`, and `image_api_payload.reference_crop_plan` so image agents can use the approved master image and the exact per-platform crop policy. DCimage command output also adds a human-readable reference note, but still performs no provider call locally.

When DCimage Bot or another image agent returns a reviewed PNG, attach it back to the pack manually:

```bash
social-pack attach-generated-image outputs/local-cafe-spring-launch-001 \
  --platform instagram_story \
  --source /path/to/dcimage-returned-instagram-story.png \
  --provider dcimage \
  --handoff-json /tmp/image-handoff/instagram_story.handoff.json
```

`attach-generated-image` validates that the PNG canvas matches the selected platform's template-registry dimensions before copying anything. It writes `assets/generated/<platform>.png`, updates `manifest.json` and `sha256.txt`, records the optional handoff JSON path for traceability, and keeps the same local-only non-actions: no provider calls, no publishing, no credential storage, and no production changes. After generated assets are attached, `gen-contact-sheet` includes them as “Generated Assets” QA cards and `inspect` validates their file presence, dimensions, SHA256 hashes, and non-actions before reporting handoff readiness.

To make deterministic HTML previews use attached generated rasters before browser rendering, run:

```bash
social-pack prepare-raster-previews outputs/local-cafe-spring-launch-001 \
  --platforms instagram_carousel,x_thread \
  --headline "Short route" \
  --body "Readable one-line body copy." \
  --tag "Save this"
social-pack render-png outputs/local-cafe-spring-launch-001 \
  --renderer playwright
```

`prepare-raster-previews` rewrites `previews/<platform>.html` sample-data so `image` points to `../assets/generated/<platform>.png`, sets the raster-visible `visual_style`, records `raster_preview_preparation` in the manifest, and performs no image generation or publishing. Continue with `render-png --renderer playwright` for browser-backed final PNGs.

To generate local preview crops from the approved master image and recorded crop plan:

```bash
social-pack render-reference-crops outputs/local-cafe-spring-launch-001
```

This writes `assets/reference-crops/<platform>.png`, validates PNG dimensions against each crop-plan canvas, updates `manifest.json`/`sha256.txt`, and records `no_blur_padding: true`. It validates `QA/reference-lock.json` against `QA/reference-lock.schema.json` before writing crops, so corrupted same-source policies fail before artifact mutation. Run `gen-contact-sheet` after `render-reference-crops` to include reference crop thumbnails in `QA/contact-sheet.html`; the contact sheet records `reference_crop_count`, flags hash/dimension mismatches, and shows “Reference Crops · no blur padding” cards for manual review. `social-pack inspect` also validates the reference-lock schema and each manifest-recorded crop's PNG dimensions and SHA256 hash, so tampered or missing reference crops block handoff readiness. It is a local preview/crop executor only; it does not generate new imagery or publish anything.

## 5. Render local placeholder PNGs

```bash
social-pack render-png outputs/local-cafe-spring-launch-001 \
  --renderer pillow-placeholder
```

The default renderer is deterministic and local. It reads template ids and canvas dimensions from `templates/template-registry.json`, then verifies dimensions and hashes without calling image providers.

Optional browser-accurate rendering uses the generated HTML previews as source of truth:

```bash
social-pack render-png outputs/local-cafe-spring-launch-001 \
  --renderer playwright
```

Requirements: run `generate --render-html` first and install the optional `[render]` dependencies plus Chromium. This renderer still runs locally and does not call social platforms or paid image providers.

Real-environment smoke shape:

```bash
python3 -m venv /tmp/social-pack-render-smoke
/tmp/social-pack-render-smoke/bin/python -m pip install -e '.[render]'
/tmp/social-pack-render-smoke/bin/python -m playwright install chromium
/tmp/social-pack-render-smoke/bin/social-pack generate examples/campaign.example.json --output-root /tmp/spg-outputs --dry-run --render-html
/tmp/social-pack-render-smoke/bin/social-pack render-png /tmp/spg-outputs/local-cafe-spring-launch-001 --renderer playwright
```

## 6. Generate contact sheet QA

```bash
social-pack gen-contact-sheet outputs/local-cafe-spring-launch-001
```

This writes:

```text
outputs/local-cafe-spring-launch-001/QA/contact-sheet.html
```

The contact sheet includes safe-area overlay and dimension QA.

## 7. Export a handoff ZIP

```bash
social-pack export-zip outputs/local-cafe-spring-launch-001
```

This creates:

```text
outputs/local-cafe-spring-launch-001.zip
```

The final ZIP SHA256 is written back into the pack manifest.

## 8. Inspect handoff readiness

```bash
social-pack inspect outputs/local-cafe-spring-launch-001
```

A handoff-ready pack returns `handoff_ready: true` and verifies:

- manifest exists
- HTML previews exist
- PNG renders exist
- contact sheet dimension QA passes
- ZIP hash matches manifest
- non-actions are preserved
- no publish side-effect keys are present
- no credential-like artifacts are present

## 9. One-shot smoke command

```bash
rm -rf outputs/local-cafe-spring-launch-001 outputs/local-cafe-spring-launch-001.zip
social-pack validate examples/campaign.example.json
social-pack validate-adapters contracts/platform-adapters.json
social-pack bundle examples/campaign.example.json --output-root outputs --renderer pillow-placeholder --force
# Optional for product/SKU packs after human approval of the master image:
# social-pack attach-master-image outputs/local-cafe-spring-launch-001 --source /path/to/approved-master-product.png --identity-lock product-sku
```

## 10. Safety boundaries

Current MVP non-actions:

- no paid image/video generation
- no social platform publishing
- no platform credential storage
- no production service changes
- no archive copy

Reserved adapter contract non-actions:

- no social platform publishing
- no platform credential storage
- no outbound platform API calls
- no production service changes

## 11. Editing a campaign

Copy the example campaign and update campaign data:

```bash
cp examples/campaign.example.json /tmp/my-campaign.json
$EDITOR /tmp/my-campaign.json
social-pack validate /tmp/my-campaign.json
social-pack bundle /tmp/my-campaign.json --output-root outputs --renderer pillow-placeholder --force
```

Keep credentials out of campaign files. `account_ref` may be a non-secret identifier only.
