import unittest
from updater.model import validate_extractor_result


class TestExtractorResultValidation(unittest.TestCase):
    """
    Unit tests for the `validate_extractor_result` function.
    These tests verify that invalid extractor results are correctly identified.
    """

    def test_empty_cid(self):
        """
        Test that an extractor result with an empty 'cid' is considered invalid.
        """
        extractor_result = {
            "cid": "",
            "tax_no": "DE123456789",
            "pages": [
                {
                    "url": "https://example.com",
                    "date": "2025-06-14T14:32:10",
                    "content": "Text",
                }
            ],
        }
        is_valid, errors = validate_extractor_result(extractor_result)
        self.assertFalse(is_valid)
        self.assertIn("cid", errors[0].lower())

    def test_invalid_tax_no(self):
        """
        Test that an extractor result with an invalid tax number is considered invalid.
        """
        extractor_result = {
            "cid": "valid-id",
            "tax_no": "DE 12 89",  # Invalid format
            "pages": [
                {
                    "url": "https://example.com",
                    "date": "2025-06-15T14:32:10",
                    "content": "Text",
                }
            ],
        }
        is_valid, errors = validate_extractor_result(extractor_result)
        self.assertFalse(is_valid)
        self.assertTrue(any("tax_no" in err for err in errors))

    def test_empty_page_content(self):
        """
        Test that an extractor result with an empty page 'content' is considered invalid.
        """
        extractor_result = {
            "cid": "valid-id",
            "tax_no": "DE123456789",
            "pages": [
                {
                    "url": "https://example.com",
                    "date": "2025-06-16T14:32:10",
                    "content": "   ",
                }
            ],
        }
        is_valid, errors = validate_extractor_result(extractor_result)
        self.assertFalse(is_valid)
        self.assertTrue(any("content" in err for err in errors))


if __name__ == "__main__":
    unittest.main()
