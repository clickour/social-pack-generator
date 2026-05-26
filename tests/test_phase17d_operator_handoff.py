from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / "docs" / "OPERATOR_HANDOFF.md"
README = ROOT / "README.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"


def test_phase17d_operator_handoff_doc_exists_with_canonical_workflows() -> None:
    text = HANDOFF.read_text(encoding="utf-8")
    required = [
        "# Social Pack Generator Operator Handoff",
        "Localhost-only dashboard",
        "Single campaign handoff",
        "Reference-lock product/SKU workflow",
        "Batch handoff workflow",
        "Publishing adapter dry-run",
        "Product/SKU consistency gate",
        "Batch scale smoke",
        "Troubleshooting",
        "Non-actions",
        "social-pack-dashboard --host 127.0.0.1",
        "social_pack/cli.py batch-run",
        "publish-dry-run",
        "validate-sku-consistency",
        "batch_scale_smoke.py --count 10",
        "no provider calls",
        "no social platform publishing",
        "no credential storage",
        "no public hosting",
    ]
    for marker in required:
        assert marker in text


def test_phase17d_operator_handoff_links_from_readme_and_roadmap() -> None:
    readme = README.read_text(encoding="utf-8")
    roadmap = ROADMAP.read_text(encoding="utf-8")
    assert "docs/OPERATOR_HANDOFF.md" in readme
    assert "Phase 17D" in roadmap
    assert "docs/OPERATOR_HANDOFF.md" in roadmap


def test_phase17d_operator_handoff_is_secret_free() -> None:
    text = HANDOFF.read_text(encoding="utf-8").lower()
    forbidden = ["api" + "_key", "access" + "_token", "client" + "_secret", "bearer ", "sk-", "ghp_"]
    for token in forbidden:
        assert token not in text
