import json
import unittest
from unittest.mock import MagicMock

from shared.address_recognition import address_recognition
from shared.models.contact import Contact


class TestAddressRecognition(unittest.TestCase):
    """Unit tests for the `address_recognition` function, ensuring robust handling of LLM responses."""

    def setUp(self) -> None:
        """Set up a sample page and a mock LLM interface for testing."""
        self.page_content = "Some content"
        self.mock_llm = MagicMock()

    def test_json_with_contact(self) -> None:
        """Test that a JSON returned from the LLM with a 'contact' is correctly extracted."""
        self.mock_llm.build_query.return_value = json.dumps(
            {
                "contact": {
                    "contact_partner": "Max Mustermann",
                    "street": "Musterstraße",
                    "no": "1",
                    "zip": "12345",
                    "city": "Musterstadt",
                    "phone": "0123456789",
                    "email": "info@muster.com",
                }
            }
        )

        contact = address_recognition(self.page_content, self.mock_llm)
        contact_expectation = Contact(
            contact_partner="Max Mustermann",
            street="Musterstraße",
            no="1",
            zip="12345",
            city="Musterstadt",
            phone="0123456789",
            email="info@muster.com",
        )
        self.assertEqual(contact, contact_expectation)

    def test_empty_contact(self) -> None:
        """Test that an empty JSON returned from the LLM is correctly returned as Contact."""
        self.mock_llm.build_query.return_value = json.dumps({"contact": {}})
        contact_empty = address_recognition(self.page_content, self.mock_llm)
        self.assertEqual(contact_empty, Contact())

    def test_json_without_contact(self) -> None:
        """Test that wrong JSON returned from the LLM is correctly returned as None."""
        self.mock_llm.build_query.return_value = json.dumps(
            {"address": {"city": "Musterstadt"}}
        )
        contact = address_recognition(self.page_content, self.mock_llm)
        self.assertEqual(contact, Contact())

    def test_partial_contact(self) -> None:
        """Test that a partial JSON returned from the LLM is correctly returned as partial Contact."""
        self.mock_llm.build_query.return_value = json.dumps(
            {"contact": {"city": "Musterstadt"}}
        )

        contact = address_recognition(self.page_content, self.mock_llm)

        self.assertEqual(contact.city, "Musterstadt")
        self.assertEqual(contact.street, "")

    def test_wrong_types(self) -> None:
        """Test that wrong format is not passed on to the return"""
        self.mock_llm.build_query.return_value = json.dumps({"contact": {"zip": 12345}})

        contact = address_recognition(self.page_content, self.mock_llm)
        self.assertIsInstance(contact.zip, str)
        self.assertEqual(contact.zip, "")

    def test_none_response(self) -> None:
        """Test that a None response from the LLM is correctly returned as empty Contact."""
        self.mock_llm.build_query.return_value = None

        contact = address_recognition(self.page_content, self.mock_llm)
        self.assertEqual(contact, Contact())
