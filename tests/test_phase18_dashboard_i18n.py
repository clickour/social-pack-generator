from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from social_pack_dashboard.app import create_app

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "web" / "dashboard-prototype.html"


def test_dashboard_has_three_language_interface_controls() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'data-step="phase-18-dashboard-i18n"',
        'data-i18n-root',
        'id="uiLanguageSelect"',
        'data-language-option="zh-TW"',
        'data-language-option="ja"',
        'data-language-option="en"',
        '繁體中文',
        '日本語',
        'English',
        'localStorage.setItem(\'social-pack-dashboard-language\'',
        'applyDashboardLanguage',
    ]
    for marker in required:
        assert marker in text


def test_dashboard_prompt_language_selector_and_prompt_text_exist() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8")
    required = [
        'id="promptLanguageSelect"',
        'name="prompt_language"',
        'data-prompt-language-option="zh-TW"',
        'data-prompt-language-option="ja"',
        'data-prompt-language-option="en"',
        'id="promptLanguagePreview"',
        'image_generation_prompt',
        'negative_prompt',
        'must_show',
        'must_avoid',
        'source_metadata',
    ]
    for marker in required:
        assert marker in text


def test_dashboard_health_reports_supported_languages() -> None:
    client = TestClient(create_app())
    payload = client.get("/health").json()
    assert payload["ok"] is True
    assert payload["supported_ui_languages"] == ["zh-TW", "ja", "en"]
    assert payload["supported_prompt_languages"] == ["zh-TW", "ja", "en"]
    assert payload["default_ui_language"] == "zh-TW"


def test_dashboard_i18n_keeps_local_only_boundaries() -> None:
    text = PROTOTYPE.read_text(encoding="utf-8").lower()
    assert "http://" not in text
    assert "https://" not in text
    for token in ["api" + "_key", "access" + "_token", "client" + "_secret", "bearer ", " sk-", "ghp_"]:
        assert token not in text
