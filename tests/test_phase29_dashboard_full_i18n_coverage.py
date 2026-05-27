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
    "action.generatePack",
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
