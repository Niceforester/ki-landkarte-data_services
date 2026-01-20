import unittest
from datetime import datetime
from unittest.mock import MagicMock

from shared.llm.prompt_builder import PromptFactory
from shared.models.contact import Contact
from shared.models.extractor_result import ExtractorResult
from shared.models.llm_task import LLMTask
from shared.models.page import Page

from updater.updater.contactextraction.contact_extraction_utility import (
    extract_contact_person,
    extract_email,
    extract_phone_number,
    extract_street_house_number,
    extract_zip_code_and_city,
)
from updater.updater.model import (
    create_payload,
    generate_company_name,
    generate_description,
    generate_keyfacts,
    generate_tags,
    validate_extractor_result,
)


class TestExtractorResultUpdater(unittest.TestCase):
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

        # sad path for no contact name in content
        res_fail = Contact()
        content_fail = "Dr. ____K___--- weitere Infos"
        result_failed = extract_contact_person(content_fail, res_fail)
        self.assertTrue(result_failed.contact_partner == "")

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


class TestGenerateDescription(unittest.TestCase):
    """Unit tests for the generate_description() function."""

    def setUp(self) -> None:
        """Set up a sample page and a mock LLM interface for testing."""
        self.pages = [
            Page(
                url="https://example.com/about",
                content="About us page content",
                date=datetime.today(),
            )
        ]
        self.mock_llm = MagicMock()

    def test_generate_description_happy_path(self) -> None:
        """
        Ensure that generate_description returns tuple(long, short)
        when LLM returns valid summaries.
        """
        # Mock two sequential LLM responses
        self.mock_llm.build_query.side_effect = [
            "LONG_DESCRIPTION_TEXT",
            "SHORT_DESCRIPTION_TEXT",
        ]

        desc_long, desc_short = generate_description(self.pages, self.mock_llm)

        self.assertEqual(desc_long, "LONG_DESCRIPTION_TEXT")
        self.assertEqual(desc_short, "SHORT_DESCRIPTION_TEXT")

        # LLM must be called twice
        self.assertEqual(self.mock_llm.build_query.call_count, 2)

    def test_generate_description_llm_returns_none(self) -> None:
        """
        Ensure the function does not crash when the LLM returns None.
        It should fallback to empty strings.
        """
        self.mock_llm.build_query.return_value = None

        desc_long, desc_short = generate_description(self.pages, self.mock_llm)

        self.assertEqual(desc_long, "")
        self.assertEqual(desc_short, "")

    def test_generate_description_payload_content(self) -> None:
        """
        Ensure the payload sent to LLM contains page content.
        This checks whether create_payload() worked correctly.
        """
        self.mock_llm.build_query.return_value = "dummy"

        generate_description(self.pages, self.mock_llm)

        # Extract actual payload sent to LLM
        args, kwargs = self.mock_llm.build_query.call_args
        payload = kwargs.get("payload", None)

        self.assertIsNotNone(payload)
        self.assertIn("About us page content", payload)

    def test_generate_description_llm_called_with_correct_tasks(self) -> None:
        """
        Ensure the correct PromptFactory.Task enums are used.
        """
        self.mock_llm.build_query.side_effect = ["long", "short"]

        generate_description(self.pages, self.mock_llm)

        # call_args_list gives the calls in order
        first_call = self.mock_llm.build_query.call_args_list[0]
        second_call = self.mock_llm.build_query.call_args_list[1]

        self.assertEqual(first_call.kwargs["task"], PromptFactory.Task.DESCRIPTION_LONG)
        self.assertEqual(
            second_call.kwargs["task"], PromptFactory.Task.DESCRIPTION_SHORT
        )


