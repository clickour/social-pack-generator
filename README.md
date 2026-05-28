# Social Pack Generator

[![CI](https://github.com/clickour/social-pack-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/clickour/social-pack-generator/actions/workflows/ci.yml)

Open, industry-agnostic campaign pack generator for high-quality social media assets.

## Product Direction

This project is **not tied to a single brand**. It is designed as an open architecture that can support many industries, teams, and campaign types:

- Travel and tourism
- Food and beverage
- Retail and ecommerce
- Education and courses
- Real estate and local services
- Healthcare and wellness
- Events and communities
- B2B / SaaS / professional services

The system turns a structured campaign brief into platform-ready social packs: images, short videos, copy, posting order, QA artifacts, manifest, and checksums.

## Architecture Principles

1. **Open vertical architecture** — industry/category presets are data, not hard-coded product logic.
2. **Platform adapters** — Instagram, X, TikTok, YouTube Shorts, Facebook, LinkedIn, Pinterest, LINE, Discord, Telegram, and future channels can be added via adapters.
3. **Template engine first** — HTML/CSS remains the source of truth for deterministic layouts; image/video models are used as asset sources, not unreviewed final truth.
4. **Adapter contracts before implementation** — reserved platform adapters are metadata-only until future approval gates add credentials and network calls.
5. **Highest quality media standard** — prompt presets must include explicit art direction, composition, lighting, typography, rendering, upscaling, safe-area, and QA requirements.
6. **Human-in-the-loop delivery** — v0.1 generates and verifies asset packs; publishing integrations remain optional and gated.

## v0.1 Scope

- `campaign.schema.json` for open campaign briefs
- Industry/category choices and extensible custom categories
- Prompt system with at least five built-in content categories and at least five visual style choices
- Media quality standards for image, video, typography, captions, and delivery artifacts
- Platform adapter contracts for reasonable social-platform integration
- Data-backed campaign preset and platform-alias registries, including preset `recommended_platforms`
- Template registry and first reusable editorial HTML/CSS template family
- Example campaign briefs

## Local CLI

Install locally from the repository root:

```bash
python3 -m pip install -e .
```

For development and tests, install optional validation/test tools with `python3 -m pip install -e '.[dev,validate]'`.
For browser-accurate screenshots, install optional Playwright support with `python3 -m pip install -e '.[render]' && python3 -m playwright install chromium`.
For the localhost-only dashboard shell, install optional dashboard support with `python3 -m pip install -e '.[dashboard]'`, then run `social-pack-dashboard --host 127.0.0.1 --port 8765`. The dashboard primary action is now **Bundle pack / 一鍵直出**, which calls the same direct-output CLI entry point as `social-pack bundle`. Phase 10 expands the localhost-only dashboard into connected operator controls for inspect evidence, prompt export, attach generated images, raster preview preparation, render/contact-sheet QA, ZIP download, and final inspect. Phase 11/Phase 12 add a full dashboard handoff browser smoke via `python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877`, freezing the local UI path through ZIP handoff without provider calls or publishing. Use a dedicated smoke port such as `8877` whenever `8765` is already occupied by the persistent dashboard service.
Phase 5D browser smoke and Phase 5F end-state evidence are documented in the dashboard runbook/evidence docs below.

Full usage instructions are in [`docs/USAGE.md`](docs/USAGE.md). Consolidated operator handoff is in [`docs/OPERATOR_HANDOFF.md`](docs/OPERATOR_HANDOFF.md). Registry extension rules are in [`docs/REGISTRIES.md`](docs/REGISTRIES.md). Brand-neutral prompt/copy/QA standards are in [`docs/SOCIAL_PROMPT_STANDARDS.md`](docs/SOCIAL_PROMPT_STANDARDS.md). Phase 4/5 dashboard planning is in [`docs/WEB_DASHBOARD.md`](docs/WEB_DASHBOARD.md), with operator handoff in [`docs/DASHBOARD_OPERATOR_RUNBOOK.md`](docs/DASHBOARD_OPERATOR_RUNBOOK.md), acceptance evidence in [`docs/DASHBOARD_ACCEPTANCE_EVIDENCE.md`](docs/DASHBOARD_ACCEPTANCE_EVIDENCE.md), and a local prototype at [`web/dashboard-prototype.html`](web/dashboard-prototype.html). Phase 6 real campaign trial operations are in [`docs/PHASE6_REAL_CAMPAIGN_RUNBOOK.md`](docs/PHASE6_REAL_CAMPAIGN_RUNBOOK.md), with acceptance evidence in [`docs/PHASE6_ACCEPTANCE_EVIDENCE.md`](docs/PHASE6_ACCEPTANCE_EVIDENCE.md). Phase 7 premium visual review operations are in [`docs/PHASE7_PREMIUM_VISUAL_RUNBOOK.md`](docs/PHASE7_PREMIUM_VISUAL_RUNBOOK.md), with acceptance evidence in [`docs/PHASE7_ACCEPTANCE_EVIDENCE.md`](docs/PHASE7_ACCEPTANCE_EVIDENCE.md). Phase 8 raster-backed template review operations are in [`docs/PHASE8_RASTER_TEMPLATE_RUNBOOK.md`](docs/PHASE8_RASTER_TEMPLATE_RUNBOOK.md), with acceptance evidence in [`docs/PHASE8_ACCEPTANCE_EVIDENCE.md`](docs/PHASE8_ACCEPTANCE_EVIDENCE.md). CI troubleshooting is in [`docs/CI.md`](docs/CI.md). The local quality-gate workflow is [`.github/workflows/ci.yml`](.github/workflows/ci.yml); branch protection policy/evidence is in [`.github/BRANCH_PROTECTION.md`](.github/BRANCH_PROTECTION.md).

Then run:

```bash
social-pack validate examples/campaign.example.json
social-pack validate-adapters contracts/platform-adapters.json
social-pack validate-registries --json
social-pack list-templates --json
social-pack list-platforms --json
social-pack list-presets --json
social-pack list-prompts --json
social-pack new-campaign \
  --campaign-id my-campaign-001 \
  --brand-name "My Brand" \
  --topic "My campaign topic" \
  --preset travel_tourism \
  --platforms ig-carousel,x-thread \
  --output /tmp/my-campaign.json
social-pack generate examples/campaign.example.json \
  --output-root outputs \
  --dry-run \
  --render-html
social-pack bundle examples/campaign.example.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
social-pack render-png outputs/local-cafe-spring-launch-001 \
  --renderer pillow-placeholder
social-pack gen-contact-sheet outputs/local-cafe-spring-launch-001
social-pack export-zip outputs/local-cafe-spring-launch-001
social-pack inspect-evidence outputs/local-cafe-spring-launch-001
social-pack export-image-prompt outputs/local-cafe-spring-launch-001 \
  --platform instagram_carousel \
  --format dcimage
social-pack export-image-prompt outputs/local-cafe-spring-launch-001 \
  --platform instagram_carousel \
  --format json \
  --output /tmp/instagram-carousel-image-handoff.json
social-pack export-image-prompts outputs/local-cafe-spring-launch-001 \
  --format json \
  --output /tmp/image-handoff/
social-pack export-image-prompts outputs/local-cafe-spring-launch-001 \
  --platforms instagram_carousel,x_thread \
  --format dcimage \
  --output /tmp/dcimage-handoff/
social-pack attach-generated-image outputs/local-cafe-spring-launch-001 \
  --platform instagram_carousel \
  --source /path/to/dcimage-returned-instagram-carousel.png \
  --provider dcimage \
  --handoff-json /tmp/image-handoff/instagram_carousel.handoff.json
social-pack prepare-raster-previews outputs/local-cafe-spring-launch-001 \
  --platforms instagram_carousel,x_thread \
  --headline "Short route" \
  --body "Readable one-line body copy." \
  --tag "Save this"
social-pack render-png outputs/local-cafe-spring-launch-001 \
  --renderer playwright
social-pack attach-master-image outputs/local-cafe-spring-launch-001 \
  --source /path/to/approved-master-product.png \
  --identity-lock product-sku
social-pack render-reference-crops outputs/local-cafe-spring-launch-001
social-pack inspect outputs/local-cafe-spring-launch-001
```

Direct script execution also remains available for development, e.g. `python3 social_pack/cli.py validate examples/campaign.example.json`.

Generated local packs and handoff archives include:

```text
outputs/
├── <campaign-id>.zip
└── <campaign-id>/
├── QA/qa-checklist.md
├── QA/prompt-evidence.json
├── QA/contact-sheet.html
├── copy/brief-summary.md
├── previews/*.html
├── renders/*.png
├── campaign.normalized.json
├── manifest.json
└── sha256.txt
```

Current CLI intentionally creates a local scaffold, HTML previews, prompt evidence packets, dimensioned placeholder PNGs or opt-in Playwright screenshots, an HTML contact sheet with dimension QA and a safe-area overlay, a local ZIP handoff archive with a final SHA256 hash, an `inspect-evidence` traceability report for `QA/prompt-evidence.json`, `export-image-prompt` single-platform handoff output, `export-image-prompts` multi-platform JSON/DCimage handoff bundles for DCimage Bot or image API agents, `attach-generated-image` manual import of DCimage/image-agent returned PNGs with platform-native dimension checks, manifest/SHA256 tracking, contact-sheet Generated Assets cards, and inspect tamper detection, `prepare-raster-previews` preview-payload rewriting so attached generated rasters become deterministic template backgrounds before Playwright rendering, `attach-master-image` reference-lock metadata for same-source product/SKU crops, reference-aware image handoff payloads that include the master image and per-platform crop plan, `render-reference-crops` local master-image crop previews, and an `inspect` readiness report that verifies the pack is safe to hand off. `social-pack bundle` is the bundle-first wrapper for the direct-output chain (`generate → render-png → gen-contact-sheet → export-zip → inspect`) and is the same path used by the dashboard's **Bundle pack / 一鍵直出** action. Render metadata is registry-driven from `templates/template-registry.json`; `contracts/platform-adapters.json` records reserved per-adapter media requirements such as platform-native canvas, accepted formats, crop strategy, max asset size, and local QA gates while still declaring no endpoints or credential fields; `list-platforms` shows aliases, template ids, canvas sizes, and render support; `list-prompts` shows industry prompt presets used by `QA/prompt-evidence.json`; `validate-registries` checks cross-registry consistency before generation. MP4 composition, remote archive copy, and platform publishing remain later gated steps.

## v0.1 Non-goals

- No automatic public posting by default
- No production account actions without explicit adapter credentials and approval
- No paid image/video generation unless explicitly configured and approved
- No brand-specific hard-coding

## Repository Status

Initial version-management repository. Current work: schema-first open architecture.
