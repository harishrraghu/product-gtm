"""Minimal JSON Schema subset validator (type, required, properties, items, enum).

ponytail: ~40 lines covers every schema in schemas/; swap in the `jsonschema`
package if schemas ever need $ref/allOf/patternProperties.
"""

import json
from pathlib import Path

SCHEMAS = Path(__file__).parent / "schemas"
TYPES = {"object": dict, "array": list, "string": str, "number": (int, float),
         "integer": int, "boolean": bool}


def validate(data, schema, path="$") -> list[str]:
    errors = []
    t = schema.get("type")
    if t and not isinstance(data, TYPES[t]):
        return [f"{path}: expected {t}, got {type(data).__name__}"]
    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: {data!r} not in {schema['enum']}")
    if isinstance(data, dict):
        for key in schema.get("required", []):
            if key not in data:
                errors.append(f"{path}: missing required '{key}'")
        for key, sub in schema.get("properties", {}).items():
            if key in data:
                errors.extend(validate(data[key], sub, f"{path}.{key}"))
    if isinstance(data, list) and "items" in schema:
        for i, item in enumerate(data):
            errors.extend(validate(item, schema["items"], f"{path}[{i}]"))
    return errors


def validate_stage(stage: str, data) -> list[str]:
    schema_path = SCHEMAS / f"{stage}.schema.json"
    if not schema_path.exists():
        return []
    return validate(data, json.loads(schema_path.read_text(encoding="utf-8")))