class TestGenerateTags(unittest.TestCase):
    """Unit tests for the `generate_tags` function, ensuring robust handling of LLM responses."""

    def setUp(self) -> None:
        """Set up a sample page and a mock LLM interface for testing."""
        self.pages = [
            Page(
                url="https://example.com", content="Some content", date=datetime.today()
            )
        ]
        self.mock_llm = MagicMock()

    def test_dict_with_tags(self) -> None:
        """Test that a dict returned from the LLM with a 'tags' key is correctly extracted."""
        self.mock_llm.build_query.return_value = {"tags": ["A", "B"]}
        tags = generate_tags(self.pages, self.mock_llm)
        self.assertEqual(tags, ["A", "B"])

    def test_list_of_strings(self) -> None:
        """Test that a list of strings returned from the LLM is correctly returned as tags."""
        self.mock_llm.build_query.return_value = ["X", "Y"]
        tags = generate_tags(self.pages, self.mock_llm)
        self.assertEqual(tags, ["X", "Y"])

    def test_string_json_object(self) -> None:
        """Test that a JSON string representing a dict with 'tags' is correctly parsed."""
        self.mock_llm.build_query.return_value = '{"tags": ["tag1", "tag2"]}'
        tags = generate_tags(self.pages, self.mock_llm)
        self.assertEqual(tags, ["tag1", "tag2"])

    def test_string_json_array(self) -> None:
        """Test that a JSON string representing a list of tags is correctly parsed."""
        self.mock_llm.build_query.return_value = '["tagA","tagB"]'
        tags = generate_tags(self.pages, self.mock_llm)
        self.assertEqual(tags, ["tagA", "tagB"])

    def test_string_comma_separated(self) -> None:
        """Test that a plain comma-separated string from the LLM is split into a list of tags."""
        self.mock_llm.build_query.return_value = "tag1, tag2 , tag3"
        tags = generate_tags(self.pages, self.mock_llm)
        self.assertEqual(tags, ["tag1", "tag2", "tag3"])

    def test_llm_raises_exception(self) -> None:
        """Test that if the LLM raises an exception, the function returns an empty list."""
        self.mock_llm.build_query.side_effect = Exception("LLM failed")
        tags = generate_tags(self.pages, self.mock_llm)
        self.assertEqual(tags, [])

    def test_llm_returns_unexpected_type(self) -> None:
        """Test that an unexpected LLM return type (e.g., integer) results in an empty list."""
        self.mock_llm.build_query.return_value = 12345
        tags = generate_tags(self.pages, self.mock_llm)
        self.assertEqual(tags, [])


class TestCreatePayload(unittest.TestCase):
    """Unit tests for the function `create_payload`."""

    def setUp(self) -> None:
        """Creates an example list of Pages and an LLMTask object."""
        self.pages = [
            Page(
                url="https://example.com",
                content="Inhalt Seite 1",
                date=datetime.today(),
            ),
            Page(
                url="https://example.com/about",
                content="Inhalt Seite 2",
                date=datetime.today(),
            ),
        ]
        self.specs = LLMTask(
            name="tags_task",
            required_keywords={"about", "Unternehmen", "homepage", "services"},
            optional_keywords={"company", "press", "news", "products", "blog"},
            max_chars=6000,
        )

    def test_payload_contains_page_content(self) -> None:
        """Checks whether the contents of the selected pages are included in the payload."""
        payload = create_payload(self.specs, self.pages)
        self.assertIn("Inhalt Seite 1", payload)
        self.assertIn("Inhalt Seite 2", payload)

    def test_payload_separator_present(self) -> None:
        """Checks whether the separators between the page contents are inserted."""
        payload = create_payload(self.specs, self.pages)
        self.assertIn("\n\n---\n\n", payload)

    def test_empty_pages_list(self) -> None:
        """Checks whether an empty string is returned when the page list is empty."""
        payload = create_payload(self.specs, [])
        self.assertEqual(payload, "")

    def test_single_page_payload(self) -> None:
        """Checks whether no unnecessary separator is included for a single page."""
        single_page = [
            Page(
                url="https://example.com",
                content="Nur eine Seite",
                date=datetime.today(),
            )
        ]
        payload = create_payload(self.specs, single_page)
        self.assertEqual(payload, "Nur eine Seite")

    def test_pages_with_empty_content(self) -> None:
        """Checks whether pages without content are ignored."""
        pages_with_empty = [
            Page(url="https://example.com", content="", date=datetime.today()),
            Page(
                url="https://example.com/about",
                content="Valider Inhalt",
                date=datetime.today(),
            ),
        ]
        payload = create_payload(self.specs, pages_with_empty)
        self.assertEqual("Valider Inhalt", payload)


