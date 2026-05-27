# Spec: Direct Output Architecture for Social Pack Generator

## Objective

Build a local-first social pack system where a single validated campaign brief can be turned into a complete delivery bundle with no manual intermediate assembly.

"Direct output" means:
- one input brief produces one normalized campaign package
- the package automatically resolves presets, platform aliases, templates, and prompt evidence
- the system renders or prepares all requested platform artifacts
- the system performs deterministic QA and writes a manifest + hashes
- the system exports a ready-to-deliver bundle for Discord/local handoff

Primary user:
- an operator who wants a fast, repeatable way to generate social campaign packs without stitching together files by hand

Success looks like:
- the user can start from a compact campaign form or JSON brief
- the system can output a full pack with zero ad hoc editing
- the bundle is complete enough for human review, downstream generation, or manual publishing
- all outputs remain local-first and do not require outbound platform API calls

## Tech Stack

- Python 3.12+
- JSON Schema for campaign validation
- Pillow for image work and reference crops
- Playwright for HTML/CSS rendering when available
- FFmpeg for video assembly when applicable
- Local filesystem bundles with manifest + SHA256 verification
- systemd user service for the dashboard/runtime

Existing core files in the repo:
- `social_pack/cli.py` — campaign normalization, prompt evidence, pack assembly helpers
- `campaign.schema.json` — canonical campaign data contract
- `templates/template-registry.json` — platform template registry
- `presets/campaign-presets.json` — starter campaign presets
- `presets/platform-aliases.json` — user-facing alias resolution

## Commands

Build / validate:
```bash
pytest tests/test_phase29_dashboard_full_i18n_coverage.py tests/test_phase18_dashboard_i18n.py tests/test_dashboard_ui.py tests/test_dashboard_phase10_ui.py -q
pytest tests/test_phase17e_production_prep.py tests/test_phase17f_release_evidence_bundle.py -q
```

Campaign creation / validation:
```bash
social-pack new-campaign --campaign-id <id> --brand-name <brand> --topic <topic> --output outputs/<id>.campaign.json
social-pack validate outputs/<id>.campaign.json
```

Normalize, render, and package:
```bash
social-pack generate outputs/<id>.campaign.json
social-pack render-png outputs/<pack-dir> --renderer pillow-placeholder
social-pack gen-contact-sheet outputs/<pack-dir>
social-pack export-zip outputs/<pack-dir>
```

Inspection / prompt export:
```bash
social-pack inspect outputs/<pack-dir>
social-pack export-image-prompt outputs/<pack-dir> --platform instagram_carousel
social-pack export-image-prompts outputs/<pack-dir> --format json --output outputs/<pack-dir>/handoff
```

Service / dashboard:
```bash
systemctl --user status social-pack-dashboard.service
curl -s http://127.0.0.1:8765/
```

## Project Structure

Recommended structure for the direct-output pipeline:

```text
social_pack/
  cli.py                  # entrypoint + pack pipeline
  schema.py               # schema helpers (if split out later)
  normalize.py            # campaign normalization and alias resolution
  prompts.py              # prompt evidence generation
  templates.py            # template registry / adapter lookup
  render.py               # png/video render helpers
  qa.py                   # deterministic checks
  bundle.py               # manifest, hashes, archive, export

campaign.schema.json      # canonical campaign contract
presets/
  campaign-presets.json
  platform-aliases.json
templates/
  template-registry.json
  shared/
  platform/
prompts/
  prompt-presets.json
QA/
  reference-lock.schema.json
docs/
  ARCHITECTURE_DIRECT_OUTPUT_SPEC.md
  SOCIAL_PROMPT_STANDARDS.md
outputs/
  <campaign-id>/
    campaign.normalized.json
    QA/
    renders/
    previews/
    copy/
    manifest.json
    sha256.txt
    *.zip
```

## Code Style

Guiding principles:
- deterministic data in, deterministic bundles out
- keep normalization separate from rendering
- prefer explicit, serializable artifacts over hidden runtime state
- never store secrets in campaign files
- prefer small functions with one responsibility
- fail fast on schema or registry mismatches

Example style:

