"""JSON extraction and parsing helpers."""

from __future__ import annotations

import json
from typing import Any, Dict

from .schemas import CustomerReading


def extract_json_object(text: str) -> Dict[str, Any]:
    raw = text.strip()
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = None

    if isinstance(parsed, dict):
        return parsed
    if parsed is not None:
        raise ValueError("Top-level JSON is not an object")

    start = raw.find("{")
    if start == -1:
        raise ValueError("No JSON object found in text")

    depth = 0
    in_string = False
    escape = False

    for idx in range(start, len(raw)):
        ch = raw[idx]

        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue

        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                candidate = raw[start:idx + 1]
                try:
                    obj = json.loads(candidate)
                except json.JSONDecodeError as err:
                    raise ValueError(f"Found brace-balanced block but invalid JSON: {err}") from err
                if not isinstance(obj, dict):
                    raise ValueError("Extracted JSON is not an object")
                return obj

    raise ValueError("Could not find a balanced top-level JSON object")


def parse_customer_reading(text: str) -> CustomerReading:
    try:
        obj = extract_json_object(text)
    except ValueError as err:
        raise ValueError(f"JSON extraction failed: {err}") from err

    try:
        if hasattr(CustomerReading, "model_validate"):
            return CustomerReading.model_validate(obj)
        return CustomerReading.parse_obj(obj)
    except Exception as err:
        raise ValueError(f"CustomerReading validation failed: {err}") from err
