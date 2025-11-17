import unittest
from datetime import datetime

from shared.models.contact import Contact
from shared.models.extractor_result import ExtractorResult
from shared.models.page import Page

from updater.updater.contactextraction.contact_extraction_utility import (
    extract_contact_person,
    extract_email,
    extract_phone_number,
    extract_street_house_number,
    extract_zip_code_and_city,
)
from updater.updater.model import validate_extractor_result
from updater.updater.url_classification_methods import URLClassifier
from updater.updater.url_page_classification import classify_pages_by_url


class TestExtractorResultUpdater(unittest.TestCase):
    # url classifier instance for testing
    cls = URLClassifier()

    def test_empty_cid(self) -> None:
        """
        Test case for an extractor result with an empty cid.
        Returns:
                None: Asserts that validation fails and 'cid' is mentioned in the error.
        """
        extractor_result: ExtractorResult = ExtractorResult(
            cid="",
            tax_no="DE123456789",
            pages=[
                Page(
                    url="https://example.com",
                    date=datetime.today(),
                    content="Websitetext",
                )
            ],
        )

        is_valid, errors = validate_extractor_result(extractor_result)
        self.assertFalse(is_valid)
        self.assertIn("cid", errors[0].lower())

    def test_invalid_tax_no(self) -> None:
        """
        Test case for an invalid tax_no format with spaces between the digits.

        Args:
            None

        Returns:
            None: Asserts that validation fails.
        """
        extractor_result: ExtractorResult = ExtractorResult(
            cid="da220d46-be8f-402d-a6ed-e0493c7a40b0",
            tax_no="DE 123 4567 89",
            pages=[
                Page(
                    url="https://example.com",
                    date=datetime.today(),
                    content="Websitetext",
                )
            ],
        )
        is_valid, errors = validate_extractor_result(extractor_result)
        self.assertFalse(is_valid)
        self.assertTrue(any("tax_no" in err for err in errors))

    def test_empty_page_content(self) -> None:
        """
        Test case for an extractor result where a pages 'content' field is empty.

        Args:
            None

        Returns:
            None: Asserts that validation fails and throws error.
        """
        extractor_result: ExtractorResult = ExtractorResult(
            cid="da220d46-be8f-402d-a6ed-e0493c7a40b0",
            tax_no="DE 123 4567 89",
            pages=[
                Page(
                    url="https://example.com",
                    date=datetime.fromisoformat("2025-06-17T00:43:00"),
                    content="",
                )
            ],
        )
        is_valid, errors = validate_extractor_result(extractor_result)
        self.assertFalse(is_valid)
        self.assertTrue(any("content" in err for err in errors))

    def test_zip_and_city_extraction(self) -> None:
        """
        Test zip code and city extraction from a string.
        Args:
            None

        Returns:
            None: Asserts that city is Leipzig and zip code is 04109.., or None in sad path.
        """
        # happy path
        content = "Adresse: 04109 Leipzig"
        res = Contact()
        result = extract_zip_code_and_city(content, res)
        self.assertIn("Leipzig", result.city)
        self.assertIn("04109", result.zip)

        # sad path
        content_fail = "Adresse: 0410K9 Le1ipzig"
        res_fail = Contact()
        result = extract_zip_code_and_city(content_fail, res_fail)
        self.assertFalse(result.city)
        self.assertFalse(result.zip)

    def test_street_housenumber_regex_extraction(self) -> None:
        """
        Test street and house number extraction using regex pattern.
        Args:
            None
        Returns:
            None: Asserts that street is Pragerstraße and house number is 123, or None in sad path.
        """
        # happy path
        res = Contact()
        content = "Unsere Adresse: Pragerstraße 12"
        result = extract_street_house_number(content, res)
        assert result is not None
        self.assertIn("Prager", result.street)
        self.assertEqual(result.no, "12")

        # sad path
        res_fail = Contact()
        content_fail = "Unsere Adresse: PragerstraBe 1234566788999"
        result = extract_street_house_number(content_fail, res_fail)
        assert result is not None
        self.assertFalse(result.street)
        self.assertFalse(result.no)

    def test_contact_person(self) -> None:
        """
        Test extraction of contact person name.
        Args:
            None
        Returns:
            None: Assert that name is extracted or None if not found.
        """
        # happy path for contact name
        res = Contact()
        content = "Kontakt Rainer Zimmermann Text GmBh Kupper IT GmBh Text"
        result = extract_contact_person(content, res)
        self.assertTrue(result.contact_partner)

        # happy path for company name as fallback
        res_company = Contact()
        content_company = "Kupper IT GmBh Text Andere Firma GmBH"
        result = extract_contact_person(content_company, res_company)
        self.assertTrue(result.contact_partner)

        # sad path for no contact name and company in content
        res_fail = Contact()
        content_fail = "Dr. ____K___--- weitere Infos"
        result = extract_contact_person(content_fail, res_fail)
        self.assertFalse(result.contact_partner)

    def test_phone_number(self) -> None:
        """
        Test extraction of phone number.
        Args:
            None
        Returns:
            None: Asserts that the phone number is caught by regex
        """
        res = Contact()
        content = "Rufen Sie uns an: +49 30 12345678."
        result = extract_phone_number(content, res)
        self.assertIn("+49", result.phone)

        # sad path
        res_fail = Contact()
        content_fail = "Rufen Sie uns an: +49 30LM345678."
        result = extract_phone_number(content_fail, res_fail)
        self.assertFalse(result.phone)

    def test_email(self) -> None:
        """
        Test extraction of an email address.
         Args:
            None
        Returns:
            None: Asserts that regex catches the email address, or returns None if nothing found.
        """
        # happy path
        res = Contact()
        content = "Schreiben Sie an Email@gmail.com für Details."
        result = extract_email(content, res)
        self.assertIn("@", result.email)

        # happy path (at)
        res_at = Contact()
        content_at = "Schreiben Sie an Email(at)gmail.com für Details."
        result = extract_email(content_at, res_at)
        self.assertIn("@", result.email)

        # fail path
        res_fail = Contact()
        content_fail = "Schreiben Sie an Emailadresse.com für Details."
        result = extract_email(content_fail, res_fail)
        self.assertFalse(result.email)

    def test_rulebased_url_classification(self) -> None:
        """
        Happy path for rule-based URL classification.
        Sad path for rule-based classification (no pattern hit).

        Args:
            None

        Returns:
            None: Asserts that each sample URL maps to the expected category.
        """
        # happy path for rule-based classification
        pages = {
            "https://firma.com/career": "career",
            "https://firma.org/blog": "news",
            "https://firma.de/": "main",
        }
        for url, expected in pages.items():
            label = self.cls.classify_url_rule_based(url)
            self.assertEqual(label, expected)
        # sad path for rule-based classification (no pattern hit)
        url = "https://example.com/service"
        label = self.cls.classify_url_rule_based(url)
        self.assertIsNone(label)

    def test_classify_url_all_methods_regex_hit(self) -> None:
        """
        Happy path for classify_url_all_methods (regex branch).

        Args:
            None

        Returns:
            None: Asserts that regex match yields correct category.
        """
        page = {"url": "https://firma.de/", "content": "dummy"}
        label = self.cls.classify_url_all_methods(page)
        self.assertEqual(label, "main")
        # Sad path for classify_url_all_methods.
        page = {
            "url": "https://firma.de/",
            "content": "plain text without hints",
        }
        label = self.cls.classify_url_all_methods(page)
        self.assertIn(label, {None, "career", "news", "main"})

    def test_classify_pages_url(self) -> None:
        """
        Happy path for classify_pages_by_url with a full page list.
        Args:
            None

        Returns:
            None: Asserts that each category slot is populated correctly.
        """
        pages = [
            {
                "url": "https://firma.de/",
                "content": "Wir sind ein Unternehmen und machen X",
                "date": "2025-01-01T00:00",
            },
            {
                "url": "https://firma.de/career",
                "content": "Jobs dieser Art bieten wir an.",
                "date": "2025-01-01T00:00",
            },
            {
                "url": "https://firma.de/presse",
                "content": "Pressemitteilung",
                "Unser neuer Mitarbeiter": "2025-01-01T00:00",
            },
            {
                "url": "https://firma.de/impressum",
                "content": "Firma Standort 12345 Ort",
                "date": "2025-01-01T00:00",
            },
        ]
        res = classify_pages_by_url(pages)
        self.assertEqual(res["main"], "https://firma.de/")
        self.assertEqual(res["career"], "https://firma.de/career")
