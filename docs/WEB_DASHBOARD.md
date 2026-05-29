# Web Dashboard Phase 4 Plan

## Contract-first local UI

Phase 4 starts with a local, static dashboard prototype before any service, account, or network integration. The dashboard must mirror the existing CLI workflow and registry contracts rather than inventing a separate product model.

The first slice is intentionally documentation plus a static HTML prototype:

- keep campaign and platform choices registry-driven;
- preview commands and handoff artifacts that already exist in the CLI;
- show QA state and local safety boundaries before any future backend;
- avoid platform account actions, credential fields, provider calls, or public hosting.

## Primary workflow panels

1. **Campaign brief form**
   - captures campaign id, brand/workspace name, industry/preset, topic, audience, offer, CTA, language, and tone;
   - maps to `social-pack new-campaign` and `campaign.schema.json`;
   - keeps brands as data, not template logic.

2. **Platform selection from registries**
   - displays platform aliases, adapters, canvases, and template ids from `presets/platform-aliases.json` and `templates/template-registry.json`;
   - reserves adapter media requirements from `contracts/platform-adapters.json` for future UI validation;
   - does not hard-code platform canvas metadata in frontend code.

3. **Prompt evidence preview**
   - reads the shape produced by `QA/prompt-evidence.json`;
   - surfaces image generation prompt, negative prompt, alt text, must-show, must-avoid, and source metadata;
   - mirrors `social-pack inspect-evidence` before handoff.

4. **Reference image attach workflow**
   - models the product/SKU same-source path before provider handoff;
   - maps to `social-pack attach-master-image` and `social-pack render-reference-crops`;
   - shows crop policy, platform-native final requirement, and no-blur-padding final gate.

5. **QA contact sheet viewer**
   - links rendered PNGs, reference crops, generated assets, dimensions, SHA256 snippets, and contact-sheet status;
   - mirrors `social-pack gen-contact-sheet` and `social-pack inspect` output.

6. **Export handoff controls**
   - exposes safe artifact handoff actions only: JSON/DCimage command export, ZIP export, and local inspection;
   - maps to `social-pack export-image-prompts`, `social-pack export-zip`, and `social-pack inspect`;
   - requires later approval before any service-backed action is implemented.

## Safety non-actions

- No provider calls.
- No social platform publishing.
- No credential storage.
- No production service changes.
- No public hosting or DNS changes.
- No paid image/video generation.

## Prototype artifact

The initial static prototype is:

```text
web/dashboard-prototype.html
```

It is a local review artifact only. It contains inline HTML/CSS, no external scripts, no CDN references, no analytics, no network calls, and no secret-like fields. It should be opened directly from disk for design and workflow review.

## Phase 5A localhost-only FastAPI shell

The next implementation slice adds a localhost-only FastAPI shell while preserving the CLI as the source of truth:

```bash
python3 -m pip install -e '.[dashboard]'
social-pack-dashboard --host 127.0.0.1 --port 8765
```

Available local endpoints:

```text
GET  /health
GET  /api/registries
POST /api/campaigns/draft
POST /api/packs/generate
GET  /api/packs/{campaign_id}/status
```

The shell reads repo registries, wraps existing `social-pack` CLI commands, and reports manifest / prompt-evidence status for generated packs. It is a localhost-only FastAPI shell: `--host` values other than `127.0.0.1` are rejected.

Safety boundary remains unchanged:

- No provider calls.
- No social platform publishing.
- No credential storage.
- No production service changes.
- No public hosting or DNS changes.

## Phase 5B static UI polish

The static prototype now has an interactive workspace shell:

- left-side section navigation for Brief, Platforms, Evidence, QA, and Handoff;
- pack status timeline from draft through final inspect;
- endpoint cards for the localhost backend shell;
- copyable CLI commands for users who stay in terminal mode;
- sample pack cards for travel and product/reference-lock workflows;
- QA cards for contact sheet and generated asset review;
- relative `fetch('/health')` and `fetch('/api/registries')` checks that gracefully fall back to static review mode when opened directly from disk.

It still contains no external network references and should not be treated as a public web app.

## Phase 5C live local operation flow

The prototype now wires its form controls to the localhost backend:

- `Draft campaign` posts the form payload to `POST /api/campaigns/draft`;
- `Generate pack` posts the drafted campaign path to `POST /api/packs/generate`;
- `Refresh status` reads `GET /api/packs/{campaign_id}/status` and renders `workflow_state` plus prompt-evidence packet count;
- registry load calls `GET /api/registries` and fills preset/platform controls from repo JSON data;
- `GET /` in the FastAPI shell serves the same static prototype, so the dashboard can be opened through the local backend without a separate frontend server.

All browser calls are still relative localhost calls and retain the same no-provider/no-publishing/no-credential boundary.

