"""Executable mirror of the proposed upstream \`_gives\` patch for issue #88.

Kept separate from the standalone prototype so tests exercise the exact patch
logic and helpers, rather than only a similar implementation.
"""
from __future__ import annotations

import json
import re


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


_FIELD_PAIR = re.compile(r'''^\s*["']?([\w$@.\[\]/-]+)["']?\s*([=:])\s*(.*?)\s*$''')


def _split_field_entries(text: str) -> list[str]:
    """Split a compact field string on top-level commas/ampersands only."""
    out, start, depth, quote, escaped = [], 0, 0, None, False
    for i, ch in enumerate(text):
        if quote:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch in "{[(":
            depth += 1
        elif ch in "}])":
            depth = max(0, depth - 1)
        elif depth == 0 and ch in ",&":
            part = text[start:i].strip()
            if part:
                out.append(part)
            start = i + 1
    tail = text[start:].strip()
    if tail:
        out.append(tail)
    return out


def _field_key_names_and_values(entry: str) -> tuple[set[str], list[tuple[str, str]]]:
    """Read actual structured keys, never arbitrary tokens from their values."""
    text = entry.strip()
    if not text:
        return set(), []

    def walk(value: object, prefix: tuple[str, ...] = ()) -> tuple[set[str], list[tuple[str, str]]]:
        names: set[str] = set()
        pairs: list[tuple[str, str]] = []
        if isinstance(value, dict):
            for raw_key, child in value.items():
                parts = [p for p in re.split(r'[.\[\]/]+', str(raw_key)) if p]
                if not parts:
                    continue
                full = prefix + tuple(parts)
                names.add(_norm(''.join(full)))
                names.update(_norm(p) for p in full)
                if isinstance(child, (dict, list)):
                    child_names, child_pairs = walk(child, full)
                    names.update(child_names)
                    pairs.extend(child_pairs)
                else:
                    pairs.append((_norm(parts[-1]), str(child)))
        elif isinstance(value, list):
            for child in value:
                child_names, child_pairs = walk(child, prefix)
                names.update(child_names)
                pairs.extend(child_pairs)
        return names, pairs

    # A complete JSON object/array is parsed structurally. Text in values and
    # array elements is never promoted to a field name.
    if text.startswith(('{', '[')):
        try:
            parsed = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            parsed = None
        if isinstance(parsed, (dict, list)):
            return walk(parsed)

    names: set[str] = set()
    pairs: list[tuple[str, str]] = []
    segments = _split_field_entries(text)
    parsed_any = False
    for segment in segments:
        match = _FIELD_PAIR.match(segment)
        if not match:
            continue
        parsed_any = True
        key, _separator, raw_value = match.groups()
        key_parts = [p for p in re.split(r'[.\[\]/]+', key) if p]
        if key_parts:
            names.add(_norm(key))
            names.update(_norm(p) for p in key_parts)
            pairs.append((_norm(key_parts[-1]), raw_value.strip().strip('"\'')))
        nested = raw_value.strip()
        if nested.startswith(('{', '[')):
            try:
                nested_json = json.loads(nested)
            except (json.JSONDecodeError, TypeError):
                nested_json = None
            if isinstance(nested_json, (dict, list)):
                child_names, child_pairs = walk(nested_json, tuple(key_parts))
                names.update(child_names)
                pairs.extend(child_pairs)

    if parsed_any:
        return names, pairs

    # The answer schema allows a bare field name as one item. Accept the whole
    # item, but not arbitrary words inside a prose/list value.
    bare = text.strip('"\'')
    if bare:
        names.add(_norm(bare))
        # The recorder may return a bare dotted, indexed or slash-delimited key path.
        names.update(_norm(part) for part in re.split(r'[.\[\]/]+', bare) if part)
    return names, pairs


def _gives(entry: str, field: str) -> bool:
    """Match a field against an actual key or a complete bare-field entry."""
    name, _, value = field.partition('=')
    names, pairs = _field_key_names_and_values(entry)
    if not value:
        return _norm(name) in names
    want = _norm(value)
    date = re.fullmatch(r'\d{4}-\d{2}-\d{2}', value)
    for got_name, got in pairs:
        if got_name != _norm(name) or '{' in got or '|' in got:
            continue
        if _norm(got) == want or (date and _norm(got).startswith(want)):
            return True
    return False

# Test-facing wrappers around the exact upstream helper names.
def gives(entry: str, field: str) -> bool:
    return _gives(entry, field)


def gives_all(entries: list[str], required_fields: list[str]) -> bool:
    return all(any(_gives(entry, field) for entry in entries) for field in required_fields)
