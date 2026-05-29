from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"


def test_dashboard_prototype_phase_5b_has_interactive_workspace_markers() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-dashboard-prototype="phase-5b-local"',
        'data-shell="dashboard-workspace"',
        'data-nav="brief"',
        'data-nav="platforms"',
        'data-nav="evidence"',
        'data-nav="qa"',
        'data-nav="handoff"',
        'data-panel="brief"',
        'data-panel="platforms"',
        'data-panel="evidence"',
        'data-panel="qa"',
        'data-panel="handoff"',
        'data-status-timeline',
        'data-pack-state="prompt_evidence_ready"',
    ]
    for marker in required:
        assert marker in html


def test_dashboard_prototype_phase_5b_maps_backend_endpoints_without_external_networks() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-endpoint="GET /health"',
        'data-endpoint="GET /api/registries"',
        'data-endpoint="POST /api/campaigns/draft"',
        'data-endpoint="POST /api/packs/bundle"',
        'data-endpoint="GET /api/packs/{campaign_id}/status"',
        "fetch('/health'",
        "fetch('/api/registries'",
    ]
    for marker in required:
        assert marker in html
    forbidden = ["https://", "http://", "cdn.", "analytics", "api" + "_key", "secret"]
    lowered = html.lower()
    for token in forbidden:
        assert token not in lowered


def test_dashboard_prototype_phase_5b_has_copyable_command_and_mock_pack_cards() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-command-action="copy"',
        'data-command="new-campaign"',
        'data-command="generate"',
        'data-command="inspect-evidence"',
        'data-command="export-image-prompts"',
        'data-pack-card="sample-travel"',
        'data-pack-card="sample-product"',
        'data-qa-card="contact-sheet"',
        'data-qa-card="generated-assets"',
    ]
    for marker in required:
        assert marker in html


def test_dashboard_prototype_phase_5c_wires_form_to_backend_operations() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-dashboard-prototype="phase-5c-local"',
        'id="campaignForm"',
        'name="campaign_id"',
        'name="brand_name"',
        'name="topic"',
        'name="preset"',
        'name="platforms"',
        'name="output_root"',
        'id="draftCampaign"',
        'id="generatePack"',
        'id="refreshStatus"',
        'id="draftResult"',
        'id="packStatus"',
        'data-live-region="dashboard-result"',
        'async function draftCampaignFromForm',
        'async function generatePackFromDraft',
        'async function refreshPackStatus',
    ]
    for marker in required:
        assert marker in html


def test_dashboard_prototype_phase_5c_uses_relative_backend_posts_and_renders_live_results() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        "fetch('/api/campaigns/draft'",
        "fetch('/api/packs/bundle'",
        "fetch(`/api/packs/${encodeURIComponent(campaignId)}/status`",
        "method: 'POST'",
        "renderRegistryOptions",
        "renderPackStatus",
        "prompt_evidence",
        "workflow_state",
    ]
    for marker in required:
        assert marker in html
    forbidden = ["https://", "http://", "cdn.", "analytics", "api" + "_key", "secret"]
    lowered = html.lower()
    for token in forbidden:
        assert token not in lowered


def test_dashboard_prototype_exposes_one_step_effect_image_controls() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'id="generateEffectImages"',
        'name="effect_image_provider"',
        'name="effect_command_template"',
        "runPackAction('generate-effect-images')",
        "/api/packs/generate-effect-images",
        "field.effectImageProvider",
        "field.effectCommandTemplate",
        "action.generateEffectImages",
        "tools/generate_effect_image.py --handoff {handoff_json} --output {output_path} --provider comfyui",
        "command (bridge / ComfyUI)",
        '--comfyui-endpoint 127.0.0.1:8188',
        '<option value=\"comfyui\">comfyui</option>',
    ]
    for marker in required:
        assert marker in html


def test_dashboard_prototype_surfaces_beginner_friendly_comfyui_default_guidance() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'id="effectProviderHint"',
        'data-i18n="evidence.effectProviderHint"',
        'id="effectCommandTemplateHelp"',
        'data-i18n="evidence.effectCommandTemplateHelp"',
        'v1-5-pruned-emaonly.safetensors',
        'Recommended local default',
        '127.0.0.1:8188',
    ]
    for marker in required:
        assert marker in html


def test_dashboard_prototype_syncs_effect_provider_hint_and_command_template() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'function defaultComfyuiCommandTemplate()',
        'function syncEffectImageProviderGuidance()',
        "document.querySelector('select[name=\"effect_image_provider\"]')?.addEventListener('change', syncEffectImageProviderGuidance);",
        'syncEffectImageProviderGuidance();',
        "effectProviderHint",
        "effectCommandTemplateHelp",
    ]
    for marker in required:
        assert marker in html


def test_dashboard_prototype_fetches_backend_effect_image_status_and_blocks_unready_comfyui_runs() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'id="effectProviderBackendStatus"',
        'data-endpoint="GET /api/providers/effect-image-status"',
        "fetch('/api/providers/effect-image-status'",
        'async function refreshEffectImageProviderStatus()',
        'async function preflightEffectImageProviderSelection()',
        'effectProviderBackendStatus',
        'provider_status',
        'if (!preflight.ok) return renderActionResult(\'evidenceResult\', preflight);',
    ]
    for marker in required:
        assert marker in html


def test_dashboard_prototype_derives_campaign_path_from_live_campaign_id() -> None:
    html = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'name="campaign_path" value=""',
        'function derivedCampaignPath(outputRoot, campaignId)',
        'function syncCampaignPathField()',
        'const campaignPath = syncCampaignPathField() || derivedCampaignPath(outputRoot, campaignId);',
        'document.querySelector(\'input[name="campaign_id"]\')?.addEventListener(\'input\', syncCampaignPathField);',
        'document.querySelector(\'input[name="output_root"]\')?.addEventListener(\'input\', syncCampaignPathField);',
        'syncCampaignPathField();',
    ]
    for marker in required:
        assert marker in html

    forbidden = [
        'name="campaign_path" value="outputs/dashboard-live-001.campaign.json"',
        'String(data.get(\'campaign_path\') || `${outputRoot}/${campaignId}.campaign.json`).trim();',
    ]
    for marker in forbidden:
        assert marker not in html
