# tests/test_document_processing.py

import json
import unittest

from tools.document_processing import validate_extraction_json


class DocumentProcessingTests(unittest.TestCase):

    def test_valid_extraction(self):
        payload = {
            "document": "invoice.pdf",
            "fields": {
                "invoice_number": {
                    "value": "INV-1001",
                    "page": 1,
                },
                "total": {
                    "value": "12600 BDT",
                    "page": 2,
                },
            },
            "missing_fields": [],
        }

        result = validate_extraction_json(
            json.dumps(payload),
            "invoice_number,total",
        )

        self.assertIn("Validation successful", result)
        self.assertIn("INV-1001", result)

    def test_invalid_json(self):
        result = validate_extraction_json(
            '{"fields": invalid}',
            "invoice_number",
        )

        self.assertIn("invalid JSON", result)

    def test_missing_fields_object(self):
        result = validate_extraction_json(
            '{"document": "invoice.pdf"}',
            "invoice_number",
        )

        self.assertIn("'fields' must be a JSON object", result)

    def test_required_field_missing(self):
        payload = {
            "document": "invoice.pdf",
            "fields": {},
            "missing_fields": ["invoice_number"],
        }

        result = validate_extraction_json(
            json.dumps(payload),
            "invoice_number",
        )

        self.assertIn("required fields are missing", result)

    def test_field_without_page(self):
        payload = {
            "document": "invoice.pdf",
            "fields": {
                "invoice_number": {
                    "value": "INV-1001",
                }
            },
            "missing_fields": [],
        }

        result = validate_extraction_json(
            json.dumps(payload),
            "invoice_number",
        )

        self.assertIn("must contain both 'value' and 'page'", result)

    def test_invalid_page_number(self):
        payload = {
            "document": "invoice.pdf",
            "fields": {
                "invoice_number": {
                    "value": "INV-1001",
                    "page": 0,
                }
            },
            "missing_fields": [],
        }

        result = validate_extraction_json(
            json.dumps(payload),
            "invoice_number",
        )

        self.assertIn("positive integer or null", result)


if __name__ == "__main__":
    unittest.main()