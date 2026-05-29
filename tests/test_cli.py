from __future__ import annotations

import json
import hashlib
import os
import struct
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "social_pack" / "cli.py"
EXAMPLE = ROOT / "examples" / "campaign.example.json"
ADAPTER_CONTRACT = ROOT / "contracts" / "platform-adapters.json"


def run_cli(*args: str, cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=cwd or ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        env=env,
    )


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as f:
        assert f.read(8) == b"\x89PNG\r\n\x1a\n"
        length = struct.unpack(">I", f.read(4))[0]
        assert f.read(4) == b"IHDR"
        assert length == 13
        return struct.unpack(">II", f.read(8))


def validate_jsonschema(instance: Any, schema: Any) -> None:
    import jsonschema
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(instance=instance, schema=schema)


def test_github_actions_ci_workflow_runs_local_quality_gates() -> None:
    workflow_path = ROOT / ".github" / "workflows" / "ci.yml"
    assert workflow_path.exists()
    text = workflow_path.read_text(encoding="utf-8")
    required_snippets = [
        "name: CI",
        "pull_request:",
        "push:",
        "branches: [main]",
        "actions/checkout@v4",
        "actions/setup-python@v5",
        "python-version: '3.12'",
        "python -m pip install -e .[dev,validate]",
        "python -m json.tool campaign.schema.json",
        "python social_pack/cli.py validate examples/campaign.example.json",
        "python social_pack/cli.py validate-adapters contracts/platform-adapters.json",
        "python social_pack/cli.py validate-registries --json",
        "python scripts/validate_templates.py",
        "python -m py_compile social_pack/cli.py scripts/validate_templates.py",
        "python -m pytest tests/ -q",
        "git diff --check",
    ]
    for snippet in required_snippets:
        assert snippet in text
    forbidden = ["secrets.", "deploy", "publish", "playwright install", "curl "]
    lowered = text.lower()
    for token in forbidden:
        assert token not in lowered


def test_registry_authoring_guide_documents_safe_extension_workflow() -> None:
    guide_path = ROOT / "docs" / "REGISTRIES.md"
    assert guide_path.exists()
    text = guide_path.read_text(encoding="utf-8")
    required = [
        "# Registry Authoring Guide",
        "presets/campaign-presets.json",
        "presets/platform-aliases.json",
        "templates/template-registry.json",
        "recommended_platforms",
        "social-pack validate-registries --json",
        "python scripts/validate_templates.py",
        "python -m pytest tests/ -q",
        "No credentials",
        "No platform publishing",
        "Checklist",
    ]
    for snippet in required:
        assert snippet in text


def test_readme_links_registry_authoring_guide_and_ci() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/REGISTRIES.md" in text
    assert ".github/workflows/ci.yml" in text


def test_branch_protection_policy_file_requires_exact_ci_check() -> None:
    policy_path = ROOT / ".github" / "branch-protection-main.json"
    assert policy_path.exists()
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    assert policy["branch"] == "main"
    assert policy["required_status_checks"]["strict"] is True
    assert policy["required_status_checks"]["contexts"] == ["Local quality gates"]
    assert policy["required_pull_request_reviews"]["required_approving_review_count"] == 1
    assert policy["required_pull_request_reviews"]["dismiss_stale_reviews"] is True
    assert policy["required_conversation_resolution"] is True
    assert policy["allow_force_pushes"] is False
    assert policy["allow_deletions"] is False
    assert policy["non_actions"] == [
        "no deployment",
        "no public staging host",
        "no DNS changes",
        "no platform publishing",
        "no GitHub secrets added",
    ]


def test_branch_protection_policy_doc_records_followthrough_evidence() -> None:
    doc_path = ROOT / ".github" / "BRANCH_PROTECTION.md"
    assert doc_path.exists()
    text = doc_path.read_text(encoding="utf-8")
    required = [
        "# Branch Protection Policy — main",
        "Required status check: `Local quality gates`",
        "Workflow: `CI`",
        "Branch: `main`",
        "Remote CI evidence",
        "actions/runs/26362237511",
        "a46a1dc0ace59a4d2fe7ddea2df86bc5ab77fa7f",
        "No deployment",
        "No public staging host",
        "No DNS changes",
        "No platform publishing",
        "No GitHub secrets added",
        "Branch protection API attempt",
        "HTTP 403",
        "Upgrade to GitHub Pro or make this repository public to enable this feature.",
        "Policy-as-file active; remote enforcement not applied",
    ]
    for snippet in required:
        assert snippet in text


