# Discord Thread Announcement — Bundle-first Dashboard Milestone

## Short version
Social Pack Generator 的 **bundle-first dashboard milestone** 已完成並推上 `main`。

### 這次完成了什麼
- CLI：`social-pack bundle`
- Dashboard：`Bundle pack / 一鍵直出`
- API：`POST /api/packs/bundle`
- 文件與 acceptance evidence 全部同步更新

### 驗證結果
- Phase 11 — PASS
- Phase 14 — PASS
- Phase 16 — PASS
- Phase 27 — PASS
- 主回歸：`231/231` passing
- 額外 reusable samples：Taipei / Tainan / Kyoto — PASS

### 這輪順手修掉的問題
- hidden input 導致 Playwright `page.fill()` timeout → 改 `page.evaluate(...)`
- Phase 14 不能再只看 `workflow_state` label → 改驗證 payload `reference_lock.exists` / `crop_count`
- smoke 與常駐 dashboard `8765` port 衝突 → 改 dedicated ports `8877–8880`

### 操作提醒
常駐 dashboard service 還是：`127.0.0.1:8765`

建議 smoke commands：
```bash
python3 scripts/dashboard_browser_smoke.py --phase 11 --port 8877
python3 scripts/dashboard_browser_smoke.py --phase 14 --port 8878
python3 scripts/dashboard_browser_smoke.py --phase 16 --port 8879
python3 scripts/dashboard_browser_smoke.py --phase 27 --port 8880
```

### 邊界不變
目前仍是 local-only：
- 無 provider calls
- 無自動發文
- 無 public hosting
- 無 credential rollout

### 目前可看的文件
- `docs/DASHBOARD_ACCEPTANCE_EVIDENCE.md`
- `docs/BUNDLE_FIRST_MILESTONE_SUMMARY.md`
- `docs/PR_BUNDLE_FIRST_MILESTONE.md`

## Ultra-short version
bundle-first dashboard milestone 已完成：CLI / Dashboard / API / docs / evidence 全對齊，`231/231` tests PASS，Phase 11/14/16/27 smoke 全 PASS，Taipei / Tainan / Kyoto reuse validations 全 PASS，dedicated ports 改為 8877–8880，local-only 邊界維持不變。
