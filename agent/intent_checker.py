"""
Keyword-based user intent checker for YatraSetu Travel Desk.

Verifies whether the tool selected by the LLM matches the user's actual
request using simple, readable Python string matching.
"""


def _detect_expected_intent(user_request):
    """
    Infer the user's primary intent from simple keyword rules.

    Returns one of: 'get_pnr_status', 'search_trains', 'book_ticket',
    'cancel_ticket', or None if unclear.
    """
    text = user_request.lower().strip()

    # 1. Status inquiries must be checked before cancellation/booking so
    #    phrases like "Is my PNR ... confirmed?" are never treated as cancel/book.
    status_keywords = [
        "status",
        "pnr status",
        "check pnr",
        "ticket status",
        "booking status",
        "confirmed?",
        "is my pnr",
        "is my ticket",
    ]
    if any(keyword in text for keyword in status_keywords):
        return "get_pnr_status"

    # 2. Explicit cancellation keywords.
    cancel_keywords = [
        "cancel ticket",
        "cancel booking",
        "ticket cancellation",
        "cancel my",
        "cancel ",
    ]
    if any(keyword in text for keyword in cancel_keywords) or text == "cancel":
        return "cancel_ticket"

    # 3. Explicit booking keywords.
    book_keywords = [
        "book ticket",
        "reserve seats",
        "book seats",
        "make a booking",
        "book for",
        "book ",
    ]
    if any(keyword in text for keyword in book_keywords):
        return "book_ticket"

    # 4. Train search keywords (including "<City A> to <City B>" route queries).
    search_keywords = [
        "search trains",
        "find trains",
        "train availability",
        "trains between",
        "trains from",
        "trains on",
        "trains",
    ]
    if any(keyword in text for keyword in search_keywords) or " to " in text:
        return "search_trains"

    return None


def check_user_intent(user_request, tool_name):
    """
    Check whether the selected tool matches the user's request.

    Returns a tuple: (is_match, reason).
    """
    if not isinstance(user_request, str) or not user_request.strip():
        return False, "User request is empty; cannot verify intent."

    expected_tool = _detect_expected_intent(user_request)

    if expected_tool is None:
        return False, f"Could not determine user intent for tool '{tool_name}'."

    if expected_tool == tool_name:
        return True, f"User intent matches '{tool_name}'."

    # Provide a clear, specific explanation for common mismatches (such as T6).
    intent_labels = {
        "get_pnr_status": "ticket status",
        "search_trains": "train search",
        "book_ticket": "ticket booking",
        "cancel_ticket": "cancellation",
    }
    expected_label = intent_labels.get(expected_tool, expected_tool)
    selected_label = intent_labels.get(tool_name, tool_name)

    return False, f"The user requested {expected_label}, not {selected_label}."
