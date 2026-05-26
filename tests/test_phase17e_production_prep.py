from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREP = ROOT / "docs" / "PRODUCTION_DEPLOYMENT_PREP.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"
HANDOFF = ROOT / "docs" / "OPERATOR_HANDOFF.md"


def test_phase17e_production_prep_doc_exists_and_is_no_deploy() -> None:
    text = PREP.read_text(encoding="utf-8")
    required = [
        "# Production Deployment Prep",
        "Phase 17E",
        "Preparation only",
        "No deploy",
        "localhost binding",
        "127.0.0.1",
        "health check",
        "archive strategy",
        "Mac Pro M5",
        "4TSSD",
        "rollback",
        "preflight checklist",
        "no public hosting",
        "no DNS changes",
        "no provider calls",
        "no social platform publishing",
        "no credential storage",
    ]
    for marker in required:
        assert marker in text


def test_phase17e_prep_has_concrete_commands_but_no_apply_commands() -> None:
    text = PREP.read_text(encoding="utf-8")
    assert "social-pack-dashboard --host 127.0.0.1" in text
    assert "python3 -m pytest -q" in text
    assert "scripts/batch_scale_smoke.py --count 10" in text
    forbidden = ["kubectl apply", "terraform apply", "cloudflare", "vercel --prod", "docker push", "systemctl enable"]
    lower = text.lower()
    for token in forbidden:
        assert token not in lower


def test_phase17e_prep_is_linked_from_operator_docs_and_roadmap() -> None:
    roadmap = ROADMAP.read_text(encoding="utf-8")
    handoff = HANDOFF.read_text(encoding="utf-8")
    assert "Phase 17E" in roadmap
    assert "docs/PRODUCTION_DEPLOYMENT_PREP.md" in roadmap
    assert "docs/PRODUCTION_DEPLOYMENT_PREP.md" in handoff


def test_phase17e_prep_is_secret_free() -> None:
    text = PREP.read_text(encoding="utf-8").lower()
    forbidden = ["api" + "_key", "access" + "_token", "client" + "_secret", "bearer ", "sk-", "ghp_"]
    for token in forbidden:
        assert token not in text
