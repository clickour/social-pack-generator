from __future__ import annotations

import argparse
import contextlib
import hashlib
import html
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from shlex import quote as shell_quote
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
NON_ACTIONS = [
    "no paid image/video generation",
    "no social platform publishing",
    "no platform credential storage",
    "no production service changes",
    "no archive copy",
]
PUBLISH_MODES = {"scheduled_post", "publish_requires_approval"}
REQUIRED_PLATFORM_ADAPTERS = ["instagram", "x", "linkedin", "tiktok"]
ADAPTER_NON_ACTIONS = [
    "no social platform publishing",
    "no platform credential storage",
    "no outbound platform API calls",
    "no production service changes",
]
RASTER_PREVIEW_NON_ACTIONS = [
    "no image generation",
    "no social platform publishing",
    "no platform credential storage",
    "no production service changes",
    "no public hosting",
]
ADAPTER_INTERFACE_METHODS = {"validate_pack", "prepare_payload", "dry_run", "publish"}
READ_ONLY_ADAPTER_METHODS = ["validate_pack", "prepare_payload", "dry_run"]
class CliError(Exception):
    pass


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def emit(payload: dict[str, Any], *, stream: Any | None = None) -> None:
    if stream is None:
        stream = sys.stdout
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=stream)


def validate_jsonschema(instance: Any, schema: Any, label: str) -> None:
    try:
        import jsonschema  # type: ignore
    except Exception:
        return
    try:
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.validate(instance=instance, schema=schema)
    except Exception as exc:  # jsonschema.ValidationError or SchemaError
        raise CliError(f"{label} failed schema validation: {exc}") from exc


def validate_campaign(path: Path) -> dict[str, Any]:
    campaign = load_json(path)
    schema = load_json(ROOT / "campaign.schema.json")
    validate_jsonschema(campaign, schema, "campaign")
    return campaign


def load_registry() -> dict[str, Any]:
    registry = load_json(ROOT / "templates" / "template-registry.json")
    schema = load_json(ROOT / "templates" / "template-registry.schema.json")
    validate_jsonschema(registry, schema, "template registry")
    return registry


