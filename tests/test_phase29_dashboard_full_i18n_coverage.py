from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"


REQUIRED_I18N_KEYS = [
    # Framework/navigation
    "nav.brief",
    "nav.platforms",
    "nav.evidence",
    "nav.qa",
    "nav.handoff",
    "timeline.briefDraft",
    "timeline.packGenerated",
    "timeline.promptEvidence",
    "timeline.generatedAssets",
    "timeline.finalInspect",
    "guide.eyebrow",
    "guide.title",
    "guide.body",
    "guide.step1",
    "guide.step2",
    "guide.step3",
    "guide.step4",
    "brief.description",
    "brief.advancedSummary",
    "brief.advancedDescription",
    # Brief panel
    "brief.eyebrow",
    "brief.title",
    "brief.description",
    "field.campaignId",
    "field.brandName",
    "field.preset",
    "field.topic",
    "action.draftCampaign",
    "action.bundlePack",
    "action.refreshStatus",
    "draftEndpoint.title",
    "draftEndpoint.description",
    "draftEndpoint.waiting",
    "copyCommand.title",
    "copyCommand.description",
    # Platform / evidence / QA / handoff framework copy
    "platforms.eyebrow",
    "platforms.title",
    "platforms.registryTitle",
    "platforms.registryDescription",
    "platforms.canvasTitle",
    "platforms.canvasDescription",
    "evidence.eyebrow",
    "evidence.title",
    "evidence.travelTitle",
    "evidence.travelDescription",
    "evidence.productTitle",
    "evidence.productDescription",
    "evidence.commandsTitle",
    "evidence.connectedTitle",
    "evidence.connectedDescription",
    "evidence.effectProviderHint",
    "evidence.effectCommandTemplateHelp",
    "evidence.effectProviderBackendStatusWaiting",
    "qa.eyebrow",
    "qa.title",
    "qa.contactSheetTitle",
    "qa.contactSheetDescription",
    "qa.generatedAssetsTitle",
    "qa.generatedAssetsDescription",
    "qa.viewerTitle",
    "qa.viewerDescription",
    "qa.artifactViewersTitle",
    "qa.artifactViewersDescription",
    "handoff.eyebrow",
    "handoff.title",
    "handoff.healthTitle",
    "handoff.healthDescription",
    "handoff.maintenanceTitle",
    "handoff.maintenanceDescription",
    "handoff.internalOpsTitle",
    "handoff.internalOpsDescription",
    "handoff.generateTitle",
    "handoff.generateDescription",
    "handoff.statusTitle",
    "handoff.statusDescription",
    "handoff.batchTitle",
    "handoff.batchDescription",
    "handoff.zipTitle",
    "handoff.zipDescription",

    "field.masterImagePath",
    "field.identityLock",
    "field.handoffOutput",
    "field.generatedPlatform",
    "field.generatedImagePath",
    "field.renderer",
    "field.rasterPlatform",
    "field.maintenanceOutputRoot",
    "field.maxAgeDays",
    "field.cleanupCandidateIds",
    "field.cleanupEvidenceOutput",
    "field.batchFilePath",
    "field.batchId",
    "action.attachMasterImage",
    "action.renderReferenceCrops",
    "action.inspectEvidence",
    "action.exportPrompts",
    "action.attachGeneratedImage",
    "action.prepareRasterPreviews",
    "action.renderPng",
    "action.generateContactSheet",
    "action.refreshOutputsMaintenance",
    "action.applyOutputsCleanup",
    "action.generateBatch",
    "action.refreshBatchStatus",
    "action.exportZip",
    "action.inspectPack",
    "result.evidenceWaiting",
    "result.qaWaiting",
    "result.outputsMaintenanceWaiting",
    "result.batchWaiting",
    "result.inspectWaiting",
    "handoff.explicitApproval",
    "footer.localOnly",
]


def test_phase29_full_dashboard_framework_uses_i18n_keys() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    for key in REQUIRED_I18N_KEYS:
        assert f'data-i18n="{key}"' in text, key


def test_phase29_full_dashboard_i18n_has_zh_en_ja_values_for_required_keys() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    for lang in ["'zh-TW'", "ja", "en"]:
        section_start = text.index(f"{lang}: {{")
        section_end = text.index("      }", section_start)
        section = text[section_start:section_end]
        for key in REQUIRED_I18N_KEYS:
            assert f"'{key}':" in section, f"{lang} missing {key}"


