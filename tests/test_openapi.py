import json
from pathlib import Path

import pytest

from app.cli.generate_openapi import check_openapi, render_openapi_json, write_openapi


def test_render_openapi_json_contains_versioned_routes() -> None:
    schema = render_openapi_json()
    assert '"/v1/search"' in schema
    assert '"/v1/auth/login"' in schema
    assert '"openapi"' in schema


def test_render_openapi_json_includes_email_examples() -> None:
    schema = json.loads(render_openapi_json())
    email_schema = schema["components"]["schemas"]["Email"]
    assert email_schema["examples"] == ["engineer@example.com"]


def _property_is_documented(property_schema: object) -> bool:
    if not isinstance(property_schema, dict):
        return False
    if "example" in property_schema or "examples" in property_schema:
        return True
    if "$ref" in property_schema:
        return True
    for key in ("anyOf", "allOf", "oneOf"):
        variants = property_schema.get(key)
        if (
            isinstance(variants, list)
            and variants
            and all(_property_is_documented(variant) for variant in variants)
        ):
            return True
    return False


def test_render_openapi_json_documents_all_model_properties_with_examples_or_refs() -> None:
    schema = json.loads(render_openapi_json())
    components = schema["components"]["schemas"]
    missing: list[str] = []
    for schema_name, model_schema in components.items():
        properties = model_schema.get("properties")
        if not isinstance(properties, dict):
            continue
        for field_name, field_schema in properties.items():
            if not _property_is_documented(field_schema):
                missing.append(f"{schema_name}.{field_name}")

    assert missing == []


def test_check_openapi_fails_when_file_is_outdated(tmp_path: Path) -> None:
    output = tmp_path / "openapi.json"
    output.write_text('{"stale":true}\n', encoding="utf-8")

    with pytest.raises(RuntimeError, match="Run `make openapi`"):
        check_openapi(output)


def test_write_openapi_writes_expected_content(tmp_path: Path) -> None:
    output = tmp_path / "openapi.json"
    write_openapi(output)

    assert output.read_text(encoding="utf-8") == render_openapi_json()
