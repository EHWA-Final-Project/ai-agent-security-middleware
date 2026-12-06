"""Argument check against the JSON Schema an MCP server publishes in ``tools/list``.

Only the keywords that matter for tool arguments are enforced, so there is no
extra dependency and the result is deterministic:

    type, required, properties, additionalProperties, items, enum,
    anyOf / oneOf, local ``$ref`` (``#/$defs/...``)

Anything else in the schema (formats, lengths, defaults, ...) is ignored.

Strictness: an object schema that lists ``properties`` rejects an argument that is
not listed unless ``additionalProperties`` is true or a schema. That is the
point of the check: a server may silently ignore an unknown argument, but the
caller should never be allowed to send one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

_MAX_DEPTH = 8
_MAX_VIOLATIONS = 5


@dataclass(frozen=True)
class SchemaViolation:
    path: str  # argument path, e.g. "to", "options.mode", "files[1]"
    reason: str  # "missing required argument", "expected string", "unexpected argument", ...

    def as_dict(self) -> dict[str, str]:
        return {"path": self.path, "reason": self.reason}


def _type_ok(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "array":
        return isinstance(value, (list, tuple))
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    return True  # unknown type keyword: not enforced


def _resolve(schema: Any, root: dict[str, Any]) -> Any:
    seen = 0
    while isinstance(schema, dict) and "$ref" in schema and seen < _MAX_DEPTH:
        ref = schema["$ref"]
        seen += 1
        if not isinstance(ref, str) or not ref.startswith("#/"):
            return {}  # unresolvable reference: not enforced
        node: Any = root
        for part in ref[2:].split("/"):
            node = node.get(part) if isinstance(node, dict) else None
        schema = node if node is not None else {}
    return schema


def _join(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def _check(value: Any, schema: Any, root: dict[str, Any], path: str, depth: int, out: list[SchemaViolation]) -> None:
    if len(out) >= _MAX_VIOLATIONS:
        return
    schema = _resolve(schema, root)
    if not isinstance(schema, dict) or not schema:
        return
    if depth > _MAX_DEPTH:
        out.append(SchemaViolation(path or "<root>", "nesting too deep"))
        return

    for key in ("anyOf", "oneOf"):
        alternatives = schema.get(key)
        if isinstance(alternatives, list) and alternatives:
            for alt in alternatives:
                trial: list[SchemaViolation] = []
                _check(value, alt, root, path, depth + 1, trial)
                if not trial:
                    break
            else:
                out.append(SchemaViolation(path or "<root>", "matches none of the allowed types"))
                return

    expected = schema.get("type")
    if isinstance(expected, str):
        types = [expected]
    elif isinstance(expected, list):
        types = [t for t in expected if isinstance(t, str)]
    else:
        types = []
    if types and not any(_type_ok(value, t) for t in types):
        out.append(SchemaViolation(path or "<root>", f"expected {' or '.join(types)}"))
        return

    allowed = schema.get("enum")
    if isinstance(allowed, list) and value not in allowed:
        out.append(SchemaViolation(path or "<root>", "value not in enum"))
        return

    if isinstance(value, dict):
        properties = schema.get("properties")
        properties = properties if isinstance(properties, dict) else {}
        required = schema.get("required")
        for name in required if isinstance(required, list) else []:
            if isinstance(name, str) and name not in value:
                out.append(SchemaViolation(_join(path, name), "missing required argument"))
        extra_rule = schema.get("additionalProperties")
        for name, item in value.items():
            if len(out) >= _MAX_VIOLATIONS:
                return
            if name in properties:
                _check(item, properties[name], root, _join(path, str(name)), depth + 1, out)
            elif properties and extra_rule is None or extra_rule is False:
                out.append(SchemaViolation(_join(path, str(name)), "unexpected argument"))
            elif isinstance(extra_rule, dict):
                _check(item, extra_rule, root, _join(path, str(name)), depth + 1, out)

    if isinstance(value, (list, tuple)):
        items = schema.get("items")
        if isinstance(items, dict):
            for index, item in enumerate(value):
                _check(item, items, root, f"{path}[{index}]", depth + 1, out)


def validate_arguments(schema: Any, arguments: Any) -> list[SchemaViolation]:
    """Violations of ``arguments`` against a tool's ``inputSchema`` (empty list = valid).

    A missing or empty schema is not enforced. Arguments that are not an object
    are a violation.
    """
    if not isinstance(schema, dict) or not schema:
        return []
    out: list[SchemaViolation] = []
    if not isinstance(arguments, dict):
        return [SchemaViolation("<root>", "arguments must be an object")]
    _check(arguments, schema, schema, "", 0, out)
    return out[:_MAX_VIOLATIONS]
