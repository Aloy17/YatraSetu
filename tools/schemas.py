"""
Strict JSON Schema (Draft 2020-12) definitions for YatraSetu tools.

These schemas define the exact argument types, formats, patterns, and
constraints required before any simulated tool call can be accepted.
"""

JSON_SCHEMA_DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"

# Allowed railway travel classes across search and booking tools.
ALLOWED_CLASSES = ["SL", "3A", "2A", "1A", "CC"]

# Reusable regular expression patterns.
PNR_PATTERN = "^[0-9]{10}$"
STATION_CODE_PATTERN = "^[A-Z]{2,5}$"
TRAIN_NUMBER_PATTERN = "^[0-9]{5}$"
DATE_PATTERN = "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"


# Schema A: get_pnr_status
# Rejects non-string PNRs (such as integers that drop leading zeros in T2)
# and any PNR not matching exactly 10 digits.
GET_PNR_STATUS_SCHEMA = {
    "$schema": JSON_SCHEMA_DRAFT_2020_12,
    "title": "get_pnr_status",
    "type": "object",
    "properties": {
        "pnr": {
            "type": "string",
            "pattern": PNR_PATTERN,
        }
    },
    "required": ["pnr"],
    "additionalProperties": False,
}


# Schema B: search_trains
# Enforces 2-5 uppercase station codes (rejecting full city names like T7),
# YYYY-MM-DD dates (rejecting DD/MM/YYYY like T3), and valid class codes
# (rejecting "Sleeper" like T4).
SEARCH_TRAINS_SCHEMA = {
    "$schema": JSON_SCHEMA_DRAFT_2020_12,
    "title": "search_trains",
    "type": "object",
    "properties": {
        "from_code": {
            "type": "string",
            "pattern": STATION_CODE_PATTERN,
        },
        "to_code": {
            "type": "string",
            "pattern": STATION_CODE_PATTERN,
        },
        "date": {
            "type": "string",
            "format": "date",
            "pattern": DATE_PATTERN,
        },
        "class": {
            "type": "string",
            "enum": ALLOWED_CLASSES,
        },
    },
    "required": ["from_code", "to_code", "date", "class"],
    "additionalProperties": False,
}


# Schema C: book_ticket
# Enforces a 5-digit string train_no, YYYY-MM-DD date, allowed class, and
# 1 to 6 passenger objects (rejecting 7 passengers in T5).
BOOK_TICKET_SCHEMA = {
    "$schema": JSON_SCHEMA_DRAFT_2020_12,
    "title": "book_ticket",
    "type": "object",
    "properties": {
        "train_no": {
            "type": "string",
            "pattern": TRAIN_NUMBER_PATTERN,
        },
        "date": {
            "type": "string",
            "format": "date",
            "pattern": DATE_PATTERN,
        },
        "class": {
            "type": "string",
            "enum": ALLOWED_CLASSES,
        },
        "passengers": {
            "type": "array",
            "minItems": 1,
            "maxItems": 6,
            "items": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "minLength": 1,
                    }
                },
                "required": ["name"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["train_no", "date", "class", "passengers"],
    "additionalProperties": False,
}


# Schema D: cancel_ticket
# Same strict PNR validation as get_pnr_status.
CANCEL_TICKET_SCHEMA = {
    "$schema": JSON_SCHEMA_DRAFT_2020_12,
    "title": "cancel_ticket",
    "type": "object",
    "properties": {
        "pnr": {
            "type": "string",
            "pattern": PNR_PATTERN,
        }
    },
    "required": ["pnr"],
    "additionalProperties": False,
}


# Lookup table mapping tool names to their JSON Schema definitions.
TOOL_SCHEMAS = {
    "get_pnr_status": GET_PNR_STATUS_SCHEMA,
    "search_trains": SEARCH_TRAINS_SCHEMA,
    "book_ticket": BOOK_TICKET_SCHEMA,
    "cancel_ticket": CANCEL_TICKET_SCHEMA,
}
