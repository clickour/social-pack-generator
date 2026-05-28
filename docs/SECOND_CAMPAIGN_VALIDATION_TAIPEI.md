# Second Campaign Validation — Taipei Weekend Route

## Purpose
Validate that the bundle-first direct-output flow is reusable on a second campaign/topic, not only the original smoke fixtures.

## Run
```bash
social-pack bundle outputs/dashboard-second-validation-taipei-001.campaign.json \
  --output-root outputs \
  --renderer pillow-placeholder \
  --force
```

## Result
- status: `ok: true`
- summary: `pass`
- handoff_ready: `true`
- execution_policy: `local_direct_output_only`
- selected platform: `instagram_carousel`

## Campaign
- campaign id: `dashboard-second-validation-taipei-001`
- topic: `Taipei weekend route for first-time visitors`
- brand: `EZ2Fun`
- locale: `zh-TW`

## Verified artifacts
- manifest: `outputs/dashboard-second-validation-taipei-001/manifest.json`
- preview: `previews/instagram_carousel.html`
- render: `renders/instagram_carousel.png`
- contact sheet: `QA/contact-sheet.html`
- zip: `outputs/dashboard-second-validation-taipei-001.zip`

## Key hashes
- prompt evidence sha256: `f0873561ed3f1276e086d1cfa3ff9bd2380384a475dba536e039defaa2ac7333`
- contact sheet sha256: `59301cabc3503b6360100075fff8e2ed7278d039b309f9a23aa46de0e3a4b9a2`
- render png sha256: `00930c92b48ac5e058467746a60061b0cb408bfbf2e1333c1f0895de3313e1cf`
- final zip sha256: `9188ba5b47bcf87d1edd7370ebe22f77f6d7a847b4299cbbc08773a8de4b8bb6`

## Non-actions preserved
- no paid image/video generation
- no social platform publishing
- no platform credential storage
- no production service changes
- no archive copy

## Conclusion
The bundle-first chain remains reusable beyond the original smoke campaign set. A second destination/topic can complete the full local handoff path and produce a valid manifest, PNG render, contact sheet, and ZIP artifact without provider or publishing side effects.
