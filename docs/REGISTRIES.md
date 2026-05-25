# Registry Authoring Guide

This guide explains how to safely extend Social Pack Generator registries without adding hard-coded product logic or platform side effects.

## Registry files

The local MVP uses data-backed registries and contract files:

```text
presets/campaign-presets.json
presets/platform-aliases.json
prompts/prompt-presets.json
templates/template-registry.json
contracts/platform-adapters.json
```

Their schemas live next to them:

```text
presets/campaign-presets.schema.json
presets/platform-aliases.schema.json
prompts/prompt-presets.schema.json
templates/template-registry.schema.json
contracts/platform-adapters.schema.json
```

## Safety boundaries

- No credentials in registry files.
- No platform publishing from registry changes.
- No endpoint URLs, tokens, account secrets, or production account identifiers.
- No brand-specific product identity in templates; brand names belong in campaign data.
- No generated outputs committed from local smoke runs.

## Add or update a campaign preset

Edit:

```text
presets/campaign-presets.json
```

Each preset should define:

- `id`
- `label`
- `description`
- `defaults.industry`
- `defaults.content_category`
- `defaults.visual_style`
- `defaults.tone`
- `recommended_platforms`

Rules:

1. Keep preset ids sorted alphabetically.
2. Keep preset ids unique.
3. `recommended_platforms` must use aliases from `presets/platform-aliases.json`.
4. Presets provide starter defaults only; they must not imply posting, scheduling, credentials, or paid generation.

## Add or update a platform alias

Edit:

```text
presets/platform-aliases.json
```

Each alias maps a user-facing CLI token to an adapter:

```json
{
  "alias": "linkedin-document",
  "adapter": "linkedin_document_carousel"
}
```

Rules:

1. Keep aliases sorted alphabetically.
2. Keep aliases unique.
3. Alias adapters must have a corresponding renderable template in `templates/template-registry.json` for v0.1 local rendering.
4. Aliases do not define API credentials or publishing behavior.

## Add or update a prompt preset

Edit:

```text
prompts/prompt-presets.json
```

Each prompt preset should define:

- `id`
- `label`
- `industry`
- `content_category`
- `visual_style`
- `prompt_template`
- `must_show`
- `must_avoid`
- `source_standard`

Rules:

1. Keep prompt preset ids sorted alphabetically.
2. Keep prompt preset ids unique.
3. Use placeholders such as `[BRAND]`, `[INDUSTRY]`, `[SUBJECT]`, `[OFFER]`, and `[CTA]` instead of hard-coded client or campaign names.
4. Prompt presets are evidence inputs only; they must not call image/video providers, store credentials, or imply platform publishing.
5. `social-pack generate` uses the matching prompt preset to write `QA/prompt-evidence.json` before any paid generation step.
6. Run `social-pack inspect-evidence <pack-dir-or-evidence-json>` before handing prompt evidence to DCimage Bot or future render agents; it validates required fields, prompt registry references, prompt preset ids, unresolved placeholders, must-show/must-avoid lists, and local-only non-actions.
7. Use `social-pack export-image-prompt <pack-dir-or-evidence-json> --platform <adapter> --format dcimage` to produce a one-line `!imagine` handoff for DCimage Bot, or `--format json --output <path>` to produce a structured image API payload.
8. Use `social-pack export-image-prompts <pack-dir-or-evidence-json> --format json --output <dir>` to batch-export every verified platform packet as `image-prompt-handoff-bundle.json` plus per-platform `*.handoff.json` files. Use `--format dcimage --output <dir>` to write `dcimage-commands.txt` plus per-platform `*.imagine.txt` files. Add `--platforms instagram_carousel,x_thread` to filter the batch. This is a handoff artifact only and must not call paid image providers.

## Add or update platform adapter media requirements

Edit:

```text
contracts/platform-adapters.json
```

Each reserved adapter must define `media_requirements` for every `supported_campaign_adapters` entry. These requirements are still metadata-only; they do not enable endpoints, credentials, or publishing.

Each media requirement should define:

- `asset_kind`
- `canvas.width`
- `canvas.height`
- `canvas.format`
- `accepted_formats`
- `max_asset_size_mb`
- `crop_strategy`
- `qa_gates`

Rules:

1. `media_requirements` keys must exactly cover `supported_campaign_adapters`.
2. Include `platform_native_canvas`, `safe_area_preserved`, and `no_blur_padding_final` in `qa_gates`.
3. Use `subject_aware_crop_from_same_master` for landscape/document-style adapters and `shrink_to_fit_complete_subject_before_crop` for vertical Story/Reels/TikTok-style adapters.
4. Keep `endpoints` and `credential_fields` empty and `publish_enabled: false`.
5. Validate with `social-pack validate-adapters contracts/platform-adapters.json`.

## Add or update a template entry

Edit:

```text
templates/template-registry.json
```

Each template entry should define:

- `id`
- `name`
- `adapter`
- `canvas.width`
- `canvas.height`
- `canvas.format`
- `canvas.safe_area`
- `source.html`
- `source.css`
- `slots`
- `quality_gates`

Rules:

1. Template ids must be unique.
2. Template adapters must be unique unless a future multi-template selection policy is explicitly designed.
3. Every template adapter must have at least one alias in `presets/platform-aliases.json`.
4. `source.html` and every CSS path must exist.
5. Include required quality gates: `dimension_check`, `safe_area_check`, and `hash_manifest`.

## Checklist

Before committing any registry change, run:

```bash
social-pack validate-registries --json
python scripts/validate_templates.py
python -m pytest tests/ -q
```

Recommended full local gate:

```bash
python -m json.tool presets/campaign-presets.json >/tmp/campaign-presets.validated.json
python -m json.tool presets/platform-aliases.json >/tmp/platform-aliases.validated.json
python -m json.tool prompts/prompt-presets.json >/tmp/prompt-presets.validated.json
python -m json.tool templates/template-registry.json >/tmp/template-registry.validated.json
python -m json.tool contracts/platform-adapters.json >/tmp/platform-adapters.validated.json
python social_pack/cli.py validate-adapters contracts/platform-adapters.json
python social_pack/cli.py validate-registries --json
python social_pack/cli.py list-platforms --json
python social_pack/cli.py list-prompts --json
python social_pack/cli.py inspect-evidence /tmp/<generated-pack-dir>
python social_pack/cli.py export-image-prompt /tmp/<generated-pack-dir> --platform instagram_carousel --format json --output /tmp/image-handoff.json
python social_pack/cli.py export-image-prompts /tmp/<generated-pack-dir> --format json --output /tmp/image-handoff/
python scripts/validate_templates.py
python -m pytest tests/ -q
```

## What `validate-registries` checks

```text
template_adapters_unique
template_adapters_have_aliases
alias_adapters_have_templates
recommended_platforms_resolve
```

Exit codes:

```text
0 = all registry consistency checks pass
1 = semantic registry consistency failure
2 = malformed JSON, schema validation failure, or CLI error
```

## CI

The repository CI workflow is:

```text
.github/workflows/ci.yml
```

It runs JSON syntax checks, CLI contract checks, `validate-registries`, static template checks, Python compile checks, pytest, and whitespace-safe diff checks on pushes and pull requests targeting `main`.
