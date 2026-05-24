from __future__ import annotations

import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "social_pack" / "cli.py"
EXAMPLE = ROOT / "examples" / "campaign.example.json"


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=cwd or ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def test_validate_accepts_example_campaign() -> None:
    result = run_cli("validate", str(EXAMPLE))
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["campaign_id"] == "local-cafe-spring-launch-001"


def test_list_templates_returns_registry_entries() -> None:
    result = run_cli("list-templates", "--json")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    template_ids = {item["id"] for item in payload["templates"]}
    assert "editorial-x-thread-card" in template_ids
    assert "editorial-instagram-carousel-card" in template_ids
    assert "editorial-instagram-story-frame" in template_ids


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


def test_gen_contact_sheet_validates_render_dimensions_and_updates_manifest(tmp_path: Path) -> None:
    pack_dir = generate_pack_with_pngs(tmp_path)

    result = run_cli("gen-contact-sheet", str(pack_dir))
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["dimension_qa"] == "pass"
    assert payload["contact_sheet"] == "QA/contact-sheet.html"

    sheet_path = pack_dir / "QA" / "contact-sheet.html"
    assert sheet_path.exists()
    html = sheet_path.read_text(encoding="utf-8")
    assert "Contact Sheet" in html
    assert "safe-area overlay" in html
    assert "x_thread" in html and "1600×900" in html
    assert "instagram_carousel" in html and "1080×1350" in html
    assert "instagram_story" in html and "1080×1920" in html
    assert "sha256" in html

    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contact_sheet"]["path"] == "QA/contact-sheet.html"
    assert manifest["contact_sheet"]["dimension_qa"] == "pass"
    checked = {item["path"]: item for item in manifest["contact_sheet"]["checked_pngs"]}
    assert checked["renders/x_thread.png"]["actual"] == {"width": 1600, "height": 900}
    assert checked["renders/x_thread.png"]["expected"] == {"width": 1600, "height": 900}
    assert checked["renders/x_thread.png"]["status"] == "pass"
    sha_text = (pack_dir / "sha256.txt").read_text(encoding="utf-8")
    assert "QA/contact-sheet.html" in sha_text