def test_phase29_beginner_guide_section_exists_and_is_numbered() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    assert 'data-i18n="guide.title"' in text
    assert 'data-i18n="guide.step1"' in text
    assert 'data-i18n="guide.step4"' in text
    assert 'aria-label="Beginner step-by-step guide"' in text
    assert '<div class="beginner-steps compact-steps">' in text
    assert '<p class="quick-start-inline"' not in text
    assert '<input type="hidden" name="output_root"' in text
    assert '<input type="hidden" name="campaign_path"' in text
    assert 'placeholder="my-first-campaign"' in text
    assert 'class="primary"' in text
    assert '<details class="advanced-settings">' in text
    assert 'data-i18n="brief.advancedSummary"' in text
    assert 'data-i18n="brief.advancedDescription"' in text


def test_phase29_only_brief_panel_is_visible_on_first_load() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    assert 'section[data-panel] { display: none; }' in text
    assert 'section[data-panel].active { display: block; }' in text
    assert 'data-panel="brief" class="active"' in text
    for panel in ['platforms', 'evidence', 'qa', 'handoff']:
        assert f'data-panel="{panel}"' in text
        assert f'data-panel="{panel}" class="active"' not in text


def test_phase29_workspace_tabs_are_horizontal_and_compact() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    assert 'class="section-tabs compact-tabs"' in text
    assert 'nav.section-tabs.compact-tabs { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px;' in text
    assert 'nav.section-tabs.compact-tabs button {' in text
    assert 'padding: 9px 10px;' in text
    assert '.hero { border-radius: 26px; padding: 20px; min-height: 160px;' in text


def test_phase29_workspace_panel_is_compact() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    assert '.panel-head { display: flex; gap: 12px; align-items: start; justify-content: space-between; margin: 4px 4px 10px; }' in text
    assert '.status { display: grid; grid-template-columns: repeat(5, 1fr); gap: 5px; margin: 10px 0; }' in text
    assert '.status span { border-radius: 14px; border: 1px solid rgba(247,198,110,0.2); padding: 8px 10px; color: var(--muted); background: rgba(0,0,0,0.18); font-size: 11px; }' in text
    assert '.card, .endpoint, .pack-card, .qa-card { border-radius: 22px; padding: 14px; min-height: 150px; position: relative; overflow: hidden; }' in text
    assert '.field-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px; margin-top: 10px; }' in text
    assert '.fake-field, input, select, textarea { border-radius: 14px; border: 1px solid rgba(255,255,255,0.1); padding: 10px; color: var(--ink); background: rgba(255,255,255,0.035); font: inherit; font-size: 12px; width: 100%; }' in text
    assert 'textarea { min-height: 72px; resize: vertical; }' in text
    assert '.actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }' in text
    assert '.actions button { border: 0; border-radius: 14px; background: var(--gold); color: #241405; padding: 9px 12px; font-weight: 700; cursor: pointer; }' in text


def test_phase29_top_intro_is_more_compact() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    assert '.beginner-guide { border-radius: 28px; padding: 12px 14px; margin: 0 0 10px;' in text
    assert '.beginner-guide p { margin: 0 0 8px; }' in text
    assert '.compact-steps div { border: 1px solid rgba(247,198,110,0.18); border-radius: 16px; padding: 10px;' in text
    assert '.compact-steps strong { display: block; color: var(--gold); margin-bottom: 4px;' in text
    assert '.compact-steps span { display: block; color: var(--muted); font-size: 12px; line-height: 1.38; }' in text


def test_phase29_hero_is_not_overly_tall() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    assert 'margin-bottom: 12px;' in text
    assert '.hero { border-radius: 26px; padding: 20px; min-height: 160px; position: relative; overflow: hidden; }' in text
    assert 'h1 { max-width: 760px; margin: 0; font-size: clamp(34px, 4.8vw, 64px); line-height: 0.94; letter-spacing: -0.07em; }' in text
    assert '.hero p { max-width: 630px; margin: 12px 0 0; }' in text


def test_phase29_guardrail_is_compact_info_strip() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    assert '.guardrail { border-radius: 28px; padding: 12px 14px; }' in text
    assert '.guardrail strong { color: var(--coral); }' in text
    assert '.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }' in text
    assert '.chip { border: 1px solid var(--line); border-radius: 999px; padding: 5px 8px; color: var(--ink); background: rgba(255,255,255,0.045); font-size: 11px; }' in text
    assert '.status-line { color: var(--aqua); font-family: "Courier New", monospace; font-size: 11px; margin-top: 6px; }' in text


def test_phase29_beginner_guide_is_collapsed_by_default() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    assert '<details class="beginner-guide compact" aria-label="Beginner step-by-step guide">' in text
    assert '<summary class="guide-summary">' in text
    assert 'data-i18n="guide.eyebrow"' in text
    assert '<div class="guide-body">' in text
    assert '<details class="beginner-guide compact" aria-label="Beginner step-by-step guide" open>' not in text
