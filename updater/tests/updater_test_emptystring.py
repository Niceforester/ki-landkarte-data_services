import unittest
from datetime import datetime
from unittest.mock import Mock

from shared.models.extractor_result import ExtractorResult
from shared.models.page import Page

from updater.updater.model import create_updater_result


class TestUpdaterResultEmptyFields(unittest.TestCase):
    def test_updater_result_empty_fields(self) -> None:
        """
        Test case for an UpdaterResult created from an ExtractorResult with only empty values.

        Ensures that all fields in UpdaterResult (including contact fields) are empty strings or empty arrays
        when the input contains no data. This verifies that no placeholder or fallback data is present in the result.

        Args:
            None

        Returns:
            None: Asserts that all UpdaterResult fields are empty.
        """
        mock_llm = Mock()
        extractor_result = ExtractorResult(
            cid="",
            tax_no="",
            pages=[
                Page(
                    url="",
                    date=datetime.now(),  # cannot be None if datetime is not optional
                    content="",
                )
            ],
        )
        updater_result = create_updater_result(extractor_result, mock_llm)
        self.assertEqual(updater_result.logo, "")
        self.assertEqual(updater_result.tags, [])
        self.assertEqual(updater_result.description_long, "")
        self.assertEqual(updater_result.description_short, "")
        self.assertEqual(updater_result.use_cases, [])
        self.assertEqual(updater_result.references, [])
        self.assertEqual(updater_result.key_facts, [])
        self.assertEqual(updater_result.urls.main, "")
        self.assertEqual(updater_result.urls.career, "")
        self.assertEqual(updater_result.urls.news, "")
        self.assertEqual(updater_result.name, "")
        self.assertEqual(updater_result.contact.contact_partner, "")
        self.assertEqual(updater_result.contact.street, "")
        self.assertEqual(updater_result.contact.no, "")
        self.assertEqual(updater_result.contact.zip, "")
        self.assertEqual(updater_result.contact.city, "")
        self.assertEqual(updater_result.contact.phone, "")
        self.assertEqual(updater_result.contact.email, "")


if __name__ == "__main__":
    unittest.main()
