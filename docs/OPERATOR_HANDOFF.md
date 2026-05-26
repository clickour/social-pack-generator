# Social Pack Generator Operator Handoff

This is the consolidated operator handoff for the local-first Social Pack Generator. It summarizes the safe workflow from campaign brief to ZIP handoff, batch handoff, product/SKU reference-lock gates, and dry-run-only publishing adapter planning.

## Safety model

The system is intentionally local-first and conservative.

### Non-actions

- no provider calls unless a later explicit generation gate is approved
- no social platform publishing
- no credential storage
- no public hosting
- no production service changes

Do not add platform credentials to campaign files, manifests, docs, or generated outputs. Publishing adapters remain metadata/planning contracts only.

## Localhost-only dashboard

Start the dashboard only on localhost:

```bash
social-pack-dashboard --host 127.0.0.1 --port 8765
```

Do not bind to public interfaces. The dashboard is a thin local wrapper around CLI commands; it is not a production-hosted application.

Useful dashboard evidence commands:

```bash
python3 scripts/dashboard_browser_smoke.py --phase 16 \
  --port 8775 \
  --evidence-dir outputs/dashboard-browser-smoke-phase16
```

## Single campaign handoff

Canonical local handoff flow:

```bash
python3 social_pack/cli.py new-campaign \
  --campaign-id example-campaign-001 \
  --brand-name "Example Brand" \
  --topic "Example launch" \
  --preset travel_tourism \
  --platforms ig-carousel,x-thread \
  --output outputs/example-campaign-001.campaign.json \
  --force

python3 social_pack/cli.py validate outputs/example-campaign-001.campaign.json
python3 social_pack/cli.py generate outputs/example-campaign-001.campaign.json \
  --output-root outputs --render-html --force
python3 social_pack/cli.py render-png outputs/example-campaign-001 --renderer pillow-placeholder
python3 social_pack/cli.py gen-contact-sheet outputs/example-campaign-001
python3 social_pack/cli.py export-zip outputs/example-campaign-001 --force
python3 social_pack/cli.py inspect outputs/example-campaign-001
```

Expected final state: `handoff_ready: true`, manifest hashes present, ZIP exported, and non-actions preserved.

## Reference-lock product/SKU workflow

Use this when a product/SKU must remain visually consistent across platforms.

```bash
python3 social_pack/cli.py attach-master-image outputs/example-campaign-001 \
  --source /absolute/path/to/approved-master.png \
  --identity-lock product-sku \
  --force

python3 social_pack/cli.py render-reference-crops outputs/example-campaign-001
python3 social_pack/cli.py gen-contact-sheet outputs/example-campaign-001
python3 social_pack/cli.py inspect outputs/example-campaign-001
```

The approved master image SHA256 becomes the identity anchor. Final/premium assets should preserve product shape, packaging, decoration, ingredients, and SKU marks without blur padding as the final solution.

## Batch handoff workflow

Create a batch JSON that lists campaign paths, then run the full local handoff pipeline:

```bash
python3 social_pack/cli.py batch-run outputs/batch.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
```

`social_pack/cli.py batch-run` executes:

```text
generate → render-png → gen-contact-sheet → export-zip → inspect
```

Expected policy: `local_batch_handoff_only`.

## Publishing adapter dry-run

Phase 17A adds a publishing-adapter skeleton that plans future publishing but does not publish.

```bash
python3 social_pack/cli.py publish-dry-run outputs/example-campaign-001 \
  --platforms instagram,x,linkedin
```

Expected fields:

```text
test_mode_only
publish_ready: false
network_calls: []
credential_fields: []
```

This is a safe planning contract only. It performs no outbound platform calls and stores no credentials.

## Product/SKU consistency gate

Before product campaign handoff or future publish planning, validate product identity consistency.

Single-SKU campaign set:

```bash
python3 social_pack/cli.py validate-sku-consistency \
  outputs/pack-a outputs/pack-b \
  --mode single-sku
```

Multi-SKU campaign set:

```bash
python3 social_pack/cli.py validate-sku-consistency \
  outputs/sku-a-pack-1 outputs/sku-a-pack-2 outputs/sku-b-pack-1 \
  --mode multi-sku
```

Passing output reports `product_identity_ready: true`.

## Batch scale smoke

Run a deterministic scale smoke before larger production-like handoff work:

```bash
python3 scripts/batch_scale_smoke.py --count 10 --min-count 10 \
  --output-root outputs/phase17c-batch-scale \
  --evidence-dir outputs/phase17c-batch-scale-evidence
```

Evidence includes elapsed time, throughput, handoff-ready count, ZIP hashes, and local-only policy.

## Troubleshooting

### `inspect` is not handoff-ready

Run the missing earlier stage shown by the failed check. Common fixes:

- missing previews: rerun `generate --render-html`
- missing PNGs: rerun `render-png`
- missing contact sheet: rerun `gen-contact-sheet`
- missing ZIP/final hash: rerun `export-zip --force`

### Batch status failed

Open `outputs/_batches/<batch-id>/batch-handoff-summary.json` and inspect failed item errors. Fix the individual campaign file, then rerun `batch-run --force`.

### Product identity failed

If `validate-sku-consistency` fails, re-attach the same approved master image for all single-SKU packs, or set/group the intended SKU identity before multi-SKU validation.

### Dashboard cannot start

Confirm the dashboard is bound to `127.0.0.1`, dependencies are installed with dashboard/render extras, and the port is free. Do not switch to public binding as a workaround.

### Publishing dry-run shows blockers

That is expected. `publish-dry-run` must remain blocked until a future explicitly approved adapter implementation gate adds real platform behavior.

## Release checklist for local handoff

- Registries validate.
- Template static checks pass.
- Full tests pass.
- Browser or batch smoke evidence exists for the relevant workflow.
- ZIP hash and manifest hash are recorded.
- Mac/4TSSD or configured archive backup is written when required.
- Non-actions remain intact.

## Production preparation reference

Phase 17E production readiness planning is documented in `docs/PRODUCTION_DEPLOYMENT_PREP.md`. It is preparation only: no deploy, no public hosting, no DNS changes, no provider calls, no social platform publishing, and no credential storage.
## Phase 17F release evidence bundle

Build a local handoff bundle with:

```bash
python3 scripts/release_evidence_bundle.py --phase phase17f --output-dir outputs/phase17f-release-evidence
```

Record the returned `archive_sha256` in the final delivery note.

## Phase 28 — operator acceptance and service-level smoke

Use the final internal acceptance bundle before calling the localhost operator workflow finished:

```bash
cd /data/projects/social-pack-generator
python3 scripts/phase28_operator_acceptance.py --json
```

This service-level smoke summarizes operator acceptance across dashboard service status, localhost smoke, watchdog quiet-ok behavior, and outputs maintenance digest status. Success is reported as `acceptance_ready: true`.

Non-actions remain required: No provider calls, No social platform publishing, No credential storage, and no public hosting.
