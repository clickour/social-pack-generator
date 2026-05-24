# Spec: Social Pack Generator Open Architecture

## Objective

Build an open, industry-agnostic generator that converts a campaign brief into high-quality social media asset packs. The system must support many business categories rather than a single brand, and it must be able to add platform adapters in a controlled way.

## Success Criteria for Step 1–5 Local MVP

- The repository no longer uses a brand-specific product identity.
- `campaign.schema.json` supports open industry/category presets and custom categories.
- Prompt settings expose at least 5 content categories and 5 visual style choices.
- Image and video requests include premium quality controls: resolution class, art direction, composition, lighting, typography, safe areas, negative constraints, and QA gates.
- Platform support is represented as adapter contracts, not hard-coded publishing actions.
- `contracts/platform-adapters.json` reserves v0.2 adapter metadata for Instagram, X, LinkedIn, and TikTok without credentials, endpoints, outbound calls, or publish implementation.
- `contracts/platform-adapters.schema.json` plus `social-pack validate-adapters` provide schema and semantic safety gates for reserved adapters.
- `social-pack validate-registries` provides cross-registry gates for campaign presets, platform aliases, and template render metadata.
- Template registry defines reusable platform templates with canvas, safe area, slots, sources, and QA gates.
- `pyproject.toml` package metadata exposes the installable `social-pack` console script with Pillow as a runtime dependency for the default placeholder PNG renderer.
- Local CLI validates campaign files, lists templates, lists supported platforms, lists data-backed campaign presets, creates schema-valid starter campaigns from data-backed presets and platform aliases, uses preset `recommended_platforms` when `--platforms` is omitted, generates deterministic output folders, writes manifest/checksums, can render HTML previews, can render dimensioned placeholder PNGs from registry-driven template/canvas metadata for pipeline validation, can optionally render browser-accurate PNG screenshots with Playwright, can generate a contact sheet with PNG dimension QA, can export a local ZIP handoff archive with final SHA256, and can inspect a pack for handoff readiness.
- Installed CLI acceptance covers the full local pipeline: `validate → generate → render-png → gen-contact-sheet → export-zip`.
- Publishing-like delivery modes are blocked unless explicitly acknowledged; even then, no real platform API calls are made by the local CLI.
- Example campaign validates as JSON.
- GitHub Actions CI runs local-only quality gates on pushes and pull requests to `main` without secrets, deployment, publishing, or paid/browser install steps.
- Registry authoring is documented in `docs/REGISTRIES.md`.
- Remote CI follow-through records the exact required check name `Local quality gates`; branch protection policy is documented in `.github/BRANCH_PROTECTION.md` and `.github/branch-protection-main.json`; `scripts/apply_branch_protection.py` provides a dry-run-first apply helper; `docs/CI.md` documents CI troubleshooting.

## Commands

Current verification commands:

```bash
python3 -m json.tool campaign.schema.json >/tmp/campaign.schema.validated.json
python3 -m json.tool examples/campaign.example.json >/tmp/campaign.example.validated.json
python3 -m pip install -e .
social-pack validate examples/campaign.example.json
python3 -m pip install -e '.[dev,validate]'
python3 scripts/validate_templates.py
python3 scripts/apply_branch_protection.py --repo clickour/social-pack-generator
python3 -m pytest tests/ -q
python3 social_pack/cli.py validate examples/campaign.example.json
python3 social_pack/cli.py validate-adapters contracts/platform-adapters.json
python3 social_pack/cli.py validate-registries --json
python3 social_pack/cli.py list-templates --json
python3 social_pack/cli.py list-platforms --json
python3 social_pack/cli.py list-presets --json
python3 social_pack/cli.py new-campaign --campaign-id my-campaign-001 --brand-name "My Brand" --topic "My topic" --preset travel_tourism --platforms ig-carousel,x-thread --output /tmp/my-campaign.json
python3 social_pack/cli.py generate examples/campaign.example.json --output-root outputs --dry-run --render-html --force
python3 social_pack/cli.py render-png outputs/local-cafe-spring-launch-001 --renderer pillow-placeholder
# Optional after installing `.[render]` and Chromium:
python3 social_pack/cli.py render-png outputs/local-cafe-spring-launch-001 --renderer playwright
python3 social_pack/cli.py gen-contact-sheet outputs/local-cafe-spring-launch-001
python3 social_pack/cli.py export-zip outputs/local-cafe-spring-launch-001
python3 social_pack/cli.py inspect outputs/local-cafe-spring-launch-001
git diff --staged --stat
git status --short --branch
```

Future commands:

```bash
social-pack render-png outputs/<campaign-id>
social-pack gen-contact-sheet outputs/<campaign-id>
social-pack export-zip outputs/<campaign-id>
social-pack inspect outputs/<campaign-id>
social-pack render-video outputs/<campaign-id>
social-pack deliver outputs/<campaign-id> --target discord --requires-approval
```

## Project Structure

```text
campaign.schema.json           JSON schema for campaign briefs
contracts/platform-adapters.schema.json JSON schema for reserved adapter contracts
contracts/platform-adapters.json Reserved v0.2 platform adapter metadata contracts
presets/campaign-presets.schema.json JSON schema for starter campaign presets
presets/campaign-presets.json Data-backed starter campaign presets
presets/platform-aliases.schema.json JSON schema for new-campaign platform aliases
presets/platform-aliases.json Data-backed platform alias registry
pyproject.toml                 Python package metadata and `social-pack` console script
social_pack/cli.py             Local CLI for validate/validate-adapters/validate-registries/list-templates/list-platforms/list-presets/new-campaign/generate/render-png/gen-contact-sheet/export-zip/inspect
scripts/validate_templates.py  Static schema/template invariant checks
scripts/apply_branch_protection.py Dry-run-first helper for applying `.github/branch-protection-main.json` via GitHub API
templates/                     Template registry, HTML/CSS sources, sample placeholder assets
examples/                      Example campaign briefs and template payloads
tests/                         Pytest coverage for CLI behavior and safety gates
docs/SPEC.md                   Product and architecture spec
docs/ROADMAP.md                Implementation roadmap
docs/USAGE.md                  Local MVP operating instructions
docs/CI.md                     CI troubleshooting and branch protection apply helper notes
docs/REGISTRIES.md             Registry authoring guide and extension checklist
docs/PLATFORM_ADAPTERS.md      Adapter contract boundaries and future implementation gates
docs/TEMPLATE_ARCHITECTURE.md  Template extraction architecture
.github/workflows/ci.yml       GitHub Actions local quality gates
.github/BRANCH_PROTECTION.md   Branch protection policy and remote CI evidence
.github/branch-protection-main.json Machine-readable branch protection policy
README.md                      Overview and usage direction
```

## Boundaries

Always:

- Keep the core system brand-neutral.
- Treat platforms as adapters.
- Validate campaign inputs before rendering.
- Preserve human review and QA artifacts.
- Use highest-quality defaults for final image/video packs.

Ask first:

- Enabling auto-publishing.
- Adding paid model calls.
- Storing platform credentials.
- Changing public deployment or service state.

Never:

- Commit secrets.
- Hard-code a single customer/brand as the product name.
- Publish to external social platforms without explicit approval.
- Lower image/video quality silently to save cost without marking draft mode.

## Open Questions

- Final CLI package name: current working name is `social-pack`.
- First target implementation language/package layout.
- Which platform adapter should be implemented first after local generation.
