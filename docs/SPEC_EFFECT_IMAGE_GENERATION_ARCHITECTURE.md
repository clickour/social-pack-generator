# Spec: One-step Effect Image Generation Architecture

## Objective
Add a one-step effect-image generation path to Social Pack Generator so an operator can go from an existing local pack with prompt evidence to:

1. image prompt handoff export
2. image generation via a pluggable provider adapter
3. generated image attachment back into the pack
4. raster preview preparation
5. PNG rendering
6. contact-sheet QA
7. ZIP export
8. final inspect / handoff-ready status

The goal is not to turn the dashboard into a hosted SaaS image generator. The goal is to preserve the repo's direct-output architecture while removing the operator's current manual multi-step loop.

## Assumptions
- The current pack already has prompt evidence (`QA/prompt-evidence.json`).
- The existing `attach-generated-image`, `prepare-raster-previews`, `render-png`, `gen-contact-sheet`, `export-zip`, and `inspect` commands remain the source of truth.
- A real image provider may be external, local, or bot-driven, so the generator architecture must use adapters rather than hard-code one provider.
- Local-only operation still matters for the dashboard shell; external generation should be opt-in and explicit via a provider adapter.

## Commands
Build / install:
```bash
python3 -m pip install -e '.[dashboard,render]'
```

Test:
```bash
pytest -q
```

Run dashboard:
```bash
social-pack-dashboard --host 127.0.0.1 --port 8765
```

New CLI target to add:
```bash
social-pack generate-effect-images outputs/<campaign-id> \
  --provider mock|comfyui|command \
  --platforms instagram_carousel,instagram_story \
  --handoff-output handoff \
  --generated-output generated \
  --renderer playwright \
  [--command-template 'python3 tools/generate_effect_image.py --handoff {handoff_json} --output {output_path} --provider comfyui --comfyui-endpoint 127.0.0.1:8188 --checkpoint v1-5-pruned-emaonly.safetensors'] \
  [--force]
```

Native ComfyUI provider env contract:
```bash
export SOCIAL_PACK_COMFYUI_PROVIDER_MODE=comfyui
export SOCIAL_PACK_COMFYUI_ENDPOINT=127.0.0.1:8188
export SOCIAL_PACK_COMFYUI_CHECKPOINT=v1-5-pruned-emaonly.safetensors
# optional
export SOCIAL_PACK_COMFYUI_WORKFLOW_JSON=/absolute/path/to/workflow-api.json
export SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT=tools/generate_effect_image.py
export SOCIAL_PACK_COMFYUI_TIMEOUT=120
export SOCIAL_PACK_COMFYUI_POLL_INTERVAL=0.5
```

Smoke without a live ComfyUI instance:
```bash
export SOCIAL_PACK_COMFYUI_PROVIDER_MODE=mock
```

## Project Structure
- `social_pack/cli.py` → CLI source of truth and direct-output orchestration
- `social_pack_dashboard/app.py` → dashboard API wrappers around CLI
- `web/dashboard-prototype.html` → operator UI
- `tests/` → regression tests
- `docs/` → specs, runbooks, operator references

## Code Style
Keep the dashboard thin and orchestration-heavy in the CLI.

Preferred pattern:
```python
result = run_effect_image_pipeline(
    pack_dir=Path(args.pack_dir),
    provider=args.provider,
    command_template=args.command_template,
)
emit(result)
```

Avoid duplicating pipeline logic in the dashboard backend. The dashboard should only translate JSON requests into CLI-compatible orchestration parameters.

## Testing Strategy
- Unit/regression tests for CLI orchestration and backend endpoint headers/behavior.
- Dashboard HTML regression tests for the new one-step control and required fields.
- Full `pytest -q` green before finalizing.

## Boundaries
- Always:
  - keep existing CLI commands as the underlying source of truth
  - preserve local direct-output bundle / QA / ZIP semantics
  - verify generated images match expected canvas dimensions before attachment
  - for native ComfyUI, tolerate provider-side 8px latent alignment internally but normalize the final PNG back to the requested platform canvas before attachment
  - for native ComfyUI, choose a checkpoint that actually exists in the local inventory and vary the sampler seed per invocation so repeated runs do not collapse into cache-only history records
- Ask first:
  - hard-wiring a specific commercial provider or secret format
  - enabling non-local default network calls from the dashboard shell
- Never:
  - publish to social platforms
  - store platform credentials in pack artifacts
  - break the current manual handoff path while adding one-step orchestration

## Architecture Decisions
1. **Add one orchestration command instead of replacing existing commands.**
   - `generate-effect-images` will compose the current handoff/import/QA path.
2. **Use provider adapters.**
   - `mock`: deterministic local provider for tests and demo.
   - `command`: operator-supplied local command template for real image generation.
3. **Keep generated image validation strict.**
   - The adapter must produce PNGs matching each selected platform's required canvas.
   - For ComfyUI-style latent workflows, round generation canvases to provider-compatible multiples first, then crop back to the requested handoff canvas before attachment.
   - Native ComfyUI defaults should point at a real local checkpoint, and workflow seeds must vary per invocation so rerunning the same handoff still yields attachable output instead of cache-only history.
4. **Keep dashboard as a thin wrapper.**
   - New endpoint: `POST /api/packs/generate-effect-images`
   - New UI button: one-step effect image generation.

## Success Criteria
- A single CLI command can go from prompt evidence to `handoff_ready` using generated assets.
- A single dashboard action can trigger the same orchestration path.
- The system writes handoff JSON artifacts before provider execution.
- The provider adapter output is validated, attached, rendered into previews, QA'd, zipped, and inspected.
- The `mock` adapter makes the full path testable without any external service.
- The `command` adapter allows a real local bridge script/bot wrapper to be plugged in without changing repo code again.

## Implementation Plan
### Phase 1 — CLI orchestration foundation
- add provider adapter helpers
- add handoff artifact writer helper
- add `generate-effect-images` CLI orchestration

### Phase 2 — Dashboard integration
- add request schema + endpoint
- add form fields and action button
- wire JS action to the new endpoint

### Phase 3 — Regression + docs
- add backend/HTML regression tests
- update runbook with one-step effect-image flow
- verify full test suite

## Open Questions
- Which real provider command will the operator eventually plug into `--command-template` (DCimage bridge, ComfyUI script, custom local API wrapper)?
- Should a future phase add a structured provider config file instead of a raw command template?