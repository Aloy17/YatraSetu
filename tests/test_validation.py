"""
Unit tests for the YatraSetu JSON parsing and schema validation engine.
"""

import unittest

from validator.validation import parse_arguments, validate_arguments, validate_tool_call


class TestValidationEngine(unittest.TestCase):
    """Tests covering JSON parsing and schema validation rules."""

    def test_valid_10_digit_pnr_string(self):
        """A 10-digit string PNR should pass get_pnr_status validation."""
        is_valid, errors = validate_arguments("get_pnr_status", {"pnr": "4512378960"})
        self.assertTrue(is_valid)
        self.assertEqual(errors, [])

    def test_integer_pnr_rejected(self):
        """An integer PNR (like T2) must be rejected."""
        is_valid, errors = validate_arguments("get_pnr_status", {"pnr": 451237896})
        self.assertFalse(is_valid)
        self.assertTrue(any("pnr must be a string" in err for err in errors))

    def test_valid_search_trains_arguments(self):
        """Valid station codes, YYYY-MM-DD date, and class should pass."""
        args = {
            "from_code": "PUNE",
            "to_code": "NDLS",
            "date": "2026-12-15",
            "class": "3A",
        }
        is_valid, errors = validate_arguments("search_trains", args)
        self.assertTrue(is_valid)
        self.assertEqual(errors, [])

    def test_invalid_date_format_rejected(self):
        """DD/MM/YYYY date format must be rejected."""
        args = {
            "from_code": "PUNE",
            "to_code": "NDLS",
            "date": "15/12/2026",
            "class": "3A",
        }
        is_valid, errors = validate_arguments("search_trains", args)
        self.assertFalse(is_valid)
        self.assertTrue(any("date" in err for err in errors))

    def test_invalid_travel_class_rejected(self):
        """Invalid travel class like 'Sleeper' must be rejected."""
        args = {
            "from_code": "CSMT",
            "to_code": "MAO",
            "date": "2026-12-20",
            "class": "Sleeper",
        }
        is_valid, errors = validate_arguments("search_trains", args)
        self.assertFalse(is_valid)
        self.assertTrue(any("class must be one of" in err for err in errors))

    def test_seven_passengers_rejected(self):
        """Booking for 7 passengers exceeds the maximum limit of 6."""
        args = {
            "train_no": "12051",
            "date": "2026-12-20",
            "class": "CC",
            "passengers": [{"name": f"Passenger {i}"} for i in range(1, 8)],
        }
        is_valid, errors = validate_arguments("book_ticket", args)
        self.assertFalse(is_valid)
        self.assertTrue(any("maximum allowed count of 6" in err for err in errors))

    def test_missing_required_fields_rejected(self):
        """Missing required fields in search_trains must be rejected."""
        args = {
            "from_code": "CSMT",
            "to_code": "MAO",
        }
        is_valid, errors = validate_arguments("search_trains", args)
        self.assertFalse(is_valid)
        self.assertTrue(any("required property" in err for err in errors))

    def test_additional_unexpected_properties_rejected(self):
        """Extra properties not in the schema must be rejected."""
        args = {
            "pnr": "4512378960",
            "extra_field": "unexpected",
        }
        is_valid, errors = validate_arguments("get_pnr_status", args)
        self.assertFalse(is_valid)
        self.assertTrue(any("Additional properties" in err for err in errors))

    def test_malformed_json_rejected(self):
        """Malformed JSON strings must fail during parsing."""
        raw = 'search_trains({"from code": "CSMT" "to code": "MAO"})'
        parsed, error = parse_arguments(raw)
        self.assertIsNone(parsed)
        self.assertIsNotNone(error)
        self.assertIn("Invalid JSON syntax", error)

        result = validate_tool_call(
            {"id": "T4", "tool": "search_trains", "arguments": raw}
        )
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("Invalid JSON syntax", result["errors"][0])


if __name__ == "__main__":
    unittest.main()
