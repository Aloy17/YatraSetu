"""
Tool definitions for the YatraSetu Travel Desk application.

Each tool is described using a plain Python dictionary containing its name,
description, required arguments, side-effect information, and confirmation policy.
All tool executions in this project are simulated.
"""

# Metadata for all four simulated railway travel tools.
TOOL_DEFINITIONS = {
    "get_pnr_status": {
        "name": "get_pnr_status",
        "description": "Check the current booking status of a 10-digit Indian Railways PNR.",
        "required_arguments": ["pnr"],
        "arguments": {
            "pnr": "10-digit PNR number as a string.",
        },
        "side_effects": "None.",
        "requires_confirmation": False,
    },
    "search_trains": {
        "name": "search_trains",
        "description": "Search available trains between two station codes for a date and class.",
        "required_arguments": ["from_code", "to_code", "date", "class"],
        "arguments": {
            "from_code": "Origin station code (2 to 5 uppercase letters).",
            "to_code": "Destination station code (2 to 5 uppercase letters).",
            "date": "Journey date in YYYY-MM-DD format.",
            "class": "Travel class: one of SL, 3A, 2A, 1A, CC.",
        },
        "side_effects": "None.",
        "requires_confirmation": False,
    },
    "book_ticket": {
        "name": "book_ticket",
        "description": "Book train tickets for 1 to 6 passengers on a specified train, date, and class.",
        "required_arguments": ["train_no", "date", "class", "passengers"],
        "arguments": {
            "train_no": "5-digit train number as a string.",
            "date": "Journey date in YYYY-MM-DD format.",
            "class": "Travel class: one of SL, 3A, 2A, 1A, CC.",
            "passengers": "List of passenger objects (maximum 6 passengers).",
        },
        "side_effects": "Charges the user's wallet.",
        "requires_confirmation": True,
    },
    "cancel_ticket": {
        "name": "cancel_ticket",
        "description": "Cancel an existing train ticket using its 10-digit PNR number.",
        "required_arguments": ["pnr"],
        "arguments": {
            "pnr": "10-digit PNR number as a string.",
        },
        "side_effects": (
            "Issues a refund after deducting the cancellation charge. "
            "Cancellation is irreversible."
        ),
        "requires_confirmation": True,
    },
}
