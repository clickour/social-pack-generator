# Final Public Announcement — Bundle-first Dashboard Milestone

Social Pack Generator 的 **bundle-first dashboard milestone** 已正式完成並推上 `main`。

這次不是只把功能做出來，而是把整條 operator path、驗證鏈、文件鏈、公告鏈一起收斂完成，讓後續不管是內部操作、驗證、交接，還是對外說明，都有一致版本可以引用。

## 這次完成了什麼

### 核心操作路徑統一
現在 Social Pack Generator 的主要本地直出流程已經統一為：

`generate → render-png → gen-contact-sheet → export-zip → inspect`

對應入口也已經對齊：
- CLI：`social-pack bundle`
- Dashboard：`Bundle pack / 一鍵直出 / パック直出`
- API：`POST /api/packs/bundle`

### 驗證鏈完成
本輪已完成並凍結的 dashboard smoke：
- Phase 11 — full handoff PASS
- Phase 14 — reference lock PASS
- Phase 16 — batch handoff PASS
- Phase 27 — cleanup apply PASS

完整回歸：
- `pytest -q` → `231 passed`

### 可重用性不只停留在 smoke fixtures
bundle-first flow 另外在三個額外 destination/topic sample 上再次跑通：
- Taipei weekend route
- Tainan food and old-town weekend route
- Kyoto slow-travel weekend route

三組額外驗證都成功產出：
- manifest
- preview HTML
- rendered PNG
- contact sheet
- ZIP artifact

這代表目前的 bundle-first 路徑不是只對測試 fixture 成立，而是已經能在多個旅遊主題 sample 上穩定重用。

## 這輪實際修掉的問題
- hidden input 導致 Playwright `page.fill()` timeout → 改為 `page.evaluate(...)`
- Phase 14 不再依賴不穩定的 `workflow_state` label → 改驗證 payload `reference_lock.exists` / `reference_lock.crop_count`
- smoke 與常駐 dashboard service `127.0.0.1:8765` port 衝突 → 改用 dedicated ports `8877–8880`
- runbook / tests / milestone 文案 drift → 全部回收對齊到 bundle-first 語意

## 操作提醒
常駐 dashboard service 仍是：
- `127.0.0.1:8765`

建議 smoke ports：
- Phase 11 → `8877`
- Phase 14 → `8878`
- Phase 16 → `8879`
- Phase 27 → `8880`

## 邊界不變
這個 milestone 仍然明確維持 local-only：
- no provider calls
- no social platform publishing
- no credential storage
- no public hosting
- no production DNS changes
- no production service rollout beyond the existing localhost dashboard service

## 目前已可引用的正式文件
- `docs/DASHBOARD_ACCEPTANCE_EVIDENCE.md`
- `docs/BUNDLE_FIRST_MILESTONE_SUMMARY.md`
- `docs/PR_BODY_BUNDLE_FIRST_READY.md`
- `docs/RELEASE_NOTES_BUNDLE_FIRST_FINAL.md`
- `docs/FINAL_PUBLIC_ANNOUNCEMENT_BUNDLE_FIRST.md`

## 一句話版本
Social Pack Generator 的 bundle-first dashboard milestone 已封版：CLI / Dashboard / API / docs / evidence / release notes 全對齊，231 tests PASS，Phase 11/14/16/27 smoke 全 PASS，並已在 Taipei / Tainan / Kyoto 三個額外 sample 上證明流程可重用，同時維持 local-only 邊界不變。
