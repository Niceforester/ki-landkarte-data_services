import json
import unittest
from datetime import datetime
from unittest.mock import MagicMock

from shared.llm.prompt_builder import PromptFactory
from shared.models.llm_task import LLMTask
from shared.models.page import Page
from shared.models.use_case import UseCase

from updater.updater.model_extraction import (
    create_payload,
    generate_description,
    generate_keyfacts,
    generate_tags,
    generate_usecases,
)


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


class TestGenerateUseCases(unittest.TestCase):
    """Unit tests for the `generate_usecases` function, ensuring robust handling of LLM responses."""

    def setUp(self) -> None:
        """Set up a sample page and a mock LLM interface for testing."""
        self.pages = [
            Page(
                url="https://example.com",
                content="Some content about services and company use cases",
                date=datetime.today(),
            )
        ]
        self.mock_llm = MagicMock()

    def test_dict_with_use_cases(self) -> None:
        """Test that a dict returned from the LLM with a 'use_cases' key is correctly parsed into UseCase objects."""
        self.mock_llm.build_query.return_value = {
            "use_cases": [{"title": "Case1", "description": "Desc1", "references": []}]
        }
        use_cases = generate_usecases(self.pages, self.mock_llm)
        self.assertEqual(len(use_cases), 1)
        self.assertIsInstance(use_cases[0], UseCase)
        self.assertEqual(use_cases[0].title, "Case1")

    def test_list_of_dicts(self) -> None:
        """Test that a list of dicts returned from the LLM is correctly parsed into UseCase objects."""
        self.mock_llm.build_query.return_value = [
            {"title": "CaseA", "description": "DescA", "references": []},
            {"title": "CaseB", "description": "DescB", "references": []},
        ]
        use_cases = generate_usecases(self.pages, self.mock_llm)
        self.assertEqual(len(use_cases), 2)
        self.assertTrue(all(isinstance(u, UseCase) for u in use_cases))

    def test_string_json_object(self) -> None:
        """Test that a JSON string representing a dict with 'use_cases' is correctly parsed."""
        self.mock_llm.build_query.return_value = json.dumps(
            {
                "use_cases": [
                    {"title": "CaseX", "description": "DescX", "references": []}
                ]
            }
        )
        use_cases = generate_usecases(self.pages, self.mock_llm)
        self.assertEqual(len(use_cases), 1)
        self.assertEqual(use_cases[0].title, "CaseX")

    def test_string_json_array(self) -> None:
        """Test that a JSON string representing a list of use cases is correctly parsed."""
        self.mock_llm.build_query.return_value = json.dumps(
            [{"title": "CaseY", "description": "DescY", "references": []}]
        )
        use_cases = generate_usecases(self.pages, self.mock_llm)
        self.assertEqual(len(use_cases), 1)
        self.assertEqual(use_cases[0].title, "CaseY")

    def test_invalid_json_string(self) -> None:
        """Test that an invalid JSON string results in an empty list."""
        self.mock_llm.build_query.return_value = "Not a valid JSON"
        use_cases = generate_usecases(self.pages, self.mock_llm)
        self.assertEqual(use_cases, [])

    def test_llm_raises_exception(self) -> None:
        """Test that if the LLM raises an exception, the function returns an empty list."""
        self.mock_llm.build_query.side_effect = Exception("LLM failed")
        use_cases = generate_usecases(self.pages, self.mock_llm)
        self.assertEqual(use_cases, [])

    def test_llm_returns_unexpected_type(self) -> None:
        """Test that an unexpected LLM return type (e.g., integer) results in an empty list."""
        self.mock_llm.build_query.return_value = 12345
        use_cases = generate_usecases(self.pages, self.mock_llm)
        self.assertEqual(use_cases, [])
