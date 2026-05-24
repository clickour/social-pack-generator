# Spec: Social Pack Generator Open Architecture

## Objective

Build an open, industry-agnostic generator that converts a campaign brief into high-quality social media asset packs. The system must support many business categories rather than a single brand, and it must be able to add platform adapters in a controlled way.

## Success Criteria for Step 1

- The repository no longer uses a brand-specific product identity.
- `campaign.schema.json` supports open industry/category presets and custom categories.
- Prompt settings expose at least 5 content categories and 5 visual style choices.
- Image and video requests include premium quality controls: resolution class, art direction, composition, lighting, typography, safe areas, negative constraints, and QA gates.
- Platform support is represented as adapter contracts, not hard-coded publishing actions.
- Example campaign validates as JSON.

## Commands

Current verification commands:

```bash
python3 -m json.tool campaign.schema.json >/tmp/campaign.schema.validated.json
python3 -m json.tool examples/campaign.example.json >/tmp/campaign.example.validated.json
git diff --staged --stat
git status --short --branch
```

Future commands:

```bash
social-pack validate examples/campaign.example.json
social-pack generate examples/campaign.example.json --quality premium
```

## Project Structure

```text
campaign.schema.json           JSON schema for campaign briefs
examples/                      Example campaign briefs
docs/SPEC.md                   Product and architecture spec
docs/ROADMAP.md                Implementation roadmap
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