def templates_by_adapter(registry: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {template["adapter"]: template for template in registry.get("templates", [])}


def png_canvas_by_adapter(registry: dict[str, Any]) -> dict[str, tuple[int, int]]:
    canvases: dict[str, tuple[int, int]] = {}
    for template in registry.get("templates", []):
        canvas = template["canvas"]
        if canvas.get("format") == "png":
            canvases[template["adapter"]] = (canvas["width"], canvas["height"])
    return canvases


def load_campaign_presets() -> dict[str, dict[str, Any]]:
    registry = load_json(ROOT / "presets" / "campaign-presets.json")
    schema = load_json(ROOT / "presets" / "campaign-presets.schema.json")
    validate_jsonschema(registry, schema, "campaign presets")
    presets = registry.get("presets", [])
    preset_ids = [item["id"] for item in presets]
    if preset_ids != sorted(preset_ids):
        raise CliError("campaign presets must be sorted by id")
    if len(preset_ids) != len(set(preset_ids)):
        raise CliError("campaign preset ids must be unique")
    return {item["id"]: item for item in presets}


def load_platform_aliases() -> dict[str, str]:
    registry = load_json(ROOT / "presets" / "platform-aliases.json")
    schema = load_json(ROOT / "presets" / "platform-aliases.schema.json")
    validate_jsonschema(registry, schema, "platform aliases")
    aliases = registry.get("aliases", [])
    alias_ids = [item["alias"] for item in aliases]
    if alias_ids != sorted(alias_ids):
        raise CliError("platform aliases must be sorted by alias")
    if len(alias_ids) != len(set(alias_ids)):
        raise CliError("platform aliases must be unique")
    return {item["alias"]: item["adapter"] for item in aliases}


def load_prompt_presets() -> dict[str, dict[str, Any]]:
    registry = load_json(ROOT / "prompts" / "prompt-presets.json")
    schema = load_json(ROOT / "prompts" / "prompt-presets.schema.json")
    validate_jsonschema(registry, schema, "prompt presets")
    prompts = registry.get("prompts", [])
    prompt_ids = [item["id"] for item in prompts]
    if prompt_ids != sorted(prompt_ids):
        raise CliError("prompt preset ids must be sorted by id")
    if len(prompt_ids) != len(set(prompt_ids)):
        raise CliError("prompt preset ids must be unique")
    return {item["id"]: item for item in prompts}


def load_reference_lock_schema() -> dict[str, Any]:
    return load_json(ROOT / "QA" / "reference-lock.schema.json")


def validate_reference_lock(reference_lock: dict[str, Any]) -> None:
    validate_jsonschema(reference_lock, load_reference_lock_schema(), "reference lock schema validation")


def prompt_preset_for_campaign(campaign: dict[str, Any]) -> dict[str, Any] | None:
    presets = load_prompt_presets()
    workspace = campaign["workspace"]
    profile = campaign["prompt_profile"]
    candidates = [
        workspace.get("industry"),
        profile.get("content_category"),
        profile.get("visual_style"),
    ]
    for candidate in candidates:
        if candidate in presets:
            return presets[candidate]
    for preset in presets.values():
        if preset["industry"] == workspace.get("industry"):
            return preset
    return None


def pass_check(check_id: str, details: str) -> dict[str, str]:
    return {"id": check_id, "status": "pass", "details": details}


def fail_check(check_id: str, details: str) -> dict[str, str]:
    return {"id": check_id, "status": "fail", "details": details}


def validate_registry_consistency() -> list[dict[str, str]]:
    registry = load_registry()
    aliases = load_platform_aliases()
    presets = load_campaign_presets()
    templates = registry.get("templates", [])
    template_adapters = [template["adapter"] for template in templates]
    template_adapter_set = set(template_adapters)
    alias_adapter_set = set(aliases.values())

    checks: list[dict[str, str]] = []
    duplicate_template_adapters = sorted({adapter for adapter in template_adapters if template_adapters.count(adapter) > 1})
    checks.append(
        fail_check("template_adapters_unique", ",".join(duplicate_template_adapters))
        if duplicate_template_adapters
        else pass_check("template_adapters_unique", f"{len(template_adapter_set)} template adapters are unique")
    )

    template_adapters_without_aliases = sorted(template_adapter_set - alias_adapter_set)
    checks.append(
        fail_check("template_adapters_have_aliases", ",".join(template_adapters_without_aliases))
        if template_adapters_without_aliases
        else pass_check("template_adapters_have_aliases", "every template adapter has at least one alias")
    )

    alias_adapters_without_templates = sorted(alias_adapter_set - template_adapter_set)
    checks.append(
        fail_check("alias_adapters_have_templates", ",".join(alias_adapters_without_templates))
        if alias_adapters_without_templates
        else pass_check("alias_adapters_have_templates", "every alias adapter has a render template")
    )

    unknown_recommended: list[str] = []
    for preset_id, preset in presets.items():
        for alias in preset.get("recommended_platforms", []):
            if alias not in aliases:
                unknown_recommended.append(f"{preset_id}:{alias}")
    checks.append(
        fail_check("recommended_platforms_resolve", ",".join(sorted(unknown_recommended)))
        if unknown_recommended
        else pass_check("recommended_platforms_resolve", "all preset recommended_platforms resolve to aliases")
    )
    return checks


def slug_safe(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch == "-" else "-" for ch in value.lower()).strip("-")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_campaign_platforms(platforms_text: str | None, recommended_platforms: list[str] | None = None) -> list[dict[str, Any]]:
    aliases = load_platform_aliases()
    source_platforms = platforms_text or ",".join(recommended_platforms or ["ig-carousel", "ig-story", "x-thread"])
    tokens = [item.strip() for item in source_platforms.split(",") if item.strip()]
    adapters: list[str] = []
    unknown: list[str] = []
    for token in tokens:
        adapter = aliases.get(token)
        if adapter is None:
            unknown.append(token)
            continue
        if adapter not in adapters:
            adapters.append(adapter)
    if unknown:
        raise CliError(f"unknown platform alias(es): {', '.join(unknown)}")
    if not adapters:
        raise CliError("at least one platform must be selected")
    return [{"adapter": adapter, "delivery_mode": "asset_pack", "enabled": True} for adapter in adapters]


def starter_campaign(args: argparse.Namespace) -> dict[str, Any]:
    preset_entry = load_campaign_presets()[args.preset]
    preset = preset_entry["defaults"]
    industry = args.industry or preset["industry"]
    content_category = args.content_category or preset["content_category"]
    visual_style = args.visual_style or preset["visual_style"]
    tone = args.tone or preset["tone"]
    return {
        "schema_version": "0.1.0",
        "campaign_id": args.campaign_id,
        "workspace": {
            "name": args.workspace_name,
            "brand_name": args.brand_name,
            "industry": industry,
            "locale": args.locale,
            "timezone": args.timezone,
        },
        "brief": {
            "topic": args.topic,
            "objective": args.objective,
            "audience": args.audience,
            "offer": args.offer,
            "cta": {
                "primary": args.primary_cta,
                "secondary": args.secondary_cta,
            },
            "keywords": [item.strip() for item in args.keywords.split(",") if item.strip()],
        },
        "platforms": resolve_campaign_platforms(args.platforms, preset_entry.get("recommended_platforms")),
        "prompt_profile": {
            "content_category": content_category,
            "visual_style": visual_style,
            "tone": tone,
            "quality_tier": args.quality_tier,
            "language_policy": {
                "primary_language": args.locale,
                "text_density": "low",
                "exact_text_required": True,
            },
        },
        "media_quality": {
            "image": {
                "resolution_class": "platform_native_or_higher",
                "composition": "clear focal subject, premium negative space, safe area preserved",
                "lighting": "soft natural light with controlled highlights",
                "rendering": "high-detail, no compression artifacts, no distorted typography/logos",
                "upscale_required": True,
            },
            "video": {
                "resolution_class": "platform_native_or_higher",
                "duration_seconds": {"min": 8, "max": 12},
                "codec": "h264",
                "motion": "smooth camera movement, no jitter, no warped typography",
                "audio": "optional licensed or generated ambient audio only",
            },
        },
        "assets": [],
    }


def render_brief_summary(campaign: dict[str, Any]) -> str:
    workspace = campaign["workspace"]
    brief = campaign["brief"]
    platforms = ", ".join(p["adapter"] for p in campaign["platforms"] if p.get("enabled"))
    keywords = ", ".join(brief.get("keywords", []))
    return f"""# Campaign Brief Summary

- Campaign ID: `{campaign['campaign_id']}`
- Client brand: {workspace['brand_name']}
- Industry: {workspace['industry']}
- Locale: {workspace['locale']}
- Topic: {brief['topic']}
- Objective: {brief['objective']}
- Audience: {brief['audience']}
- Offer: {brief.get('offer', '(none)')}
- Primary CTA: {brief['cta']['primary']}
- Secondary CTA: {brief['cta'].get('secondary', '(none)')}
- Keywords: {keywords}
- Enabled platforms: {platforms}
"""


def render_qa_checklist(campaign: dict[str, Any], registry: dict[str, Any]) -> str:
    profile = campaign["prompt_profile"]
    template_count = len(registry["templates"])
    return f"""# QA Checklist

## Campaign

- [ ] Campaign brief reviewed by a human.
- [ ] Claims, dates, prices, medical/legal/financial statements verified if present.
- [ ] Client brand is campaign data, not product identity.

## Prompt / Creative Direction

- Content category: `{profile['content_category']}`
- Visual style: `{profile['visual_style']}`
- Quality tier: `{profile['quality_tier']}`
- [ ] Premium/hero outputs use approved source images or reviewed generated candidates.
- [ ] Negative constraints checked: no distorted typography, warped logo, low-resolution artifacts, or unsafe claims.

## Template / Media

- Template registry entries available: {template_count}
- [ ] Dimensions match target platform.
- [ ] Safe areas preserved.
- [ ] Text is legible and deterministic.
- [ ] Contact sheet or preview reviewed.
- [ ] `manifest.json` and `sha256.txt` generated.

## Non-actions in this local pack

{chr(10).join(f'- {item}' for item in NON_ACTIONS)}
"""


def preview_payload(campaign: dict[str, Any], adapter: str) -> dict[str, Any]:
    workspace = campaign["workspace"]
    brief = campaign["brief"]
    profile = campaign["prompt_profile"]
    keywords = brief.get("keywords", [])
    visual_style = profile["visual_style"]
    image = (
        "../../../templates/assets/watercolor/taichung-watercolor-scene.png"
        if visual_style == "watercolor_illustration"
        else "../../../templates/samples/placeholder-gradient.svg"
    )
    return {
        "mode": adapter,
        "brand_name": workspace["brand_name"],
        "brand_context": profile["content_category"].replace("_", " ").title(),
        "kicker": brief["topic"].upper()[:36],
        "headline": brief.get("story_angle") or brief.get("offer") or brief["objective"],
        "body": brief["audience"],
        "tag": brief["cta"]["primary"],
        "stamps": keywords[:4],
        "image": image,
        "visual_style": visual_style,
        "language": profile.get("language_policy", {}).get("primary_language", workspace.get("locale", "en-US")),
    }


def fill_prompt_template(template: str, campaign: dict[str, Any]) -> str:
    workspace = campaign["workspace"]
    brief = campaign["brief"]
    replacements = {
        "[BRAND]": workspace["brand_name"],
        "[INDUSTRY]": workspace["industry"],
        "[SUBJECT]": brief["topic"],
        "[OFFER]": brief.get("offer", brief["objective"]),
        "[CTA]": brief["cta"]["primary"],
    }
    for key, value in replacements.items():
        template = template.replace(key, str(value))
    return template


PRODUCT_IDENTITY_INDUSTRIES = {
    "food_beverage",
    "retail_ecommerce",
}


def visual_generation_policy_for_campaign(campaign: dict[str, Any]) -> dict[str, Any]:
    industry = campaign["workspace"]["industry"]
    is_product_campaign = industry in PRODUCT_IDENTITY_INDUSTRIES
    policy = {
        "platform_native_final_required": True,
        "blur_padding_policy": "fallback_or_draft_only",
        "subject_preservation_gate": "required",
        "story_product_scaling": "shrink_to_fit_complete_product_before_crop",
        "product_identity_lock": "same_source_or_reference_locked_required" if is_product_campaign else "not_required_for_scenario_campaigns",
        "qa_notes": [
            "final outputs must present the intended subject, not secondary props or empty space",
            "blur padding may be used only for draft/fallback review, not final-quality assets",
        ],
    }
    if is_product_campaign:
        policy["qa_notes"].append(
            "product/SKU variants must preserve ingredient, topping, decoration, shape, and packaging identity"
        )
    else:
        policy["qa_notes"].append(
            "scenario variants may use platform-native compositions when the activity/people/context remain on-brief"
        )
    return policy


def prompt_evidence_packet(campaign: dict[str, Any], platform: dict[str, Any], template: dict[str, Any] | None, prompt_preset: dict[str, Any] | None) -> dict[str, Any]:
    workspace = campaign["workspace"]
    brief = campaign["brief"]
    profile = campaign["prompt_profile"]
    adapter = platform["adapter"]
    keywords = brief.get("keywords", [])
    keyword_text = ", ".join(keywords) if keywords else "campaign-specific anchors"
    negative_constraints = profile.get("negative_constraints") or [
        "no distorted typography",
        "no illegible small text",
        "no warped logos",
        "no low-resolution artifacts",
        "no unsafe claims",
    ]
    preset_must_show = list(prompt_preset.get("must_show", [])) if prompt_preset else []
    preset_must_avoid = list(prompt_preset.get("must_avoid", [])) if prompt_preset else []
    canvas = template.get("canvas", {}) if template else {}
    canvas_text = f"{canvas.get('width')}×{canvas.get('height')}" if canvas else "platform-native canvas"
    must_show = preset_must_show + [
        f"brand context: {workspace['brand_name']}",
        f"industry context: {workspace['industry']}",
        f"subject/topic: {brief['topic']}",
        f"audience: {brief['audience']}",
        f"primary CTA: {brief['cta']['primary']}",
    ]
    if brief.get("offer"):
        must_show.append(f"offer/value: {brief['offer']}")
    policy = visual_generation_policy_for_campaign(campaign)
    if policy["product_identity_lock"] == "same_source_or_reference_locked_required":
        must_show.append("same product identity across platform variants")
        negative_constraints.append("Do not independently generate per-platform product variants that change SKU identity.")
    must_avoid = list(dict.fromkeys(negative_constraints + preset_must_avoid))
    if "blur padding in final output" not in must_avoid:
        must_avoid.append("blur padding in final output")
    industry_label = workspace["industry"].replace("_", " ")
    base_prompt = fill_prompt_template(prompt_preset["prompt_template"], campaign) if prompt_preset else ""
    fallback_prompt = (
        f"Create a premium, brand-safe editorial visual for {workspace['brand_name']} "
        f"in the {workspace['industry']} industry, designed for {adapter} on {canvas_text}. "
        f"Subject: {brief['topic']}. Audience: {brief['audience']}. "
        f"Offer/value: {brief.get('offer', brief['objective'])}. CTA: {brief['cta']['primary']}. "
        f"Visual style: {profile['visual_style']}. Tone: {profile['tone']}. "
        f"Include subject-specific anchors such as {keyword_text}. Leave natural negative space for deterministic template text."
    )
    return {
        "platform": adapter,
        "canvas": canvas,
        "image_generation_prompt": f"{base_prompt or fallback_prompt} Platform: {adapter}. Canvas: {canvas_text}. Campaign anchors: {keyword_text}.",
        "negative_prompt": ", ".join(must_avoid),
        "alt_text": f"{workspace['brand_name']} {industry_label} campaign visual about {brief['topic']} for {adapter}.",
        "must_show": must_show,
        "must_avoid": must_avoid,
        "visual_generation_policy": policy,
        "source_metadata": {
            "standard_doc": "docs/SOCIAL_PROMPT_STANDARDS.md",
            "prompt_registry": "prompts/prompt-presets.json",
            "prompt_preset_id": prompt_preset.get("id") if prompt_preset else None,
            "template_id": template.get("id") if template else None,
            "content_category": profile["content_category"],
            "visual_style": profile["visual_style"],
            "quality_tier": profile["quality_tier"],
            "asset_policy": "prompt evidence only; no paid generation performed by local generate",
        },
    }


def render_prompt_evidence(campaign: dict[str, Any], enabled_platforms: list[dict[str, Any]], template_by_adapter: dict[str, dict[str, Any]]) -> dict[str, Any]:
    prompt_preset = prompt_preset_for_campaign(campaign)
    packets = [
        prompt_evidence_packet(campaign, platform, template_by_adapter.get(platform["adapter"]), prompt_preset)
        for platform in enabled_platforms
    ]
    return {
        "schema_version": "0.1.0",
        "campaign_id": campaign["campaign_id"],
        "source_standard": "docs/SOCIAL_PROMPT_STANDARDS.md",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "prompt_evidence_packets": packets,
        "non_actions": NON_ACTIONS,
    }


def render_preview_html(template_html: str, item: dict[str, Any]) -> str:
    json_payload = json.dumps(item, ensure_ascii=False).replace("</", "<\\/")
    template_html = template_html.replace('href="../shared/base.css"', 'href="../../../templates/shared/base.css"')
    sample_start = '<script type="application/json" id="sample-data">'
    start = template_html.index(sample_start) + len(sample_start)
    end = template_html.index("</script>", start)
    return template_html[:start] + "\n" + json_payload + "\n  " + template_html[end:]


def collect_artifacts(pack_dir: Path) -> list[dict[str, Any]]:
    artifacts = []
    for path in sorted(p for p in pack_dir.rglob("*") if p.is_file() and p.name not in {"manifest.json", "sha256.txt"}):
        rel = path.relative_to(pack_dir).as_posix()
        artifacts.append({"path": rel, "size": path.stat().st_size, "sha256": sha256_file(path)})
    return artifacts


def write_manifest_and_hashes(pack_dir: Path, manifest: dict[str, Any]) -> None:
    manifest_path = pack_dir / "manifest.json"
    write_text(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    lines = []
    for path in sorted(p for p in pack_dir.rglob("*") if p.is_file()):
        rel = path.relative_to(pack_dir).as_posix()
        lines.append(f"{sha256_file(path)}  {rel}")
    write_text(pack_dir / "sha256.txt", "\n".join(lines) + "\n")


def load_manifest(pack_dir: Path) -> dict[str, Any]:
    manifest_path = pack_dir / "manifest.json"
    if not manifest_path.exists():
        raise CliError(f"missing manifest.json in pack directory: {pack_dir}")
    return load_json(manifest_path)


def canvas_for_crop_plan(adapter: str, template_by_adapter: dict[str, dict[str, Any]]) -> dict[str, Any]:
    template = template_by_adapter.get(adapter, {})
    canvas = template.get("canvas", {})
    return {
        "width": canvas.get("width"),
        "height": canvas.get("height"),
        "format": canvas.get("format"),
    }


def crop_fit_strategy(adapter: str) -> str:
    if adapter in {"instagram_story", "facebook_story", "instagram_reels", "tiktok_video", "youtube_shorts"}:
        return "shrink_to_fit_complete_subject_before_crop"
    return "subject_aware_crop_from_same_master"


def build_reference_lock(pack_dir: Path, manifest: dict[str, Any], master_rel: str, identity_lock: str) -> dict[str, Any]:
    registry = load_registry()
    template_by_adapter = templates_by_adapter(registry)
    master_path = pack_dir / master_rel
    crop_plan = []
    for adapter in manifest.get("selected_platforms", []):
        crop_plan.append({
            "platform": adapter,
            "canvas": canvas_for_crop_plan(adapter, template_by_adapter),
            "source": master_rel,
            "identity_lock": identity_lock,
            "fit_strategy": crop_fit_strategy(adapter),
            "must_show": [
                "complete approved master subject/product identity",
                "same ingredient, topping, decoration, shape, packaging, and SKU marks across platform variants",
                "natural platform-native composition without changing the master product identity",
            ],
            "must_avoid": [
                "blur padding in final output",
                "independent product redesigns that change ingredient, topping, decoration, shape, packaging, or SKU marks",
                "cropping that removes the primary subject or turns props/background into the hero",
            ],
        })
    return {
        "schema_version": "0.1.0",
        "campaign_id": manifest.get("campaign_id"),
        "identity_lock": identity_lock,
        "master_asset": {
            "path": master_rel,
            "role": "product_reference_master" if identity_lock == "product-sku" else "reference_master",
            "size": master_path.stat().st_size,
            "sha256": sha256_file(master_path),
        },
        "crop_plan": crop_plan,
        "qa_policy": {
            "same_source_required": True,
            "platform_native_final_required": True,
            "blur_padding_policy": "fallback_or_draft_only",
            "story_product_scaling": "shrink_to_fit_complete_product_before_crop",
            "product_identity_gate": "preserve visible cross-section, filling, ingredients, decoration, shape, packaging, and SKU marks",
        },
        "execution_policy": "handoff metadata only; no provider call performed",
        "non_actions": NON_ACTIONS,
    }


def update_prompt_evidence_with_reference_lock(pack_dir: Path, reference_rel: str, master_rel: str, identity_lock: str) -> dict[str, Any] | None:
    evidence_path = pack_dir / "QA" / "prompt-evidence.json"
    if not evidence_path.exists():
        return None
    evidence = load_json(evidence_path)
    reference_metadata = {
        "path": reference_rel,
        "master_asset": master_rel,
        "identity_lock": identity_lock,
    }
    for packet in evidence.get("prompt_evidence_packets", []):
        packet.setdefault("source_metadata", {})["reference_lock"] = reference_metadata
        must_show = packet.setdefault("must_show", [])
        if "use the approved master product image as the source reference" not in must_show:
            must_show.append("use the approved master product image as the source reference")
        must_avoid = packet.setdefault("must_avoid", [])
        avoid = "independent product redesigns that change ingredient, topping, decoration, shape, packaging, or SKU marks"
        if avoid not in must_avoid:
            must_avoid.append(avoid)
        negative_prompt = packet.get("negative_prompt", "")
        if avoid not in negative_prompt:
            packet["negative_prompt"] = ", ".join(item for item in [negative_prompt, avoid] if item)
    write_text(evidence_path, json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    return evidence


def pillow_resampling_lanczos() -> Any:
    try:
        from PIL import Image
        return Image.Resampling.LANCZOS
    except Exception:
        from PIL import Image
        return Image.LANCZOS


def image_average_rgb(image: Any) -> tuple[int, int, int]:
    rgb = image.convert("RGB").resize((1, 1), pillow_resampling_lanczos())
    return tuple(rgb.getpixel((0, 0)))


def render_reference_crop_png(source: Path, output: Path, width: int, height: int, fit_strategy: str) -> None:
    try:
        from PIL import Image
    except Exception as exc:
        raise CliError("Pillow is required for render-reference-crops") from exc
    if not source.exists():
        raise CliError(f"reference master image is missing: {source}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as src:
        src = src.convert("RGB")
        src_w, src_h = src.size
        if fit_strategy == "shrink_to_fit_complete_subject_before_crop":
            scale = min(width / src_w, height / src_h)
            new_size = (max(1, round(src_w * scale)), max(1, round(src_h * scale)))
            resized = src.resize(new_size, pillow_resampling_lanczos())
            canvas = Image.new("RGB", (width, height), image_average_rgb(src))
            x = (width - new_size[0]) // 2
            y = (height - new_size[1]) // 2
            canvas.paste(resized, (x, y))
            canvas.save(output, format="PNG", optimize=True)
            return

        scale = max(width / src_w, height / src_h)
        new_size = (max(1, round(src_w * scale)), max(1, round(src_h * scale)))
        resized = src.resize(new_size, pillow_resampling_lanczos())
        left = max(0, (new_size[0] - width) // 2)
        top = max(0, (new_size[1] - height) // 2)
        crop = resized.crop((left, top, left + width, top + height))
        crop.save(output, format="PNG", optimize=True)


def render_reference_crops_for_pack(pack_dir: Path) -> list[dict[str, Any]]:
    reference_path = pack_dir / "QA" / "reference-lock.json"
    if not reference_path.exists():
        raise CliError(f"missing QA/reference-lock.json in pack directory: {pack_dir}")
    reference_lock = load_json(reference_path)
    validate_reference_lock(reference_lock)
    master_rel = reference_lock.get("master_asset", {}).get("path")
    if not master_rel:
        raise CliError("reference lock has no master_asset.path")
    master_path = pack_dir / master_rel
    crops: list[dict[str, Any]] = []
    for item in reference_lock.get("crop_plan", []):
        platform = item.get("platform")
        canvas = item.get("canvas") or {}
        width = int(canvas.get("width") or 0)
        height = int(canvas.get("height") or 0)
        if not platform or width <= 0 or height <= 0:
            raise CliError(f"invalid crop plan item in reference lock: {item}")
        fit_strategy = item.get("fit_strategy") or "subject_aware_crop_from_same_master"
        out = pack_dir / "assets" / "reference-crops" / f"{platform}.png"
        render_reference_crop_png(master_path, out, width, height, fit_strategy)
        actual_width, actual_height = png_dimensions(out)
        if (actual_width, actual_height) != (width, height):
            raise CliError(f"reference crop produced {actual_width}x{actual_height} for {platform}; expected {width}x{height}")
        crops.append({
            "platform": platform,
            "path": out.relative_to(pack_dir).as_posix(),
            "width": width,
            "height": height,
            "renderer": "pillow-reference-crop",
            "source_master_asset": master_rel,
            "source_reference_lock": "QA/reference-lock.json",
            "fit_strategy": fit_strategy,
            "no_blur_padding": True,
            "size": out.stat().st_size,
            "sha256": sha256_file(out),
        })
    return crops


def render_placeholder_png(path: Path, adapter: str, width: int, height: int, label: str) -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:
        raise CliError("Pillow is required for --renderer pillow-placeholder") from exc

    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (width, height), "#fff7e8")
    draw = ImageDraw.Draw(image)
    for y in range(height):
        ratio = y / max(height - 1, 1)
        r = int(255 * (1 - ratio) + 47 * ratio)
        g = int(247 * (1 - ratio) + 93 * ratio)
        b = int(232 * (1 - ratio) + 80 * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    margin = max(36, width // 20)
    draw.rounded_rectangle(
        [margin, margin, width - margin, height - margin],
        radius=max(24, width // 38),
        outline="#1e2d2f",
        width=max(4, width // 220),
    )
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", max(34, width // 24))
        body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(22, width // 44))
    except Exception:
        title_font = ImageFont.load_default()
        body_font = ImageFont.load_default()
    draw.text((margin * 1.4, margin * 1.55), label, fill="#1e2d2f", font=title_font)
    draw.text(
        (margin * 1.4, margin * 1.55 + max(54, width // 16)),
        f"{adapter} · {width}×{height} · placeholder renderer",
        fill="#2f5d50",
        font=body_font,
    )
    image.save(path, format="PNG", optimize=True)


def render_playwright_png(path: Path, html_path: Path, width: int, height: int) -> None:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception as exc:
        raise CliError("Playwright is required for --renderer playwright; install with: python3 -m pip install -e '.[render]' && python3 -m playwright install chromium") from exc

    path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as manager:
        browser = manager.chromium.launch()
        try:
            page = browser.new_page()
            page.set_viewport_size({"width": width, "height": height})
            page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
            page.screenshot(path=str(path), full_page=False)
        finally:
            browser.close()


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise CliError(f"not a PNG file: {path}")
        length = struct.unpack(">I", f.read(4))[0]
        if f.read(4) != b"IHDR" or length != 13:
            raise CliError(f"invalid PNG header: {path}")
        return struct.unpack(">II", f.read(8))


def attach_generated_image_to_pack(pack_dir: Path, platform: str, source: Path, provider: str, handoff_json: Path | None = None, force: bool = False) -> dict[str, Any]:
    manifest = load_manifest(pack_dir)
    if platform not in manifest.get("selected_platforms", []):
        raise CliError(f"platform {platform} is not selected in this pack")
    if not source.exists() or not source.is_file():
        raise CliError(f"generated image source does not exist: {source}")
    if provider == "dcimage" and handoff_json is not None:
        if not handoff_json.exists() or not handoff_json.is_file():
            raise CliError(f"handoff JSON does not exist: {handoff_json}")
        handoff = load_json(handoff_json)
        if handoff.get("platform") != platform:
            raise CliError(f"handoff JSON platform {handoff.get('platform')} does not match requested platform {platform}")
        if handoff.get("handoff_kind") != "image_prompt_handoff":
            raise CliError("handoff JSON must be an image_prompt_handoff artifact")

    canvas_by_adapter = png_canvas_by_adapter(load_registry())
    if platform not in canvas_by_adapter:
        raise CliError(f"platform {platform} has no PNG canvas in template registry")
    expected_width, expected_height = canvas_by_adapter[platform]
    actual_width, actual_height = png_dimensions(source)
    if (actual_width, actual_height) != (expected_width, expected_height):
        raise CliError(
            f"generated image dimensions {actual_width}x{actual_height} for {platform}; expected {expected_width}x{expected_height}"
        )

    out = pack_dir / "assets" / "generated" / f"{platform}.png"
    if out.exists() and not force:
        raise CliError(f"generated asset already exists; use --force to replace: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() != out.resolve():
        shutil.copy2(source, out)

    asset = {
        "platform": platform,
        "path": out.relative_to(pack_dir).as_posix(),
        "provider": provider,
        "source_kind": _source_kind_for_provider(provider),
        "handoff_json": str(handoff_json) if handoff_json else None,
        "width": actual_width,
        "height": actual_height,
        "size": out.stat().st_size,
        "sha256": sha256_file(out),
        "imported_at": datetime.now(timezone.utc).isoformat(),
    }
    generated_assets = manifest.get("generated_assets") or {
        "asset_kind": "manual_generated_image_imports",
        "assets": [],
        "non_actions": NON_ACTIONS,
    }
    generated_assets["assets"] = [item for item in generated_assets.get("assets", []) if item.get("platform") != platform]
    generated_assets["assets"].append(asset)
    generated_assets["assets"] = sorted(generated_assets["assets"], key=lambda item: item["platform"])
    generated_assets["asset_count"] = len(generated_assets["assets"])
    generated_assets["non_actions"] = NON_ACTIONS
    manifest["generated_assets"] = generated_assets
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)
    return asset


def render_contact_sheet_html(campaign_id: str, checked_pngs: list[dict[str, Any]]) -> str:
    cards = []
    for item in checked_pngs:
        status_class = "pass" if item["status"] == "pass" else "fail"
        rel = html.escape(item["path"])
        adapter = html.escape(item["adapter"])
        kind = html.escape(item.get("kind", "render"))
        if item.get("kind") == "reference_crop":
            title_suffix = " reference crop preview"
            card_note = "<p><strong>Reference Crops</strong> · no blur padding</p>"
        elif item.get("kind") == "generated_asset":
            title_suffix = " generated asset preview"
            provider = html.escape(str(item.get("provider", "unknown")))
            card_note = f"<p><strong>Generated Assets</strong> · provider: {provider}</p>"
        else:
            title_suffix = " render"
            card_note = ""
        failure = html.escape(item.get("failure_reason", ""))
        failure_html = f"<p>Failure: <strong>{failure}</strong></p>" if failure else ""
        actual = item["actual"]
        expected = item["expected"]
        digest = html.escape(item["sha256"][:16])
        cards.append(f"""
      <article class="card {status_class}" data-kind="{kind}">
        <div class="thumb-wrap">
          <img src="../{rel}" alt="{adapter}{title_suffix}">
          <div class="safe-area" title="safe-area overlay"></div>
        </div>
        <h2>{adapter}</h2>
        {card_note}
        <p>Actual: {actual['width']}×{actual['height']}</p>
        <p>Expected: {expected['width']}×{expected['height']}</p>
        <p>Status: <strong>{item['status']}</strong></p>
        {failure_html}
        <p>sha256: <code>{digest}…</code></p>
      </article>""")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Contact Sheet · {html.escape(campaign_id)}</title>
  <style>
    body {{ font-family: Inter, system-ui, sans-serif; margin: 32px; background: #f7f1e8; color: #1e2d2f; }}
    h1 {{ margin-bottom: 4px; }}
    .note {{ color: #586765; margin-top: 0; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 24px; }}
    .card {{ background: #fffaf1; border: 2px solid #243b3d; border-radius: 18px; padding: 16px; box-shadow: 0 10px 30px rgba(30,45,47,.12); }}
    .card.fail {{ border-color: #b42318; }}
    .thumb-wrap {{ position: relative; background: #111; border-radius: 12px; overflow: hidden; }}
    img {{ display: block; width: 100%; height: auto; }}
    .safe-area {{ position: absolute; inset: 7%; border: 2px dashed rgba(255,255,255,.82); box-shadow: 0 0 0 9999px rgba(0,0,0,.16); pointer-events: none; }}
    code {{ overflow-wrap: anywhere; }}
  </style>
</head>
<body>
  <h1>Contact Sheet</h1>
  <p class="note">Campaign: {html.escape(campaign_id)} · includes safe-area overlay, Reference Crops, and dimension/hash QA.</p>
  <section class="grid">
{''.join(cards)}
  </section>
</body>
</html>
"""


def manifest_has_any_key(data: Any, forbidden: set[str]) -> bool:
    if isinstance(data, dict):
        for key, value in data.items():
            if str(key) in forbidden or manifest_has_any_key(value, forbidden):
                return True
    elif isinstance(data, list):
        return any(manifest_has_any_key(item, forbidden) for item in data)
    return False


def resolve_manifest_path(pack_dir: Path, manifest_path: str) -> Path:
    path = Path(manifest_path)
    if path.is_absolute():
        return path
    return pack_dir / path


def check_result(check_id: str, passed: bool, detail: str) -> dict[str, str]:
    return {"id": check_id, "status": "pass" if passed else "fail", "detail": detail}


def validate_adapter_contract(path: Path) -> dict[str, Any]:
    contract = load_json(path)
    schema = load_json(ROOT / "contracts" / "platform-adapters.schema.json")
    validate_jsonschema(contract, schema, "platform adapter contract")
    adapters = contract.get("adapters", [])
    adapter_ids = [adapter.get("id") for adapter in adapters]
    checks: list[dict[str, str]] = []

    required_present = all(adapter_id in adapter_ids for adapter_id in REQUIRED_PLATFORM_ADAPTERS)
    missing = [adapter_id for adapter_id in REQUIRED_PLATFORM_ADAPTERS if adapter_id not in adapter_ids]
    checks.append(check_result("required_adapters_present", required_present, "missing: " + ", ".join(missing) if missing else "all required adapters present"))

    publishing_violations = [str(adapter.get("id")) for adapter in adapters if adapter.get("publish_enabled") is not False or adapter.get("implementation") != "not_implemented"]
    checks.append(check_result("publishing_disabled", not publishing_violations, "publish_enabled/implementation violations: " + ", ".join(publishing_violations) if publishing_violations else "all adapters disabled and not implemented"))

    endpoint_violations = [str(adapter.get("id")) for adapter in adapters if adapter.get("endpoints") != []]
    checks.append(check_result("no_endpoints", not endpoint_violations, "endpoint violations: " + ", ".join(endpoint_violations) if endpoint_violations else "no endpoints declared"))

    credential_violations = [str(adapter.get("id")) for adapter in adapters if adapter.get("credential_fields") != [] or adapter.get("credential_policy") != "do_not_store_in_repo_or_campaign"]
    checks.append(check_result("no_credential_fields", not credential_violations, "credential violations: " + ", ".join(credential_violations) if credential_violations else "no credential fields declared"))

    media_coverage_violations: list[str] = []
    media_safety_violations: list[str] = []
    for adapter in adapters:
        adapter_id = str(adapter.get("id"))
        supported = set(adapter.get("supported_campaign_adapters", []))
        media_requirements = adapter.get("media_requirements", {})
        requirement_keys = set(media_requirements.keys())
        for missing in sorted(supported - requirement_keys):
            media_coverage_violations.append(f"{adapter_id}:{missing}")
        for extra in sorted(requirement_keys - supported):
            media_coverage_violations.append(f"{adapter_id}:unexpected:{extra}")
        for campaign_adapter, requirement in media_requirements.items():
            qa_gates = set(requirement.get("qa_gates", []))
            if "platform_native_canvas" not in qa_gates or "safe_area_preserved" not in qa_gates:
                media_safety_violations.append(f"{adapter_id}:{campaign_adapter}:missing_core_qa_gates")
            if "no_blur_padding_final" not in qa_gates:
                media_safety_violations.append(f"{adapter_id}:{campaign_adapter}:missing_no_blur_padding_final")
    checks.append(check_result(
        "media_requirements_cover_supported_campaign_adapters",
        not media_coverage_violations,
        ", ".join(media_coverage_violations) if media_coverage_violations else "all supported campaign adapters have media requirements",
    ))
    checks.append(check_result(
        "media_requirements_are_safe_and_local",
        not media_safety_violations,
        ", ".join(media_safety_violations) if media_safety_violations else "media requirements include local QA gates and no-blur final policy",
    ))

    interface_violations: list[str] = []
    readonly_violations: list[str] = []
    publish_violations: list[str] = []
    for adapter in adapters:
        adapter_id = str(adapter.get("id"))
        interface = adapter.get("interface", {})
        if set(interface.keys()) != ADAPTER_INTERFACE_METHODS:
            interface_violations.append(adapter_id)
            continue
        for method in READ_ONLY_ADAPTER_METHODS:
            if interface[method].get("side_effects") != []:
                readonly_violations.append(f"{adapter_id}.{method}")
        publish = interface["publish"]
        if publish.get("status") != "reserved_requires_future_approval" or publish.get("side_effects") != ["platform_publish"]:
            publish_violations.append(adapter_id)
    checks.append(check_result("stable_interface_shape", not interface_violations, "interface violations: " + ", ".join(interface_violations) if interface_violations else "all adapters share required interface"))
    checks.append(check_result("read_only_methods_have_no_side_effects", not readonly_violations, "read-only side effects: " + ", ".join(readonly_violations) if readonly_violations else "read-only methods have no side effects"))
    checks.append(check_result("publish_reserved_only", not publish_violations, "publish violations: " + ", ".join(publish_violations) if publish_violations else "publish is reserved only"))

    non_actions_ok = contract.get("non_actions") == ADAPTER_NON_ACTIONS
    checks.append(check_result("non_actions_preserved", non_actions_ok, f"{len(contract.get('non_actions', []))} non-action(s)"))

    ok = (
        contract.get("schema_version") == "0.2.0"
        and contract.get("contract_kind") == "platform_adapter_registry"
        and contract.get("scope") == "metadata_contract_only"
        and contract.get("default_publish_enabled") is False
        and contract.get("credential_storage") == "external_only"
        and all(item["status"] == "pass" for item in checks)
    )
    return {
        "ok": ok,
        "summary": "pass" if ok else "fail",
        "path": str(path),
        "schema_version": contract.get("schema_version"),
        "contract_kind": contract.get("contract_kind"),
        "adapter_count": len(adapters),
        "reserved_adapters": [adapter_id for adapter_id in REQUIRED_PLATFORM_ADAPTERS if adapter_id in adapter_ids],
        "checks": checks,
    }



def load_adapter_contract() -> dict[str, Any]:
    return load_json(ROOT / "contracts" / "platform-adapters.json")


def publishing_adapter_map() -> dict[str, dict[str, Any]]:
    contract = load_adapter_contract()
    validate_adapter_contract(ROOT / "contracts" / "platform-adapters.json")
    return {adapter["id"]: adapter for adapter in contract.get("adapters", [])}


def publish_dry_run_plan(pack_dir: Path, platform_ids: list[str] | None = None) -> dict[str, Any]:
    manifest = load_manifest(pack_dir)
    adapters = publishing_adapter_map()
    requested = platform_ids or sorted(adapters)
    unknown = [adapter_id for adapter_id in requested if adapter_id not in adapters]
    if unknown:
        raise CliError("unknown publishing adapter(s): " + ", ".join(unknown))
    selected_platforms = set(manifest.get("selected_platforms", manifest.get("platforms", [])))
    plans: list[dict[str, Any]] = []
    for adapter_id in requested:
        adapter = adapters[adapter_id]
        supported = adapter.get("supported_campaign_adapters", [])
        matched = [platform for platform in supported if platform in selected_platforms]
        plans.append({
            "adapter_id": adapter_id,
            "display_name": adapter.get("display_name"),
            "status": "blocked_reserved_only",
            "mode": "test_mode_only",
            "publish_enabled": adapter.get("publish_enabled"),
            "implementation": adapter.get("implementation"),
            "requires_explicit_approval": adapter.get("requires_explicit_approval"),
            "credential_source": "external_runtime_only",
            "supported_campaign_adapters": supported,
            "matched_pack_platforms": matched,
            "reserved_outputs": adapter.get("reserved_outputs", []),
            "would_call_endpoints": [],
            "network_calls": [],
            "credential_fields": [],
            "blockers": [
                "adapter implementation is reserved/not_implemented",
                "publish_enabled is false",
                "future publish requires explicit approval and external runtime credentials",
            ],
        })
    return {
        "ok": True,
        "pack_dir": str(pack_dir),
        "campaign_id": manifest.get("campaign_id"),
        "mode": "test_mode_only",
        "publish_ready": False,
        "plans": plans,
        "network_calls": [],
        "credential_fields": [],
        "non_actions": ADAPTER_NON_ACTIONS,
    }


def sku_reference_record(pack_dir: Path) -> dict[str, Any]:
    manifest = load_manifest(pack_dir)
    reference_lock = manifest.get("reference_lock", {})
    master_asset = reference_lock.get("master_asset", {})
    identity_key = reference_lock.get("identity_key") or reference_lock.get("sku_id") or manifest.get("campaign_id")
    return {
        "pack_dir": str(pack_dir),
        "campaign_id": manifest.get("campaign_id"),
        "identity_lock": reference_lock.get("identity_lock"),
        "identity_key": identity_key,
        "reference_lock_path": reference_lock.get("path"),
        "master_sha256": master_asset.get("sha256"),
        "master_asset_path": master_asset.get("path"),
    }


def validate_sku_consistency(pack_dirs: list[Path], mode: str) -> dict[str, Any]:
    records = [sku_reference_record(pack_dir) for pack_dir in pack_dirs]
    checks: list[dict[str, str]] = []
    locks_present = all(record.get("identity_lock") == "product-sku" and record.get("master_sha256") for record in records)
    missing = [record["pack_dir"] for record in records if not (record.get("identity_lock") == "product-sku" and record.get("master_sha256"))]
    checks.append(check_result("reference_locks_present", locks_present, ", ".join(missing) if missing else f"{len(records)} product-sku reference lock(s) present"))

    identity_groups: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        identity_groups.setdefault(str(record.get("identity_key")), []).append(record)

    if mode == "single-sku":
        sha_map: dict[str, list[str]] = {}
        for record in records:
            sha_map.setdefault(str(record.get("master_sha256")), []).append(str(record.get("campaign_id") or record.get("pack_dir")))
        same_sha = locks_present and len(sha_map) == 1 and bool(records)
        detail = "one master SHA256 shared across all packs" if same_sha else "; ".join(f"{sha}:{','.join(names)}" for sha, names in sorted(sha_map.items()))
        checks.append(check_result("single_sku_same_master_sha256", same_sha, detail))
    else:
        violations: list[str] = []
        for identity_key, group in sorted(identity_groups.items()):
            shas = sorted({str(record.get("master_sha256")) for record in group})
            if len(shas) > 1:
                violations.append(f"{identity_key}:" + ",".join(str(record.get("campaign_id")) for record in group))
        checks.append(check_result("multi_sku_identity_groups_consistent", locks_present and not violations, "; ".join(violations) if violations else f"{len(identity_groups)} identity group(s) consistent"))

    consistent = all(check["status"] == "pass" for check in checks)
    return {
        "ok": consistent,
        "mode": mode,
        "consistent": consistent,
        "product_identity_ready": consistent,
        "pack_count": len(records),
        "identity_groups": {key: [record["campaign_id"] for record in group] for key, group in sorted(identity_groups.items())},
        "records": records,
        "checks": checks,
        "non_actions": NON_ACTIONS,
    }

def evidence_check(check_id: str, passed: bool, details: str) -> dict[str, str]:
    return {"id": check_id, "status": "pass" if passed else "fail", "details": details}


def resolve_evidence_path(path: Path) -> Path:
    if path.is_dir():
        return path / "QA" / "prompt-evidence.json"
    return path


def text_contains_placeholder(value: Any) -> list[str]:
    placeholders = ["[BRAND]", "[INDUSTRY]", "[SUBJECT]", "[PLATFORM]", "[CANVAS]", "[OFFER]", "[CTA]", "[AUDIENCE]"]
    text = json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value
    return [placeholder for placeholder in placeholders if placeholder in text]


def inspect_prompt_evidence(path: Path) -> dict[str, Any]:
    evidence_path = resolve_evidence_path(path)
    checks: list[dict[str, str]] = []
    evidence_exists = evidence_path.exists()
    checks.append(evidence_check("evidence_exists", evidence_exists, str(evidence_path)))
    if not evidence_exists:
        return {
            "ok": False,
            "summary": "fail",
            "evidence_ready": False,
            "evidence_path": str(evidence_path),
            "campaign_id": None,
            "packet_count": 0,
            "prompt_preset_ids": [],
            "checks": checks,
        }

    evidence = load_json(evidence_path)
    required_top = {"schema_version", "campaign_id", "source_standard", "prompt_evidence_packets", "non_actions"}
    missing_top = sorted(required_top - set(evidence.keys()))
    checks.append(evidence_check("required_top_level_fields", not missing_top, ", ".join(missing_top) if missing_top else "all required top-level fields present"))

    packets = evidence.get("prompt_evidence_packets", [])
    packet_required = {"platform", "canvas", "image_generation_prompt", "negative_prompt", "alt_text", "must_show", "must_avoid", "source_metadata"}
    packet_missing: list[str] = []
    for index, packet in enumerate(packets):
        missing = sorted(packet_required - set(packet.keys()))
        if missing:
            packet_missing.append(f"packet[{index}]:" + ",".join(missing))
    checks.append(evidence_check("required_packet_fields", bool(packets) and not packet_missing, "; ".join(packet_missing) if packet_missing else f"{len(packets)} packet(s) complete"))

    registry_refs = sorted({packet.get("source_metadata", {}).get("prompt_registry") for packet in packets if packet.get("source_metadata", {}).get("prompt_registry")})
    registry_paths = [ROOT / ref for ref in registry_refs]
    registry_ok = bool(registry_refs) and all(path.exists() for path in registry_paths)
    checks.append(evidence_check("prompt_registry_exists", registry_ok, ", ".join(registry_refs) if registry_refs else "missing prompt_registry"))

    prompt_presets = load_prompt_presets()
    preset_ids = sorted({packet.get("source_metadata", {}).get("prompt_preset_id") for packet in packets if packet.get("source_metadata", {}).get("prompt_preset_id")})
    unknown_preset_ids = sorted(preset_id for preset_id in preset_ids if preset_id not in prompt_presets)
    checks.append(evidence_check("prompt_preset_ids_resolve", bool(preset_ids) and not unknown_preset_ids, ", ".join(unknown_preset_ids) if unknown_preset_ids else ", ".join(preset_ids)))

    placeholder_hits: list[str] = []
    for index, packet in enumerate(packets):
        for field in ["image_generation_prompt", "negative_prompt", "alt_text", "must_show", "must_avoid"]:
            for placeholder in text_contains_placeholder(packet.get(field, "")):
                placeholder_hits.append(f"packet[{index}].{field}:{placeholder}")
    checks.append(evidence_check("placeholders_replaced", not placeholder_hits, "; ".join(placeholder_hits) if placeholder_hits else "no unresolved placeholders"))

    must_lists_ok = bool(packets) and all(isinstance(packet.get("must_show"), list) and packet.get("must_show") and isinstance(packet.get("must_avoid"), list) and packet.get("must_avoid") for packet in packets)
    checks.append(evidence_check("must_show_must_avoid_present", must_lists_ok, f"{len(packets)} packet(s) checked"))

    non_actions_ok = evidence.get("non_actions") == NON_ACTIONS
    checks.append(evidence_check("non_actions_preserved", non_actions_ok, f"{len(evidence.get('non_actions', []))} non-action(s)"))

    ready = all(check["status"] == "pass" for check in checks)
    return {
        "ok": ready,
        "summary": "pass" if ready else "fail",
        "evidence_ready": ready,
        "evidence_path": str(evidence_path),
        "campaign_id": evidence.get("campaign_id"),
        "packet_count": len(packets),
        "prompt_preset_ids": preset_ids,
        "checks": checks,
    }


def one_line(value: str) -> str:
    return " ".join(str(value).split())


def pack_dir_for_evidence_path(evidence_path: Path) -> Path:
    if evidence_path.name == "prompt-evidence.json" and evidence_path.parent.name == "QA":
        return evidence_path.parent.parent
    return evidence_path.parent


def reference_context_for_packet(evidence_path: Path, packet: dict[str, Any]) -> dict[str, Any] | None:
    reference_meta = packet.get("source_metadata", {}).get("reference_lock")
    if not reference_meta:
        return None
    pack_dir = pack_dir_for_evidence_path(evidence_path)
    reference_rel = reference_meta.get("path")
    if not reference_rel:
        return None
    reference_path = pack_dir / reference_rel
    if not reference_path.exists():
        return None
    reference_lock = load_json(reference_path)
    platform = packet.get("platform")
    crop_plan = next((item for item in reference_lock.get("crop_plan", []) if item.get("platform") == platform), None)
    return {
        "reference_lock_path": reference_rel,
        "identity_lock": reference_lock.get("identity_lock"),
        "master_asset": reference_lock.get("master_asset"),
        "crop_plan": crop_plan,
        "qa_policy": reference_lock.get("qa_policy"),
        "execution_policy": reference_lock.get("execution_policy"),
    }


def dcimage_command_for_packet(packet: dict[str, Any], reference_context: dict[str, Any] | None = None) -> str:
    prompt = one_line(packet["image_generation_prompt"])
    negative = one_line(packet["negative_prompt"])
    platform = packet["platform"]
    reference_note = ""
    if reference_context and reference_context.get("master_asset"):
        master_path = reference_context["master_asset"].get("path")
        identity_lock = reference_context.get("identity_lock")
        fit_strategy = (reference_context.get("crop_plan") or {}).get("fit_strategy")
        reference_note = f" Reference image: {master_path}. Identity lock: {identity_lock}. Crop plan: {fit_strategy}."
    return f"!imagine {prompt} Platform: {platform}.{reference_note} --negative {negative}"


def image_api_payload_for_packet(packet: dict[str, Any], reference_context: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = {
        "prompt": packet["image_generation_prompt"],
        "negative_prompt": packet["negative_prompt"],
        "alt_text": packet["alt_text"],
        "must_show": packet["must_show"],
        "must_avoid": packet["must_avoid"],
        "source_metadata": packet["source_metadata"],
    }
    if reference_context:
        payload["reference_image"] = reference_context.get("master_asset")
        payload["reference_crop_plan"] = reference_context.get("crop_plan")
        payload["reference_qa_policy"] = reference_context.get("qa_policy")
    return payload


def image_prompt_handoff(path: Path, platform: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
    inspection = inspect_prompt_evidence(path)
    if not inspection["evidence_ready"]:
        return {
            "ok": False,
            "summary": "fail",
            "error": "prompt evidence is not ready; run inspect-evidence for details",
            "inspection": inspection,
        }, None
    evidence_path = Path(inspection["evidence_path"])
    evidence = load_json(evidence_path)
    packets = evidence.get("prompt_evidence_packets", [])
    packet = next((item for item in packets if item.get("platform") == platform), None)
    if packet is None:
        available = sorted(item.get("platform") for item in packets if item.get("platform"))
        return {
            "ok": False,
            "summary": "fail",
            "error": f"platform {platform} not found in prompt evidence; available: {', '.join(available)}",
        }, None
    reference_context = reference_context_for_packet(evidence_path, packet)
    handoff = {
        "schema_version": "0.1.0",
        "handoff_kind": "image_prompt_handoff",
        "campaign_id": evidence["campaign_id"],
        "platform": platform,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dcimage_command": dcimage_command_for_packet(packet, reference_context),
        "image_api_payload": image_api_payload_for_packet(packet, reference_context),
        "reference_context": reference_context,
        "source_packet": packet,
        "source_evidence": inspection["evidence_path"],
        "execution_policy": "handoff only; no provider call performed",
        "non_actions": evidence.get("non_actions", NON_ACTIONS),
    }
    return {"ok": True, "summary": "pass", "platform": platform, "handoff": handoff}, handoff


def image_prompt_handoff_bundle(path: Path, platforms_text: str | None = None) -> tuple[dict[str, Any], dict[str, Any] | None]:
    inspection = inspect_prompt_evidence(path)
    if not inspection["evidence_ready"]:
        return {
            "ok": False,
            "summary": "fail",
            "error": "prompt evidence is not ready; run inspect-evidence for details",
            "inspection": inspection,
        }, None
    evidence_path = Path(inspection["evidence_path"])
    evidence = load_json(evidence_path)
    packets = evidence.get("prompt_evidence_packets", [])
    packets_by_platform = {packet.get("platform"): packet for packet in packets if packet.get("platform")}
    available = list(packets_by_platform.keys())
    if platforms_text:
        selected = [item.strip() for item in platforms_text.split(",") if item.strip()]
    else:
        selected = available
    missing = [platform for platform in selected if platform not in packets_by_platform]
    if missing:
        return {
            "ok": False,
            "summary": "fail",
            "error": f"platform(s) {', '.join(missing)} not found in prompt evidence; available: {', '.join(sorted(available))}",
        }, None
    handoffs: list[dict[str, Any]] = []
    for platform in selected:
        packet = packets_by_platform[platform]
        reference_context = reference_context_for_packet(evidence_path, packet)
        handoffs.append({
            "schema_version": "0.1.0",
            "handoff_kind": "image_prompt_handoff",
            "campaign_id": evidence["campaign_id"],
            "platform": platform,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "dcimage_command": dcimage_command_for_packet(packet, reference_context),
            "image_api_payload": image_api_payload_for_packet(packet, reference_context),
            "reference_context": reference_context,
            "source_packet": packet,
            "source_evidence": inspection["evidence_path"],
            "execution_policy": "handoff only; no provider call performed",
            "non_actions": evidence.get("non_actions", NON_ACTIONS),
        })
    bundle_reference = None
    if handoffs and handoffs[0].get("reference_context"):
        context = handoffs[0]["reference_context"]
        bundle_reference = {
            "path": context.get("reference_lock_path"),
            "identity_lock": context.get("identity_lock"),
            "master_asset": context.get("master_asset"),
        }
    bundle = {
        "schema_version": "0.1.0",
        "handoff_kind": "image_prompt_handoff_bundle",
        "campaign_id": evidence["campaign_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "platforms": selected,
        "handoffs": handoffs,
        "reference_lock": bundle_reference,
        "source_evidence": inspection["evidence_path"],
        "execution_policy": "handoff only; no provider call performed",
        "non_actions": evidence.get("non_actions", NON_ACTIONS),
    }
    return {
        "ok": True,
        "summary": "pass",
        "campaign_id": evidence["campaign_id"],
        "handoff_count": len(handoffs),
        "platforms": selected,
        "bundle": bundle,
    }, bundle


def write_image_prompt_handoff_bundle(output_dir: Path, bundle: dict[str, Any], format: str = "json") -> list[str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    handoffs = bundle["handoffs"]
    if format == "json":
        bundle_path = output_dir / "image-prompt-handoff-bundle.json"
        write_text(bundle_path, json.dumps(bundle, ensure_ascii=False, indent=2) + "\n")
        written = [str(bundle_path)]
        for handoff in handoffs:
            platform_path = output_dir / f"{handoff['platform']}.handoff.json"
            write_text(platform_path, json.dumps(handoff, ensure_ascii=False, indent=2) + "\n")
            written.append(str(platform_path))
        return written
    commands = [handoff["dcimage_command"] for handoff in handoffs]
    commands_path = output_dir / "dcimage-commands.txt"
    write_text(commands_path, "\n".join(commands) + "\n")
    written = [str(commands_path)]
    for handoff in handoffs:
        platform_path = output_dir / f"{handoff['platform']}.imagine.txt"
        write_text(platform_path, handoff["dcimage_command"] + "\n")
        written.append(str(platform_path))
    return written


def _provider_generated_output_dir(pack_dir: Path, handoff_output: str, generated_output: str) -> Path:
    return pack_dir / handoff_output / generated_output


def comfyui_provider_config() -> dict[str, Any]:
    bridge_script_raw = os.environ.get("SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT", "tools/generate_effect_image.py").strip() or "tools/generate_effect_image.py"
    provider_mode = os.environ.get("SOCIAL_PACK_COMFYUI_PROVIDER_MODE", "comfyui").strip() or "comfyui"
    endpoint = os.environ.get("SOCIAL_PACK_COMFYUI_ENDPOINT", "127.0.0.1:8188").strip() or "127.0.0.1:8188"
    checkpoint = os.environ.get("SOCIAL_PACK_COMFYUI_CHECKPOINT", "v1-5-pruned-emaonly.safetensors").strip() or "v1-5-pruned-emaonly.safetensors"
    workflow_json = os.environ.get("SOCIAL_PACK_COMFYUI_WORKFLOW_JSON", "").strip() or None
    timeout_raw = os.environ.get("SOCIAL_PACK_COMFYUI_TIMEOUT", "120").strip() or "120"
    poll_interval_raw = os.environ.get("SOCIAL_PACK_COMFYUI_POLL_INTERVAL", "0.5").strip() or "0.5"

    if provider_mode not in {"mock", "comfyui"}:
        raise CliError("SOCIAL_PACK_COMFYUI_PROVIDER_MODE must be one of: mock, comfyui")
    try:
        timeout = float(timeout_raw)
    except ValueError as exc:
        raise CliError("SOCIAL_PACK_COMFYUI_TIMEOUT must be a number") from exc
    try:
        poll_interval = float(poll_interval_raw)
    except ValueError as exc:
        raise CliError("SOCIAL_PACK_COMFYUI_POLL_INTERVAL must be a number") from exc
    if timeout <= 0:
        raise CliError("SOCIAL_PACK_COMFYUI_TIMEOUT must be > 0")
    if poll_interval <= 0:
        raise CliError("SOCIAL_PACK_COMFYUI_POLL_INTERVAL must be > 0")

    bridge_script_path = (ROOT / bridge_script_raw).resolve() if not Path(bridge_script_raw).is_absolute() else Path(bridge_script_raw)
    if not bridge_script_path.exists() or not bridge_script_path.is_file():
        raise CliError(f"SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT does not exist: {bridge_script_path}")
    if workflow_json:
        workflow_path = Path(workflow_json)
        if not workflow_path.exists() or not workflow_path.is_file():
            raise CliError(f"SOCIAL_PACK_COMFYUI_WORKFLOW_JSON does not exist: {workflow_path}")

    return {
        "bridge_script": str(bridge_script_path),
        "provider_mode": provider_mode,
        "endpoint": endpoint,
        "checkpoint": checkpoint,
        "workflow_json": workflow_json,
        "timeout": timeout,
        "poll_interval": poll_interval,
    }


def _provider_output_path(pack_dir: Path, handoff_output: str, generated_output: str, platform: str) -> Path:
    return _provider_generated_output_dir(pack_dir, handoff_output, generated_output) / f"{platform}.png"


def _source_kind_for_provider(provider: str) -> str:
    if provider == "dcimage":
        return "manual_dcimage_bot_output"
    if provider == "command":
        return "generated_command_bridge_output"
    if provider == "comfyui":
        return "generated_comfyui_bridge_output"
    if provider == "mock":
        return "generated_mock_adapter_output"
    if provider == "image-agent":
        return "manual_image_agent_output"
    return "manual_image_agent_output"


def _run_command_provider(command_template: str, *, pack_dir: Path, handoff_json: Path, output_path: Path, handoff: dict[str, Any]) -> None:
    if not command_template.strip():
        raise CliError("command provider requires --command-template")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = command_template.format(
        output_path=str(output_path),
        handoff_json=str(handoff_json),
        platform=handoff["platform"],
        pack_dir=str(pack_dir),
        campaign_id=handoff["campaign_id"],
    )
    env = os.environ.copy()
    env.update({
        "SOCIAL_PACK_HANDOFF_JSON": str(handoff_json),
        "SOCIAL_PACK_OUTPUT_PATH": str(output_path),
        "SOCIAL_PACK_PLATFORM": str(handoff["platform"]),
        "SOCIAL_PACK_PACK_DIR": str(pack_dir),
        "SOCIAL_PACK_CAMPAIGN_ID": str(handoff["campaign_id"]),
        "SOCIAL_PACK_IMAGE_API_PAYLOAD": json.dumps(handoff.get("image_api_payload", {}), ensure_ascii=False),
    })
    result = subprocess.run(command, shell=True, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode != 0:
        raise CliError(f"command image provider failed ({result.returncode}): {command}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}")
    if not output_path.exists():
        raise CliError(f"command image provider did not write output PNG: {output_path}")


def _run_comfyui_provider(*, pack_dir: Path, handoff_json: Path, output_path: Path, handoff: dict[str, Any], config: dict[str, Any]) -> None:
    bridge_script = str(config["bridge_script"])
    provider_mode = str(config["provider_mode"])
    command = [
        sys.executable,
        bridge_script,
        "--handoff",
        str(handoff_json),
        "--output",
        str(output_path),
        "--provider",
        provider_mode,
    ]
    if provider_mode == "comfyui":
        command.extend([
            "--comfyui-endpoint",
            str(config["endpoint"]),
            "--checkpoint",
            str(config["checkpoint"]),
            "--timeout",
            str(config["timeout"]),
            "--poll-interval",
            str(config["poll_interval"]),
        ])
        if config.get("workflow_json"):
            command.extend(["--workflow-json", str(config["workflow_json"])])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({
        "SOCIAL_PACK_HANDOFF_JSON": str(handoff_json),
        "SOCIAL_PACK_OUTPUT_PATH": str(output_path),
        "SOCIAL_PACK_PLATFORM": str(handoff["platform"]),
        "SOCIAL_PACK_PACK_DIR": str(pack_dir),
        "SOCIAL_PACK_CAMPAIGN_ID": str(handoff["campaign_id"]),
        "SOCIAL_PACK_IMAGE_API_PAYLOAD": json.dumps(handoff.get("image_api_payload", {}), ensure_ascii=False),
    })
    result = subprocess.run(command, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode != 0:
        rendered = " ".join(shell_quote(part) for part in command)
        raise CliError(f"comfyui image provider failed ({result.returncode}): {rendered}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}")
    if not output_path.exists():
        raise CliError(f"comfyui image provider did not write output PNG: {output_path}")


def _run_mock_provider(pack_dir: Path, handoff_output: str, generated_output: str, handoff: dict[str, Any]) -> Path:
    platform = handoff["platform"]
    canvas_by_adapter = png_canvas_by_adapter(load_registry())
    if platform not in canvas_by_adapter:
        raise CliError(f"platform {platform} has no PNG canvas in template registry")
    width, height = canvas_by_adapter[platform]
    output_path = _provider_output_path(pack_dir, handoff_output, generated_output, platform)
    render_placeholder_png(output_path, platform, width, height, f"{handoff['campaign_id']} mock effect")
    return output_path


def _call_cli_json(func: Any, args: argparse.Namespace) -> dict[str, Any]:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        func(args)
    raw = buffer.getvalue().strip()
    if not raw:
        return {"ok": True}
    return json.loads(raw)


def run_effect_image_pipeline(
    pack_dir: Path,
    *,
    provider: str,
    platforms_text: str | None = None,
    handoff_output: str = "handoff",
    generated_output: str = "generated",
    command_template: str | None = None,
    renderer: str = "playwright",
    visual_style: str = "watercolor_illustration",
    headline: str | None = None,
    body: str | None = None,
    tag: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    result, bundle = image_prompt_handoff_bundle(pack_dir, platforms_text)
    if bundle is None:
        raise CliError(result.get("error", "prompt handoff bundle could not be created"))

    handoff_dir = pack_dir / handoff_output
    written_handoffs = write_image_prompt_handoff_bundle(handoff_dir, bundle, format="json")
    generated_dir = _provider_generated_output_dir(pack_dir, handoff_output, generated_output)
    generated_dir.mkdir(parents=True, exist_ok=True)
    provider_config = comfyui_provider_config() if provider == "comfyui" else None

    attached_assets: list[dict[str, Any]] = []
    generated_files: list[str] = []
    for handoff in bundle["handoffs"]:
        platform = handoff["platform"]
        handoff_json = handoff_dir / f"{platform}.handoff.json"
        output_path = _provider_output_path(pack_dir, handoff_output, generated_output, platform)
        if output_path.exists() and force:
            output_path.unlink()
        if provider == "mock":
            output_path = _run_mock_provider(pack_dir, handoff_output, generated_output, handoff)
        elif provider == "command":
            _run_command_provider(command_template or "", pack_dir=pack_dir, handoff_json=handoff_json, output_path=output_path, handoff=handoff)
        elif provider == "comfyui":
            assert provider_config is not None
            _run_comfyui_provider(pack_dir=pack_dir, handoff_json=handoff_json, output_path=output_path, handoff=handoff, config=provider_config)
        else:
            raise CliError(f"unsupported effect image provider: {provider}")
        generated_files.append(str(output_path))
        attached_assets.append(attach_generated_image_to_pack(pack_dir, platform, output_path, provider, handoff_json, force=True))

    prepared = prepare_raster_previews(pack_dir, ",".join(bundle["platforms"]), visual_style, headline, body, tag)
    render_result = _call_cli_json(cmd_render_png, argparse.Namespace(pack_dir=str(pack_dir), renderer=renderer))
    contact_sheet_result = _call_cli_json(cmd_gen_contact_sheet, argparse.Namespace(pack_dir=str(pack_dir)))
    zip_result = _call_cli_json(cmd_export_zip, argparse.Namespace(pack_dir=str(pack_dir), output=None, force=True))
    inspect_result = inspect_pack(pack_dir)

    return {
        "ok": True,
        "summary": "pass" if inspect_result.get("handoff_ready") else "partial",
        "pack_dir": str(pack_dir),
        "provider": provider,
        "provider_config": provider_config,
        "platforms": bundle["platforms"],
        "handoff_output_dir": str(handoff_dir),
        "handoff_written_files": written_handoffs,
        "generated_output_dir": str(generated_dir),
        "generated_files": generated_files,
        "generated_assets": attached_assets,
        "prepared_previews": prepared,
        "render_result": render_result,
        "contact_sheet_result": contact_sheet_result,
        "zip_result": zip_result,
        "inspect_result": inspect_result,
        "final_artifact": inspect_result.get("final_artifact"),
        "handoff_ready": inspect_result.get("handoff_ready"),
        "execution_policy": "effect_image_pipeline_local_or_explicit_adapter",
        "non_actions": NON_ACTIONS,
    }



def inspect_pack(pack_dir: Path) -> dict[str, Any]:
    manifest_path = pack_dir / "manifest.json"
    checks: list[dict[str, str]] = []
    checks.append(check_result("manifest_exists", manifest_path.exists(), str(manifest_path)))
    manifest = load_manifest(pack_dir)

    rendered_previews = [str(path) for path in manifest.get("rendered_previews", [])]
    previews_ok = bool(rendered_previews) and all((pack_dir / path).exists() for path in rendered_previews)
    checks.append(check_result("html_previews_exist", previews_ok, f"{len(rendered_previews)} manifest preview(s)"))

    rendered_pngs = manifest.get("rendered_pngs", [])
    pngs_ok = bool(rendered_pngs) and all((pack_dir / item.get("path", "")).exists() for item in rendered_pngs)
    checks.append(check_result("png_renders_exist", pngs_ok, f"{len(rendered_pngs)} rendered PNG(s)"))

    contact_sheet = manifest.get("contact_sheet") or {}
    contact_path = pack_dir / contact_sheet.get("path", "") if contact_sheet else pack_dir / ""
    contact_ok = bool(contact_sheet) and contact_path.exists() and contact_sheet.get("dimension_qa") == "pass"
    checks.append(check_result("contact_sheet_ready", contact_ok, contact_sheet.get("path", "missing")))

    final = manifest.get("final_artifact") or {}
    final_path_text = final.get("path", "")
    zip_path = resolve_manifest_path(pack_dir, final_path_text) if final_path_text else pack_dir / ""
    expected_hash = final.get("sha256")
    actual_hash = sha256_file(zip_path) if zip_path.exists() and zip_path.is_file() else None
    zip_ok = bool(expected_hash) and expected_hash != "pending" and actual_hash == expected_hash
    checks.append(check_result("zip_hash_matches_manifest", zip_ok, final_path_text or "missing"))

    non_actions_ok = manifest.get("non_actions") == NON_ACTIONS
    checks.append(check_result("non_actions_preserved", non_actions_ok, f"{len(manifest.get('non_actions', []))} non-action(s)"))

    forbidden_publish_keys = {"published_at", "publish_result", "platform_post_id", "platform_url"}
    publish_ok = not manifest_has_any_key(manifest, forbidden_publish_keys)
    checks.append(check_result("no_publish_side_effects", publish_ok, "no publish result keys in manifest"))

    credential_markers = (".env", "credential", "credentials", "secret", "token")
    credential_hits = [path.relative_to(pack_dir).as_posix() for path in pack_dir.rglob("*") if path.is_file() and any(marker in path.name.lower() for marker in credential_markers)]
    credential_ok = not credential_hits
    checks.append(check_result("no_credential_artifacts", credential_ok, ", ".join(credential_hits) if credential_hits else "none"))

    reference_crops_summary: dict[str, Any] | None = None
    reference_lock_meta = manifest.get("reference_lock") or {}
    reference_crops = manifest.get("reference_crops") or {}
    if reference_lock_meta or reference_crops:
        reference_lock_path_text = reference_lock_meta.get("path") or reference_crops.get("source_reference_lock") or "QA/reference-lock.json"
        reference_lock_path = pack_dir / reference_lock_path_text
        reference_lock_ok = False
        reference_lock_detail = reference_lock_path_text
        if reference_lock_path.exists():
            try:
                validate_reference_lock(load_json(reference_lock_path))
                reference_lock_ok = True
            except CliError as exc:
                reference_lock_detail = str(exc)
        else:
            reference_lock_detail = f"missing {reference_lock_path_text}"
        checks.append(check_result("reference_lock_schema_valid", reference_lock_ok, reference_lock_detail))

    if reference_crops:
        crop_items = reference_crops.get("crops", [])
        crop_failures: list[str] = []
        no_blur_padding_ok = reference_crops.get("no_blur_padding") is True
        if not no_blur_padding_ok:
            crop_failures.append("no_blur_padding is not true")
        for item in crop_items:
            rel = item.get("path", "")
            crop_path = pack_dir / rel
            platform = item.get("platform", rel or "unknown")
            if not crop_path.exists():
                crop_failures.append(f"missing {platform}:{rel}")
                continue
            try:
                actual_width, actual_height = png_dimensions(crop_path)
            except CliError as exc:
                crop_failures.append(f"invalid png {platform}:{exc}")
                continue
            if actual_width != item.get("width") or actual_height != item.get("height"):
                crop_failures.append(f"dimension mismatch {platform}: {actual_width}x{actual_height} != {item.get('width')}x{item.get('height')}")
            actual_crop_hash = sha256_file(crop_path)
            if actual_crop_hash != item.get("sha256"):
                crop_failures.append(f"sha256 mismatch {platform}:{rel}")
        crops_ok = bool(crop_items) and not crop_failures
        checks.append(check_result("reference_crops_ready", crops_ok, "; ".join(crop_failures) if crop_failures else f"{len(crop_items)} reference crop(s)"))
        reference_crops_summary = {
            "crop_count": len(crop_items),
            "no_blur_padding": no_blur_padding_ok,
            "crops": crop_items,
        }

    generated_assets_summary: dict[str, Any] | None = None
    generated_assets = manifest.get("generated_assets") or {}
    if generated_assets:
        asset_items = generated_assets.get("assets", [])
        asset_failures: list[str] = []
        for item in asset_items:
            rel = item.get("path", "")
            asset_path = pack_dir / rel
            platform = item.get("platform", rel or "unknown")
            if not asset_path.exists():
                asset_failures.append(f"missing {platform}:{rel}")
                continue
            try:
                actual_width, actual_height = png_dimensions(asset_path)
            except CliError as exc:
                asset_failures.append(f"invalid png {platform}:{exc}")
                continue
            if actual_width != item.get("width") or actual_height != item.get("height"):
                asset_failures.append(f"dimension mismatch {platform}: {actual_width}x{actual_height} != {item.get('width')}x{item.get('height')}")
            actual_asset_hash = sha256_file(asset_path)
            if actual_asset_hash != item.get("sha256"):
                asset_failures.append(f"sha256 mismatch {platform}:{rel}")
        assets_ok = bool(asset_items) and not asset_failures and generated_assets.get("non_actions") == NON_ACTIONS
        if generated_assets.get("non_actions") != NON_ACTIONS:
            asset_failures.append("generated asset non_actions mismatch")
        checks.append(check_result("generated_assets_ready", assets_ok, "; ".join(asset_failures) if asset_failures else f"{len(asset_items)} generated asset(s)"))
        generated_assets_summary = {
            "asset_count": len(asset_items),
            "assets": asset_items,
        }

    handoff_ready = all(item["status"] == "pass" for item in checks)
    return {
        "ok": True,
        "summary": "pass" if handoff_ready else "fail",
        "handoff_ready": handoff_ready,
        "campaign_id": manifest.get("campaign_id"),
        "pack_dir": str(pack_dir),
        "checks": checks,
        "non_actions": manifest.get("non_actions", []),
        "final_artifact": {
            "path": str(zip_path),
            "manifest_path": final_path_text,
            "sha256": expected_hash,
            "sha256_match": zip_ok,
        },
        "reference_crops": reference_crops_summary,
        "generated_assets": generated_assets_summary,
    }


def cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.campaign)
    campaign = validate_campaign(path)
    emit({"ok": True, "campaign_id": campaign["campaign_id"], "path": str(path)})
    return 0


def cmd_validate_adapters(args: argparse.Namespace) -> int:
    payload = validate_adapter_contract(Path(args.contract))
    emit(payload)
    return 0 if payload["ok"] else 1


def cmd_publish_dry_run(args: argparse.Namespace) -> int:
    platform_ids = [item.strip() for item in args.platforms.split(",") if item.strip()] if args.platforms else None
    payload = publish_dry_run_plan(Path(args.pack_dir), platform_ids)
    emit(payload)
    return 0


def cmd_validate_sku_consistency(args: argparse.Namespace) -> int:
    payload = validate_sku_consistency([Path(item) for item in args.pack_dirs], args.mode)
    emit(payload)
    return 0 if payload["ok"] else 1


def cmd_list_templates(args: argparse.Namespace) -> int:
    registry = load_registry()
    templates = [
        {
            "id": t["id"],
            "name": t["name"],
            "adapter": t["adapter"],
            "canvas": t["canvas"],
            "quality_gates": t["quality_gates"],
        }
        for t in registry["templates"]
    ]
    if args.json:
        emit({"ok": True, "templates": templates})
    else:
        for t in templates:
            print(f"{t['id']}\t{t['adapter']}\t{t['canvas']['width']}x{t['canvas']['height']}")
    return 0


def cmd_validate_registries(args: argparse.Namespace) -> int:
    checks = validate_registry_consistency()
    ok = all(check["status"] == "pass" for check in checks)
    if args.json:
        emit({"ok": ok, "checks": checks})
    else:
        for check in checks:
            print(f"{check['status'].upper()}\t{check['id']}\t{check['details']}")
    return 0 if ok else 1


def cmd_list_presets(args: argparse.Namespace) -> int:
    preset_registry = load_campaign_presets()
    presets = [
        {
            "id": preset_id,
            "label": preset["label"],
            "description": preset["description"],
            "industry": preset["defaults"]["industry"],
            "content_category": preset["defaults"]["content_category"],
            "visual_style": preset["defaults"]["visual_style"],
            "tone": preset["defaults"]["tone"],
            "recommended_platforms": preset.get("recommended_platforms", []),
        }
        for preset_id, preset in preset_registry.items()
    ]
    if args.json:
        emit({"ok": True, "schema_version": "0.1.0", "presets": presets})
    else:
        for preset in presets:
            print(f"{preset['id']}\t{preset['industry']}\t{preset['content_category']}\t{preset['visual_style']}")
    return 0


def cmd_list_prompts(args: argparse.Namespace) -> int:
    prompt_registry = load_prompt_presets()
    prompts = [
        {
            "id": prompt_id,
            "label": prompt["label"],
            "industry": prompt["industry"],
            "content_category": prompt["content_category"],
            "visual_style": prompt["visual_style"],
            "prompt_template": prompt["prompt_template"],
            "must_show": prompt["must_show"],
            "must_avoid": prompt["must_avoid"],
            "source_standard": prompt["source_standard"],
        }
        for prompt_id, prompt in prompt_registry.items()
    ]
    if args.json:
        emit({"ok": True, "schema_version": "0.1.0", "prompts": prompts})
    else:
        print("prompt_id\tindustry\tcontent_category\tvisual_style")
        for prompt in prompts:
            print(f"{prompt['id']}\t{prompt['industry']}\t{prompt['content_category']}\t{prompt['visual_style']}")
    return 0


def platform_rows() -> list[dict[str, Any]]:
    registry = load_registry()
    aliases = load_platform_aliases()
    templates = templates_by_adapter(registry)
    aliases_by_adapter: dict[str, list[str]] = {}
    for alias, adapter in aliases.items():
        aliases_by_adapter.setdefault(adapter, []).append(alias)
    adapters = sorted(set(aliases_by_adapter) | set(templates))
    rows = []
    for adapter in adapters:
        template = templates.get(adapter)
        canvas = template["canvas"] if template else None
        rows.append({
            "adapter": adapter,
            "aliases": sorted(aliases_by_adapter.get(adapter, [])),
            "template_id": template["id"] if template else None,
            "canvas": canvas,
            "render_supported": bool(template and canvas and canvas.get("format") == "png"),
        })
    return rows


def cmd_list_platforms(args: argparse.Namespace) -> int:
    rows = platform_rows()
    if args.json:
        emit({"ok": True, "platforms": rows})
    else:
        print("adapter\taliases\ttemplate_id\tcanvas\trender_supported")
        for row in rows:
            canvas = row["canvas"]
            canvas_text = f"{canvas['width']}x{canvas['height']}" if canvas else "-"
            print(f"{row['adapter']}\t{','.join(row['aliases'])}\t{row['template_id'] or '-'}\t{canvas_text}\t{str(row['render_supported']).lower()}")
    return 0


def cmd_new_campaign(args: argparse.Namespace) -> int:
    output = Path(args.output)
    if output.exists() and not args.force:
        raise CliError(f"campaign file already exists; use --force to replace: {output}")
    campaign = starter_campaign(args)
    schema = load_json(ROOT / "campaign.schema.json")
    validate_jsonschema(campaign, schema, "campaign")
    write_text(output, json.dumps(campaign, ensure_ascii=False, indent=2) + "\n")
    emit({"ok": True, "campaign_id": campaign["campaign_id"], "path": str(output)})
    return 0


def generate_pack(
    campaign_path: Path,
    output_root: Path,
    *,
    dry_run: bool,
    render_html: bool,
    allow_publish: bool,
    force: bool,
    batch_id: str | None = None,
) -> dict[str, Any]:
    campaign = validate_campaign(campaign_path)
    registry = load_registry()
    enabled_platforms = [p for p in campaign["platforms"] if p.get("enabled")]
    blocked = [p for p in enabled_platforms if p["delivery_mode"] in PUBLISH_MODES]
    if blocked and not allow_publish:
        modes = ", ".join(f"{p['adapter']}:{p['delivery_mode']}" for p in blocked)
        raise CliError(f"publishing-like delivery modes require --allow-publish: {modes}")

    pack_dir = output_root / campaign["campaign_id"]
    if pack_dir.exists() and not force:
        raise CliError(f"output directory already exists; use --force to replace: {pack_dir}")
    if pack_dir.exists():
        shutil.rmtree(pack_dir)
    for sub in ["copy", "QA", "previews", "assets", "platforms"]:
        (pack_dir / sub).mkdir(parents=True, exist_ok=True)

    write_text(pack_dir / "copy" / "brief-summary.md", render_brief_summary(campaign))
    write_text(pack_dir / "QA" / "qa-checklist.md", render_qa_checklist(campaign, registry))
    write_text(pack_dir / "campaign.normalized.json", json.dumps(campaign, ensure_ascii=False, indent=2) + "\n")

    rendered_previews: list[str] = []
    template_by_adapter = templates_by_adapter(registry)
    prompt_evidence = render_prompt_evidence(campaign, enabled_platforms, template_by_adapter)
    prompt_evidence_path = pack_dir / "QA" / "prompt-evidence.json"
    write_text(prompt_evidence_path, json.dumps(prompt_evidence, ensure_ascii=False, indent=2) + "\n")
    if render_html:
        for platform in enabled_platforms:
            adapter = platform["adapter"]
            template = template_by_adapter.get(adapter)
            if not template:
                continue
            template_html = (ROOT / template["source"]["html"]).read_text(encoding="utf-8")
            item = preview_payload(campaign, adapter)
            html_text = render_preview_html(template_html, item)
            out = pack_dir / "previews" / f"{adapter}.html"
            write_text(out, html_text)
            rendered_previews.append(out.relative_to(pack_dir).as_posix())

    selected_templates = [template_by_adapter[p["adapter"]]["id"] for p in enabled_platforms if p["adapter"] in template_by_adapter]
    manifest = {
        "schema_version": "0.1.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "campaign_id": campaign["campaign_id"],
        "client_brand": campaign["workspace"]["brand_name"],
        "dry_run": bool(dry_run),
        "render_html": bool(render_html),
        "selected_platforms": [p["adapter"] for p in enabled_platforms],
        "selected_templates": selected_templates,
        "rendered_previews": rendered_previews,
        "prompt_evidence": {
            "path": prompt_evidence_path.relative_to(pack_dir).as_posix(),
            "packet_count": len(prompt_evidence["prompt_evidence_packets"]),
            "sha256": sha256_file(prompt_evidence_path),
        },
        "non_actions": NON_ACTIONS,
    }
    if batch_id:
        manifest["batch"] = {"batch_id": batch_id, "execution_policy": "local_batch_generate_only"}
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)
    return {"ok": True, "campaign_id": campaign["campaign_id"], "output_dir": str(pack_dir), "manifest": str(pack_dir / "manifest.json")}


def cmd_generate(args: argparse.Namespace) -> int:
    payload = generate_pack(
        Path(args.campaign),
        Path(args.output_root),
        dry_run=bool(args.dry_run),
        render_html=bool(args.render_html),
        allow_publish=bool(args.allow_publish),
        force=bool(args.force),
    )
    emit(payload)
    return 0


def cmd_batch_generate(args: argparse.Namespace) -> int:
    batch_path = Path(args.batch)
    batch = load_json(batch_path)
    batch_id = batch.get("batch_id") or batch_path.stem
    campaigns = batch.get("campaigns")
    if not isinstance(campaigns, list) or not campaigns:
        raise CliError("batch file must contain a non-empty campaigns list")

    output_root = Path(args.output_root)
    report_dir = output_root / "_batches" / str(batch_id)
    report_dir.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    for index, item in enumerate(campaigns):
        if not isinstance(item, dict) or not item.get("campaign_path"):
            items.append({"index": index, "status": "failed", "error": "campaign item must include campaign_path"})
            continue
        campaign_path = Path(item["campaign_path"])
        try:
            generated = generate_pack(
                campaign_path,
                output_root,
                dry_run=bool(args.dry_run),
                render_html=bool(args.render_html),
                allow_publish=bool(args.allow_publish),
                force=bool(args.force),
                batch_id=str(batch_id),
            )
        except Exception as exc:
            items.append({
                "index": index,
                "campaign_path": str(campaign_path),
                "status": "failed",
                "error": str(exc),
            })
            continue
        items.append({
            "index": index,
            "campaign_path": str(campaign_path),
            "campaign_id": generated["campaign_id"],
            "pack_dir": generated["output_dir"],
            "manifest": generated["manifest"],
            "status": "succeeded",
        })

    succeeded = len([item for item in items if item["status"] == "succeeded"])
    failed = len(items) - succeeded
    summary = {"total": len(items), "succeeded": succeeded, "failed": failed}
    payload = {
        "ok": failed == 0,
        "batch_id": str(batch_id),
        "batch_status": "complete" if failed == 0 else "failed",
        "summary": summary,
        "items": items,
        "execution_policy": "local_batch_generate_only",
        "non_actions": NON_ACTIONS,
    }
    report_path = report_dir / "batch-summary.json"
    payload["report_path"] = str(report_path)
    write_text(report_path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    emit(payload)
    return 0 if failed == 0 else 1


def _silent_cli_call(func: Any, namespace: argparse.Namespace) -> int:
    with contextlib.redirect_stdout(io.StringIO()):
        return int(func(namespace))


def _set_manifest_batch_policy(pack_dir: Path, batch_id: str, execution_policy: str) -> None:
    manifest = load_manifest(pack_dir)
    manifest["batch"] = {"batch_id": batch_id, "execution_policy": execution_policy}
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)


def cmd_batch_run(args: argparse.Namespace) -> int:
    batch_path = Path(args.batch)
    batch = load_json(batch_path)
    batch_id = str(batch.get("batch_id") or batch_path.stem)
    campaigns = batch.get("campaigns")
    if not isinstance(campaigns, list) or not campaigns:
        raise CliError("batch file must contain a non-empty campaigns list")

    output_root = Path(args.output_root)
    report_dir = output_root / "_batches" / batch_id
    report_dir.mkdir(parents=True, exist_ok=True)
    pipeline = ["generate", "render-png", "gen-contact-sheet", "export-zip", "inspect"]
    items: list[dict[str, Any]] = []
    for index, item in enumerate(campaigns):
        if not isinstance(item, dict) or not item.get("campaign_path"):
            items.append({"index": index, "status": "failed", "handoff_ready": False, "error": "campaign item must include campaign_path"})
            continue
        campaign_path = Path(item["campaign_path"])
        try:
            generated = generate_pack(
                campaign_path,
                output_root,
                dry_run=True,
                render_html=True,
                allow_publish=bool(args.allow_publish),
                force=bool(args.force),
                batch_id=batch_id,
            )
            pack_dir = Path(generated["output_dir"])
            _set_manifest_batch_policy(pack_dir, batch_id, "local_batch_handoff_only")
            _silent_cli_call(cmd_render_png, argparse.Namespace(pack_dir=str(pack_dir), renderer=args.renderer))
            _silent_cli_call(cmd_gen_contact_sheet, argparse.Namespace(pack_dir=str(pack_dir)))
            zip_path = pack_dir.with_suffix(".zip")
            _silent_cli_call(cmd_export_zip, argparse.Namespace(pack_dir=str(pack_dir), output=None, force=True))
            _set_manifest_batch_policy(pack_dir, batch_id, "local_batch_handoff_only")
            inspect_payload = inspect_pack(pack_dir)
            if not inspect_payload.get("handoff_ready"):
                raise CliError("inspect did not reach handoff_ready")
            manifest = load_manifest(pack_dir)
            items.append({
                "index": index,
                "campaign_path": str(campaign_path),
                "campaign_id": generated["campaign_id"],
                "pack_dir": str(pack_dir),
                "manifest": str(pack_dir / "manifest.json"),
                "zip_path": str(zip_path),
                "final_artifact_hash": manifest.get("final_artifact", {}).get("sha256"),
                "handoff_ready": True,
                "status": "succeeded",
            })
        except Exception as exc:
            items.append({
                "index": index,
                "campaign_path": str(campaign_path),
                "status": "failed",
                "handoff_ready": False,
                "error": str(exc),
            })

    succeeded = len([item for item in items if item["status"] == "succeeded"])
    failed = len(items) - succeeded
    handoff_ready = len([item for item in items if item.get("handoff_ready") is True])
    summary = {"total": len(items), "succeeded": succeeded, "failed": failed, "handoff_ready": handoff_ready}
    payload = {
        "ok": failed == 0,
        "batch_id": batch_id,
        "batch_status": "handoff_ready" if failed == 0 else "failed",
        "summary": summary,
        "items": items,
        "pipeline": pipeline,
        "execution_policy": "local_batch_handoff_only",
        "non_actions": NON_ACTIONS,
    }
    report_path = report_dir / "batch-handoff-summary.json"
    payload["report_path"] = str(report_path)
    write_text(report_path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    # Keep the generic status endpoint pointed at the most advanced report.
    write_text(report_dir / "batch-summary.json", json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    emit(payload)
    return 0 if failed == 0 else 1


def cmd_bundle(args: argparse.Namespace) -> int:
    generated = generate_pack(
        Path(args.campaign),
        Path(args.output_root),
        dry_run=False,
        render_html=True,
        allow_publish=bool(args.allow_publish),
        force=bool(args.force),
    )
    pack_dir = Path(generated["output_dir"])
    _silent_cli_call(cmd_render_png, argparse.Namespace(pack_dir=str(pack_dir), renderer=args.renderer))
    _silent_cli_call(cmd_gen_contact_sheet, argparse.Namespace(pack_dir=str(pack_dir)))
    _silent_cli_call(cmd_export_zip, argparse.Namespace(pack_dir=str(pack_dir), output=None, force=True))
    inspect_payload = inspect_pack(pack_dir)
    if not inspect_payload.get("handoff_ready"):
        raise CliError("inspect did not reach handoff_ready")

    payload = dict(inspect_payload)
    payload.update(
        {
            "bundle_status": "handoff_ready",
            "pipeline": ["generate", "render-png", "gen-contact-sheet", "export-zip", "inspect"],
            "execution_policy": "local_direct_output_only",
            "non_actions": NON_ACTIONS,
            "zip_path": inspect_payload["final_artifact"]["path"],
            "final_artifact_hash": inspect_payload["final_artifact"]["sha256"],
        }
    )
    emit(payload)
    return 0

def _preview_sample_data_span(preview_path: Path) -> tuple[str, int, int, dict[str, Any]]:
    text = preview_path.read_text(encoding="utf-8")
    match = re.search(r'(<script type="application/json" id="sample-data">\n)(.*?)(\n\s*</script>)', text, re.S)
    if not match:
        raise CliError(f"preview does not contain sample-data JSON: {preview_path}")
    try:
        payload = json.loads(match.group(2))
    except json.JSONDecodeError as exc:
        raise CliError(f"preview sample-data is invalid JSON: {preview_path}: {exc}") from exc
    return text, match.start(2), match.end(2), payload


def prepare_raster_previews(
    pack_dir: Path,
    platforms_text: str | None = None,
    visual_style: str = "watercolor_illustration",
    headline: str | None = None,
    body: str | None = None,
    tag: str | None = None,
) -> list[dict[str, Any]]:
    manifest = load_manifest(pack_dir)
    generated_assets = manifest.get("generated_assets", {}).get("assets", [])
    asset_by_platform = {asset.get("platform"): asset for asset in generated_assets}
    available_platforms = [platform for platform in asset_by_platform if platform]
    if platforms_text:
        platforms = [item.strip() for item in platforms_text.split(",") if item.strip()]
    else:
        platforms = available_platforms
    if not platforms:
        raise CliError("no generated asset platforms found; attach generated images first")
    missing = [platform for platform in platforms if platform not in asset_by_platform]
    if missing:
        raise CliError(f"generated asset missing for platform(s): {', '.join(missing)}")

    prepared: list[dict[str, Any]] = []
    for platform in platforms:
        asset = asset_by_platform[platform]
        asset_rel = asset["path"]
        asset_path = pack_dir / asset_rel
        if not asset_path.exists():
            raise CliError(f"generated asset file missing for {platform}: {asset_rel}")
        preview_path = pack_dir / "previews" / f"{platform}.html"
        if not preview_path.exists():
            raise CliError(f"preview file missing for {platform}: {preview_path}")
        text, start, end, payload = _preview_sample_data_span(preview_path)
        payload["image"] = f"../{asset_rel}"
        payload["visual_style"] = visual_style
        if headline is not None:
            payload["headline"] = headline
        if body is not None:
            payload["body"] = body
        if tag is not None:
            payload["tag"] = tag
        preview_path.write_text(text[:start] + json.dumps(payload, ensure_ascii=False) + text[end:], encoding="utf-8")
        prepared.append({
            "platform": platform,
            "preview": preview_path.relative_to(pack_dir).as_posix(),
            "image": payload["image"],
            "visual_style": visual_style,
            "source_asset_sha256": asset.get("sha256"),
        })

    manifest["raster_preview_preparation"] = {
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "prepared_count": len(prepared),
        "platforms": [item["platform"] for item in prepared],
        "visual_style": visual_style,
        "previews": prepared,
        "non_actions": RASTER_PREVIEW_NON_ACTIONS,
    }
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)
    return prepared


def cmd_generate_effect_images(args: argparse.Namespace) -> int:
    payload = run_effect_image_pipeline(
        Path(args.pack_dir),
        provider=args.provider,
        platforms_text=args.platforms,
        handoff_output=args.handoff_output,
        generated_output=args.generated_output,
        command_template=args.command_template,
        renderer=args.renderer,
        visual_style=args.visual_style,
        headline=args.headline,
        body=args.body,
        tag=args.tag,
        force=args.force,
    )
    emit(payload)
    return 0 if payload.get("handoff_ready") else 1


def cmd_prepare_raster_previews(args: argparse.Namespace) -> int:
    pack_dir = Path(args.pack_dir)
    prepared = prepare_raster_previews(
        pack_dir,
        args.platforms,
        args.visual_style,
        args.headline,
        args.body,
        args.tag,
    )
    emit({
        "ok": True,
        "pack_dir": str(pack_dir),
        "prepared_count": len(prepared),
        "prepared_previews": prepared,
        "next_recommended_command": f"social-pack render-png {pack_dir} --renderer playwright",
        "non_actions": RASTER_PREVIEW_NON_ACTIONS,
    })
    return 0


def cmd_render_png(args: argparse.Namespace) -> int:
    pack_dir = Path(args.pack_dir)
    manifest = load_manifest(pack_dir)
    selected_platforms = manifest.get("selected_platforms", [])
    if not selected_platforms:
        raise CliError("manifest has no selected_platforms to render")
    canvas_by_adapter = png_canvas_by_adapter(load_registry())
    preview_paths = {Path(path).stem: pack_dir / path for path in manifest.get("rendered_previews", [])}
    rendered_pngs: list[dict[str, Any]] = []
    for adapter in selected_platforms:
        if adapter not in canvas_by_adapter:
            continue
        width, height = canvas_by_adapter[adapter]
        out = pack_dir / "renders" / f"{adapter}.png"
        if args.renderer == "pillow-placeholder":
            render_placeholder_png(out, adapter, width, height, manifest.get("client_brand", "Client brand"))
        elif args.renderer == "playwright":
            html_path = preview_paths.get(adapter)
            if not html_path or not html_path.exists():
                raise CliError(f"missing HTML preview for {adapter}; run generate --render-html before render-png --renderer playwright")
            render_playwright_png(out, html_path, width, height)
        else:
            raise CliError(f"unsupported PNG renderer: {args.renderer}")
        actual_width, actual_height = png_dimensions(out)
        if (actual_width, actual_height) != (width, height):
            raise CliError(f"renderer {args.renderer} produced {actual_width}x{actual_height} for {adapter}; expected {width}x{height}")
        rendered_pngs.append({
            "path": out.relative_to(pack_dir).as_posix(),
            "width": width,
            "height": height,
            "renderer": args.renderer,
            "source_preview": preview_paths[adapter].relative_to(pack_dir).as_posix() if args.renderer == "playwright" else None,
            "size": out.stat().st_size,
            "sha256": sha256_file(out),
        })
    manifest["render_png"] = True
    manifest["png_renderer"] = args.renderer
    manifest["rendered_pngs"] = rendered_pngs
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)
    emit({"ok": True, "pack_dir": str(pack_dir), "renderer": args.renderer, "rendered_pngs": rendered_pngs})
    return 0


def cmd_gen_contact_sheet(args: argparse.Namespace) -> int:
    pack_dir = Path(args.pack_dir)
    manifest = load_manifest(pack_dir)
    rendered_pngs = manifest.get("rendered_pngs", [])
    if not rendered_pngs:
        raise CliError("manifest has no rendered_pngs; run render-png first")

    checked_pngs: list[dict[str, Any]] = []
    canvas_by_adapter = png_canvas_by_adapter(load_registry())
    for item in rendered_pngs:
        rel_path = item["path"]
        path = pack_dir / rel_path
        if not path.exists():
            raise CliError(f"rendered PNG listed in manifest is missing: {rel_path}")
        adapter = Path(rel_path).stem
        actual_width, actual_height = png_dimensions(path)
        expected_width, expected_height = canvas_by_adapter.get(adapter, (item["width"], item["height"]))
        status = "pass" if (actual_width, actual_height) == (expected_width, expected_height) else "fail"
        checked_pngs.append({
            "path": rel_path,
            "adapter": adapter,
            "kind": "render",
            "actual": {"width": actual_width, "height": actual_height},
            "expected": {"width": expected_width, "height": expected_height},
            "status": status,
            "sha256": sha256_file(path),
        })

    checked_reference_crops: list[dict[str, Any]] = []
    reference_crops = manifest.get("reference_crops") or {}
    for item in reference_crops.get("crops", []):
        rel_path = item["path"]
        path = pack_dir / rel_path
        adapter = item.get("platform") or Path(rel_path).stem
        expected_width = item.get("width")
        expected_height = item.get("height")
        failure_reasons: list[str] = []
        actual_width = 0
        actual_height = 0
        actual_sha = ""
        if not path.exists():
            failure_reasons.append("missing reference crop")
        else:
            try:
                actual_width, actual_height = png_dimensions(path)
            except CliError as exc:
                failure_reasons.append(f"invalid png: {exc}")
            actual_sha = sha256_file(path)
            if actual_width != expected_width or actual_height != expected_height:
                failure_reasons.append(f"dimension mismatch: {actual_width}x{actual_height} != {expected_width}x{expected_height}")
            if actual_sha != item.get("sha256"):
                failure_reasons.append("sha256 mismatch")
        status = "pass" if not failure_reasons and reference_crops.get("no_blur_padding") is True else "fail"
        if reference_crops.get("no_blur_padding") is not True:
            failure_reasons.append("no_blur_padding is not true")
        checked_reference_crops.append({
            "path": rel_path,
            "adapter": adapter,
            "kind": "reference_crop",
            "actual": {"width": actual_width, "height": actual_height},
            "expected": {"width": expected_width, "height": expected_height},
            "status": status,
            "sha256": actual_sha,
            "manifest_sha256": item.get("sha256"),
            "failure_reason": "; ".join(failure_reasons),
        })
    checked_pngs.extend(checked_reference_crops)

    checked_generated_assets: list[dict[str, Any]] = []
    generated_assets = manifest.get("generated_assets") or {}
    for item in generated_assets.get("assets", []):
        rel_path = item["path"]
        path = pack_dir / rel_path
        adapter = item.get("platform") or Path(rel_path).stem
        expected_width = item.get("width")
        expected_height = item.get("height")
        failure_reasons: list[str] = []
        actual_width = 0
        actual_height = 0
        actual_sha = ""
        if not path.exists():
            failure_reasons.append("missing generated asset")
        else:
            try:
                actual_width, actual_height = png_dimensions(path)
            except CliError as exc:
                failure_reasons.append(f"invalid png: {exc}")
            actual_sha = sha256_file(path)
            if actual_width != expected_width or actual_height != expected_height:
                failure_reasons.append(f"dimension mismatch: {actual_width}x{actual_height} != {expected_width}x{expected_height}")
            if actual_sha != item.get("sha256"):
                failure_reasons.append("sha256 mismatch")
        checked_generated_assets.append({
            "path": rel_path,
            "adapter": adapter,
            "kind": "generated_asset",
            "provider": item.get("provider"),
            "actual": {"width": actual_width, "height": actual_height},
            "expected": {"width": expected_width, "height": expected_height},
            "status": "pass" if not failure_reasons else "fail",
            "sha256": actual_sha,
            "manifest_sha256": item.get("sha256"),
            "failure_reason": "; ".join(failure_reasons),
        })
    checked_pngs.extend(checked_generated_assets)

    dimension_qa = "pass" if all(item["status"] == "pass" for item in checked_pngs) else "fail"
    sheet_rel = "QA/contact-sheet.html"
    sheet_path = pack_dir / sheet_rel
    write_text(sheet_path, render_contact_sheet_html(manifest.get("campaign_id", pack_dir.name), checked_pngs))
    manifest["contact_sheet"] = {
        "path": sheet_rel,
        "dimension_qa": dimension_qa,
        "safe_area_overlay": True,
        "checked_pngs": checked_pngs,
        "reference_crop_count": len(checked_reference_crops),
        "reference_crops": checked_reference_crops,
        "generated_asset_count": len(checked_generated_assets),
        "generated_assets": checked_generated_assets,
        "size": sheet_path.stat().st_size,
        "sha256": sha256_file(sheet_path),
    }
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)
    emit({"ok": True, "pack_dir": str(pack_dir), "contact_sheet": sheet_rel, "dimension_qa": dimension_qa})
    return 0


def cmd_export_zip(args: argparse.Namespace) -> int:
    pack_dir = Path(args.pack_dir)
    manifest = load_manifest(pack_dir)
    if not manifest.get("contact_sheet"):
        raise CliError("manifest has no contact_sheet; run gen-contact-sheet first")

    zip_path = Path(args.output) if args.output else pack_dir.with_suffix(".zip")
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists() and not args.force:
        raise CliError(f"zip already exists; use --force to replace: {zip_path}")
    if zip_path.exists():
        zip_path.unlink()

    manifest["final_artifact"] = {
        "path": f"../{zip_path.name}" if zip_path.parent == pack_dir.parent else str(zip_path),
        "type": "zip",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "size": 0,
        "sha256": "pending",
        "note": "Final ZIP hash is written to the pack manifest after archive creation.",
    }
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)

    base = pack_dir.name
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(p for p in pack_dir.rglob("*") if p.is_file()):
            zf.write(path, f"{base}/{path.relative_to(pack_dir).as_posix()}")

    final_hash = sha256_file(zip_path)
    manifest["final_artifact"]["size"] = zip_path.stat().st_size
    manifest["final_artifact"]["sha256"] = final_hash
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)

    emit({"ok": True, "pack_dir": str(pack_dir), "zip_path": str(zip_path), "final_artifact_hash": final_hash})
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    payload = inspect_pack(Path(args.pack_dir))
    emit(payload)
    return 0 if payload["handoff_ready"] else 1


def cmd_inspect_evidence(args: argparse.Namespace) -> int:
    payload = inspect_prompt_evidence(Path(args.path))
    emit(payload)
    return 0 if payload["evidence_ready"] else 1


def cmd_export_image_prompt(args: argparse.Namespace) -> int:
    result, handoff = image_prompt_handoff(Path(args.path), args.platform)
    if handoff is None:
        emit(result)
        return 1
    if args.format == "dcimage":
        print(handoff["dcimage_command"])
        return 0
    if args.output:
        output_path = Path(args.output)
        write_text(output_path, json.dumps(handoff, ensure_ascii=False, indent=2) + "\n")
        emit({"ok": True, "summary": "pass", "format": "json", "output": str(output_path), "platform": args.platform})
    else:
        emit(handoff)
    return 0


def cmd_export_image_prompts(args: argparse.Namespace) -> int:
    result, bundle = image_prompt_handoff_bundle(Path(args.path), args.platforms)
    if bundle is None:
        emit(result)
        return 1
    handoffs = bundle["handoffs"]
    if args.format == "dcimage" and not args.output:
        print("\n".join(handoff["dcimage_command"] for handoff in handoffs))
        return 0
    if args.output:
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)
        if args.format == "json":
            bundle_path = output_dir / "image-prompt-handoff-bundle.json"
            write_text(bundle_path, json.dumps(bundle, ensure_ascii=False, indent=2) + "\n")
            written = [str(bundle_path)]
            for handoff in handoffs:
                platform_path = output_dir / f"{handoff['platform']}.handoff.json"
                write_text(platform_path, json.dumps(handoff, ensure_ascii=False, indent=2) + "\n")
                written.append(str(platform_path))
        else:
            commands = [handoff["dcimage_command"] for handoff in handoffs]
            commands_path = output_dir / "dcimage-commands.txt"
            write_text(commands_path, "\n".join(commands) + "\n")
            written = [str(commands_path)]
            for handoff in handoffs:
                platform_path = output_dir / f"{handoff['platform']}.imagine.txt"
                write_text(platform_path, handoff["dcimage_command"] + "\n")
                written.append(str(platform_path))
        emit({
            "ok": True,
            "summary": "pass",
            "format": args.format,
            "output_dir": str(output_dir),
            "handoff_count": len(handoffs),
            "platforms": bundle["platforms"],
            "written_files": written,
            "execution_policy": bundle["execution_policy"],
            "non_actions": bundle["non_actions"],
        })
    else:
        emit(bundle)
    return 0



def cmd_attach_generated_image(args: argparse.Namespace) -> int:
    asset = attach_generated_image_to_pack(
        Path(args.pack_dir),
        args.platform,
        Path(args.source),
        args.provider,
        Path(args.handoff_json) if args.handoff_json else None,
        args.force,
    )
    emit({
        "ok": True,
        "pack_dir": args.pack_dir,
        "platform": args.platform,
        "provider": args.provider,
        "generated_asset": asset,
        "non_actions": NON_ACTIONS,
    })
    return 0


def cmd_render_reference_crops(args: argparse.Namespace) -> int:
    pack_dir = Path(args.pack_dir)
    manifest = load_manifest(pack_dir)
    crops = render_reference_crops_for_pack(pack_dir)
    reference_lock = load_json(pack_dir / "QA" / "reference-lock.json")
    manifest["reference_crops"] = {
        "renderer": "pillow-reference-crop",
        "source_reference_lock": "QA/reference-lock.json",
        "source_master_asset": reference_lock.get("master_asset", {}).get("path"),
        "no_blur_padding": True,
        "crop_count": len(crops),
        "crops": crops,
    }
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)
    emit({
        "ok": True,
        "pack_dir": str(pack_dir),
        "renderer": "pillow-reference-crop",
        "crop_count": len(crops),
        "reference_crops": crops,
        "non_actions": NON_ACTIONS,
    })
    return 0


def cmd_attach_master_image(args: argparse.Namespace) -> int:
    pack_dir = Path(args.pack_dir)
    manifest = load_manifest(pack_dir)
    source = Path(args.source)
    if not source.exists() or not source.is_file():
        raise CliError(f"master image source does not exist: {source}")
    assets_dir = pack_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    target = assets_dir / source.name
    if target.exists() and not args.force:
        raise CliError(f"master image already exists in pack; use --force to replace: {target}")
    if source.resolve() != target.resolve():
        shutil.copy2(source, target)
    master_rel = target.relative_to(pack_dir).as_posix()
    reference_rel = "QA/reference-lock.json"
    reference_lock = build_reference_lock(pack_dir, manifest, master_rel, args.identity_lock)
    validate_reference_lock(reference_lock)
    reference_path = pack_dir / reference_rel
    write_text(reference_path, json.dumps(reference_lock, ensure_ascii=False, indent=2) + "\n")

    update_prompt_evidence_with_reference_lock(pack_dir, reference_rel, master_rel, args.identity_lock)
    evidence_path = pack_dir / "QA" / "prompt-evidence.json"
    if evidence_path.exists():
        manifest["prompt_evidence"] = {
            "path": evidence_path.relative_to(pack_dir).as_posix(),
            "packet_count": len(load_json(evidence_path).get("prompt_evidence_packets", [])),
            "sha256": sha256_file(evidence_path),
        }

    reference_lock_summary = {
        "path": master_rel,
        "sha256": reference_lock["master_asset"]["sha256"],
        "size": reference_lock["master_asset"]["size"],
    }
    manifest["reference_lock"] = {
        "path": reference_rel,
        "identity_lock": args.identity_lock,
        "master_asset": reference_lock["master_asset"],
        "crop_plan_count": len(reference_lock["crop_plan"]),
        "sha256": sha256_file(reference_path),
    }
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)
    emit({
        "ok": True,
        "pack_dir": str(pack_dir),
        "identity_lock": args.identity_lock,
        "reference_lock": reference_lock_summary,
        "reference_lock_path": reference_rel,
        "crop_plan_count": len(reference_lock["crop_plan"]),
        "non_actions": NON_ACTIONS,
    })
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="social-pack", description="Generate local social media asset packs from campaign briefs.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="Validate a campaign JSON file.")
    p_validate.add_argument("campaign")
    p_validate.set_defaults(func=cmd_validate)

    p_validate_adapters = sub.add_parser("validate-adapters", help="Validate reserved platform adapter contracts.")
    p_validate_adapters.add_argument("contract")
    p_validate_adapters.set_defaults(func=cmd_validate_adapters)

    p_publish_dry_run = sub.add_parser("publish-dry-run", help="Plan a future platform publish in test-mode only; never calls platform APIs.")
    p_publish_dry_run.add_argument("pack_dir")
    p_publish_dry_run.add_argument("--platforms", help="Comma-separated publishing adapter ids, e.g. instagram,x,linkedin. Defaults to all reserved adapters.")
    p_publish_dry_run.set_defaults(func=cmd_publish_dry_run)

    p_sku_consistency = sub.add_parser("validate-sku-consistency", help="Validate product/SKU reference-lock consistency across packs.")
    p_sku_consistency.add_argument("pack_dirs", nargs="+", help="Generated pack directories containing manifest.json reference_lock metadata.")
    p_sku_consistency.add_argument("--mode", choices=["single-sku", "multi-sku"], default="single-sku")
    p_sku_consistency.set_defaults(func=cmd_validate_sku_consistency)

    p_validate_registries = sub.add_parser("validate-registries", help="Validate campaign/template/platform registry consistency.")
    p_validate_registries.add_argument("--json", action="store_true")
    p_validate_registries.set_defaults(func=cmd_validate_registries)

    p_templates = sub.add_parser("list-templates", help="List reusable templates.")
    p_templates.add_argument("--json", action="store_true")
    p_templates.set_defaults(func=cmd_list_templates)

    p_platforms = sub.add_parser("list-platforms", help="List platform aliases, templates, canvas sizes, and render support.")
    p_platforms.add_argument("--json", action="store_true")
    p_platforms.set_defaults(func=cmd_list_platforms)

    p_presets = sub.add_parser("list-presets", help="List campaign starter presets.")
    p_presets.add_argument("--json", action="store_true")
    p_presets.set_defaults(func=cmd_list_presets)

    p_prompts = sub.add_parser("list-prompts", help="List industry prompt presets used by prompt evidence packets.")
    p_prompts.add_argument("--json", action="store_true")
    p_prompts.set_defaults(func=cmd_list_prompts)

    p_new = sub.add_parser("new-campaign", help="Create a schema-valid starter campaign JSON file.")
    p_new.add_argument("--campaign-id", required=True, help="Stable slug, e.g. local-cafe-spring-launch-001.")
    p_new.add_argument("--brand-name", required=True, help="Client or campaign brand name; stored as campaign data only.")
    p_new.add_argument("--topic", required=True, help="Campaign topic or launch theme.")
    p_new.add_argument("--output", required=True, help="Path for the new campaign JSON file.")
    p_new.add_argument("--workspace-name", default="Starter Workspace")
    p_new.add_argument("--preset", default="custom", choices=sorted(load_campaign_presets()), help="Starter defaults for industry, content category, visual style, and tone.")
    p_new.add_argument("--platforms", help="Comma-separated platform aliases, e.g. ig-carousel,ig-story,x-thread.")
    p_new.add_argument("--industry")
    p_new.add_argument("--locale", default="zh-TW")
    p_new.add_argument("--timezone", default="Asia/Taipei")
    p_new.add_argument("--objective", default="Generate a reviewed local social asset pack for this campaign")
    p_new.add_argument("--audience", default="Describe the target audience and context before final generation")
    p_new.add_argument("--offer", default="Describe the offer, product, event, or message")
    p_new.add_argument("--primary-cta", default="Save this post")
    p_new.add_argument("--secondary-cta", default="Share with someone who needs this")
    p_new.add_argument("--keywords", default="campaign, social pack, local handoff")
    p_new.add_argument("--content-category")
    p_new.add_argument("--visual-style")
    p_new.add_argument("--tone")
    p_new.add_argument("--quality-tier", default="premium", choices=["draft", "standard", "premium", "hero"])
    p_new.add_argument("--force", action="store_true")
    p_new.set_defaults(func=cmd_new_campaign)

    p_generate = sub.add_parser("generate", help="Generate a local pack scaffold.")
    p_generate.add_argument("campaign")
    p_generate.add_argument("--output-root", default="outputs")
    p_generate.add_argument("--dry-run", action="store_true")
    p_generate.add_argument("--render-html", action="store_true")
    p_generate.add_argument("--allow-publish", action="store_true", help="Acknowledge publishing-like delivery modes; no actual platform calls are made.")
    p_generate.add_argument("--force", action="store_true")
    p_generate.set_defaults(func=cmd_generate)

    p_bundle = sub.add_parser("bundle", help="Run the full direct-output pipeline and emit a handoff-ready bundle.")
    p_bundle.add_argument("campaign")
    p_bundle.add_argument("--output-root", default="outputs")
    p_bundle.add_argument("--renderer", default="pillow-placeholder", choices=["pillow-placeholder", "playwright"])
    p_bundle.add_argument("--allow-publish", action="store_true", help="Acknowledge publishing-like delivery modes; no actual platform calls are made.")
    p_bundle.add_argument("--force", action="store_true")
    p_bundle.set_defaults(func=cmd_bundle)

    p_batch = sub.add_parser("batch-generate", help="Generate multiple local packs from a batch JSON file and write a summary report.")
    p_batch.add_argument("batch")
    p_batch.add_argument("--output-root", default="outputs")
    p_batch.add_argument("--dry-run", action="store_true")
    p_batch.add_argument("--render-html", action="store_true")
    p_batch.add_argument("--allow-publish", action="store_true", help="Acknowledge publishing-like delivery modes; no actual platform calls are made.")
    p_batch.add_argument("--force", action="store_true")
    p_batch.set_defaults(func=cmd_batch_generate)

    p_batch_run = sub.add_parser("batch-run", help="Run a local full handoff pipeline for every campaign in a batch JSON file.")
    p_batch_run.add_argument("batch")
    p_batch_run.add_argument("--output-root", default="outputs")
    p_batch_run.add_argument("--renderer", default="pillow-placeholder", choices=["pillow-placeholder", "playwright"])
    p_batch_run.add_argument("--allow-publish", action="store_true", help="Acknowledge publishing-like delivery modes; no actual platform calls are made.")
    p_batch_run.add_argument("--force", action="store_true")
    p_batch_run.set_defaults(func=cmd_batch_run)

    p_render_png = sub.add_parser("render-png", help="Render local PNG files from generated pack previews.")
    p_render_png.add_argument("pack_dir")
    p_render_png.add_argument("--renderer", default="pillow-placeholder", choices=["pillow-placeholder", "playwright"])
    p_render_png.set_defaults(func=cmd_render_png)

    p_prepare_raster = sub.add_parser("prepare-raster-previews", help="Rewrite preview payloads to use attached generated raster assets before browser rendering.")
    p_prepare_raster.add_argument("pack_dir")
    p_prepare_raster.add_argument("--platforms", help="Optional comma-separated platform adapter ids. Defaults to all generated assets in the manifest.")
    p_prepare_raster.add_argument("--visual-style", default="watercolor_illustration", help="Preview visual_style value that selects the raster-visible template path.")
    p_prepare_raster.add_argument("--headline", help="Optional shorter headline for rendered cards.")
    p_prepare_raster.add_argument("--body", help="Optional shorter body copy for rendered cards.")
    p_prepare_raster.add_argument("--tag", help="Optional CTA/tag copy for rendered cards.")
    p_prepare_raster.set_defaults(func=cmd_prepare_raster_previews)

    p_contact_sheet = sub.add_parser("gen-contact-sheet", help="Generate an HTML contact sheet and dimension QA from rendered PNGs.")
    p_contact_sheet.add_argument("pack_dir")
    p_contact_sheet.set_defaults(func=cmd_gen_contact_sheet)

    p_export_zip = sub.add_parser("export-zip", help="Create a handoff ZIP archive for a generated pack.")
    p_export_zip.add_argument("pack_dir")
    p_export_zip.add_argument("--output", help="Optional ZIP path. Defaults to <pack-dir>.zip next to the pack directory.")
    p_export_zip.add_argument("--force", action="store_true")
    p_export_zip.set_defaults(func=cmd_export_zip)

    p_inspect = sub.add_parser("inspect", help="Inspect a generated pack and report local handoff readiness.")
    p_inspect.add_argument("pack_dir")
    p_inspect.set_defaults(func=cmd_inspect)

    p_inspect_evidence = sub.add_parser("inspect-evidence", help="Inspect QA/prompt-evidence.json traceability and readiness.")
    p_inspect_evidence.add_argument("path", help="Pack directory or QA/prompt-evidence.json path.")
    p_inspect_evidence.set_defaults(func=cmd_inspect_evidence)

    p_export_prompt = sub.add_parser("export-image-prompt", help="Export a DCimage command or JSON image prompt payload from prompt evidence.")
    p_export_prompt.add_argument("path", help="Pack directory or QA/prompt-evidence.json path.")
    p_export_prompt.add_argument("--platform", required=True, help="Platform adapter id from prompt evidence, e.g. instagram_carousel.")
    p_export_prompt.add_argument("--format", choices=["dcimage", "json"], default="dcimage")
    p_export_prompt.add_argument("--output", help="Optional JSON output path when --format json is used.")
    p_export_prompt.set_defaults(func=cmd_export_image_prompt)

    p_export_prompts = sub.add_parser("export-image-prompts", help="Batch-export DCimage commands or JSON image prompt payloads from prompt evidence.")
    p_export_prompts.add_argument("path", help="Pack directory or QA/prompt-evidence.json path.")
    p_export_prompts.add_argument("--platforms", help="Optional comma-separated platform adapter ids. Defaults to all prompt evidence packets.")
    p_export_prompts.add_argument("--format", choices=["dcimage", "json"], default="json")
    p_export_prompts.add_argument("--output", help="Optional output directory for batch handoff artifacts.")
    p_export_prompts.set_defaults(func=cmd_export_image_prompts)

    p_generate_effect_images = sub.add_parser("generate-effect-images", help="One-step effect-image pipeline: export handoffs, run a provider adapter, attach generated PNGs, QA, ZIP, and inspect.")
    p_generate_effect_images.add_argument("pack_dir")
    p_generate_effect_images.add_argument("--provider", choices=["mock", "command", "comfyui"], default="mock")
    p_generate_effect_images.add_argument("--platforms", help="Optional comma-separated platform adapter ids. Defaults to all prompt evidence packets.")
    p_generate_effect_images.add_argument("--handoff-output", default="handoff")
    p_generate_effect_images.add_argument("--generated-output", default="generated")
    p_generate_effect_images.add_argument("--command-template", help="Shell command template for provider=command. Supports {handoff_json}, {output_path}, {platform}, {pack_dir}, {campaign_id}.")
    p_generate_effect_images.add_argument("--renderer", choices=["pillow-placeholder", "playwright"], default="playwright")
    p_generate_effect_images.add_argument("--visual-style", default="watercolor_illustration")
    p_generate_effect_images.add_argument("--headline")
    p_generate_effect_images.add_argument("--body")
    p_generate_effect_images.add_argument("--tag")
    p_generate_effect_images.add_argument("--force", action="store_true")
    p_generate_effect_images.set_defaults(func=cmd_generate_effect_images)

    p_attach_generated = sub.add_parser("attach-generated-image", help="Attach a manually returned DCimage/image-agent PNG to a pack without provider calls.")
    p_attach_generated.add_argument("pack_dir")
    p_attach_generated.add_argument("--platform", required=True, help="Platform adapter id matching the generated image canvas.")
    p_attach_generated.add_argument("--source", required=True, help="Generated PNG returned by DCimage Bot or an image agent.")
    p_attach_generated.add_argument("--provider", default="dcimage", choices=["dcimage", "image-agent", "manual"])
    p_attach_generated.add_argument("--handoff-json", help="Optional per-platform JSON handoff artifact used to request this image.")
    p_attach_generated.add_argument("--force", action="store_true", help="Replace an existing generated asset for the same platform.")
    p_attach_generated.set_defaults(func=cmd_attach_generated_image)

    p_attach_master = sub.add_parser("attach-master-image", help="Attach an approved master/reference image and create a same-source crop/QA plan.")
    p_attach_master.add_argument("pack_dir")
    p_attach_master.add_argument("--source", required=True, help="Approved master image path to copy into the pack assets directory.")
    p_attach_master.add_argument("--identity-lock", default="product-sku", choices=["product-sku", "subject", "custom"], help="Reference identity gate to apply across platform variants.")
    p_attach_master.add_argument("--force", action="store_true", help="Replace an existing copied master image with the same filename.")
    p_attach_master.set_defaults(func=cmd_attach_master_image)

    p_reference_crops = sub.add_parser("render-reference-crops", help="Render local PNG crop previews from QA/reference-lock.json and the approved master image.")
    p_reference_crops.add_argument("pack_dir")
    p_reference_crops.set_defaults(func=cmd_render_reference_crops)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except CliError as exc:
        emit({"ok": False, "error": str(exc)}, stream=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        emit({"ok": False, "error": f"invalid JSON: {exc}"}, stream=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

