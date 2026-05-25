from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_registries() -> dict[str, Any]:
    return {
        "ok": True,
        "source": "repo registries",
        "campaign_presets": load_json(ROOT / "presets" / "campaign-presets.json"),
        "platform_aliases": load_json(ROOT / "presets" / "platform-aliases.json"),
        "template_registry": load_json(ROOT / "templates" / "template-registry.json"),
        "prompt_presets": load_json(ROOT / "prompts" / "prompt-presets.json"),
        "platform_adapters": load_json(ROOT / "contracts" / "platform-adapters.json"),
    }
