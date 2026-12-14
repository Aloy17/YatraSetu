"""
JSON parsing and schema validation engine for YatraSetu Travel Desk.

This module parses raw tool-call arguments, validates them against the
Draft 2020-12 JSON Schemas defined in tools/schemas.py, and reports
clear, beginner-friendly error messages without modifying original data.
"""

import json
import re
from jsonschema import Draft202012Validator, FormatChecker

from tools.schemas import TOOL_SCHEMAS

# Matches placeholder passenger lists preserved in the case study (e.g. "[7 names]").
PASSENGER_PLACEHOLDER_PATTERN = re.compile(r"\[\s*(\d+)\s+names\s*\]")


def parse_arguments(raw_arguments):
    """
    Parse a JSON string into a Python dictionary.

    Returns a tuple: (parsed_dict, error_message).
    If parsing fails or the JSON value is not an object, returns (None, error_message).
    """
    if not isinstance(raw_arguments, str):
        return None, "Arguments must be a JSON string."

    try:
        parsed = json.loads(raw_arguments)
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON syntax: {exc.msg} (at position {exc.pos})."

    if not isinstance(parsed, dict):
        return None, "Parsed JSON arguments must be a JSON object (key-value pairs)."

    return parsed, None


def _format_validation_error(error):
    """Convert a jsonschema ValidationError into a readable message."""
    field_path = ".".join(str(part) for part in error.path)

    if error.validator == "type" and field_path:
        return f"{field_path} must be a {error.validator_value}."
    if error.validator == "enum" and field_path:
        return f"{field_path} must be one of {error.validator_value}."
    if error.validator == "pattern" and field_path:
        return f"{field_path} does not match the required pattern ({error.validator_value})."
    if error.validator == "format" and field_path:
        return f"{field_path} must be a valid {error.validator_value} (YYYY-MM-DD)."
    if error.validator == "maxItems" and field_path:
        return f"{field_path} exceeds the maximum allowed count of {error.validator_value}."
    if error.validator == "minItems" and field_path:
        return f"{field_path} must contain at least {error.validator_value} item(s)."
    if field_path:
        return f"{field_path}: {error.message}"
    return error.message


def validate_arguments(tool_name, arguments):
    """
    Validate a parsed argument dictionary against the tool's JSON Schema.

    Returns a tuple: (is_valid, error_messages).
    """
    schema = TOOL_SCHEMAS.get(tool_name)
    if schema is None:
        return False, [f"Unknown tool '{tool_name}'. No schema available."]

    if not isinstance(arguments, dict):
        return False, ["Arguments must be a dictionary."]

    # Use Draft 2020-12 with FormatChecker so 'date' format is checked.
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    raw_errors = sorted(validator.iter_errors(arguments), key=lambda err: list(err.path))

    error_messages = [_format_validation_error(err) for err in raw_errors]
    is_valid = len(error_messages) == 0
    return is_valid, error_messages


def _missing_required_fields(tool_name, inspected_fields):
    """Return any required schema fields missing from inspected_fields."""
    if not isinstance(inspected_fields, dict):
        return []
    required = TOOL_SCHEMAS.get(tool_name, {}).get("required", [])
    return [field for field in required if field not in inspected_fields]


def _handle_passenger_placeholder(call_id, tool_name, raw_arguments, match):
    """
    Handle case-study tool calls that contain placeholder passenger lists
    such as '[7 names]' or '[2 names]' without fabricating passenger names.
    """
    passenger_count = int(match.group(1))
    errors = []

    # Check if the non-placeholder fields can be inspected by replacing the
    # placeholder with an empty list purely for key inspection (never returned).
    inspected_fields = None
    try:
        inspected_fields = json.loads(PASSENGER_PLACEHOLDER_PATTERN.sub("[]", raw_arguments))
    except json.JSONDecodeError:
        inspected_fields = None

    missing = _missing_required_fields(tool_name, inspected_fields)

    if passenger_count > 6:
        errors.append(
            f"passengers contains placeholder '[{passenger_count} names]', "
            "which exceeds the maximum limit of 6 passengers and is not valid passenger JSON."
        )
        if missing:
            errors.append(f"Missing required field(s): {', '.join(missing)}.")
        return {
            "id": call_id,
            "tool": tool_name,
            "status": "INVALID",
            "errors": errors,
            "parsed_arguments": None,
        }

    # For valid-sized placeholders like T8 ('[2 names]'), structural validation
    # cannot be fully completed without real passenger objects.
    errors.append(
        f"Limitation: Structural validation cannot be fully completed because "
        f"'passengers' uses placeholder data ('[{passenger_count} names]') "
        "instead of valid passenger objects."
    )
    if missing:
        errors.append(f"Missing required field(s): {', '.join(missing)}.")

    return {
        "id": call_id,
        "tool": tool_name,
        "status": "INCOMPLETE",
        "errors": errors,
        "parsed_arguments": None,
    }


def validate_tool_call(tool_call):
    """
    Validate a single tool-call entry loaded from data/tool_calls.json.

    Returns a dictionary containing:
    - id: Tool call ID
    - tool: Tool name
    - status: 'VALID', 'INVALID', or 'INCOMPLETE'
    - errors: List of error or limitation messages
    - parsed_arguments: Parsed dictionary if available, otherwise None
    """
    call_id = tool_call.get("id", "UNKNOWN")
    tool_name = tool_call.get("tool", "")
    raw_arguments = tool_call.get("arguments")

    # If arguments are stored as a string, parse them first.
    if isinstance(raw_arguments, str):
        placeholder_match = PASSENGER_PLACEHOLDER_PATTERN.search(raw_arguments)
        if placeholder_match:
            return _handle_passenger_placeholder(
                call_id, tool_name, raw_arguments, placeholder_match
            )

        parsed_arguments, parse_error = parse_arguments(raw_arguments)
        if parse_error:
            return {
                "id": call_id,
                "tool": tool_name,
                "status": "INVALID",
                "errors": [parse_error],
                "parsed_arguments": None,
            }
    elif isinstance(raw_arguments, dict):
        parsed_arguments = raw_arguments
    else:
        return {
            "id": call_id,
            "tool": tool_name,
            "status": "INVALID",
            "errors": ["Arguments must be a JSON object or JSON string."],
            "parsed_arguments": None,
        }

    is_valid, validation_errors = validate_arguments(tool_name, parsed_arguments)
    status = "VALID" if is_valid else "INVALID"

    return {
        "id": call_id,
        "tool": tool_name,
        "status": status,
        "errors": validation_errors,
        "parsed_arguments": parsed_arguments,
    }
