"""
Command-line entry point for YatraSetu Travel Desk – Tool Call Validator.

Loads the sample tool calls from data/tool_calls.json, validates their JSON
arguments, checks whether the selected tool matches the user's intent,
applies the confirmation policy, and prints the execution decision.
"""

import json
from pathlib import Path

from agent.confirmation import (
    decide_execution,
    get_confirmation_message,
    requires_confirmation,
)
from agent.intent_checker import check_user_intent
from validator.validation import validate_tool_call


def load_tool_calls(file_path):
    """Load the list of sample tool calls from a JSON file."""
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def evaluate_tool_call(tool_call):
    """Run validation, intent checking, and confirmation policy on one call."""
    validation_result = validate_tool_call(tool_call)
    user_request = tool_call.get("user_prompt", "")
    tool_name = validation_result["tool"]

    intent_match, intent_reason = check_user_intent(user_request, tool_name)
    needs_confirmation = requires_confirmation(tool_name)
    execution_decision = decide_execution(
        validation_result, intent_match, user_confirmed=False
    )

    confirmation_prompt = None
    if execution_decision == "AWAITING_CONFIRMATION":
        confirmation_prompt = get_confirmation_message(
            tool_name, validation_result.get("parsed_arguments")
        )

    return {
        "validation": validation_result,
        "intent_match": intent_match,
        "intent_reason": intent_reason,
        "requires_confirmation": needs_confirmation,
        "confirmation_prompt": confirmation_prompt,
        "execution": execution_decision,
    }


def _get_confirmation_status(needs_confirmation, execution_decision):
    """Return a clear confirmation status matching the execution decision."""
    if not needs_confirmation:
        return "Not required"
    if execution_decision == "NOT READY – Arguments are incomplete.":
        return "Not requested – incomplete arguments"
    if execution_decision == "REJECTED_INVALID_ARGUMENTS":
        return "Not requested – invalid arguments"
    if execution_decision == "REJECTED_INTENT_MISMATCH":
        return "Not requested – intent mismatch"
    if execution_decision == "REJECTED_UNKNOWN_TOOL":
        return "Not requested – unknown tool"
    if execution_decision == "AWAITING_CONFIRMATION":
        return "Awaiting user confirmation"
    return "Confirmed by user"


def print_validation_report(evaluated_results):
    """Display the validation, intent, confirmation, and execution report."""
    print("YatraSetu Travel Desk – Tool Call Validator")
    print()

    for entry in evaluated_results:
        validation = entry["validation"]
        intent_label = "MATCH" if entry["intent_match"] else "MISMATCH"
        confirmation_policy = (
            "Required" if entry["requires_confirmation"] else "Not required"
        )
        confirmation_status = _get_confirmation_status(
            entry["requires_confirmation"], entry["execution"]
        )

        print(f"{validation['id']} – {validation['tool']}")
        print(f"Validation: {validation['status']}")
        if validation["errors"]:
            for error in validation["errors"]:
                print(f"Error: {error}")

        print(f"Intent: {intent_label}")
        print(f"Reason: {entry['intent_reason']}")
        print(f"Confirmation policy: {confirmation_policy}")
        print(f"Confirmation status: {confirmation_status}")
        if entry["confirmation_prompt"]:
            print(f"Confirmation Prompt: {entry['confirmation_prompt']}")
        print(f"Execution: {entry['execution']}")
        print()


def main():
    """Load all sample tool calls, evaluate them, and display the report."""
    base_dir = Path(__file__).resolve().parent
    data_file = base_dir / "data" / "tool_calls.json"

    tool_calls = load_tool_calls(data_file)
    evaluated_results = [evaluate_tool_call(call) for call in tool_calls]
    print_validation_report(evaluated_results)


if __name__ == "__main__":
    main()