def test_apply_branch_protection_helper_defaults_to_dry_run() -> None:
    helper = ROOT / "scripts" / "apply_branch_protection.py"
    assert helper.exists()
    result = subprocess.run(
        [sys.executable, str(helper), "--repo", "clickour/social-pack-generator"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["dry_run"] is True
    assert payload["method"] == "PUT"
    assert payload["url"] == "https://api.github.com/repos/clickour/social-pack-generator/branches/main/protection"
    assert payload["payload"]["required_status_checks"]["contexts"] == ["Local quality gates"]
    assert payload["non_actions"] == [
        "no deployment",
        "no public staging host",
        "no DNS changes",
        "no platform publishing",
        "no GitHub secrets added",
    ]


def test_apply_branch_protection_helper_requires_token_for_apply() -> None:
    helper = ROOT / "scripts" / "apply_branch_protection.py"
    env = dict(os.environ)
    env.pop("GITHUB_TOKEN", None)
    result = subprocess.run(
        [sys.executable, str(helper), "--repo", "clickour/social-pack-generator", "--apply"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        env=env,
    )
    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "GITHUB_TOKEN" in payload["error"]


def test_ci_troubleshooting_doc_and_badge_are_linked() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "actions/workflows/ci.yml/badge.svg" in readme
    assert "docs/CI.md" in readme
    doc = (ROOT / "docs" / "CI.md")
    assert doc.exists()
    text = doc.read_text(encoding="utf-8")
    required = [
        "# CI Troubleshooting",
        "Local quality gates",
        "gh run list --workflow CI",
        "gh run view",
        "scripts/apply_branch_protection.py",
        "--apply",
        "GITHUB_TOKEN",
        "HTTP 403",
        "no deployment",
        "no platform publishing",
        "social-pack validate-registries --json",
    ]
    for snippet in required:
        assert snippet in text


def test_brand_neutral_social_prompt_standards_are_documented() -> None:
    doc_path = ROOT / "docs" / "SOCIAL_PROMPT_STANDARDS.md"
    assert doc_path.exists()
    text = doc_path.read_text(encoding="utf-8")
    required = [
        "# Social Prompt Standards",
        "Brand-neutral and industry-agnostic",
        "Multi-industry visual prompt template",
        "Platform canvas recipes",
        "X / Twitter thread card",
        "Instagram carousel card",
        "Story / Reels / Shorts teaser",
        "Copy generation prompts",
        "Campaign brief expansion prompt",
        "Visual QA prompt",
        "Delivery rules",
        "Discord delivery must attach MEDIA:/absolute/path",
        "No automatic publishing",
        "[BRAND]",
        "[INDUSTRY]",
        "[SUBJECT]",
        "[PLATFORM]",
    ]
    for snippet in required:
        assert snippet in text
    forbidden_lock_ins = ["EZ2Fun", "Taichung", "Taiwan routes", "Western Platform Pack v1"]
    for token in forbidden_lock_ins:
        assert token not in text


def test_readme_links_social_prompt_standards() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/SOCIAL_PROMPT_STANDARDS.md" in readme


def test_social_prompt_standards_include_brand_neutral_industry_examples() -> None:
    text = (ROOT / "docs" / "SOCIAL_PROMPT_STANDARDS.md").read_text(encoding="utf-8")
    required_industries = [
        "food_beverage",
        "retail_ecommerce",
        "education_courses",
        "real_estate",
        "health_wellness",
        "events_community",
        "b2b_saas",
        "local_services",
        "creator_personal_brand",
        "nonprofit_public_sector",
    ]
    for industry in required_industries:
        assert industry in text
    assert "Use these as examples, not lock-ins" in text
    assert "[SUBJECT]" in text and "[OFFER]" in text and "[CTA]" in text


def test_generate_writes_prompt_evidence_packet_for_each_selected_platform(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    result = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run", "--render-html")
    assert result.returncode == 0, result.stderr
    pack_dir = Path(json.loads(result.stdout)["output_dir"])
    evidence_path = pack_dir / "QA" / "prompt-evidence.json"
    assert evidence_path.exists()

    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    assert evidence["schema_version"] == "0.1.0"
    assert evidence["campaign_id"] == "local-cafe-spring-launch-001"
    assert evidence["source_standard"] == "docs/SOCIAL_PROMPT_STANDARDS.md"
    assert evidence["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]
    packets = evidence["prompt_evidence_packets"]
    assert {item["platform"] for item in packets} == {"instagram_carousel", "instagram_story", "x_thread"}
    for packet in packets:
        for key in ["image_generation_prompt", "negative_prompt", "alt_text", "must_show", "must_avoid", "source_metadata"]:
            assert key in packet
        assert "North Star Cafe" in packet["image_generation_prompt"]
        assert "food beverage" in packet["alt_text"].lower()
        assert isinstance(packet["must_show"], list) and packet["must_show"]
        assert isinstance(packet["must_avoid"], list) and packet["must_avoid"]
        assert packet["source_metadata"]["standard_doc"] == "docs/SOCIAL_PROMPT_STANDARDS.md"
        assert packet["source_metadata"]["template_id"]

    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["prompt_evidence"]["path"] == "QA/prompt-evidence.json"
    assert manifest["prompt_evidence"]["packet_count"] == 3
    assert len(manifest["prompt_evidence"]["sha256"]) == 64
    assert "QA/prompt-evidence.json" in (pack_dir / "sha256.txt").read_text(encoding="utf-8")


def test_prompt_presets_registry_exists_and_is_brand_neutral() -> None:
    registry_path = ROOT / "prompts" / "prompt-presets.json"
    schema_path = ROOT / "prompts" / "prompt-presets.schema.json"
    assert registry_path.exists()
    assert schema_path.exists()
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    assert registry["schema_version"] == "0.1.0"
    assert registry["preset_kind"] == "prompt_presets"
    preset_ids = [item["id"] for item in registry["prompts"]]
    assert preset_ids == sorted(preset_ids)
    assert len(preset_ids) == len(set(preset_ids))
    expected = {
        "b2b_saas",
        "creator_personal_brand",
        "education_courses",
        "events_community",
        "food_beverage",
        "health_wellness",
        "local_services",
        "nonprofit_public_sector",
        "real_estate",
        "retail_ecommerce",
        "travel_tourism",
    }
    assert expected.issubset(set(preset_ids))
    text = registry_path.read_text(encoding="utf-8")
    for placeholder in ["[BRAND]", "[INDUSTRY]", "[SUBJECT]", "[OFFER]", "[CTA]"]:
        assert placeholder in text
    for forbidden in ["EZ2Fun", "Taichung", "Western Platform Pack v1"]:
        assert forbidden not in text


def test_list_prompts_returns_prompt_presets_json_and_human_output() -> None:
    result = run_cli("list-prompts", "--json")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["schema_version"] == "0.1.0"
    by_id = {item["id"]: item for item in payload["prompts"]}
    assert by_id["food_beverage"]["industry"] == "food_beverage"
    assert by_id["food_beverage"]["prompt_template"].startswith("Create")
    assert "plated hero product" in by_id["food_beverage"]["must_show"]
    assert "fake health claim" in by_id["health_wellness"]["must_avoid"]

    human = run_cli("list-prompts")
    assert human.returncode == 0, human.stderr
    assert "prompt_id" in human.stdout
    assert "food_beverage" in human.stdout
    assert "premium_editorial_photography" in human.stdout


def test_generate_prompt_evidence_uses_matching_prompt_preset(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    result = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert result.returncode == 0, result.stderr
    pack_dir = Path(json.loads(result.stdout)["output_dir"])
    evidence = json.loads((pack_dir / "QA" / "prompt-evidence.json").read_text(encoding="utf-8"))
    for packet in evidence["prompt_evidence_packets"]:
        metadata = packet["source_metadata"]
        assert metadata["prompt_preset_id"] == "food_beverage"
        assert metadata["prompt_registry"] == "prompts/prompt-presets.json"
        assert "plated hero product" in packet["must_show"]
        assert "fake discount badge" in packet["must_avoid"]
        assert "Seasonal strawberry mille-feuille set" in packet["image_generation_prompt"]


def test_prompt_evidence_encodes_product_visual_consistency_policy(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    result = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert result.returncode == 0, result.stderr
    pack_dir = Path(json.loads(result.stdout)["output_dir"])
    evidence = json.loads((pack_dir / "QA" / "prompt-evidence.json").read_text(encoding="utf-8"))

    for packet in evidence["prompt_evidence_packets"]:
        policy = packet["visual_generation_policy"]
        assert policy["platform_native_final_required"] is True
        assert policy["blur_padding_policy"] == "fallback_or_draft_only"
        assert policy["subject_preservation_gate"] == "required"
        assert policy["story_product_scaling"] == "shrink_to_fit_complete_product_before_crop"
        assert policy["product_identity_lock"] == "same_source_or_reference_locked_required"
        assert "product/SKU variants must preserve ingredient, topping, decoration, shape, and packaging identity" in policy["qa_notes"]
        assert "Do not independently generate per-platform product variants that change SKU identity." in packet["negative_prompt"]
        assert "same product identity across platform variants" in packet["must_show"]
        assert "blur padding in final output" in packet["must_avoid"]


def test_social_prompt_standards_document_product_consistency_and_no_blur_padding() -> None:
    text = (ROOT / "docs" / "SOCIAL_PROMPT_STANDARDS.md").read_text(encoding="utf-8")
    required = [
        "Product / SKU consistency gate",
        "same-source or reference-locked master product image",
        "ingredient, topping, decoration, shape, and packaging identity",
        "Blur padding is fallback/draft only",
        "Story / vertical product canvases may shrink the product to keep it complete",
        "platform-native scenario generation is acceptable for non-SKU campaigns",
    ]
    for snippet in required:
        assert snippet in text


def test_inspect_evidence_accepts_pack_directory_and_reports_traceability(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert generate.returncode == 0, generate.stderr
    pack_dir = Path(json.loads(generate.stdout)["output_dir"])

    result = run_cli("inspect-evidence", str(pack_dir))
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["summary"] == "pass"
    assert payload["evidence_ready"] is True
    assert payload["campaign_id"] == "local-cafe-spring-launch-001"
    assert payload["packet_count"] == 3
    assert payload["prompt_preset_ids"] == ["food_beverage"]
    assert {check["id"] for check in payload["checks"]} >= {
        "evidence_exists",
        "required_top_level_fields",
        "required_packet_fields",
        "prompt_registry_exists",
        "prompt_preset_ids_resolve",
        "placeholders_replaced",
        "must_show_must_avoid_present",
        "non_actions_preserved",
    }
    assert all(check["status"] == "pass" for check in payload["checks"])

    evidence_path = pack_dir / "QA" / "prompt-evidence.json"
    path_result = run_cli("inspect-evidence", str(evidence_path))
    assert path_result.returncode == 0, path_result.stderr
    assert json.loads(path_result.stdout)["evidence_path"] == str(evidence_path)


def test_inspect_evidence_rejects_unresolved_placeholder_and_unknown_preset(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert generate.returncode == 0, generate.stderr
    pack_dir = Path(json.loads(generate.stdout)["output_dir"])
    evidence_path = pack_dir / "QA" / "prompt-evidence.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    evidence["prompt_evidence_packets"][0]["image_generation_prompt"] += " [BRAND]"
    evidence["prompt_evidence_packets"][0]["source_metadata"]["prompt_preset_id"] = "missing_prompt_preset"
    evidence_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = run_cli("inspect-evidence", str(pack_dir))
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["ok"] is False
    assert payload["summary"] == "fail"
    failed = {check["id"]: check for check in payload["checks"] if check["status"] == "fail"}
    assert "prompt_preset_ids_resolve" in failed
    assert "placeholders_replaced" in failed
    assert "missing_prompt_preset" in failed["prompt_preset_ids_resolve"]["details"]
    assert "[BRAND]" in failed["placeholders_replaced"]["details"]


def test_export_image_prompt_writes_dcimage_command_and_json_payload(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert generate.returncode == 0, generate.stderr
    pack_dir = Path(json.loads(generate.stdout)["output_dir"])
    handoff_path = tmp_path / "instagram-carousel-handoff.json"

    result = run_cli(
        "export-image-prompt",
        str(pack_dir),
        "--platform",
        "instagram_carousel",
        "--format",
        "json",
        "--output",
        str(handoff_path),
    )
    assert result.returncode == 0, result.stderr
    stdout_payload = json.loads(result.stdout)
    assert stdout_payload["ok"] is True
    assert stdout_payload["format"] == "json"
    assert stdout_payload["output"] == str(handoff_path)
    assert handoff_path.exists()

    payload = json.loads(handoff_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "0.1.0"
    assert payload["handoff_kind"] == "image_prompt_handoff"
    assert payload["platform"] == "instagram_carousel"
    assert payload["dcimage_command"].startswith("!imagine ")
    assert "Seasonal strawberry mille-feuille set" in payload["dcimage_command"]
    assert "--negative" in payload["dcimage_command"]
    assert payload["image_api_payload"]["prompt"] == payload["source_packet"]["image_generation_prompt"]
    assert payload["image_api_payload"]["negative_prompt"] == payload["source_packet"]["negative_prompt"]
    assert payload["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]
    assert payload["execution_policy"] == "handoff only; no provider call performed"


def test_export_image_prompt_dcimage_stdout_and_unknown_platform_failure(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert generate.returncode == 0, generate.stderr
    pack_dir = Path(json.loads(generate.stdout)["output_dir"])

    result = run_cli("export-image-prompt", str(pack_dir), "--platform", "x_thread", "--format", "dcimage")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("!imagine ")
    assert "x_thread" in result.stdout
    assert "--negative" in result.stdout
    assert "[BRAND]" not in result.stdout

    missing = run_cli("export-image-prompt", str(pack_dir), "--platform", "missing_platform", "--format", "json")
    assert missing.returncode == 1
    error_payload = json.loads(missing.stdout)
    assert error_payload["ok"] is False
    assert error_payload["summary"] == "fail"
    assert "missing_platform" in error_payload["error"]


def test_export_image_prompts_batch_writes_json_bundle_and_per_platform_payloads(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert generate.returncode == 0, generate.stderr
    pack_dir = Path(json.loads(generate.stdout)["output_dir"])
    handoff_dir = tmp_path / "image-handoff"

    result = run_cli(
        "export-image-prompts",
        str(pack_dir),
        "--format",
        "json",
        "--output",
        str(handoff_dir),
    )
    assert result.returncode == 0, result.stderr
    stdout_payload = json.loads(result.stdout)
    assert stdout_payload["ok"] is True
    assert stdout_payload["format"] == "json"
    assert stdout_payload["handoff_count"] == 3
    assert stdout_payload["output_dir"] == str(handoff_dir)
    assert set(stdout_payload["platforms"]) == {"instagram_carousel", "instagram_story", "x_thread"}

    bundle_path = handoff_dir / "image-prompt-handoff-bundle.json"
    assert bundle_path.exists()
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    assert bundle["schema_version"] == "0.1.0"
    assert bundle["handoff_kind"] == "image_prompt_handoff_bundle"
    assert bundle["campaign_id"] == "local-cafe-spring-launch-001"
    assert bundle["execution_policy"] == "handoff only; no provider call performed"
    assert bundle["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]
    assert {item["platform"] for item in bundle["handoffs"]} == {"instagram_carousel", "instagram_story", "x_thread"}
    for platform in ["instagram_carousel", "instagram_story", "x_thread"]:
        platform_path = handoff_dir / f"{platform}.handoff.json"
        assert platform_path.exists()
        payload = json.loads(platform_path.read_text(encoding="utf-8"))
        assert payload["handoff_kind"] == "image_prompt_handoff"
        assert payload["platform"] == platform
        assert payload["dcimage_command"].startswith("!imagine ")
        assert "--negative" in payload["dcimage_command"]



def test_export_image_prompts_batch_dcimage_supports_platform_filter_and_validation_failure(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert generate.returncode == 0, generate.stderr
    pack_dir = Path(json.loads(generate.stdout)["output_dir"])
    dcimage_dir = tmp_path / "dcimage-handoff"

    result = run_cli(
        "export-image-prompts",
        str(pack_dir),
        "--platforms",
        "instagram_carousel,x_thread",
        "--format",
        "dcimage",
        "--output",
        str(dcimage_dir),
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["format"] == "dcimage"
    assert payload["handoff_count"] == 2
    assert payload["platforms"] == ["instagram_carousel", "x_thread"]
    commands_path = dcimage_dir / "dcimage-commands.txt"
    assert commands_path.exists()
    commands = commands_path.read_text(encoding="utf-8").splitlines()
    assert len(commands) == 2
    assert all(command.startswith("!imagine ") and "--negative" in command for command in commands)
    assert (dcimage_dir / "instagram_carousel.imagine.txt").exists()
    assert (dcimage_dir / "x_thread.imagine.txt").exists()
    assert not (dcimage_dir / "instagram_story.imagine.txt").exists()

    missing = run_cli("export-image-prompts", str(pack_dir), "--platforms", "missing_platform", "--format", "json")
    assert missing.returncode == 1
    error_payload = json.loads(missing.stdout)
    assert error_payload["ok"] is False
    assert error_payload["summary"] == "fail"
    assert "missing_platform" in error_payload["error"]

    evidence_path = pack_dir / "QA" / "prompt-evidence.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    evidence["prompt_evidence_packets"][0]["alt_text"] += " [BRAND]"
    evidence_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    invalid = run_cli("export-image-prompts", str(pack_dir), "--format", "json")
    assert invalid.returncode == 1
    invalid_payload = json.loads(invalid.stdout)
    assert invalid_payload["ok"] is False
    assert invalid_payload["error"] == "prompt evidence is not ready; run inspect-evidence for details"



def test_ez2fun_taichung_review_campaign_exists_and_uses_travel_platforms() -> None:
    campaign_path = ROOT / "examples" / "ez2fun-taichung-weekend.json"
    assert campaign_path.exists()
    result = run_cli("validate", str(campaign_path))
    assert result.returncode == 0, result.stderr
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    assert campaign["campaign_id"] == "ez2fun-taichung-weekend-review-001"
    assert campaign["workspace"]["brand_name"] == "EZ2Fun"
    assert campaign["workspace"]["industry"] == "travel_tourism"
    assert campaign["prompt_profile"]["visual_style"] == "hand_painted_travel_editorial"
    assert [item["adapter"] for item in campaign["platforms"]] == [
        "instagram_carousel",
        "x_thread",
        "facebook_post",
    ]
    keywords = " ".join(campaign["brief"]["keywords"])
    assert "Gaomei Wetlands" in keywords
    assert "Miyahara" in keywords
    assert "less detour" in keywords


def test_editorial_template_has_review_ready_travel_art_direction() -> None:
    html_text = (ROOT / "templates" / "platform" / "editorial-card.html").read_text(encoding="utf-8")
    css_text = (ROOT / "templates" / "shared" / "base.css").read_text(encoding="utf-8")
    assert "data-art-direction" in html_text
    assert "travel-editorial" in html_text
    required_tokens = [
        "spg-map-grid",
        "spg-paper-panel",
        "spg-stamp-row",
        "spg-cta-arrow",
        "hand-painted travel editorial",
        "safe-area frame",
        "no-geometric-template",
    ]
    combined = html_text + css_text
    for token in required_tokens:
        assert token in combined


def test_zh_tw_watercolor_review_campaign_exists_and_uses_chinese_copy() -> None:
    campaign_path = ROOT / "examples" / "ez2fun-taichung-weekend-zh-watercolor.json"
    assert campaign_path.exists()
    result = run_cli("validate", str(campaign_path))
    assert result.returncode == 0, result.stderr
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    assert campaign["campaign_id"] == "ez2fun-taichung-weekend-zh-watercolor-001"
    assert campaign["workspace"]["locale"] == "zh-TW"
    assert campaign["prompt_profile"]["visual_style"] == "watercolor_illustration"
    assert campaign["prompt_profile"]["language_policy"]["primary_language"] == "zh-TW"
    text = json.dumps(campaign, ensure_ascii=False)
    required_zh_terms = ["台中週末慢旅", "高美濕地", "宮原眼科", "草悟道", "留言「台中」取得路線"]
    for term in required_zh_terms:
        assert term in text
    assert [item["adapter"] for item in campaign["platforms"]] == [
        "instagram_carousel",
        "x_thread",
        "facebook_post",
    ]


def test_editorial_template_supports_chinese_watercolor_art_direction() -> None:
    html_text = (ROOT / "templates" / "platform" / "editorial-card.html").read_text(encoding="utf-8")
    css_text = (ROOT / "templates" / "shared" / "base.css").read_text(encoding="utf-8")
    combined = html_text + css_text
    required_tokens = [
        "watercolor-editorial",
        "spg-watercolor-scene",
        "spg-paper-fiber",
        "zh-watercolor",
        "Noto Serif TC",
        "exact-Chinese-text-by-template",
        "raster-watercolor-art",
    ]
    for token in required_tokens:
        assert token in combined


def test_watercolor_mode_uses_raster_art_not_svg_line_layers() -> None:
    html_text = (ROOT / "templates" / "platform" / "editorial-card.html").read_text(encoding="utf-8")
    css_text = (ROOT / "templates" / "shared" / "base.css").read_text(encoding="utf-8")
    asset_path = ROOT / "templates" / "assets" / "watercolor" / "taichung-watercolor-scene.png"
    prompt_path = ROOT / "templates" / "assets" / "watercolor" / "taichung-watercolor-scene.prompt.json"
    assert asset_path.exists()
    assert asset_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert prompt_path.exists()
    prompt_payload = json.loads(prompt_path.read_text(encoding="utf-8"))
    assert "image_generation_prompt" in prompt_payload
    assert "negative_prompt" in prompt_payload
    assert "alt_text" in prompt_payload
    assert "must_show" in prompt_payload
    assert "Vertical 9:16 warm realistic hand-drawn" in prompt_payload["image_generation_prompt"]
    assert "SVG line art" in prompt_payload["negative_prompt"]
    assert "高美濕地" in prompt_payload["alt_text"]
    assert "templates/assets/watercolor/taichung-watercolor-scene.png" in (ROOT / "social_pack" / "cli.py").read_text(encoding="utf-8")
    assert "spg-watercolor-scene" in html_text
    assert "watercolorDecorativeLayers" in html_text
    watercolor_branch = html_text.split("const watercolorDecorativeLayers", 1)[1].split("const defaultDecorativeLayers", 1)[0]
    banned_in_watercolor_branch = ["spg-route-line", "spg-map-grid", "spg-landmark", ".svg"]
    for token in banned_in_watercolor_branch:
        assert token not in watercolor_branch
    assert "display: none" in css_text
    assert ".spg-card.watercolor-editorial .spg-route-line" in css_text
    assert ".spg-card.watercolor-editorial .spg-map-grid" in css_text
    assert ".spg-card.watercolor-editorial .spg-landmark" in css_text


def test_validate_accepts_example_campaign() -> None:
    result = run_cli("validate", str(EXAMPLE))
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["campaign_id"] == "local-cafe-spring-launch-001"


def test_validate_adapters_accepts_reserved_contract() -> None:
    result = run_cli("validate-adapters", str(ADAPTER_CONTRACT))
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["schema_version"] == "0.2.0"
    assert payload["contract_kind"] == "platform_adapter_registry"
    assert payload["adapter_count"] == 4
    assert payload["reserved_adapters"] == ["instagram", "x", "linkedin", "tiktok"]
    checks = {item["id"]: item for item in payload["checks"]}
    assert checks["required_adapters_present"]["status"] == "pass"
    assert checks["publishing_disabled"]["status"] == "pass"
    assert checks["no_endpoints"]["status"] == "pass"
    assert checks["no_credential_fields"]["status"] == "pass"
    assert checks["read_only_methods_have_no_side_effects"]["status"] == "pass"
    assert checks["publish_reserved_only"]["status"] == "pass"
    assert checks["non_actions_preserved"]["status"] == "pass"


def test_validate_adapters_rejects_missing_required_reserved_adapter(tmp_path: Path) -> None:
    contract = json.loads(ADAPTER_CONTRACT.read_text(encoding="utf-8"))
    contract["adapters"] = [adapter for adapter in contract["adapters"] if adapter["id"] != "instagram"]
    bad_path = tmp_path / "platform-adapters.bad.json"
    bad_path.write_text(json.dumps(contract), encoding="utf-8")

    result = run_cli("validate-adapters", str(bad_path))
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["ok"] is False
    checks = {item["id"]: item for item in payload["checks"]}
    assert checks["required_adapters_present"]["status"] == "fail"
    assert "instagram" in checks["required_adapters_present"]["detail"]


def test_validate_adapters_rejects_schema_shape_errors(tmp_path: Path) -> None:
    contract = json.loads(ADAPTER_CONTRACT.read_text(encoding="utf-8"))
    contract["unexpected"] = True
    bad_path = tmp_path / "platform-adapters.schema-bad.json"
    bad_path.write_text(json.dumps(contract), encoding="utf-8")

    result = run_cli("validate-adapters", str(bad_path))
    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "platform adapter contract failed schema validation" in payload["error"]


def test_pyproject_defines_social_pack_console_script() -> None:
    import tomllib

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]
    assert project["name"] == "social-pack-generator"
    assert project["requires-python"] == ">=3.12"
    assert "Pillow>=10" in project["dependencies"]
    assert "playwright>=1.44" in pyproject["project"]["optional-dependencies"]["render"]
    assert pyproject["project"]["scripts"]["social-pack"] == "social_pack.cli:main"
    assert pyproject["project"]["scripts"]["social-pack-dashboard"] == "social_pack_dashboard.app:main"
    assert pyproject["tool"]["setuptools"]["packages"] == ["social_pack", "social_pack_dashboard"]


def test_installed_console_script_can_validate_example_campaign(tmp_path: Path) -> None:
    venv_dir = tmp_path / "venv"
    subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], cwd=ROOT, check=True)
    python = venv_dir / "bin" / "python"
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    install = subprocess.run(
        [str(python), "-m", "pip", "install", "--no-deps", "-e", str(ROOT)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        env=env,
    )
    assert install.returncode == 0, install.stderr

    social_pack = venv_dir / "bin" / "social-pack"
    result = subprocess.run(
        [str(social_pack), "validate", str(EXAMPLE)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["campaign_id"] == "local-cafe-spring-launch-001"


def test_installed_console_script_runs_full_local_pipeline(tmp_path: Path) -> None:
    venv_dir = tmp_path / "venv-full"
    subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], cwd=ROOT, check=True)
    python = venv_dir / "bin" / "python"
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    install = subprocess.run(
        [str(python), "-m", "pip", "install", "-e", str(ROOT)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        env=env,
    )
    assert install.returncode == 0, install.stderr

    social_pack = venv_dir / "bin" / "social-pack"
    output_root = tmp_path / "outputs"
    commands = [
        [str(social_pack), "validate", str(EXAMPLE)],
        [str(social_pack), "generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run", "--render-html"],
        [str(social_pack), "render-png", str(output_root / "local-cafe-spring-launch-001"), "--renderer", "pillow-placeholder"],
        [str(social_pack), "gen-contact-sheet", str(output_root / "local-cafe-spring-launch-001")],
        [str(social_pack), "export-zip", str(output_root / "local-cafe-spring-launch-001")],
    ]
    for command in commands:
        result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        assert result.returncode == 0, result.stderr

    pack_dir = output_root / "local-cafe-spring-launch-001"
    zip_path = output_root / "local-cafe-spring-launch-001.zip"
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert (pack_dir / "QA" / "contact-sheet.html").exists()
    assert (pack_dir / "renders" / "x_thread.png").exists()
    assert zip_path.exists()
    assert hashlib.sha256(zip_path.read_bytes()).hexdigest() == manifest["final_artifact"]["sha256"]
    assert manifest["contact_sheet"]["dimension_qa"] == "pass"
    assert manifest["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]


def test_list_templates_returns_registry_entries() -> None:
    result = run_cli("list-templates", "--json")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    template_ids = {item["id"] for item in payload["templates"]}
    assert "editorial-x-thread-card" in template_ids
    assert "editorial-instagram-carousel-card" in template_ids
    assert "editorial-instagram-story-frame" in template_ids


def test_campaign_presets_registry_exists_and_validates() -> None:
    preset_path = ROOT / "presets" / "campaign-presets.json"
    schema_path = ROOT / "presets" / "campaign-presets.schema.json"
    assert preset_path.exists()
    assert schema_path.exists()

    presets = json.loads(preset_path.read_text(encoding="utf-8"))
    assert presets["schema_version"] == "0.1.0"
    preset_ids = [item["id"] for item in presets["presets"]]
    assert preset_ids == sorted(preset_ids)
    expected_presets = {
        "b2b_saas",
        "custom",
        "education_courses",
        "events_community",
        "food_beverage",
        "health_wellness",
        "local_services",
        "real_estate",
        "retail_ecommerce",
        "travel_tourism",
    }
    assert expected_presets.issubset(set(preset_ids))
    travel = next(item for item in presets["presets"] if item["id"] == "travel_tourism")
    assert travel["defaults"]["content_category"] == "route_or_itinerary"
    assert travel["defaults"]["visual_style"] == "hand_painted_travel_editorial"


def test_new_industry_presets_are_available_to_new_campaign(tmp_path: Path) -> None:
    examples = {
        "b2b_saas": ("software", "feature_launch", "clean_b2b_product_marketing"),
        "education_courses": ("education", "course_enrollment", "friendly_instructional_editorial"),
        "events_community": ("events", "event_promotion", "energetic_community_editorial"),
        "health_wellness": ("health_wellness", "trust_building", "calm_clean_wellness_editorial"),
        "local_services": ("local_services", "service_explainer", "approachable_local_editorial"),
        "real_estate": ("real_estate", "property_showcase", "bright_spacious_property_editorial"),
        "retail_ecommerce": ("retail_ecommerce", "product_launch", "premium_product_catalog_editorial"),
    }
    for preset_id, (industry, content_category, visual_style) in examples.items():
        campaign_path = tmp_path / f"{preset_id}.json"
        result = run_cli(
            "new-campaign",
            "--campaign-id",
            f"{preset_id.replace('_', '-')}-001",
            "--brand-name",
            "Preset Smoke Brand",
            "--topic",
            f"{preset_id} launch",
            "--preset",
            preset_id,
            "--platforms",
            "ig-carousel",
            "--output",
            str(campaign_path),
        )
        assert result.returncode == 0, result.stderr
        campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
        assert campaign["workspace"]["industry"] == industry
        assert campaign["prompt_profile"]["content_category"] == content_category
        assert campaign["prompt_profile"]["visual_style"] == visual_style


def test_platform_aliases_registry_exists_and_validates() -> None:
    alias_path = ROOT / "presets" / "platform-aliases.json"
    schema_path = ROOT / "presets" / "platform-aliases.schema.json"
    assert alias_path.exists()
    assert schema_path.exists()

    registry = json.loads(alias_path.read_text(encoding="utf-8"))
    assert registry["schema_version"] == "0.1.0"
    assert registry["preset_kind"] == "platform_aliases"
    aliases = [item["alias"] for item in registry["aliases"]]
    assert aliases == sorted(aliases)
    assert len(aliases) == len(set(aliases))
    alias_map = {item["alias"]: item["adapter"] for item in registry["aliases"]}
    assert alias_map["ig-carousel"] == "instagram_carousel"
    assert alias_map["ig-story"] == "instagram_story"
    assert alias_map["x-thread"] == "x_thread"


def test_new_campaign_platform_aliases_are_data_backed(tmp_path: Path) -> None:
    alias_path = ROOT / "presets" / "platform-aliases.json"
    original = alias_path.read_text(encoding="utf-8")
    registry = json.loads(original)
    registry["aliases"].append({"alias": "ig-feed", "adapter": "instagram_carousel"})
    registry["aliases"] = sorted(registry["aliases"], key=lambda item: item["alias"])
    try:
        alias_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        campaign_path = tmp_path / "ig-feed.json"
        result = run_cli(
            "new-campaign",
            "--campaign-id",
            "ig-feed-data-backed-001",
            "--brand-name",
            "Alias Brand",
            "--topic",
            "Alias smoke",
            "--platforms",
            "ig-feed",
            "--output",
            str(campaign_path),
        )
    finally:
        alias_path.write_text(original, encoding="utf-8")

    assert result.returncode == 0, result.stderr
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    assert campaign["platforms"] == [
        {"adapter": "instagram_carousel", "delivery_mode": "asset_pack", "enabled": True}
    ]


def test_presets_include_recommended_platforms() -> None:
    presets = json.loads((ROOT / "presets" / "campaign-presets.json").read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in presets["presets"]}
    assert by_id["travel_tourism"]["recommended_platforms"] == ["ig-carousel", "x-thread"]
    assert by_id["events_community"]["recommended_platforms"] == ["ig-story", "x-thread"]
    assert by_id["b2b_saas"]["recommended_platforms"] == ["linkedin-document", "x-thread"]


def test_new_campaign_uses_preset_recommended_platforms_when_omitted(tmp_path: Path) -> None:
    campaign_path = tmp_path / "b2b.json"
    result = run_cli(
        "new-campaign",
        "--campaign-id",
        "b2b-default-platforms-001",
        "--brand-name",
        "B2B Brand",
        "--topic",
        "B2B default platforms",
        "--preset",
        "b2b_saas",
        "--output",
        str(campaign_path),
    )
    assert result.returncode == 0, result.stderr
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    assert campaign["platforms"] == [
        {"adapter": "linkedin_document_carousel", "delivery_mode": "asset_pack", "enabled": True},
        {"adapter": "x_thread", "delivery_mode": "asset_pack", "enabled": True},
    ]


def test_template_registry_includes_second_wave_platforms() -> None:
    result = run_cli("list-templates", "--json")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    by_adapter = {item["adapter"]: item for item in payload["templates"]}
    assert by_adapter["linkedin_document_carousel"]["canvas"] == {
        "width": 1080,
        "height": 1350,
        "format": "png",
        "safe_area": {"top": 72, "right": 58, "bottom": 58, "left": 58},
    }
    assert by_adapter["facebook_post"]["canvas"]["width"] == 1200
    assert by_adapter["facebook_post"]["canvas"]["height"] == 630
    assert by_adapter["pinterest_pin"]["canvas"]["width"] == 1000
    assert by_adapter["pinterest_pin"]["canvas"]["height"] == 1500


def test_second_wave_platforms_render_png_dimensions(tmp_path: Path) -> None:
    campaign_path = tmp_path / "second-wave.json"
    create = run_cli(
        "new-campaign",
        "--campaign-id",
        "second-wave-platforms-001",
        "--brand-name",
        "Second Wave Brand",
        "--topic",
        "Second wave platforms",
        "--platforms",
        "linkedin-document,facebook-post,pinterest-pin",
        "--output",
        str(campaign_path),
    )
    assert create.returncode == 0, create.stderr
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(campaign_path), "--output-root", str(output_root), "--dry-run", "--render-html")
    assert generate.returncode == 0, generate.stderr
    pack_dir = output_root / "second-wave-platforms-001"
    render = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    assert render.returncode == 0, render.stderr
    expected = {
        "linkedin_document_carousel.png": (1080, 1350),
        "facebook_post.png": (1200, 630),
        "pinterest_pin.png": (1000, 1500),
    }
    for name, dims in expected.items():
        assert png_size(pack_dir / "renders" / name) == dims
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["selected_platforms"] == ["linkedin_document_carousel", "facebook_post", "pinterest_pin"]
    assert len(manifest["rendered_previews"]) == 3


def test_render_png_uses_template_registry_canvas_at_runtime(tmp_path: Path) -> None:
    registry_path = ROOT / "templates" / "template-registry.json"
    original = registry_path.read_text(encoding="utf-8")
    registry = json.loads(original)
    for template in registry["templates"]:
        if template["adapter"] == "facebook_post":
            template["canvas"]["width"] = 1234
            template["canvas"]["height"] = 777
            break
    else:
        raise AssertionError("facebook_post template missing from registry")

    try:
        registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        campaign_path = tmp_path / "facebook.json"
        create = run_cli(
            "new-campaign",
            "--campaign-id",
            "registry-canvas-facebook-001",
            "--brand-name",
            "Registry Canvas Brand",
            "--topic",
            "Registry canvas smoke",
            "--platforms",
            "facebook-post",
            "--output",
            str(campaign_path),
        )
        assert create.returncode == 0, create.stderr
        output_root = tmp_path / "outputs"
        generate = run_cli("generate", str(campaign_path), "--output-root", str(output_root), "--dry-run", "--render-html")
        assert generate.returncode == 0, generate.stderr
        pack_dir = output_root / "registry-canvas-facebook-001"
        render = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
        assert render.returncode == 0, render.stderr
    finally:
        registry_path.write_text(original, encoding="utf-8")

    assert png_size(pack_dir / "renders" / "facebook_post.png") == (1234, 777)
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["selected_templates"] == ["editorial-facebook-post-card"]
    assert manifest["rendered_pngs"][0]["width"] == 1234
    assert manifest["rendered_pngs"][0]["height"] == 777


def test_cli_has_no_hardcoded_adapter_template_or_canvas_tables() -> None:
    source = CLI.read_text(encoding="utf-8")
    assert "ADAPTER_TEMPLATE =" not in source
    assert "TEMPLATE_CANVAS =" not in source


def test_list_platforms_returns_alias_template_and_render_status() -> None:
    result = run_cli("list-platforms", "--json")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    by_adapter = {item["adapter"]: item for item in payload["platforms"]}
    linkedin = by_adapter["linkedin_document_carousel"]
    assert "linkedin-document" in linkedin["aliases"]
    assert linkedin["template_id"] == "editorial-linkedin-document-card"
    assert linkedin["canvas"] == {
        "width": 1080,
        "height": 1350,
        "format": "png",
        "safe_area": {"top": 72, "right": 58, "bottom": 58, "left": 58},
    }
    assert linkedin["render_supported"] is True
    assert by_adapter["instagram_carousel"]["render_supported"] is True


def test_list_platforms_human_output_includes_aliases_and_canvas() -> None:
    result = run_cli("list-platforms")
    assert result.returncode == 0, result.stderr
    assert "adapter" in result.stdout
    assert "linkedin_document_carousel" in result.stdout
    assert "linkedin-document" in result.stdout
    assert "1080x1350" in result.stdout


def test_validate_registries_reports_cross_registry_success() -> None:
    result = run_cli("validate-registries", "--json")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    check_ids = {check["id"] for check in payload["checks"]}
    assert "template_adapters_have_aliases" in check_ids
    assert "alias_adapters_have_templates" in check_ids
    assert "recommended_platforms_resolve" in check_ids
    assert "template_adapters_unique" in check_ids
    assert all(check["status"] == "pass" for check in payload["checks"])


def test_validate_registries_human_output_lists_checks() -> None:
    result = run_cli("validate-registries")
    assert result.returncode == 0, result.stderr
    assert "template_adapters_have_aliases" in result.stdout
    assert "recommended_platforms_resolve" in result.stdout
    assert "PASS" in result.stdout


def test_validate_registries_fails_when_template_adapter_has_no_alias() -> None:
    alias_path = ROOT / "presets" / "platform-aliases.json"
    original = alias_path.read_text(encoding="utf-8")
    registry = json.loads(original)
    registry["aliases"] = [item for item in registry["aliases"] if item["adapter"] != "pinterest_pin"]
    try:
        alias_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result = run_cli("validate-registries", "--json")
    finally:
        alias_path.write_text(original, encoding="utf-8")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    failed = {check["id"]: check for check in payload["checks"] if check["status"] == "fail"}
    assert "template_adapters_have_aliases" in failed
    assert "pinterest_pin" in failed["template_adapters_have_aliases"]["details"]


def test_validate_registries_fails_when_recommended_platform_is_unknown() -> None:
    preset_path = ROOT / "presets" / "campaign-presets.json"
    original = preset_path.read_text(encoding="utf-8")
    registry = json.loads(original)
    for preset in registry["presets"]:
        if preset["id"] == "travel_tourism":
            preset["recommended_platforms"].append("unknown-network")
            break
    try:
        preset_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result = run_cli("validate-registries", "--json")
    finally:
        preset_path.write_text(original, encoding="utf-8")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    failed = {check["id"]: check for check in payload["checks"] if check["status"] == "fail"}
    assert "recommended_platforms_resolve" in failed
    assert "travel_tourism:unknown-network" in failed["recommended_platforms_resolve"]["details"]


def test_validate_registries_fails_when_alias_adapter_has_no_template() -> None:
    alias_path = ROOT / "presets" / "platform-aliases.json"
    original = alias_path.read_text(encoding="utf-8")
    registry = json.loads(original)
    registry["aliases"].append({"alias": "linkedin-post", "adapter": "linkedin_post"})
    registry["aliases"] = sorted(registry["aliases"], key=lambda item: item["alias"])
    try:
        alias_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result = run_cli("validate-registries", "--json")
    finally:
        alias_path.write_text(original, encoding="utf-8")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    failed = {check["id"]: check for check in payload["checks"] if check["status"] == "fail"}
    assert "alias_adapters_have_templates" in failed
    assert "linkedin_post" in failed["alias_adapters_have_templates"]["details"]


def test_validate_registries_fails_when_template_adapter_is_duplicated() -> None:
    registry_path = ROOT / "templates" / "template-registry.json"
    original = registry_path.read_text(encoding="utf-8")
    registry = json.loads(original)
    duplicate = dict(registry["templates"][0])
    duplicate["id"] = "duplicate-adapter-template"
    registry["templates"].append(duplicate)
    try:
        registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result = run_cli("validate-registries", "--json")
    finally:
        registry_path.write_text(original, encoding="utf-8")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    failed = {check["id"]: check for check in payload["checks"] if check["status"] == "fail"}
    assert "template_adapters_unique" in failed
    assert duplicate["adapter"] in failed["template_adapters_unique"]["details"]


def test_list_presets_returns_registry_entries() -> None:
    result = run_cli("list-presets", "--json")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["schema_version"] == "0.1.0"
    preset_ids = [item["id"] for item in payload["presets"]]
    assert "custom" in preset_ids
    assert "food_beverage" in preset_ids
    assert "travel_tourism" in preset_ids
    travel = next(item for item in payload["presets"] if item["id"] == "travel_tourism")
    assert travel["industry"] == "travel_tourism"
    assert travel["content_category"] == "route_or_itinerary"
    assert travel["visual_style"] == "hand_painted_travel_editorial"


def test_list_presets_human_output_includes_columns() -> None:
    result = run_cli("list-presets")
    assert result.returncode == 0, result.stderr
    assert "travel_tourism" in result.stdout
    assert "route_or_itinerary" in result.stdout
    assert "hand_painted_travel_editorial" in result.stdout


def test_new_campaign_writes_schema_valid_starter_file(tmp_path: Path) -> None:
    campaign_path = tmp_path / "campaign.json"
    result = run_cli(
        "new-campaign",
        "--campaign-id",
        "taipei-rooftop-launch-001",
        "--brand-name",
        "Skyline Studio",
        "--topic",
        "Taipei rooftop spring launch",
        "--output",
        str(campaign_path),
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["campaign_id"] == "taipei-rooftop-launch-001"
    assert payload["path"] == str(campaign_path)

    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    assert campaign["schema_version"] == "0.1.0"
    assert campaign["workspace"]["brand_name"] == "Skyline Studio"
    assert campaign["brief"]["topic"] == "Taipei rooftop spring launch"
    assert campaign["platforms"] == [
        {"adapter": "instagram_carousel", "delivery_mode": "asset_pack", "enabled": True},
        {"adapter": "instagram_story", "delivery_mode": "asset_pack", "enabled": True},
        {"adapter": "x_thread", "delivery_mode": "asset_pack", "enabled": True},
    ]
    assert "api" + "_key" not in campaign_path.read_text(encoding="utf-8").lower()

    validate = run_cli("validate", str(campaign_path))
    assert validate.returncode == 0, validate.stderr


def test_new_campaign_applies_preset_and_platform_aliases(tmp_path: Path) -> None:
    campaign_path = tmp_path / "travel.json"
    result = run_cli(
        "new-campaign",
        "--campaign-id",
        "kyoto-weekend-route-001",
        "--brand-name",
        "Route Studio",
        "--topic",
        "Kyoto weekend route",
        "--preset",
        "travel_tourism",
        "--platforms",
        "ig-carousel,x-thread",
        "--output",
        str(campaign_path),
    )
    assert result.returncode == 0, result.stderr
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    assert campaign["workspace"]["industry"] == "travel_tourism"
    assert campaign["prompt_profile"]["content_category"] == "route_or_itinerary"
    assert campaign["prompt_profile"]["visual_style"] == "hand_painted_travel_editorial"
    assert campaign["platforms"] == [
        {"adapter": "instagram_carousel", "delivery_mode": "asset_pack", "enabled": True},
        {"adapter": "x_thread", "delivery_mode": "asset_pack", "enabled": True},
    ]
    validate = run_cli("validate", str(campaign_path))
    assert validate.returncode == 0, validate.stderr


def test_new_campaign_rejects_unknown_platform_alias(tmp_path: Path) -> None:
    campaign_path = tmp_path / "bad-platform.json"
    result = run_cli(
        "new-campaign",
        "--campaign-id",
        "bad-platform-001",
        "--brand-name",
        "Bad Platform Brand",
        "--topic",
        "Bad platform topic",
        "--platforms",
        "ig-carousel,unknown-platform",
        "--output",
        str(campaign_path),
    )
    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "unknown-platform" in payload["error"]
    assert not campaign_path.exists()


def test_new_campaign_refuses_to_overwrite_without_force(tmp_path: Path) -> None:
    campaign_path = tmp_path / "campaign.json"
    campaign_path.write_text("{}", encoding="utf-8")
    result = run_cli(
        "new-campaign",
        "--campaign-id",
        "existing-campaign-001",
        "--brand-name",
        "Existing Brand",
        "--topic",
        "Existing topic",
        "--output",
        str(campaign_path),
    )
    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "--force" in payload["error"]
    assert campaign_path.read_text(encoding="utf-8") == "{}"


def test_generate_dry_run_creates_manifest_and_pack_structure(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    result = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    pack_dir = Path(payload["output_dir"])
    assert pack_dir.exists()
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["campaign_id"] == "local-cafe-spring-launch-001"
    assert manifest["dry_run"] is True
    assert manifest["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy"
    ]
    assert (pack_dir / "copy" / "brief-summary.md").exists()
    assert (pack_dir / "QA" / "qa-checklist.md").exists()
    assert (pack_dir / "sha256.txt").exists()


def test_generate_render_html_writes_platform_preview_files(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    result = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--render-html")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    pack_dir = Path(payload["output_dir"])
    previews = sorted((pack_dir / "previews").glob("*.html"))
    assert previews, "expected HTML preview files"
    html = previews[0].read_text(encoding="utf-8")
    assert "spg-card" in html
    assert "../../../templates/shared/base.css" in html
    assert "../../../templates/samples/placeholder-gradient.svg" in html
    assert "North Star Cafe" in html
    assert "Social Pack Generator" not in html  # product name should not be rendered as client brand
    start = html.index('<script type="application/json" id="sample-data">')
    end = html.index("</script>", start)
    raw_json = html[start:].split(">", 1)[1].split("</script>", 1)[0].strip()
    assert json.loads(raw_json)["brand_name"] == "North Star Cafe"


def test_generate_rejects_publish_modes_without_allow_publish(tmp_path: Path) -> None:
    campaign = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    campaign["platforms"][0]["delivery_mode"] = "scheduled_post"
    campaign_path = tmp_path / "campaign.json"
    campaign_path.write_text(json.dumps(campaign), encoding="utf-8")
    result = run_cli("generate", str(campaign_path), "--output-root", str(tmp_path / "outputs"), "--dry-run")
    assert result.returncode != 0
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "--allow-publish" in payload["error"]


def generate_pack_with_pngs(tmp_path: Path) -> Path:
    output_root = tmp_path / "outputs"
    generate = run_cli(
        "generate",
        str(EXAMPLE),
        "--output-root",
        str(output_root),
        "--render-html",
    )
    assert generate.returncode == 0, generate.stderr
    pack_dir = Path(json.loads(generate.stdout)["output_dir"])
    render = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    assert render.returncode == 0, render.stderr
    return pack_dir


def test_render_png_creates_dimensioned_pngs_and_updates_manifest(tmp_path: Path) -> None:
    pack_dir = generate_pack_with_pngs(tmp_path)
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["render_png"] is True
    assert manifest["png_renderer"] == "pillow-placeholder"

    expected = {
        "x_thread.png": (1600, 900),
        "instagram_carousel.png": (1080, 1350),
        "instagram_story.png": (1080, 1920),
    }
    for filename, dimensions in expected.items():
        path = pack_dir / "renders" / filename
        assert path.exists(), f"missing {path}"
        with path.open("rb") as f:
            assert f.read(8) == b"\x89PNG\r\n\x1a\n"
            length = struct.unpack(">I", f.read(4))[0]
            assert f.read(4) == b"IHDR"
            width, height = struct.unpack(">II", f.read(8))
        assert length == 13
        assert (width, height) == dimensions

    rendered_pngs = {item["path"] for item in manifest["rendered_pngs"]}
    assert "renders/x_thread.png" in rendered_pngs
    assert "renders/instagram_carousel.png" in rendered_pngs
    assert "renders/instagram_story.png" in rendered_pngs
    sha_text = (pack_dir / "sha256.txt").read_text(encoding="utf-8")
    assert "renders/x_thread.png" in sha_text


def test_render_png_playwright_uses_html_previews_and_updates_manifest(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli(
        "generate",
        str(EXAMPLE),
        "--output-root",
        str(output_root),
        "--render-html",
    )
    assert generate.returncode == 0, generate.stderr
    pack_dir = Path(json.loads(generate.stdout)["output_dir"])

    fake_pkg = tmp_path / "fake-playwright" / "playwright"
    fake_pkg.mkdir(parents=True)
    (fake_pkg / "__init__.py").write_text("", encoding="utf-8")
    (fake_pkg / "sync_api.py").write_text(
        """
from pathlib import Path
from PIL import Image

class Page:
    def __init__(self):
        self.viewport = {"width": 1, "height": 1}
    def set_viewport_size(self, viewport):
        self.viewport = viewport
    def goto(self, url, wait_until=None):
        if not url.startswith("file://"):
            raise RuntimeError("expected file URL")
    def screenshot(self, path, full_page=False):
        Image.new("RGB", (self.viewport["width"], self.viewport["height"]), "#abcdef").save(path, format="PNG")

class Browser:
    def new_page(self):
        return Page()
    def close(self):
        pass

class Chromium:
    def launch(self):
        return Browser()

class Manager:
    def __enter__(self):
        self.chromium = Chromium()
        return self
    def __exit__(self, exc_type, exc, tb):
        return False

def sync_playwright():
    return Manager()
""".strip(),
        encoding="utf-8",
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{fake_pkg.parent}{os.pathsep}{env.get('PYTHONPATH', '')}"

    result = run_cli("render-png", str(pack_dir), "--renderer", "playwright", env=env)
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["renderer"] == "playwright"

    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["png_renderer"] == "playwright"
    for item in manifest["rendered_pngs"]:
        assert item["renderer"] == "playwright"
        path = pack_dir / item["path"]
        with path.open("rb") as f:
            assert f.read(8) == b"\x89PNG\r\n\x1a\n"
            length = struct.unpack(">I", f.read(4))[0]
            assert f.read(4) == b"IHDR"
            width, height = struct.unpack(">II", f.read(8))
        assert length == 13
        assert (width, height) == (item["width"], item["height"])


def generate_pack_with_contact_sheet(tmp_path: Path) -> Path:
    pack_dir = generate_pack_with_pngs(tmp_path)
    result = run_cli("gen-contact-sheet", str(pack_dir))
    assert result.returncode == 0, result.stderr
    return pack_dir


def test_gen_contact_sheet_validates_render_dimensions_and_updates_manifest(tmp_path: Path) -> None:
    pack_dir = generate_pack_with_contact_sheet(tmp_path)
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contact_sheet"]["path"] == "QA/contact-sheet.html"
    assert manifest["contact_sheet"]["dimension_qa"] == "pass"

    sheet_path = pack_dir / "QA" / "contact-sheet.html"
    assert sheet_path.exists()
    html = sheet_path.read_text(encoding="utf-8")
    assert "Contact Sheet" in html
    assert "safe-area overlay" in html
    assert "x_thread" in html and "1600×900" in html
    assert "instagram_carousel" in html and "1080×1350" in html
    assert "instagram_story" in html and "1080×1920" in html
    assert "sha256" in html

    checked = {item["path"]: item for item in manifest["contact_sheet"]["checked_pngs"]}
    assert checked["renders/x_thread.png"]["actual"] == {"width": 1600, "height": 900}
    assert checked["renders/x_thread.png"]["expected"] == {"width": 1600, "height": 900}
    assert checked["renders/x_thread.png"]["status"] == "pass"
    sha_text = (pack_dir / "sha256.txt").read_text(encoding="utf-8")
    assert "QA/contact-sheet.html" in sha_text


def test_export_zip_creates_handoff_archive_and_final_hash(tmp_path: Path) -> None:
    pack_dir = generate_pack_with_contact_sheet(tmp_path)

    result = run_cli("export-zip", str(pack_dir))
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["zip_path"].endswith("local-cafe-spring-launch-001.zip")
    assert len(payload["final_artifact_hash"]) == 64

    zip_path = Path(payload["zip_path"])
    assert zip_path.exists()
    assert hashlib.sha256(zip_path.read_bytes()).hexdigest() == payload["final_artifact_hash"]
    assert zip_path.parent == pack_dir.parent
    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        assert "local-cafe-spring-launch-001/manifest.json" in names
        assert "local-cafe-spring-launch-001/sha256.txt" in names
        assert "local-cafe-spring-launch-001/QA/contact-sheet.html" in names
        assert "local-cafe-spring-launch-001/renders/x_thread.png" in names
        archived_manifest = json.loads(zf.read("local-cafe-spring-launch-001/manifest.json"))

    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["final_artifact"]["path"] == "../local-cafe-spring-launch-001.zip"
    assert manifest["final_artifact"]["sha256"] == payload["final_artifact_hash"]
    assert archived_manifest["final_artifact"]["sha256"] == "pending"
    assert archived_manifest["final_artifact"]["note"] == "Final ZIP hash is written to the pack manifest after archive creation."
    assert "no archive copy" in manifest["non_actions"]
    sha_text = (pack_dir / "sha256.txt").read_text(encoding="utf-8")
    assert "manifest.json" in sha_text
    assert "QA/contact-sheet.html" in sha_text


def test_bundle_runs_full_direct_output_chain_and_creates_final_delivery_bundle(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    result = run_cli("bundle", str(EXAMPLE), "--output-root", str(output_root), "--renderer", "pillow-placeholder")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["campaign_id"] == "local-cafe-spring-launch-001"
    assert payload["execution_policy"] == "local_direct_output_only"
    assert payload["pipeline"] == ["generate", "render-png", "gen-contact-sheet", "export-zip", "inspect"]
    assert payload["bundle_status"] == "handoff_ready"
    assert payload["handoff_ready"] is True
    assert Path(payload["pack_dir"]).exists()
    assert Path(payload["zip_path"]).exists()
    assert len(payload["final_artifact_hash"]) == 64

    pack_dir = Path(payload["pack_dir"])
    zip_path = Path(payload["zip_path"])
    assert hashlib.sha256(zip_path.read_bytes()).hexdigest() == payload["final_artifact_hash"]
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contact_sheet"]["path"] == "QA/contact-sheet.html"
    assert manifest["contact_sheet"]["dimension_qa"] == "pass"
    assert manifest["final_artifact"]["sha256"] == payload["final_artifact_hash"]
    assert manifest["final_artifact"]["path"].endswith("local-cafe-spring-launch-001.zip")

    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        assert "local-cafe-spring-launch-001/manifest.json" in names
        assert "local-cafe-spring-launch-001/sha256.txt" in names
        assert "local-cafe-spring-launch-001/QA/contact-sheet.html" in names
        assert "local-cafe-spring-launch-001/renders/x_thread.png" in names


def test_inspect_reports_handoff_ready_after_full_local_pipeline(tmp_path: Path) -> None:
    pack_dir = generate_pack_with_contact_sheet(tmp_path)
    export = run_cli("export-zip", str(pack_dir))
    assert export.returncode == 0, export.stderr

    result = run_cli("inspect", str(pack_dir))
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["handoff_ready"] is True
    assert payload["summary"] == "pass"
    assert payload["campaign_id"] == "local-cafe-spring-launch-001"
    assert payload["final_artifact"]["path"].endswith("local-cafe-spring-launch-001.zip")
    assert payload["final_artifact"]["sha256_match"] is True

    checks = {item["id"]: item for item in payload["checks"]}
    assert checks["manifest_exists"]["status"] == "pass"
    assert checks["html_previews_exist"]["status"] == "pass"
    assert checks["png_renders_exist"]["status"] == "pass"
    assert checks["contact_sheet_ready"]["status"] == "pass"
    assert checks["zip_hash_matches_manifest"]["status"] == "pass"
    assert checks["non_actions_preserved"]["status"] == "pass"
    assert checks["no_publish_side_effects"]["status"] == "pass"
    assert checks["no_credential_artifacts"]["status"] == "pass"
    assert payload["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]



def write_tiny_png(path: Path) -> None:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (64, 48), "#d83b5c").save(path, format="PNG")


def write_png(path: Path, size: tuple[int, int], color: str = "#3b82f6") -> None:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(path, format="PNG")


def test_attach_master_image_creates_reference_lock_plan_and_updates_evidence(tmp_path: Path) -> None:
    campaign_path = tmp_path / "bakery.json"
    create = run_cli(
        "new-campaign",
        "--campaign-id",
        "bakery-reference-lock-001",
        "--brand-name",
        "Bakery Reference Brand",
        "--topic",
        "Strawberry mille-feuille spring feature",
        "--preset",
        "food_beverage",
        "--platforms",
        "ig-carousel,ig-story,x-thread",
        "--output",
        str(campaign_path),
    )
    assert create.returncode == 0, create.stderr
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(campaign_path), "--output-root", str(output_root), "--dry-run", "--render-html")
    assert generate.returncode == 0, generate.stderr
    pack_dir = output_root / "bakery-reference-lock-001"
    master = tmp_path / "master-product.png"
    write_tiny_png(master)

    result = run_cli(
        "attach-master-image",
        str(pack_dir),
        "--source",
        str(master),
        "--identity-lock",
        "product-sku",
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["identity_lock"] == "product-sku"
    assert payload["reference_lock"]["path"] == "assets/master-product.png"
    assert payload["reference_lock"]["sha256"] == hashlib.sha256(master.read_bytes()).hexdigest()

    copied = pack_dir / "assets" / "master-product.png"
    assert copied.exists()
    assert copied.read_bytes() == master.read_bytes()
    reference_lock = json.loads((pack_dir / "QA" / "reference-lock.json").read_text(encoding="utf-8"))
    assert reference_lock["identity_lock"] == "product-sku"
    assert reference_lock["master_asset"]["path"] == "assets/master-product.png"
    assert reference_lock["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]
    crop_by_platform = {item["platform"]: item for item in reference_lock["crop_plan"]}
    assert crop_by_platform["instagram_story"]["canvas"] == {"width": 1080, "height": 1920, "format": "png"}
    assert crop_by_platform["instagram_story"]["fit_strategy"] == "shrink_to_fit_complete_subject_before_crop"
    assert crop_by_platform["x_thread"]["fit_strategy"] == "subject_aware_crop_from_same_master"
    assert "blur padding" in ", ".join(crop_by_platform["x_thread"]["must_avoid"])

    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["reference_lock"]["path"] == "QA/reference-lock.json"
    assert manifest["reference_lock"]["master_asset"]["path"] == "assets/master-product.png"
    assert manifest["reference_lock"]["identity_lock"] == "product-sku"
    assert any(item["path"] == "QA/reference-lock.json" for item in manifest["artifacts"])
    assert "QA/reference-lock.json" in (pack_dir / "sha256.txt").read_text(encoding="utf-8")

    evidence = json.loads((pack_dir / "QA" / "prompt-evidence.json").read_text(encoding="utf-8"))
    for packet in evidence["prompt_evidence_packets"]:
        assert packet["source_metadata"]["reference_lock"] == {
            "path": "QA/reference-lock.json",
            "master_asset": "assets/master-product.png",
            "identity_lock": "product-sku",
        }
        assert "use the approved master product image as the source reference" in packet["must_show"]
        assert "independent product redesigns that change ingredient, topping, decoration, shape, packaging, or SKU marks" in packet["must_avoid"]


def test_attach_master_image_rejects_missing_source_without_mutating_pack(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert generate.returncode == 0, generate.stderr
    pack_dir = output_root / "local-cafe-spring-launch-001"

    result = run_cli(
        "attach-master-image",
        str(pack_dir),
        "--source",
        str(tmp_path / "missing.png"),
        "--identity-lock",
        "product-sku",
    )

    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "master image source does not exist" in payload["error"]
    assert not (pack_dir / "QA" / "reference-lock.json").exists()
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert "reference_lock" not in manifest



def generate_reference_locked_pack(tmp_path: Path) -> Path:
    campaign_path = tmp_path / "reference-export.json"
    create = run_cli(
        "new-campaign",
        "--campaign-id",
        "reference-export-001",
        "--brand-name",
        "Reference Export Brand",
        "--topic",
        "Strawberry cake reference export",
        "--preset",
        "food_beverage",
        "--platforms",
        "ig-carousel,ig-story,x-thread",
        "--output",
        str(campaign_path),
    )
    assert create.returncode == 0, create.stderr
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(campaign_path), "--output-root", str(output_root), "--dry-run", "--render-html")
    assert generate.returncode == 0, generate.stderr
    pack_dir = output_root / "reference-export-001"
    master = tmp_path / "approved-master.png"
    write_tiny_png(master)
    attach = run_cli("attach-master-image", str(pack_dir), "--source", str(master), "--identity-lock", "product-sku")
    assert attach.returncode == 0, attach.stderr
    return pack_dir


def test_export_image_prompt_json_includes_reference_lock_context(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    result = run_cli(
        "export-image-prompt",
        str(pack_dir),
        "--platform",
        "instagram_story",
        "--format",
        "json",
    )

    assert result.returncode == 0, result.stderr
    handoff = json.loads(result.stdout)
    reference_context = handoff["reference_context"]
    assert reference_context["identity_lock"] == "product-sku"
    assert reference_context["reference_lock_path"] == "QA/reference-lock.json"
    assert reference_context["master_asset"]["path"] == "assets/approved-master.png"
    assert reference_context["crop_plan"]["platform"] == "instagram_story"
    assert reference_context["crop_plan"]["fit_strategy"] == "shrink_to_fit_complete_subject_before_crop"
    assert "blur padding in final output" in reference_context["crop_plan"]["must_avoid"]
    assert handoff["image_api_payload"]["reference_image"] == reference_context["master_asset"]
    assert handoff["image_api_payload"]["reference_crop_plan"] == reference_context["crop_plan"]
    assert handoff["source_packet"]["source_metadata"]["reference_lock"]["master_asset"] == "assets/approved-master.png"


def test_export_image_prompts_bundle_includes_per_platform_reference_context(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    result = run_cli(
        "export-image-prompts",
        str(pack_dir),
        "--platforms",
        "instagram_story,x_thread",
        "--format",
        "json",
    )

    assert result.returncode == 0, result.stderr
    bundle = json.loads(result.stdout)
    assert bundle["reference_lock"]["path"] == "QA/reference-lock.json"
    by_platform = {handoff["platform"]: handoff for handoff in bundle["handoffs"]}
    assert by_platform["instagram_story"]["reference_context"]["crop_plan"]["fit_strategy"] == "shrink_to_fit_complete_subject_before_crop"
    assert by_platform["x_thread"]["reference_context"]["crop_plan"]["fit_strategy"] == "subject_aware_crop_from_same_master"
    for handoff in by_platform.values():
        assert handoff["image_api_payload"]["reference_image"]["path"] == "assets/approved-master.png"
        assert handoff["image_api_payload"]["reference_crop_plan"]["platform"] == handoff["platform"]
        assert "Reference image: assets/approved-master.png" in handoff["dcimage_command"]



def test_render_reference_crops_creates_platform_pngs_from_master_and_updates_manifest(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)

    result = run_cli("render-reference-crops", str(pack_dir))

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["renderer"] == "pillow-reference-crop"
    assert payload["crop_count"] == 3
    assert payload["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]

    expected = {
        "instagram_carousel.png": (1080, 1350),
        "instagram_story.png": (1080, 1920),
        "x_thread.png": (1600, 900),
    }
    for filename, dims in expected.items():
        crop_path = pack_dir / "assets" / "reference-crops" / filename
        assert crop_path.exists(), f"missing {crop_path}"
        assert png_size(crop_path) == dims

    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["reference_crops"]["renderer"] == "pillow-reference-crop"
    assert manifest["reference_crops"]["source_reference_lock"] == "QA/reference-lock.json"
    assert manifest["reference_crops"]["source_master_asset"] == "assets/approved-master.png"
    assert manifest["reference_crops"]["no_blur_padding"] is True
    by_platform = {item["platform"]: item for item in manifest["reference_crops"]["crops"]}
    assert by_platform["instagram_story"]["path"] == "assets/reference-crops/instagram_story.png"
    assert by_platform["instagram_story"]["width"] == 1080
    assert by_platform["instagram_story"]["height"] == 1920
    assert by_platform["instagram_story"]["fit_strategy"] == "shrink_to_fit_complete_subject_before_crop"
    assert by_platform["x_thread"]["fit_strategy"] == "subject_aware_crop_from_same_master"
    assert any(item["path"] == "assets/reference-crops/instagram_story.png" for item in manifest["artifacts"])
    sha_text = (pack_dir / "sha256.txt").read_text(encoding="utf-8")
    assert "assets/reference-crops/instagram_story.png" in sha_text
    assert "assets/reference-crops/x_thread.png" in sha_text


def test_render_reference_crops_rejects_pack_without_reference_lock(tmp_path: Path) -> None:
    output_root = tmp_path / "outputs"
    generate = run_cli("generate", str(EXAMPLE), "--output-root", str(output_root), "--dry-run")
    assert generate.returncode == 0, generate.stderr
    pack_dir = output_root / "local-cafe-spring-launch-001"

    result = run_cli("render-reference-crops", str(pack_dir))

    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "missing QA/reference-lock.json" in payload["error"]
    assert not (pack_dir / "assets" / "reference-crops").exists()
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert "reference_crops" not in manifest


def test_reference_lock_schema_exists_and_validates_attached_master_output(tmp_path: Path) -> None:
    schema_path = ROOT / "QA" / "reference-lock.schema.json"
    assert schema_path.exists(), "reference-lock schema must be committed for handoff contract validation"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    pack_dir = generate_reference_locked_pack(tmp_path)
    reference_lock = json.loads((pack_dir / "QA" / "reference-lock.json").read_text(encoding="utf-8"))
    validate_jsonschema(reference_lock, schema)
    assert schema["$id"].endswith("reference-lock.schema.json")
    assert schema["additionalProperties"] is False


def test_render_reference_crops_rejects_malformed_reference_lock_before_writing_crops(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    reference_lock_path = pack_dir / "QA" / "reference-lock.json"
    reference_lock = json.loads(reference_lock_path.read_text(encoding="utf-8"))
    del reference_lock["qa_policy"]["same_source_required"]
    reference_lock_path.write_text(json.dumps(reference_lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = run_cli("render-reference-crops", str(pack_dir))

    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "reference lock schema validation failed" in payload["error"]
    assert "same_source_required" in payload["error"]
    assert not (pack_dir / "assets" / "reference-crops").exists()


def prepare_reference_crops_handoff_pack(tmp_path: Path) -> Path:
    pack_dir = generate_reference_locked_pack(tmp_path)
    render = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    assert render.returncode == 0, render.stderr
    contact = run_cli("gen-contact-sheet", str(pack_dir))
    assert contact.returncode == 0, contact.stderr
    export = run_cli("export-zip", str(pack_dir))
    assert export.returncode == 0, export.stderr
    reference_crops = run_cli("render-reference-crops", str(pack_dir))
    assert reference_crops.returncode == 0, reference_crops.stderr
    return pack_dir


def test_inspect_validates_reference_crops_when_manifest_records_them(tmp_path: Path) -> None:
    pack_dir = prepare_reference_crops_handoff_pack(tmp_path)

    result = run_cli("inspect", str(pack_dir))

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["handoff_ready"] is True
    checks = {check["id"]: check for check in payload["checks"]}
    assert checks["reference_lock_schema_valid"]["status"] == "pass"
    assert checks["reference_crops_ready"]["status"] == "pass"
    assert payload["reference_crops"]["crop_count"] == 3
    assert payload["reference_crops"]["no_blur_padding"] is True
    assert {item["platform"] for item in payload["reference_crops"]["crops"]} == {"instagram_carousel", "instagram_story", "x_thread"}


def test_inspect_fails_when_reference_crop_hash_does_not_match_manifest(tmp_path: Path) -> None:
    pack_dir = prepare_reference_crops_handoff_pack(tmp_path)
    crop_path = pack_dir / "assets" / "reference-crops" / "instagram_story.png"
    crop_path.write_bytes(crop_path.read_bytes() + b"tamper")

    result = run_cli("inspect", str(pack_dir))

    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["handoff_ready"] is False
    checks = {check["id"]: check for check in payload["checks"]}
    assert checks["reference_crops_ready"]["status"] == "fail"
    assert "sha256 mismatch" in checks["reference_crops_ready"]["detail"]


def test_gen_contact_sheet_includes_reference_crop_cards_when_available(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    render = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    assert render.returncode == 0, render.stderr
    reference_crops = run_cli("render-reference-crops", str(pack_dir))
    assert reference_crops.returncode == 0, reference_crops.stderr

    contact = run_cli("gen-contact-sheet", str(pack_dir))

    assert contact.returncode == 0, contact.stderr
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    contact_sheet = manifest["contact_sheet"]
    assert contact_sheet["dimension_qa"] == "pass"
    assert contact_sheet["reference_crop_count"] == 3
    assert len(contact_sheet["reference_crops"]) == 3
    html = (pack_dir / "QA" / "contact-sheet.html").read_text(encoding="utf-8")
    assert "Reference Crops" in html
    assert "reference crop preview" in html
    assert "assets/reference-crops/instagram_story.png" in html
    assert "no blur padding" in html


def test_gen_contact_sheet_marks_reference_crop_hash_mismatch_as_failed(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    render = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    assert render.returncode == 0, render.stderr
    reference_crops = run_cli("render-reference-crops", str(pack_dir))
    assert reference_crops.returncode == 0, reference_crops.stderr
    crop_path = pack_dir / "assets" / "reference-crops" / "x_thread.png"
    crop_path.write_bytes(crop_path.read_bytes() + b"tamper")

    contact = run_cli("gen-contact-sheet", str(pack_dir))

    assert contact.returncode == 0, contact.stderr
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contact_sheet"]["dimension_qa"] == "fail"
    x_thread = next(item for item in manifest["contact_sheet"]["reference_crops"] if item["adapter"] == "x_thread")
    assert x_thread["status"] == "fail"
    assert "sha256 mismatch" in x_thread["failure_reason"]
    html = (pack_dir / "QA" / "contact-sheet.html").read_text(encoding="utf-8")
    assert "sha256 mismatch" in html


def test_attach_generated_image_imports_dcimage_output_and_updates_manifest(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    handoff_dir = tmp_path / "handoff"
    export = run_cli(
        "export-image-prompts",
        str(pack_dir),
        "--platforms",
        "instagram_story",
        "--format",
        "json",
        "--output",
        str(handoff_dir),
    )
    assert export.returncode == 0, export.stderr
    handoff_json = handoff_dir / "instagram_story.handoff.json"
    generated = tmp_path / "dcimage-instagram-story.png"
    write_png(generated, (1080, 1920), "#f59e0b")

    result = run_cli(
        "attach-generated-image",
        str(pack_dir),
        "--platform",
        "instagram_story",
        "--source",
        str(generated),
        "--provider",
        "dcimage",
        "--handoff-json",
        str(handoff_json),
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["platform"] == "instagram_story"
    assert payload["provider"] == "dcimage"
    assert payload["generated_asset"]["path"] == "assets/generated/instagram_story.png"
    assert payload["generated_asset"]["width"] == 1080
    assert payload["generated_asset"]["height"] == 1920
    assert payload["generated_asset"]["sha256"] == hashlib.sha256(generated.read_bytes()).hexdigest()
    assert payload["non_actions"] == [
        "no paid image/video generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no archive copy",
    ]

    copied = pack_dir / "assets" / "generated" / "instagram_story.png"
    assert copied.exists()
    assert copied.read_bytes() == generated.read_bytes()
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    by_platform = {item["platform"]: item for item in manifest["generated_assets"]["assets"]}
    imported = by_platform["instagram_story"]
    assert imported["provider"] == "dcimage"
    assert imported["handoff_json"] == str(handoff_json)
    assert imported["source_kind"] == "manual_dcimage_bot_output"
    assert imported["path"] == "assets/generated/instagram_story.png"
    assert imported["width"] == 1080
    assert imported["height"] == 1920
    assert imported["sha256"] == hashlib.sha256(generated.read_bytes()).hexdigest()
    assert manifest["generated_assets"]["non_actions"] == payload["non_actions"]
    assert any(item["path"] == "assets/generated/instagram_story.png" for item in manifest["artifacts"])
    assert "assets/generated/instagram_story.png" in (pack_dir / "sha256.txt").read_text(encoding="utf-8")


def test_attach_generated_image_rejects_wrong_canvas_before_copy(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    generated = tmp_path / "wrong-size.png"
    write_png(generated, (640, 480), "#111827")

    result = run_cli(
        "attach-generated-image",
        str(pack_dir),
        "--platform",
        "instagram_story",
        "--source",
        str(generated),
        "--provider",
        "dcimage",
    )

    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "generated image dimensions" in payload["error"]
    assert not (pack_dir / "assets" / "generated" / "instagram_story.png").exists()
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert "generated_assets" not in manifest


def attach_generated_assets_for_selected_platforms(pack_dir: Path, tmp_path: Path) -> None:
    generated_specs = {
        "instagram_carousel": ((1080, 1350), "#ef4444"),
        "instagram_story": ((1080, 1920), "#22c55e"),
        "x_thread": ((1600, 900), "#3b82f6"),
    }
    for platform, (size, color) in generated_specs.items():
        generated = tmp_path / f"generated-{platform}.png"
        write_png(generated, size, color)
        result = run_cli(
            "attach-generated-image",
            str(pack_dir),
            "--platform",
            platform,
            "--source",
            str(generated),
            "--provider",
            "dcimage",
        )
        assert result.returncode == 0, result.stderr


def test_gen_contact_sheet_includes_generated_asset_cards_for_full_reference_trial(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    render = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    assert render.returncode == 0, render.stderr
    reference_crops = run_cli("render-reference-crops", str(pack_dir))
    assert reference_crops.returncode == 0, reference_crops.stderr
    attach_generated_assets_for_selected_platforms(pack_dir, tmp_path)

    contact = run_cli("gen-contact-sheet", str(pack_dir))

    assert contact.returncode == 0, contact.stderr
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    contact_sheet = manifest["contact_sheet"]
    assert contact_sheet["dimension_qa"] == "pass"
    assert contact_sheet["generated_asset_count"] == 3
    assert len(contact_sheet["generated_assets"]) == 3
    by_adapter = {item["adapter"]: item for item in contact_sheet["generated_assets"]}
    assert by_adapter["instagram_story"]["kind"] == "generated_asset"
    assert by_adapter["instagram_story"]["provider"] == "dcimage"
    assert by_adapter["instagram_story"]["status"] == "pass"
    html = (pack_dir / "QA" / "contact-sheet.html").read_text(encoding="utf-8")
    assert "Generated Assets" in html
    assert "generated asset preview" in html
    assert "assets/generated/instagram_story.png" in html


def test_inspect_validates_generated_assets_and_blocks_tampering(tmp_path: Path) -> None:
    pack_dir = generate_reference_locked_pack(tmp_path)
    render = run_cli("render-png", str(pack_dir), "--renderer", "pillow-placeholder")
    assert render.returncode == 0, render.stderr
    reference_crops = run_cli("render-reference-crops", str(pack_dir))
    assert reference_crops.returncode == 0, reference_crops.stderr
    attach_generated_assets_for_selected_platforms(pack_dir, tmp_path)
    contact = run_cli("gen-contact-sheet", str(pack_dir))
    assert contact.returncode == 0, contact.stderr
    export = run_cli("export-zip", str(pack_dir))
    assert export.returncode == 0, export.stderr

    ready = run_cli("inspect", str(pack_dir))
    assert ready.returncode == 0, ready.stderr
    payload = json.loads(ready.stdout)
    checks = {check["id"]: check for check in payload["checks"]}
    assert checks["generated_assets_ready"]["status"] == "pass"
    assert payload["generated_assets"]["asset_count"] == 3

    tampered = pack_dir / "assets" / "generated" / "x_thread.png"
    tampered.write_bytes(tampered.read_bytes() + b"tamper")
    failed = run_cli("inspect", str(pack_dir))
    assert failed.returncode == 1
    failed_payload = json.loads(failed.stdout)
    failed_checks = {check["id"]: check for check in failed_payload["checks"]}
    assert failed_checks["generated_assets_ready"]["status"] == "fail"
    assert "sha256 mismatch x_thread" in failed_checks["generated_assets_ready"]["detail"]


def test_generate_effect_images_command_provider_supports_bridge_script_mock_mode(tmp_path: Path) -> None:
    campaign_path = tmp_path / "effect-command-campaign.json"
    output_root = tmp_path / "outputs"
    new_campaign = run_cli(
        "new-campaign",
        "--campaign-id",
        "effect-command-001",
        "--brand-name",
        "Effect Command Brand",
        "--topic",
        "Bridge script command provider",
        "--preset",
        "travel_tourism",
        "--platforms",
        "ig-carousel,ig-story",
        "--output",
        str(campaign_path),
    )
    assert new_campaign.returncode == 0, new_campaign.stderr

    bundle = run_cli(
        "bundle",
        str(campaign_path),
        "--output-root",
        str(output_root),
        "--renderer",
        "pillow-placeholder",
        "--force",
    )
    assert bundle.returncode == 0, bundle.stderr

    pack_dir = output_root / "effect-command-001"
    result = run_cli(
        "generate-effect-images",
        str(pack_dir),
        "--provider",
        "command",
        "--handoff-output",
        "handoff-command-bridge",
        "--generated-output",
        "generated-command-bridge",
        "--renderer",
        "pillow-placeholder",
        "--command-template",
        "python3 tools/generate_effect_image.py --handoff {handoff_json} --output {output_path} --provider mock",
        "--force",
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["provider"] == "command"
    assert payload["handoff_ready"] is True
    assert len(payload["generated_files"]) == 2
    for path_text in payload["generated_files"]:
        png_path = Path(path_text)
        assert png_path.exists(), path_text
        assert png_size(png_path) in {(1080, 1350), (1080, 1920)}


def test_generate_effect_images_native_comfyui_provider_uses_env_contract(tmp_path: Path) -> None:
    campaign_path = tmp_path / "effect-comfyui.campaign.json"
    output_root = tmp_path / "outputs"
    new_campaign = run_cli(
        "new-campaign",
        "--campaign-id",
        "effect-comfyui-001",
        "--brand-name",
        "Effect ComfyUI Brand",
        "--topic",
        "Native ComfyUI provider contract",
        "--preset",
        "travel_tourism",
        "--platforms",
        "ig-carousel,x-thread",
        "--output",
        str(campaign_path),
    )
    assert new_campaign.returncode == 0, new_campaign.stderr

    bundle = run_cli(
        "bundle",
        str(campaign_path),
        "--output-root",
        str(output_root),
        "--renderer",
        "pillow-placeholder",
        "--force",
    )
    assert bundle.returncode == 0, bundle.stderr

    pack_dir = output_root / "effect-comfyui-001"
    workflow_json = tmp_path / "workflow-api.json"
    workflow_json.write_text("{}", encoding="utf-8")
    env = dict(os.environ)
    env["SOCIAL_PACK_COMFYUI_PROVIDER_MODE"] = "mock"
    env["SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT"] = "tools/generate_effect_image.py"
    env["SOCIAL_PACK_COMFYUI_ENDPOINT"] = "127.0.0.1:8199"
    env["SOCIAL_PACK_COMFYUI_CHECKPOINT"] = "custom-checkpoint.safetensors"
    env["SOCIAL_PACK_COMFYUI_WORKFLOW_JSON"] = str(workflow_json)
    result = run_cli(
        "generate-effect-images",
        str(pack_dir),
        "--provider",
        "comfyui",
        "--renderer",
        "pillow-placeholder",
        "--force",
        env=env,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["provider"] == "comfyui"
    assert payload["handoff_ready"] is True
    assert len(payload["generated_files"]) == 2
    provider_config = payload["provider_config"]
    assert provider_config["provider_mode"] == "mock"
    assert provider_config["bridge_script"].endswith("tools/generate_effect_image.py")
    assert provider_config["endpoint"] == "127.0.0.1:8199"
    assert provider_config["checkpoint"] == "custom-checkpoint.safetensors"
    assert provider_config["workflow_json"] == str(workflow_json)


def test_comfyui_provider_config_defaults_to_local_sd15_checkpoint() -> None:
    from social_pack.cli import comfyui_provider_config

    keys = {
        "SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT": "tools/generate_effect_image.py",
        "SOCIAL_PACK_COMFYUI_PROVIDER_MODE": "",
        "SOCIAL_PACK_COMFYUI_ENDPOINT": "",
        "SOCIAL_PACK_COMFYUI_CHECKPOINT": "",
        "SOCIAL_PACK_COMFYUI_WORKFLOW_JSON": "",
        "SOCIAL_PACK_COMFYUI_TIMEOUT": "",
        "SOCIAL_PACK_COMFYUI_POLL_INTERVAL": "",
    }
    with patch.dict(os.environ, keys, clear=False):
        config = comfyui_provider_config()

    assert config["provider_mode"] == "comfyui"
    assert config["endpoint"] == "127.0.0.1:8188"
    assert config["checkpoint"] == "v1-5-pruned-emaonly.safetensors"
    assert config["workflow_json"] is None
    assert config["bridge_script"].endswith("tools/generate_effect_image.py")


def test_generate_effect_images_native_comfyui_provider_rejects_invalid_env_contract(tmp_path: Path) -> None:
    campaign_path = tmp_path / "effect-comfyui-invalid-env.campaign.json"
    output_root = tmp_path / "outputs"
    new_campaign = run_cli(
        "new-campaign",
        "--campaign-id",
        "effect-comfyui-invalid-env-001",
        "--brand-name",
        "Effect ComfyUI Brand",
        "--topic",
        "Invalid ComfyUI env contract",
        "--preset",
        "travel_tourism",
        "--platforms",
        "ig-carousel",
        "--output",
        str(campaign_path),
    )
    assert new_campaign.returncode == 0, new_campaign.stderr

    bundle = run_cli(
        "bundle",
        str(campaign_path),
        "--output-root",
        str(output_root),
        "--renderer",
        "pillow-placeholder",
        "--force",
    )
    assert bundle.returncode == 0, bundle.stderr

    pack_dir = output_root / "effect-comfyui-invalid-env-001"
    env = dict(os.environ)
    env["SOCIAL_PACK_COMFYUI_PROVIDER_MODE"] = "bad-mode"
    env["SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT"] = "tools/missing_bridge.py"
    env["SOCIAL_PACK_COMFYUI_TIMEOUT"] = "not-a-number"
    result = run_cli(
        "generate-effect-images",
        str(pack_dir),
        "--provider",
        "comfyui",
        "--renderer",
        "pillow-placeholder",
        "--force",
        env=env,
    )
    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert "SOCIAL_PACK_COMFYUI_PROVIDER_MODE" in payload["error"]


def test_platform_adapter_contract_includes_media_requirements_for_supported_campaign_adapters() -> None:
    contract = json.loads(ADAPTER_CONTRACT.read_text(encoding="utf-8"))
    by_id = {adapter["id"]: adapter for adapter in contract["adapters"]}
    instagram = by_id["instagram"]
    assert "media_requirements" in instagram
    ig_story = instagram["media_requirements"]["instagram_story"]
    assert ig_story["asset_kind"] == "image_or_video"
    assert ig_story["canvas"] == {"width": 1080, "height": 1920, "format": "png_or_mp4"}
    assert ig_story["crop_strategy"] == "shrink_to_fit_complete_subject_before_crop"
    assert "no_blur_padding_final" in ig_story["qa_gates"]
    assert "safe_area_preserved" in ig_story["qa_gates"]

    x_thread = by_id["x"]["media_requirements"]["x_thread"]
    assert x_thread["canvas"] == {"width": 1600, "height": 900, "format": "png"}
    assert x_thread["crop_strategy"] == "subject_aware_crop_from_same_master"
    assert "subject_not_replaced_by_empty_space" in x_thread["qa_gates"]


def test_validate_adapters_reports_media_requirement_coverage() -> None:
    result = run_cli("validate-adapters", str(ADAPTER_CONTRACT))
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    checks = {item["id"]: item for item in payload["checks"]}
    assert checks["media_requirements_cover_supported_campaign_adapters"]["status"] == "pass"
    assert checks["media_requirements_are_safe_and_local"]["status"] == "pass"


def test_validate_adapters_rejects_missing_media_requirement_for_supported_adapter(tmp_path: Path) -> None:
    contract = json.loads(ADAPTER_CONTRACT.read_text(encoding="utf-8"))
    instagram = next(adapter for adapter in contract["adapters"] if adapter["id"] == "instagram")
    del instagram["media_requirements"]["instagram_story"]
    bad_path = tmp_path / "platform-adapters.media-missing.json"
    bad_path.write_text(json.dumps(contract), encoding="utf-8")

    result = run_cli("validate-adapters", str(bad_path))

    assert result.returncode == 1
    payload = json.loads(result.stdout)
    checks = {item["id"]: item for item in payload["checks"]}
    assert checks["media_requirements_cover_supported_campaign_adapters"]["status"] == "fail"
    assert "instagram:instagram_story" in checks["media_requirements_cover_supported_campaign_adapters"]["detail"]


def test_web_dashboard_plan_documents_contract_first_local_ui() -> None:
    doc_path = ROOT / "docs" / "WEB_DASHBOARD.md"
    assert doc_path.exists()
    text = doc_path.read_text(encoding="utf-8")
    required = [
        "# Web Dashboard Phase 4 Plan",
        "Contract-first local UI",
        "Campaign brief form",
        "Platform selection from registries",
        "Prompt evidence preview",
        "Reference image attach workflow",
        "QA contact sheet viewer",
        "Export handoff controls",
        "No provider calls",
        "No social platform publishing",
        "No credential storage",
    ]
    for snippet in required:
        assert snippet in text


def test_static_dashboard_prototype_is_local_only_and_maps_cli_workflow() -> None:
    prototype = ROOT / "web" / "dashboard-prototype.html"
    assert prototype.exists()
    html = prototype.read_text(encoding="utf-8")
    required_markers = [
        'data-dashboard-prototype="phase-4-local"',
        'data-step="brief"',
        'data-step="platforms"',
        'data-step="prompt-evidence"',
        'data-step="reference-lock"',
        'data-step="qa"',
        'data-step="handoff"',
        "social-pack new-campaign",
        "social-pack generate",
        "social-pack inspect-evidence",
        "social-pack export-image-prompts",
        "social-pack inspect",
    ]
    for marker in required_markers:
        assert marker in html
    forbidden = ["https://", "http://", "cdn.", "analytics", "publish", "api_key", "secret"]
    lowered = html.lower()
    for token in forbidden:
        assert token not in lowered


def test_readme_and_roadmap_link_phase_4_dashboard_prototype() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    assert "docs/WEB_DASHBOARD.md" in readme
    assert "web/dashboard-prototype.html" in readme
    assert "Step 6 — Web Dashboard" in roadmap
    assert "web/dashboard-prototype.html" in roadmap
    assert "no provider calls" in roadmap.lower()
