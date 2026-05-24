# Roadmap

## v0.1 — Local CLI Pack Generator

1. Define campaign schema and examples.
2. Extract reusable platform templates from existing Western Platform Pack PoC.
3. Implement CLI command:
   - `generate campaign.yaml`
   - platform selection
   - output directory creation
4. Render assets:
   - HTML/CSS as source of truth
   - Playwright screenshots for PNG
   - FFmpeg for MP4
5. QA and delivery:
   - dimensions and safe-area checks
   - contact sheet
   - manifest + SHA256
   - Discord attachment delivery
   - local4090 backup copy

## v0.2 — Template Library

- Add template registry.
- Support more layouts and destinations.
- Add brand/style presets.

## v0.3 — Review UI

- Lightweight local review interface.
- Approve/reject/regenerate per slide.

## Later

- Optional publishing integrations only after stable local QA and human approval.