class TestGenerateKeyFacts(unittest.TestCase):
    """Unit tests for the `generate_keyfacts` function, ensuring robust handling of LLM responses."""

    def setUp(self) -> None:
        """Set up a sample page and a mock LLM interface for testing."""
        self.pages = [
            Page(
                url="https://example.com", content="Some content", date=datetime.today()
            )
        ]
        self.mock_llm = MagicMock()

    def test_dict_with_key_facts(self) -> None:
        """Test that a dict returned from the LLM with a 'key_facts' key is correctly extracted."""
        self.mock_llm.build_query.return_value = {"key_facts": ["Fact1", "Fact2"]}
        key_facts = generate_keyfacts(self.pages, self.mock_llm)
        self.assertEqual(key_facts, ["Fact1", "Fact2"])

    def test_list_of_strings(self) -> None:
        """Test that a list of strings returned from the LLM is correctly returned as key facts."""
        self.mock_llm.build_query.return_value = ["InsightA", "InsightB"]
        key_facts = generate_keyfacts(self.pages, self.mock_llm)
        self.assertEqual(key_facts, ["InsightA", "InsightB"])

    def test_string_json_object(self) -> None:
        """Test that a JSON string representing a dict with 'key_facts' is correctly parsed."""
        self.mock_llm.build_query.return_value = '{"key_facts": ["KF1", "KF2"]}'
        key_facts = generate_keyfacts(self.pages, self.mock_llm)
        self.assertEqual(key_facts, ["KF1", "KF2"])

    def test_string_json_array(self) -> None:
        """Test that a JSON string representing a list of key facts is correctly parsed."""
        self.mock_llm.build_query.return_value = '["FactX","FactY"]'
        key_facts = generate_keyfacts(self.pages, self.mock_llm)
        self.assertEqual(key_facts, ["FactX", "FactY"])

    def test_string_comma_separated(self) -> None:
        """Test that a plain comma-separated string from the LLM is split into a list of key facts."""
        self.mock_llm.build_query.return_value = "Fact1, Fact2 , Fact3"
        key_facts = generate_keyfacts(self.pages, self.mock_llm)
        self.assertEqual(key_facts, ["Fact1", "Fact2", "Fact3"])

    def test_llm_raises_exception(self) -> None:
        """Test that if the LLM raises an exception, the function returns an empty list."""
        self.mock_llm.build_query.side_effect = Exception("LLM failed")
        key_facts = generate_keyfacts(self.pages, self.mock_llm)
        self.assertEqual(key_facts, [])

    def test_llm_returns_unexpected_type(self) -> None:
        """Test that an unexpected LLM return type (e.g., integer) results in an empty list."""
        self.mock_llm.build_query.return_value = 98765
        key_facts = generate_keyfacts(self.pages, self.mock_llm)
        self.assertEqual(key_facts, [])


class TestExtractCompanyName(unittest.TestCase):
    """
    Unit tests for extract_company_name_and_legal_form
    """

    def setUp(self) -> None:
        """
        Set up a sample page and a mock LLM interface for testing.
        """
        self.mock_llm = MagicMock()
        self.content = "Impressum\nMusterfirma GmbH\nMusterstraße 1\n12345 Musterstadt"

        # Example page with imprint content
        self.imprint_page = Page(
            url="https://example.com/impressum",
            content=self.content,
            date=datetime.today(),
        )

    def test_valid_company_name_with_legal_form(self) -> None:
        """LLM returns a valid company name including legal form."""
        self.mock_llm.build_query.return_value = "Musterfirma GmbH"

        result = generate_company_name([self.imprint_page], self.mock_llm)

        self.assertEqual(result, "Musterfirma GmbH")

    def test_llm_returns_none_string(self) -> None:
        """LLM explicitly returns 'NONE'."""
        self.mock_llm.build_query.return_value = "NONE"

        result = generate_company_name([self.imprint_page], self.mock_llm)

        self.assertIsNone(result)

    def test_llm_returns_empty_string(self) -> None:
        """LLM returns an empty response."""
        self.mock_llm.build_query.return_value = ""

        result = generate_company_name([self.imprint_page], self.mock_llm)
        self.assertIsNone(result)

    def test_no_imprint_page(self) -> None:
        """No imprint page exists, should return None."""
        result = generate_company_name(
            [
                Page(
                    url="https://example.com",
                    content="No Impressum",
                    date=datetime.today(),
                )
            ],
            self.mock_llm,
        )
        self.assertIsNone(result)

    def test_llm_returns_none(self) -> None:
        """LLM returns None."""
        self.mock_llm.build_query.return_value = None

        result = generate_company_name([self.imprint_page], self.mock_llm)

        self.assertIsNone(result)

    def test_llm_raises_exception(self) -> None:
        """LLM raises an exception."""
        self.mock_llm.build_query.side_effect = Exception("LLM failed")

        result = generate_company_name([self.imprint_page], self.mock_llm)

        self.assertIsNone(result)
