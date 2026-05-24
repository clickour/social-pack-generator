# EZ2Fun Social Pack Generator

Campaign Pack Generator for EZ2Fun social assets.

## Goal

Turn a structured campaign brief into platform-ready social media packs:

- Instagram Carousel: 1080×1350 PNG slides, captions, upload order, contact sheet
- Instagram Story / Reels teaser: 1080×1920 MP4, cover, overlay text
- X / Twitter Thread: 1600×900 PNG cards, thread copy, posting order

Initial delivery is intentionally human-in-the-loop:

```text
Generate → QA → Discord attachment delivery → local4090 backup → manual publish
```

## v0.1 Scope

- Campaign schema (`campaign.schema.json`)
- Reusable HTML/CSS templates
- Playwright PNG rendering
- FFmpeg MP4 rendering
- QA checks: dimensions, safe areas, contact sheets, manifest, SHA256
- Discord `MEDIA:/absolute/path` delivery
- Copy output to `F:\AI\social-assets\<campaign-id>\`

## Out of Scope for v0.1

- Auto-posting to Instagram / X
- IG Graph API
- X API
- Multi-user permissions
- Full CMS
- Production service changes

## Planned CLI

```bash
ez2fun-social-pack generate campaign.yaml \
  --platforms ig-carousel,ig-story,x-thread \
  --deliver discord \
  --copy-to-local4090
```

## Repository Status

Bootstrap repository for version management. Implementation will proceed in small reviewed increments.
