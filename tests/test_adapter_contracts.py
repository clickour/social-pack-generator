from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "contracts" / "platform-adapters.json"
SCHEMA_PATH = ROOT / "contracts" / "platform-adapters.schema.json"


def load_contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def test_platform_adapter_contract_schema_validates_contract() -> None:
    import jsonschema

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    contract = load_contract()
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(instance=contract, schema=schema)
    assert schema["$id"] == "https://github.com/clickour/social-pack-generator/contracts/platform-adapters.schema.json"


def test_platform_adapter_contract_schema_rejects_unknown_top_level_fields(tmp_path: Path) -> None:
    import jsonschema

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    contract = load_contract()
    contract["unexpected"] = True
    try:
        jsonschema.validate(instance=contract, schema=schema)
    except jsonschema.ValidationError as exc:
        assert "Additional properties" in exc.message
    else:
        raise AssertionError("schema should reject unknown top-level fields")


def test_platform_adapter_contract_exists_with_reserved_v02_stubs() -> None:
    contract = load_contract()
    assert contract["schema_version"] == "0.2.0"
    assert contract["contract_kind"] == "platform_adapter_registry"
    assert contract["scope"] == "metadata_contract_only"
    assert contract["default_publish_enabled"] is False
    assert contract["credential_storage"] == "external_only"

    adapters = {adapter["id"]: adapter for adapter in contract["adapters"]}
    for adapter_id in ["instagram", "x", "linkedin", "tiktok"]:
        assert adapter_id in adapters
        assert adapters[adapter_id]["status"] == "reserved"
        assert adapters[adapter_id]["implementation"] == "not_implemented"
        assert adapters[adapter_id]["publish_enabled"] is False
        assert adapters[adapter_id]["requires_explicit_approval"] is True
        assert adapters[adapter_id]["credential_policy"] == "do_not_store_in_repo_or_campaign"


def test_platform_adapter_contract_has_stable_interface_shape() -> None:
    contract = load_contract()
    required_methods = {"validate_pack", "prepare_payload", "dry_run", "publish"}

    for adapter in contract["adapters"]:
        assert set(adapter["interface"].keys()) == required_methods
        assert adapter["interface"]["validate_pack"]["side_effects"] == []
        assert adapter["interface"]["prepare_payload"]["side_effects"] == []
        assert adapter["interface"]["dry_run"]["side_effects"] == []
        assert adapter["interface"]["publish"]["status"] == "reserved_requires_future_approval"
        assert adapter["interface"]["publish"]["side_effects"] == ["platform_publish"]


def test_platform_adapter_contract_is_local_only_and_secret_free() -> None:
    raw = CONTRACT_PATH.read_text(encoding="utf-8")
    forbidden_fragments = [
        "api" + "_key",
        "access" + "_token",
        "client" + "_secret",
        "bearer ",
        "s" + "k-",
        "g" + "hp_",
        "x" + "oxb-",
    ]
    lower = raw.lower()
    for fragment in forbidden_fragments:
        assert fragment not in lower

    contract = load_contract()
    assert contract["non_actions"] == [
        "no social platform publishing",
        "no platform credential storage",
        "no outbound platform API calls",
        "no production service changes",
    ]
    for adapter in contract["adapters"]:
        assert adapter["endpoints"] == []
        assert adapter["credential_fields"] == []
