from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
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
ADAPTER_TEMPLATE = {
    "x_thread": "editorial-x-thread-card",
    "instagram_carousel": "editorial-instagram-carousel-card",
    "instagram_story": "editorial-instagram-story-frame",
}


class CliError(Exception):
    pass


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def emit(payload: dict[str, Any], *, stream=sys.stdout) -> None:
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


def preview_payload(campaign: dict[str, Any], adapter: str) -> dict[str, str]:
    workspace = campaign["workspace"]
    brief = campaign["brief"]
    profile = campaign["prompt_profile"]
    return {
        "mode": adapter,
        "brand_name": workspace["brand_name"],
        "brand_context": profile["content_category"].replace("_", " ").title(),
        "kicker": brief["topic"].upper()[:36],
        "headline": brief.get("story_angle") or brief.get("offer") or brief["objective"],
        "body": brief["audience"],
        "tag": brief["cta"]["primary"],
        "image": "../../templates/samples/placeholder-gradient.svg",
    }


def render_preview_html(template_html: str, item: dict[str, str]) -> str:
    json_payload = json.dumps(item, ensure_ascii=False).replace("</", "<\\/")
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


def cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.campaign)
    campaign = validate_campaign(path)
    emit({"ok": True, "campaign_id": campaign["campaign_id"], "path": str(path)})
    return 0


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


def cmd_generate(args: argparse.Namespace) -> int:
    campaign = validate_campaign(Path(args.campaign))
    registry = load_registry()
    enabled_platforms = [p for p in campaign["platforms"] if p.get("enabled")]
    blocked = [p for p in enabled_platforms if p["delivery_mode"] in PUBLISH_MODES]
    if blocked and not args.allow_publish:
        modes = ", ".join(f"{p['adapter']}:{p['delivery_mode']}" for p in blocked)
        raise CliError(f"publishing-like delivery modes require --allow-publish: {modes}")

    output_root = Path(args.output_root)
    pack_dir = output_root / campaign["campaign_id"]
    if pack_dir.exists() and not args.force:
        raise CliError(f"output directory already exists; use --force to replace: {pack_dir}")
    if pack_dir.exists():
        shutil.rmtree(pack_dir)
    for sub in ["copy", "QA", "previews", "assets", "platforms"]:
        (pack_dir / sub).mkdir(parents=True, exist_ok=True)

    write_text(pack_dir / "copy" / "brief-summary.md", render_brief_summary(campaign))
    write_text(pack_dir / "QA" / "qa-checklist.md", render_qa_checklist(campaign, registry))
    write_text(pack_dir / "campaign.normalized.json", json.dumps(campaign, ensure_ascii=False, indent=2) + "\n")

    rendered_previews: list[str] = []
    if args.render_html:
        template_html = (ROOT / "templates" / "platform" / "editorial-card.html").read_text(encoding="utf-8")
        for platform in enabled_platforms:
            adapter = platform["adapter"]
            if adapter not in ADAPTER_TEMPLATE:
                continue
            item = preview_payload(campaign, adapter)
            html_text = render_preview_html(template_html, item)
            out = pack_dir / "previews" / f"{adapter}.html"
            write_text(out, html_text)
            rendered_previews.append(out.relative_to(pack_dir).as_posix())

    selected_templates = [ADAPTER_TEMPLATE[p["adapter"]] for p in enabled_platforms if p["adapter"] in ADAPTER_TEMPLATE]
    manifest = {
        "schema_version": "0.1.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "campaign_id": campaign["campaign_id"],
        "client_brand": campaign["workspace"]["brand_name"],
        "dry_run": bool(args.dry_run),
        "render_html": bool(args.render_html),
        "selected_platforms": [p["adapter"] for p in enabled_platforms],
        "selected_templates": selected_templates,
        "rendered_previews": rendered_previews,
        "non_actions": NON_ACTIONS,
    }
    manifest["artifacts"] = collect_artifacts(pack_dir)
    write_manifest_and_hashes(pack_dir, manifest)
    emit({"ok": True, "campaign_id": campaign["campaign_id"], "output_dir": str(pack_dir), "manifest": str(pack_dir / "manifest.json")})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="social-pack", description="Generate local social media asset packs from campaign briefs.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="Validate a campaign JSON file.")
    p_validate.add_argument("campaign")
    p_validate.set_defaults(func=cmd_validate)

    p_templates = sub.add_parser("list-templates", help="List reusable templates.")
    p_templates.add_argument("--json", action="store_true")
    p_templates.set_defaults(func=cmd_list_templates)

    p_generate = sub.add_parser("generate", help="Generate a local pack scaffold.")
    p_generate.add_argument("campaign")
    p_generate.add_argument("--output-root", default="outputs")
    p_generate.add_argument("--dry-run", action="store_true")
    p_generate.add_argument("--render-html", action="store_true")
    p_generate.add_argument("--allow-publish", action="store_true", help="Acknowledge publishing-like delivery modes; no actual platform calls are made.")
    p_generate.add_argument("--force", action="store_true")
    p_generate.set_defaults(func=cmd_generate)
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
