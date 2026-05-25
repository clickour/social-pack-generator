#!/usr/bin/env python3
"""Validate Social Pack Generator schema, template registry, and static template invariants."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def validate_with_jsonschema(instance, schema, label: str) -> None:
    try:
        import jsonschema  # type: ignore
    except Exception as exc:  # pragma: no cover - dependency may be absent in minimal envs
        print(f"SKIP jsonschema validation for {label}: {type(exc).__name__}")
        return
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(instance=instance, schema=schema)
    print(f"PASS jsonschema: {label}")


def validate_schema_document(schema, label: str) -> None:
    try:
        import jsonschema  # type: ignore
    except Exception as exc:  # pragma: no cover - dependency may be absent in minimal envs
        print(f"SKIP schema document validation for {label}: {type(exc).__name__}")
        return
    jsonschema.Draft202012Validator.check_schema(schema)
    print(f"PASS schema document: {label}")


def assert_no_brand_lock(text: str, path: Path) -> None:
    former_brand_pattern = re.compile(r"e" r"z2" r"fun", re.IGNORECASE)
    if former_brand_pattern.search(text):
        raise AssertionError(f"former brand-specific term found in {path}")


def main() -> None:
    campaign_schema = load_json(ROOT / "campaign.schema.json")
    campaign_example = load_json(ROOT / "examples" / "campaign.example.json")
    registry_schema = load_json(ROOT / "templates" / "template-registry.schema.json")
    registry = load_json(ROOT / "templates" / "template-registry.json")
    preset_schema = load_json(ROOT / "presets" / "campaign-presets.schema.json")
    presets = load_json(ROOT / "presets" / "campaign-presets.json")
    alias_schema = load_json(ROOT / "presets" / "platform-aliases.schema.json")
    platform_aliases = load_json(ROOT / "presets" / "platform-aliases.json")
    prompt_schema = load_json(ROOT / "prompts" / "prompt-presets.schema.json")
    prompt_presets = load_json(ROOT / "prompts" / "prompt-presets.json")
    reference_lock_schema = load_json(ROOT / "QA" / "reference-lock.schema.json")

    validate_with_jsonschema(campaign_example, campaign_schema, "campaign example")
    validate_with_jsonschema(registry, registry_schema, "template registry")
    validate_with_jsonschema(presets, preset_schema, "campaign presets")
    validate_with_jsonschema(platform_aliases, alias_schema, "platform aliases")
    validate_with_jsonschema(prompt_presets, prompt_schema, "prompt presets")
    validate_schema_document(reference_lock_schema, "reference lock")

    preset_ids = [preset["id"] for preset in presets["presets"]]
    if preset_ids != sorted(preset_ids):
        raise AssertionError("campaign preset ids must be sorted")
    if len(preset_ids) != len(set(preset_ids)):
        raise AssertionError("campaign preset ids must be unique")

    alias_ids = [alias["alias"] for alias in platform_aliases["aliases"]]
    if alias_ids != sorted(alias_ids):
        raise AssertionError("platform aliases must be sorted")
    if len(alias_ids) != len(set(alias_ids)):
        raise AssertionError("platform aliases must be unique")

    prompt_ids = [prompt["id"] for prompt in prompt_presets["prompts"]]
    if prompt_ids != sorted(prompt_ids):
        raise AssertionError("prompt preset ids must be sorted")
    if len(prompt_ids) != len(set(prompt_ids)):
        raise AssertionError("prompt preset ids must be unique")
    prompt_text = json.dumps(prompt_presets, ensure_ascii=False)
    for placeholder in ["[BRAND]", "[INDUSTRY]", "[SUBJECT]", "[OFFER]", "[CTA]"]:
        if placeholder not in prompt_text:
            raise AssertionError(f"prompt presets missing placeholder: {placeholder}")
    assert_no_brand_lock(prompt_text, ROOT / "prompts" / "prompt-presets.json")

    alias_map = {alias["alias"]: alias["adapter"] for alias in platform_aliases["aliases"]}
    alias_adapters = set(alias_map.values())

    templates = registry["templates"]
    if len(templates) < 3:
        raise AssertionError("expected at least 3 extracted starter templates")

    ids = [t["id"] for t in templates]
    if len(ids) != len(set(ids)):
        raise AssertionError("template ids must be unique")

    template_adapters = [t["adapter"] for t in templates]
    duplicate_template_adapters = sorted({adapter for adapter in template_adapters if template_adapters.count(adapter) > 1})
    if duplicate_template_adapters:
        raise AssertionError(f"template adapters must be unique: {duplicate_template_adapters}")
    template_adapter_set = set(template_adapters)
    template_adapters_without_aliases = sorted(template_adapter_set - alias_adapters)
    if template_adapters_without_aliases:
        raise AssertionError(f"template adapters missing aliases: {template_adapters_without_aliases}")
    alias_adapters_without_templates = sorted(alias_adapters - template_adapter_set)
    if alias_adapters_without_templates:
        raise AssertionError(f"alias adapters missing templates: {alias_adapters_without_templates}")
    unknown_recommended = []
    for preset in presets["presets"]:
        for alias in preset.get("recommended_platforms", []):
            if alias not in alias_map:
                unknown_recommended.append(f"{preset['id']}:{alias}")
    if unknown_recommended:
        raise AssertionError(f"recommended platforms must resolve: {unknown_recommended}")

    for template in templates:
        html_path = ROOT / template["source"]["html"]
        if not html_path.exists():
            raise AssertionError(f"missing html source: {html_path}")
        for css in template["source"].get("css", []):
            css_path = ROOT / css
            if not css_path.exists():
                raise AssertionError(f"missing css source: {css_path}")
        gates = set(template["quality_gates"])
        required = {"dimension_check", "safe_area_check", "hash_manifest"}
        if not required.issubset(gates):
            raise AssertionError(f"template {template['id']} missing required gates: {required - gates}")

    for rel in [
        "README.md",
        "docs/SPEC.md",
        "docs/ROADMAP.md",
        "docs/TEMPLATE_ARCHITECTURE.md",
        "templates/platform/editorial-card.html",
        "templates/shared/base.css",
        "templates/template-registry.json",
    ]:
        path = ROOT / rel
        assert_no_brand_lock(path.read_text(encoding="utf-8"), path)

    html = (ROOT / "templates/platform/editorial-card.html").read_text(encoding="utf-8")
    for token in ["brand_name", "headline", "safeText", "data-mode"]:
        if token not in html:
            raise AssertionError(f"editorial-card.html missing token: {token}")

    css = (ROOT / "templates/shared/base.css").read_text(encoding="utf-8")
    for mode in ["x_thread", "instagram_carousel", "instagram_story"]:
        if f'data-mode="{mode}"' not in css:
            raise AssertionError(f"base.css missing mode styles: {mode}")

    print("PASS cross-registry consistency")
    print("PASS template static invariants")


if __name__ == "__main__":
    main()