```python
def resolve_campaign_platforms(platforms_text: str | None, recommended_platforms: list[str] | None = None) -> list[dict[str, Any]]:
    aliases = load_platform_aliases()
    source_platforms = platforms_text or ",".join(recommended_platforms or ["ig-carousel", "ig-story", "x-thread"])
    tokens = [item.strip() for item in source_platforms.split(",") if item.strip()]
    adapters: list[str] = []
    unknown: list[str] = []
    for token in tokens:
        adapter = aliases.get(token)
        if adapter is None:
            unknown.append(token)
            continue
        if adapter not in adapters:
            adapters.append(adapter)
    if unknown:
        raise CliError(f"unknown platform alias(es): {', '.join(unknown)}")
    if not adapters:
        raise CliError("at least one platform must be selected")
    return [{"adapter": adapter, "delivery_mode": "asset_pack", "enabled": True} for adapter in adapters]
```

Conventions:
- use canonical adapter names internally (`instagram_carousel`, `x_thread`, etc.)
- accept friendly aliases at the boundary (`ig-carousel`, `x-thread`)
- keep user-facing copy short, plain, and non-technical
- every pack should be reproducible from its manifest and inputs

## Testing Strategy

Test layers:

1. **Schema tests**
   - campaign shape
   - preset registry shape
   - alias registry shape
   - template registry consistency

2. **Normalization tests**
   - alias resolution
   - preset selection
   - default values
   - platform deduplication and ordering

3. **Artifact tests**
   - prompt evidence contents
   - manifest contents
   - SHA256 output
   - preview render dimensions
   - reference crop dimensions

4. **Dashboard/UI tests**
   - compact first screen
   - i18n coverage
   - collapsed guide by default
   - compact workspace hierarchy

5. **Smoke tests**
   - local service reachable
   - pack generation can complete end-to-end
   - exported bundle contains required files

Verification expectations:
- all tests pass before commit
- every architecture change should have a test or smoke check
- any new platform/template must be covered by schema + registry consistency checks

## Boundaries

- **Always:**
  - validate campaign JSON before generation
  - keep all direct-output artifacts local-first
  - write manifest and SHA256 for every bundle
  - keep platform aliases, presets, and templates schema-checked
  - preserve i18n labels in the UI

- **Ask first:**
  - adding new external provider calls
  - changing output folder conventions
  - changing template registry shape
  - introducing publishing integrations
  - expanding from asset-pack output into live platform publishing

- **Never:**
  - store secrets in campaign files or manifests
  - silently skip QA gates
  - generate a pack without manifest/hashes
  - remove human review steps from claims-sensitive campaigns
  - break the local-first / no outbound-call rule

## Success Criteria

The architecture is done when all of these are true:

- a compact campaign brief can be normalized into a valid campaign JSON
- the campaign can resolve platform aliases and presets without manual editing
- the system can produce platform-specific artifacts from a single source of truth
- every pack contains:
  - normalized campaign JSON
  - prompt evidence
  - rendered previews or prepared asset placeholders
  - QA checklist / contact sheet
  - manifest.json
  - sha256.txt
- the output bundle is ready for Discord attachment or local archive handoff
- no step requires the operator to manually assemble file trees

## Open Questions

1. Should the direct-output pipeline stop at asset packs, or also generate publish-ready drafts for platforms like X/Instagram?
2. Which render path should be the default in production: Pillow placeholder, HTML/CSS + Playwright, or mixed mode?
3. Do we want a single `generate` command to both normalize and render, or a two-step `normalize` → `render` flow?
4. Should the dashboard expose the same pipeline stages explicitly, or keep them behind one primary button?

## Proposed Direct-Output Pipeline

1. **Input**
   - campaign form or `.campaign.json`

2. **Normalize**
   - fill defaults from workspace + preset
   - resolve platform aliases
   - validate schema
   - attach quality tier and language policy

3. **Plan**
   - pick templates by adapter
   - choose prompt preset
   - derive output package structure
   - determine whether reference-lock rules apply

4. **Render / Prepare**
   - generate prompt evidence
   - render previews or placeholder assets
   - build reference crops when needed
   - prepare copy files and QA artifacts

5. **QA**
   - dimension checks
   - safe-area checks
   - legibility checks
   - registry/template consistency checks
   - claims verification checklist

6. **Bundle**
   - collect artifacts
   - write manifest
   - write sha256
   - export archive or delivery folder

7. **Deliver**
   - attach bundle to Discord
   - optionally mirror to local archive path

## Architecture Goal for the UI

The dashboard should act as a thin front door to the pipeline:
- top of page = essential inputs only
- one primary action = generate the pack
- advanced controls stay collapsed or secondary
- the output story should be obvious: input → generate → QA → bundle

The UI should not feel like a configuration manual.
It should feel like a ready-to-run production tool.
