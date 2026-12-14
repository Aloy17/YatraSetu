"""
Unit tests for intent checking, confirmation policy, and safe execution decisions.
"""

import unittest

from agent.confirmation import (
    decide_execution,
    get_confirmation_message,
    requires_confirmation,
)
from agent.intent_checker import check_user_intent


class TestIntentChecker(unittest.TestCase):
    """Tests for keyword-based intent matching."""

    def test_status_request_matches_get_pnr_status(self):
        """Status inquiry should match get_pnr_status."""
        matched, _ = check_user_intent("Status of PNR 4512378960?", "get_pnr_status")
        self.assertTrue(matched)

    def test_status_request_does_not_match_cancel_ticket(self):
        """Status inquiry (like T6) must not match cancel_ticket."""
        matched, reason = check_user_intent(
            "Is my PNR 4512378960 confirmed?", "cancel_ticket"
        )
        self.assertFalse(matched)
        self.assertIn("ticket status", reason)

    def test_train_search_request_matches_search_trains(self):
        """Train search queries should match search_trains."""
        matched, _ = check_user_intent(
            "Pune to Delhi trains on 15 Dec, 3AC", "search_trains"
        )
        self.assertTrue(matched)

    def test_booking_request_matches_book_ticket(self):
        """Booking requests should match book_ticket."""
        matched, _ = check_user_intent(
            "Book 2 seats on 12051 on 20 Dec in CC", "book_ticket"
        )
        self.assertTrue(matched)

    def test_cancellation_request_matches_cancel_ticket(self):
        """Cancellation requests should match cancel_ticket."""
        matched, _ = check_user_intent(
            "Please cancel my ticket for PNR 4512378960", "cancel_ticket"
        )
        self.assertTrue(matched)


class TestConfirmationAndExecution(unittest.TestCase):
    """Tests for confirmation policy, messages, and safe execution decisions."""

    def test_get_pnr_status_does_not_require_confirmation(self):
        """Read-only PNR status check should not require confirmation."""
        self.assertFalse(requires_confirmation("get_pnr_status"))

    def test_search_trains_does_not_require_confirmation(self):
        """Read-only train search should not require confirmation."""
        self.assertFalse(requires_confirmation("search_trains"))

    def test_book_ticket_requires_confirmation(self):
        """Ticket booking charges wallet and must require confirmation."""
        self.assertTrue(requires_confirmation("book_ticket"))

    def test_cancel_ticket_requires_confirmation(self):
        """Ticket cancellation is irreversible and must require confirmation."""
        self.assertTrue(requires_confirmation("cancel_ticket"))

    def test_booking_without_approval_awaits_confirmation(self):
        """Valid booking without user approval must stay AWAITING_CONFIRMATION."""
        validation = {"id": "T_BOOK", "tool": "book_ticket", "status": "VALID"}
        decision = decide_execution(validation, intent_match=True, user_confirmed=False)
        self.assertEqual(decision, "AWAITING_CONFIRMATION")

    def test_cancellation_without_approval_awaits_confirmation(self):
        """Valid cancellation without user approval must stay AWAITING_CONFIRMATION."""
        validation = {"id": "T_CANCEL", "tool": "cancel_ticket", "status": "VALID"}
        decision = decide_execution(validation, intent_match=True, user_confirmed=False)
        self.assertEqual(decision, "AWAITING_CONFIRMATION")

    def test_explicit_approval_allows_ready_to_execute(self):
        """Explicit approval on a valid, intent-matched booking returns READY_TO_EXECUTE."""
        validation = {"id": "T_BOOK", "tool": "book_ticket", "status": "VALID"}
        decision = decide_execution(validation, intent_match=True, user_confirmed=True)
        self.assertEqual(decision, "READY_TO_EXECUTE")

    def test_cancellation_with_explicit_confirmation(self):
        """Explicit approval on a valid, intent-matched cancellation returns READY_TO_EXECUTE."""
        validation = {"id": "T_CANCEL", "tool": "cancel_ticket", "status": "VALID"}
        decision = decide_execution(validation, intent_match=True, user_confirmed=True)
        self.assertEqual(decision, "READY_TO_EXECUTE")

    def test_incomplete_booking_arguments_never_ready(self):
        """Incomplete booking arguments (like T8) must never proceed or request confirmation."""
        validation = {"id": "T8", "tool": "book_ticket", "status": "INCOMPLETE"}
        decision = decide_execution(validation, intent_match=True, user_confirmed=True)
        self.assertEqual(decision, "NOT READY – Arguments are incomplete.")

    def test_unknown_tool_rejected_even_if_valid_and_confirmed(self):
        """Unknown tools must fail safely and never receive READY_TO_EXECUTE."""
        validation = {"id": "T_UNKNOWN", "tool": "delete_all_bookings", "status": "VALID"}
        self.assertTrue(requires_confirmation("delete_all_bookings"))
        decision = decide_execution(validation, intent_match=True, user_confirmed=True)
        self.assertEqual(decision, "REJECTED_UNKNOWN_TOOL")

    def test_invalid_arguments_never_ready_to_execute(self):
        """Invalid arguments must be rejected even if intent matches and confirmed."""
        validation = {"id": "T2", "tool": "get_pnr_status", "status": "INVALID"}
        decision = decide_execution(validation, intent_match=True, user_confirmed=True)
        self.assertEqual(decision, "REJECTED_INVALID_ARGUMENTS")

    def test_intent_mismatch_never_ready_to_execute(self):
        """Intent mismatch (like T6) must be rejected even if confirmed."""
        validation = {"id": "T6", "tool": "cancel_ticket", "status": "VALID"}
        decision = decide_execution(validation, intent_match=False, user_confirmed=True)
        self.assertEqual(decision, "REJECTED_INTENT_MISMATCH")

    def test_confirmation_messages_and_incomplete_guard(self):
        """Confirmation messages format cleanly and return None when incomplete."""
        booking_msg = get_confirmation_message(
            "book_ticket",
            {
                "train_no": "12051",
                "date": "2026-12-20",
                "class": "CC",
                "passengers": [{"name": "Asha"}, {"name": "Ravi"}],
            },
        )
        self.assertEqual(
            booking_msg,
            "You are about to book 2 seats on train 12051 for 20 December 2026 "
            "in AC Chair Car (CC). This booking will charge your wallet. "
            "Do you confirm that you want to proceed?",
        )

        cancel_msg = get_confirmation_message("cancel_ticket", {"pnr": "4512378960"})
        self.assertEqual(
            cancel_msg,
            "You are about to cancel the ticket associated with PNR 4512378960. "
            "The refund will be issued after deducting the cancellation charge. "
            "This action is irreversible. Do you confirm?",
        )

        self.assertIsNone(get_confirmation_message("book_ticket", {"date": "2026-12-20"}))


if __name__ == "__main__":
    unittest.main()