## Phase 10A → 10E connected local dashboard workflow

Phase 10 turns the dashboard from a draft/generate shell into a full local operator workflow while keeping the CLI as the source of truth.

### Phase 10A — workflow map

The UI maps the complete handoff chain: brief draft → generate → inspect evidence → export prompts → attach generated image → `prepare-raster-previews` → render → contact sheet → `export-zip` → `inspect`. This is a workflow map only; it does not add provider calls or publishing.

### Phase 10B — backend endpoints

The localhost FastAPI shell exposes thin wrappers around existing CLI commands:

```text
POST /api/packs/inspect-evidence
POST /api/packs/export-image-prompts
POST /api/packs/attach-generated-image
POST /api/packs/prepare-raster-previews
POST /api/packs/render-png
POST /api/packs/contact-sheet
POST /api/packs/export-zip
POST /api/packs/inspect
GET  /api/packs/{campaign_id}/artifact?kind=contact_sheet|manifest|zip
```

### Phase 10C — connected frontend controls

The prototype adds local buttons for evidence inspection, prompt export, generated-image import, raster-preview preparation, PNG render, contact-sheet generation, ZIP export, and final inspect. All calls use relative localhost paths and preserve the existing `social-pack-dashboard --host 127.0.0.1 --port 8765` launch command.

### Phase 10D — QA viewer

The QA panel links the local contact sheet, manifest JSON, ZIP artifact, and latest inspect result. The contact sheet can be viewed in an iframe served by the local artifact endpoint.

### Phase 10E — ZIP handoff

The handoff panel runs `export-zip`, then `inspect`, then exposes a ZIP download link for manual Discord/Telegram delivery. ZIP download is local only; the dashboard never uploads, publishes, or stores platform credentials.

### Phase 10F — effect-image provider preflight

The Evidence panel now performs a localhost-only effect-image provider preflight before a live ComfyUI run:

```text
GET /api/providers/effect-image-status
```

The backend reports the verified local defaults (`127.0.0.1:8188`, `v1-5-pruned-emaonly.safetensors`), bridge mode, and a lightweight `/system_stats` reachability probe. The frontend uses that response to:

- show beginner-friendly provider status inline;
- auto-confirm when native ComfyUI is reachable;
- block `Generate effect images` when the operator selected `comfyui` but the backend is still in mock mode, misconfigured, or unreachable.

This preflight does **not** generate images. It stays inside localhost and preserves the same no-publishing / no-credential / no-production-change boundary.

Safety boundary for every Phase 10 slice:

- no provider calls
- no social platform publishing
- no credential storage
- no production service changes
- no public hosting or DNS changes

## Phase 13 — reference-lock dashboard gate

Phase 13 connects the product/SKU reference-lock workflow to the same localhost dashboard without changing the CLI source of truth.

Added local endpoint wrappers:

```text
POST /api/packs/attach-master-image
POST /api/packs/render-reference-crops
```

The UI exposes `attach-master-image` for approved master/reference images and `render-reference-crops` for local same-source crop previews. Status now reports `reference-lock` progress with `reference_locked` and `reference_crops_ready` workflow states before final raster/template/ZIP handoff.

Safety boundary for Phase 13 remains:

- no provider calls
- no social platform publishing
- no credential storage
- no production service changes
- no public hosting or DNS changes

## Future implementation gates

After this prototype is accepted, a later Phase 4 slice can choose one of these implementation paths:

1. **Static dashboard shell** — read local fixture JSON files and preview pack artifacts.
2. **Local FastAPI/Flask wrapper** — call existing CLI commands behind localhost-only endpoints.
3. **Desktop/Tauri wrapper** — package the local workflow without public exposure.

All paths must continue to preserve the existing CLI as the source of truth and keep provider/platform actions behind explicit future gates.

## Phase 15A — Batch-generate panel

The localhost dashboard now includes a Phase 15A `batch-generate` control for explicit batch JSON files. The UI remains a thin client over the CLI and never creates provider calls or platform publishing side effects.

- CLI: `social-pack batch-generate <batch.json> --output-root outputs --dry-run --render-html`
- API: `POST /api/batches/generate`
- Status: `GET /api/batches/{batch_id}/status`
- Execution policy: `local_batch_generate_only`
- Non-actions: No provider calls, No social platform publishing, no credential storage, no production service changes.

## Phase 15B — Batch-run full handoff

The dashboard exposes `POST /api/batches/run` as a thin localhost wrapper around:

```bash
social-pack batch-run <batch.json> --output-root outputs --renderer pillow-placeholder --force
```

The endpoint returns per-campaign ZIP path, final artifact hash, and handoff readiness. It preserves `local_batch_handoff_only`, No provider calls, No social platform publishing, no credential storage, and no production changes.
