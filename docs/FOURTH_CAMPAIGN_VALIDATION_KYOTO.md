# Fourth Campaign Validation — Kyoto Weekend Route

## Purpose
Add a fourth destination check to broaden confidence that the bundle-first direct-output flow is reusable across multiple local travel-route campaigns.

## Run
```bash
social-pack bundle outputs/dashboard-fourth-validation-kyoto-001.campaign.json \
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
- campaign id: `dashboard-fourth-validation-kyoto-001`
- topic: `Kyoto slow-travel weekend route`
- brand: `EZ2Fun`
- locale: `zh-TW`

## Verified artifacts
- manifest: `outputs/dashboard-fourth-validation-kyoto-001/manifest.json`
- preview: `previews/instagram_carousel.html`
- render: `renders/instagram_carousel.png`
- contact sheet: `QA/contact-sheet.html`
- zip: `outputs/dashboard-fourth-validation-kyoto-001.zip`

## Key hashes
- prompt evidence sha256: `b4371bac73b4aa720c9e902988eb3543eb11c77aa841151f0d822b9f1d123c5c`
- contact sheet sha256: `86aaf5bbe486920403aede7c35e4c4bfd7ba0ad072e90748df55f5b7be1da6fd`
- render png sha256: `00930c92b48ac5e058467746a60061b0cb408bfbf2e1333c1f0895de3313e1cf`
- final zip sha256: `b492924b4aa49e3be6ee767f5b879e3506ca0bc052b8122a760acb780a4b2810`

## Non-actions preserved
- no paid image/video generation
- no social platform publishing
- no platform credential storage
- no production service changes
- no archive copy

## Conclusion
A fourth destination/topic also completes the bundle-first local handoff path successfully, reinforcing that the current direct-output chain is reusable beyond the original smoke fixtures and multiple additional validation samples.
