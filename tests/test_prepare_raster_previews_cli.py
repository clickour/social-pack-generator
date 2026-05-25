from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "social_pack" / "cli.py"


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=cwd or ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def sample_data(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" id="sample-data">\n(.*?)\n\s*</script>', text, re.S)
    assert match, path
    return json.loads(match.group(1))


def test_prepare_raster_previews_rewrites_preview_payloads_from_generated_assets(tmp_path: Path) -> None:
    campaign = tmp_path / "campaign.json"
    out = tmp_path / "outputs"
    result = run_cli(
        "new-campaign",
        "--campaign-id", "raster-preview-smoke-001",
        "--brand-name", "Test Brand",
        "--topic", "Raster preview smoke",
        "--preset", "travel_tourism",
        "--platforms", "ig-carousel,x-thread",
        "--output", str(campaign),
    )
    assert result.returncode == 0, result.stderr
    assert run_cli("generate", str(campaign), "--output-root", str(out), "--render-html").returncode == 0
    pack = out / "raster-preview-smoke-001"
    assert run_cli("render-png", str(pack), "--renderer", "pillow-placeholder").returncode == 0
    for platform in ["instagram_carousel", "x_thread"]:
        attach = run_cli(
            "attach-generated-image", str(pack),
            "--platform", platform,
            "--source", str(pack / "renders" / f"{platform}.png"),
            "--provider", "manual",
            "--force",
        )
        assert attach.returncode == 0, attach.stderr

    result = run_cli(
        "prepare-raster-previews", str(pack),
        "--platforms", "instagram_carousel,x_thread",
        "--visual-style", "watercolor_illustration",
        "--headline", "Short route",
        "--body", "Readable one-line body copy.",
        "--tag", "Save this",
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["prepared_count"] == 2
    assert payload["non_actions"] == [
        "no image generation",
        "no social platform publishing",
        "no platform credential storage",
        "no production service changes",
        "no public hosting",
    ]

    for platform in ["instagram_carousel", "x_thread"]:
        data = sample_data(pack / "previews" / f"{platform}.html")
        assert data["image"] == f"../assets/generated/{platform}.png"
        assert data["visual_style"] == "watercolor_illustration"
        assert data["headline"] == "Short route"
        assert data["body"] == "Readable one-line body copy."
        assert data["tag"] == "Save this"

    manifest = json.loads((pack / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["raster_preview_preparation"]["prepared_count"] == 2
    assert manifest["raster_preview_preparation"]["platforms"] == ["instagram_carousel", "x_thread"]


def test_prepare_raster_previews_is_documented_in_readme_and_usage() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    usage = (ROOT / "docs" / "USAGE.md").read_text(encoding="utf-8")
    assert "prepare-raster-previews" in readme
    assert "prepare-raster-previews" in usage
    assert "render-png --renderer playwright" in usage
