"""Safer field-name/value matching for the OB-Code-WebSearch grader issue #88.

This is a focused, standalone compatibility prototype. It does not import or alter
Openbenchmarks' repository. The intended upstream change is shown in patches/.
"""
from __future__ import annotations

import json
import re
from typing import Any


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


_PAIR = re.compile(r"(?:^|[&,])\s*([\w$@.\[\]/-]+)\s*([=:])\s*")


def _segments(key: str) -> list[str]:
    return [part for part in re.split(r"[.\[\]/]", key) if part]


def _json_pairs(value: Any, prefix: tuple[str, ...] = ()) -> tuple[set[str], list[tuple[str, str]]]:
    names: set[str] = set()
    pairs: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for raw_key, child in value.items():
            key = str(raw_key)
            parts = _segments(key)
            if not parts:
                continue
            full = prefix + tuple(parts)
            names.add(_norm("".join(full)))
            names.update(_norm(part) for part in full)
            if isinstance(child, (dict, list)):
                child_names, child_pairs = _json_pairs(child, full)
                names.update(child_names)
                pairs.extend(child_pairs)
            else:
                pairs.append((_norm(parts[-1]), str(child)))
    elif isinstance(value, list):
        for child in value:
            child_names, child_pairs = _json_pairs(child, prefix)
            names.update(child_names)
            pairs.extend(child_pairs)
    return names, pairs


def _extract_names_and_values(entry: str) -> tuple[set[str], list[tuple[str, str]]]:
    text = entry.strip()
    if not text:
        return set(), []

    # First parse a complete JSON object/array so tokens in strings and arrays
    # remain values, never field names.
    if text[:1] in "{[":
        try:
            parsed = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            parsed = None
        if isinstance(parsed, (dict, list)):
            return _json_pairs(parsed)

    names: set[str] = set()
    pairs: list[tuple[str, str]] = []
    matches = list(_PAIR.finditer(text))
    if matches:
        for index, match in enumerate(matches):
            key = match.group(1)
            value_start = match.end()
            value_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            raw_value = text[value_start:value_end].strip().strip(",& ")
            key_parts = _segments(key)
            if key_parts:
                names.add(_norm(key))
                names.update(_norm(part) for part in key_parts)
                pairs.append((_norm(key_parts[-1]), raw_value.strip().strip('"\'')))
                # Some callers serialize a body inside a \`body=...\` field.
                nested = raw_value.strip().rstrip(",")
                if nested[:1] in "{[":
                    try:
                        child = json.loads(nested)
                    except json.JSONDecodeError:
                        child = None
                    if isinstance(child, (dict, list)):
                        child_names, child_pairs = _json_pairs(child, tuple(key_parts))
                        names.update(child_names)
                        pairs.extend(child_pairs)
        return names, pairs

    # A standalone field name is accepted only as a whole entry. Do not split
    # arbitrary prose/list values into candidate field names.
    bare = text.strip().strip('"\'')
    if bare:
        names.add(_norm(bare))
        # The recorder may represent a JSON/XML/CSV key as a bare dotted,
        # indexed or slash-delimited path (for example items.quantity).
        names.update(_norm(part) for part in _segments(bare))
    return names, pairs


def gives(entry: str, required_field: str) -> bool:
    """Return whether entry carries the required field, optionally with its fixed value.

    Keys are matched only against actual keys or a complete bare-field entry.
    Values never satisfy a field-name requirement.
    """
    field_name, separator, required_value = required_field.partition("=")
    names, pairs = _extract_names_and_values(entry)
    wanted_name = _norm(field_name)
    if not separator or not required_value:
        return wanted_name in names

    wanted_value = _norm(required_value)
    date_only = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", required_value))
    for got_name, got_value in pairs:
        if got_name != wanted_name:
            continue
        cleaned = got_value.strip().strip('"\'')
        if not cleaned or "{" in cleaned or "|" in cleaned:
            continue
        normalized = _norm(cleaned)
        if normalized == wanted_value or (date_only and normalized.startswith(wanted_value)):
            return True
    return False


def gives_all(entries: list[str], required_fields: list[str]) -> bool:
    return all(any(gives(entry, field) for entry in entries) for field in required_fields)
