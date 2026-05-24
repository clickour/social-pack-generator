# Template Architecture v0.1

## Purpose

Template extraction turns a one-off campaign proof of concept into reusable, brand-neutral platform templates.

The current source of truth is:

```text
HTML/CSS template → Playwright screenshot → PNG frame/card → optional FFmpeg MP4 → QA artifacts
```

No social-platform publishing is performed in this step.

## Design Rules

- The product is `Social Pack Generator`; client brand names are campaign data.
- Templates must not hard-code a customer, industry, destination, or CTA.
- Text is rendered deterministically in HTML/CSS whenever exact text matters.
- Image/video model output is treated as source material or candidate art, not unverified final layout.
- All templates must define canvas size, safe area, required slots, and quality gates.

## Current Template Family

The first extracted family is `editorial-card`:

| Template ID | Adapter | Canvas | Output |
|---|---:|---:|---|
| `editorial-x-thread-card` | `x_thread` | 1600×900 | PNG |
| `editorial-instagram-carousel-card` | `instagram_carousel` | 1080×1350 | PNG |
| `editorial-instagram-story-frame` | `instagram_story` | 1080×1920 | PNG frame |

The story frame template is intentionally a frame source. A later render step can turn multiple frames into an H.264 MP4.

## Slot Contract

Common slots:

```json
{
  "brand_name": "Client brand label",
  "kicker": "Section label",
  "headline": "Main message",
  "body": "Supporting sentence",
  "tag": "CTA or metadata pill",
  "image": "Approved source image or generated candidate"
}
```

## Quality Standard

Every final image pack should include:

- `dimension_check`
- `safe_area_check`
- `legibility_check` or `caption_legibility_check`
- `contact_sheet_review` or `thumbnail_review`
- `hash_manifest`

Premium or hero output should also include vision QA before delivery.

## Explicit Non-actions

This step does **not**:

- call any paid image/video generation provider;
- publish to Instagram, X, TikTok, YouTube, Facebook, LinkedIn, LINE, Discord, or Telegram;
- store platform credentials;
- change any production service;
- copy generated assets to an archive.
