"""
Human-in-the-loop confirmation policy and safe execution decision logic.

Prevents sensitive operations (book_ticket, cancel_ticket) from proceeding
without valid arguments, matching user intent, and explicit user approval.
All executions in this project are simulated.
"""

from datetime import datetime

from tools.tool_definitions import TOOL_DEFINITIONS

# Human-readable class names for booking confirmation prompts.
CLASS_DISPLAY_NAMES = {
    "SL": "Sleeper (SL)",
    "3A": "AC 3 Tier (3A)",
    "2A": "AC 2 Tier (2A)",
    "1A": "AC First Class (1A)",
    "CC": "AC Chair Car (CC)",
}


def requires_confirmation(tool_name):
    """
    Return True if the given tool requires explicit user confirmation
    before execution, based on TOOL_DEFINITIONS.

    Unknown tools fail closed (return True) so they are never treated as read-only.
    """
    tool_info = TOOL_DEFINITIONS.get(tool_name)
    if tool_info is None:
        return True
    return bool(tool_info.get("requires_confirmation", True))


def _format_display_date(date_str):
    """Convert 'YYYY-MM-DD' to '20 December 2026' when valid."""
    try:
        parsed_date = datetime.strptime(date_str, "%Y-%m-%d")
        return f"{parsed_date.day} {parsed_date.strftime('%B %Y')}"
    except (TypeError, ValueError):
        return date_str


def get_confirmation_message(tool_name, arguments):
    """
    Generate a clear confirmation message for sensitive tools.

    Returns None if the tool does not require confirmation or if required
    arguments are missing or incomplete.
    """
    if not requires_confirmation(tool_name):
        return None

    if not isinstance(arguments, dict):
        return None

    if tool_name == "book_ticket":
        train_no = arguments.get("train_no")
        date_str = arguments.get("date")
        travel_class = arguments.get("class")
        passengers = arguments.get("passengers")

        if not (train_no and date_str and travel_class and isinstance(passengers, list) and passengers):
            return None

        seat_count = len(passengers)
        seat_word = "seat" if seat_count == 1 else "seats"
        formatted_date = _format_display_date(date_str)
        class_label = CLASS_DISPLAY_NAMES.get(travel_class, travel_class)

        return (
            f"You are about to book {seat_count} {seat_word} on train {train_no} "
            f"for {formatted_date} in {class_label}. "
            "This booking will charge your wallet. "
            "Do you confirm that you want to proceed?"
        )

    if tool_name == "cancel_ticket":
        pnr = arguments.get("pnr")
        if not pnr:
            return None

        return (
            f"You are about to cancel the ticket associated with PNR {pnr}. "
            "The refund will be issued after deducting the cancellation charge. "
            "This action is irreversible. Do you confirm?"
        )

    return None


def decide_execution(validation_result, intent_match, user_confirmed=False):
    """
    Determine whether a tool call is eligible for simulated execution.

    Follows strict safety order:
    1. Reject unknown tools explicitly (never treat unknown tools as read-only).
    2. Arguments must be VALID (not INVALID or INCOMPLETE).
    3. User intent must match the selected tool.
    4. If confirmation is required, explicit approval (user_confirmed=True) is needed.
    """
    validation_status = validation_result.get("status")
    tool_name = validation_result.get("tool", "")

    if tool_name not in TOOL_DEFINITIONS:
        return "REJECTED_UNKNOWN_TOOL"

    if validation_status == "INCOMPLETE":
        return "NOT READY – Arguments are incomplete."

    if validation_status != "VALID":
        return "REJECTED_INVALID_ARGUMENTS"

    if not intent_match:
        return "REJECTED_INTENT_MISMATCH"

    if requires_confirmation(tool_name):
        if user_confirmed is True:
            return "READY_TO_EXECUTE"
        return "AWAITING_CONFIRMATION"

    return "READY_TO_EXECUTE"
