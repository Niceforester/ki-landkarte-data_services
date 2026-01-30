import json
import unittest
from datetime import datetime
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from _pytest.monkeypatch import MonkeyPatch
from lxml.etree import ParserError
from shared.constants import LLM_DECISION_THRESHOLD, LLM_RELEVANCE_THRESHOLD
from shared.llm.prompt_builder import PromptFactory
from shared.models.contact import Contact
from shared.models.crawl_results import CrawlResult
from shared.models.llm_score import LlmScoreResult
from shared.models.page import Page
from shared.page_classifier import PageClassifier

import extractor.extractor.parser as parser_fail
from extractor.extractor import company_scoring, data_extraction
from extractor.extractor.data_extraction import extract_from_crawlresult
from extractor.extractor.extract_utility import (
    does_contain_central_germany_zip,
    extract_tax_no,
)
from extractor.extractor.parser import extract_plaintext

zip_mock_llm = MagicMock()
zip_mock_llm.build_query.return_value = json.dumps({"contact": {"zip": "04109"}})


@pytest.fixture
def kupper_crawl_result() -> CrawlResult:
    """
    Fixture function to create a complete kupper crawl_result.
    Args:
        None
    Returns:
        CrawlResult: CrawlResult for Kupper
    """
    html = """
    <html>
      <head><title>Impressum</title></head>
      <body>
        <p>Firma: Kupper IT GmbH</p>
        <p>Adresse: Prager Straße 15</p>
        <p>04109 Leipzig</p>
        <p>USt-ID: DE123456789</p>
        <p>Branche: IT-Dienstleistungen</p>
      </body>
    </html>
    """
    return CrawlResult(
        tld="www.kupper-it.com",
        pages=[
            Page(
                url="https://www.kupper-it.com/impressum",
                date=datetime.fromisoformat("2025-06-12T17:45:50"),
                content=html,
            )
        ],
    )


@pytest.fixture
def extracted_pages() -> list[Page]:
    """
    Fixture function to create a minimal list of extracted pages for scoring.
    Args:
        None
    Returns:
        list[Page]: list of extracted pages
    """
    return [
        Page(
            url="https://www.kupper-it.com/",
            date=datetime.fromisoformat("2025-06-12T17:45:50"),
            content="about news haupt_url ki automatisierung computer vision deep learning anbieterkennzeichnung",
        )
    ]


def test_extract_from_crawlresult_with_valid_data(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction from a valid CrawlResult that includes
    an imprint page and a central german postal code.
    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture
    Returns:
        Asserts expected values from extracted result.
    """

    def fake_get_company_id_by_tax_no(_tax_no: str) -> None:
        """
        Mocked function to return None for tax_no lookup.
        Args:
            _tax_no: extracted tax number
        Returns:
            None: cid lookup result
        """
        return None

    def fake_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return False for blacklist check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False means not a blacklist candidate
        """
        return False

    def fake_is_relevant_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return True for relevant check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: True means relevant candidate
        """
        return True

    monkeypatch.setattr(
        data_extraction, "get_company_id_by_tax_no", fake_get_company_id_by_tax_no
    )
    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fake_is_blacklist_candidate
    )
    monkeypatch.setattr(
        data_extraction, "is_relevant_candidate", fake_is_relevant_candidate
    )

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is not None

    assert isinstance(result.cid, str)
    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1
    page = result.pages[0]
    assert "Kupper IT GmbH" in page.content
    assert "04109" in page.content
    assert "Leipzig" in page.content
    assert "DE123456789" in result.tax_no or "DE123456789" in page.content


@patch("extractor.extractor.data_extraction.get_company_id_by_tax_no")
def test_extract_from_crawlresult_with_cid(
    get_company_id_by_tax_no: Any,
    kupper_crawl_result: CrawlResult,
    monkeypatch: MonkeyPatch,
) -> None:
    """
    Test extraction from a valid CrawlResult that includes
    an imprint page and a central german postal code.
    Args:
        get_company_id_by_tax_no: Magic Mock for cid lookup function
        kupper_crawl_result: CrawlResult fixture
        monkeypatch: monkeypatching fixture
    Returns:
        Asserts expected values from extracted result.
    """

    def fake_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return False for blacklist check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False means not a blacklist candidate
        """
        return False

    def fake_is_relevant_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return True for relevant check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: True means relevant candidate
        """
        return True

    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fake_is_blacklist_candidate
    )
    monkeypatch.setattr(
        data_extraction, "is_relevant_candidate", fake_is_relevant_candidate
    )

    get_company_id_by_tax_no.return_value = "123"

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is not None
    assert isinstance(result.cid, str)
    assert result.cid == "123"
    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1
    page = result.pages[0]
    assert "Kupper IT GmbH" in page.content
    assert "04109" in page.content
    assert "Leipzig" in page.content
    assert "DE123456789" in result.tax_no or "DE123456789" in page.content


def test_is_blacklist_candidate_false_when_score_below_threshold(
    monkeypatch: MonkeyPatch, extracted_pages: list[Page]
) -> None:
    """
    Test blacklist candidate check when irrelevance score is below threshold.
    Args:
        monkeypatch: monkeypatching fixture
        extracted_pages: list of extracted pages
    Returns:
        Asserts False for not being a blacklist candidate.
    """

    def fake_score_company(_payload: str, _task: Any, _marking: str) -> LlmScoreResult:
        """
        Mock score_company to return a low irrelevance score.
        Args:
            _payload: llm payload
            _task: llm task
            _marking: score field name
        Returns:
            LlmScoreResult: score result
        """
        return LlmScoreResult(score=LLM_DECISION_THRESHOLD - 0.01)

    monkeypatch.setattr(company_scoring, "score_company", fake_score_company)

    assert company_scoring.is_blacklist_candidate(extracted_pages) is False


def test_is_relevant_candidate_true_when_score_at_or_above_threshold(
    monkeypatch: MonkeyPatch, extracted_pages: list[Page]
) -> None:
    """
    Test relevant candidate check when relevance score is at/above threshold.
    Args:
        monkeypatch: monkeypatching fixture
        extracted_pages: list of extracted pages
    Returns:
        Asserts True for relevant candidate.
    """

    def fake_score_company(_payload: str, _task: Any, _marking: str) -> LlmScoreResult:
        """
        Mock score_company to return a high relevance score.
        Args:
            _payload: llm payload
            _task: llm task
            _marking: score field name
        Returns:
            LlmScoreResult: score result
        """
        return LlmScoreResult(score=LLM_RELEVANCE_THRESHOLD + 0.01)

    monkeypatch.setattr(company_scoring, "score_company", fake_score_company)

    assert company_scoring.is_relevant_candidate(extracted_pages) is True


def test_score_company_success_parses_float(monkeypatch: MonkeyPatch) -> None:
    """
    Test score_company successful path when LLM returns valid JSON and float.
    Args:
        monkeypatch: monkeypatching fixture
    Returns:
        Asserts that score is parsed and returned as float.
    """

    class FakeMistral:
        """
        Fake LLM instance used to return a valid JSON payload.
        """

        def build_query(self, task: Any, payload: str, schema: dict[str, str]) -> str:
            """
            Return a valid JSON with the requested marking.
            Args:
                task: llm task
                payload: scoring payload
                schema: schema definition
            Returns:
                str: json response string
            """
            assert isinstance(payload, str)
            assert isinstance(schema, dict)
            return json.dumps({"relevance_score": 0.7})

    monkeypatch.setattr(company_scoring, "MistralLlmInstance", FakeMistral)
    result = company_scoring.score_company(
        "{}", PromptFactory.Task.COMPANY_RELEVANCE_SCORING, "relevance_score"
    )
    assert isinstance(result, LlmScoreResult)
    assert result.score == 0.7


@patch("extractor.extractor.data_extraction.get_company_id_by_tax_no")
@patch("extractor.extractor.data_extraction.generate_cid")
def test_extract_from_crawlresult_without_cid(
    get_company_id_by_tax_no: Any,
    generate_cid: Any,
    kupper_crawl_result: CrawlResult,
    monkeypatch: MonkeyPatch,
) -> None:
    """
    Test extraction from a valid CrawlResult that includes
    an imprint page and a central german postal code.s
    Args:
        get_company_id_by_tax_no: Magic Mock for cid lookup function
        generate_cid: Magic Mock for cid generation function
        kupper_crawl_result: CrawlResult fixture
        monkeypatch: monkeypatching fixture
    Returns:
        Asserts expected values from extracted result.
    """

    def fake_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return False for blacklist check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False means not a blacklist candidate
        """
        return False

    def fake_is_relevant_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return True for relevant check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: True means relevant candidate
        """
        return True

    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fake_is_blacklist_candidate
    )
    monkeypatch.setattr(
        data_extraction, "is_relevant_candidate", fake_is_relevant_candidate
    )

    get_company_id_by_tax_no.return_value = None
    generate_cid.return_value = "123"

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is not None
    assert isinstance(result.cid, str)
    assert result.cid == "123"
    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1
    page = result.pages[0]
    assert "Kupper IT GmbH" in page.content
    assert "04109" in page.content
    assert "Leipzig" in page.content
    assert "DE123456789" in result.tax_no or "DE123456789" in page.content


def test_extract_from_crawlresult_relevant_company(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction if the LLM classifies the company as relevant.
    The mocked relevance scoring returns a low relevance_score so that the
    company is treated as relevant for the project and not added to the blacklist.

    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_unklarheitenresult: CrawlResult fixture

    Returns:
        Asserts that an ExtractorResult is returned and no blacklist call is made.
    """

    def fake_get_company_id_by_tax_no(_tax_no: str) -> None:
        """
        Mocked function to return None for tax_no lookup.
        Args:
            _tax_no: extracted tax number
        Returns:
            None: cid lookup result
        """
        return None

    def fake_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return False for blacklist check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False means not a blacklist candidate
        """
        return False

    def fake_is_relevant_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return True for relevant check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: True means relevant candidate
        """
        return True

    monkeypatch.setattr(
        data_extraction, "get_company_id_by_tax_no", fake_get_company_id_by_tax_no
    )
    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fake_is_blacklist_candidate
    )
    monkeypatch.setattr(
        data_extraction, "is_relevant_candidate", fake_is_relevant_candidate
    )

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)

    assert result is not None
    assert result.tax_no == "DE123456789"
    assert result.cid is not None
    assert len(result.pages) == 1


def test_extract_from_crawlresult_irrelevant_company(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when the LLM classifies the company as not relevant.
    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture

    Returns:
        Asserts that no ExtractorResult is returned and the blacklist is called.
    """

    def fake_get_company_id_by_tax_no(_tax_no: str) -> None:
        """
        Mocked function to return None for tax_no lookup.
        Args:
            _tax_no: extracted tax number
        Returns:
            None: cid lookup result
        """
        return None

    def fake_generate_cid() -> str:
        """
        Mocked function to return a fixed CID.
        Args:
            None
        Returns:
            str: generated cid
        """
        return "123"

    def fake_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return True for blacklist check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: True means blacklist candidate
        """
        return True

    called: dict[str, Optional[str]] = {"url": None}

    def fake_send_to_blacklist(url: str) -> None:
        """
        Mocked function to record the URL that was sent to the blacklist.
        Args:
            url: tld of the company
        Returns:
            None
        """
        called["url"] = url

    monkeypatch.setattr(
        data_extraction, "get_company_id_by_tax_no", fake_get_company_id_by_tax_no
    )
    monkeypatch.setattr(data_extraction, "generate_cid", fake_generate_cid)
    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fake_is_blacklist_candidate
    )
    monkeypatch.setattr(data_extraction, "send_to_blacklist", fake_send_to_blacklist)
    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is None
    assert called["url"] == "www.kupper-it.com"


def test_extract_from_crawlresult_without_tax_no_send_to_blacklist(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when imprint exists but no tax number is present.
    Args:
        monkeypatch: monkeypatching fixture
    Returns:
        Asserts that extraction returns None and blacklist is called.
    """
    called: dict[str, Optional[str]] = {"url": None, "llm_called": None}

    def fake_extract_tax_no(_content: str) -> None:
        """
        Mocked function to return None for tax_no extraction.
        Args:
            _content: imprint page content
        Returns:
            None: no tax number found
        """
        return None

    def fake_send_to_blacklist(url: str) -> None:
        """
        Mocked function to record the URL that was sent to the blacklist.
        Args:
            url: tld of the company
        Returns:
            None
        """
        called["url"] = url

    def fail_llm_call(_pages: list[Page]) -> bool:
        """
        Mocked function to ensure LLM is not called in this path.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False
        """
        called["llm_called"] = "called"
        return False

    monkeypatch.setattr(data_extraction, "extract_tax_no", fake_extract_tax_no)
    monkeypatch.setattr(data_extraction, "send_to_blacklist", fake_send_to_blacklist)
    monkeypatch.setattr(data_extraction, "is_blacklist_candidate", fail_llm_call)

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)

    assert result is None
    assert called["url"] == "www.kupper-it.com"
    assert called["llm_called"] is None


@patch("extractor.extractor.data_extraction.get_company_id_by_tax_no")
@patch("extractor.extractor.data_extraction.generate_cid")
def test_extract_from_crawlresult_new_company_llm_relevant_no_blacklist(
    get_company_id_by_tax_no: Any,
    generate_cid: Any,
    monkeypatch: MonkeyPatch,
    kupper_crawl_result: CrawlResult,
) -> None:
    """
    Test extraction when CID lookup fails and LLM finds company to be relevant.
    Args:
        get_company_id_by_tax_no: mocked CID lookup
        generate_cid: mocked CID generation
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture

    Returns:
        Asserts that no blacklist call happens and result is returned.
    """
    get_company_id_by_tax_no.return_value = None
    generate_cid.return_value = "new-123"

    called: dict[str, Optional[str]] = {"url": None}

    def fake_send_to_blacklist(url: str) -> None:
        """
        Mock call to send_to_blacklist. Stores url to validate call.
        Args:
            url: company url
        Returns:
            None
        """
        called["url"] = url

    def fake_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return False for blacklist check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False means not a blacklist candidate
        """
        return False

    def fake_is_relevant_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return True for relevant check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: True means relevant candidate
        """
        return True

    monkeypatch.setattr(data_extraction, "send_to_blacklist", fake_send_to_blacklist)
    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fake_is_blacklist_candidate
    )
    monkeypatch.setattr(
        data_extraction, "is_relevant_candidate", fake_is_relevant_candidate
    )

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is not None
    assert called["url"] is None


def test_imprint_in_headings() -> None:
    """
    tests if “Impressum” is found in HTML headings tags
    Args:
        None

    Returns:
        None: Asserts that `find_imprint_in_crawlresult` returns a non-None result.
    """
    page = Page(
        url="https://kupper.com/about",
        date=datetime.fromisoformat("2025-06-12T17:45:50"),
        content="<html><body><h1>Unser Impressum</h1></body></html>",
    )
    crawl = CrawlResult(tld="example.com", pages=[page])
    classifier = PageClassifier()
    result = classifier.find_imprint_page_from_crawl_result(crawl)
    assert crawl
    assert result is not None


def test_extract_plaintext_lxml_path() -> None:
    """
    test if the fast lxml method can strip
    all markup and script content from an HTML string
    Args:
        None

    Returns:
        None: Asserts that extracted lines match expected output.
    """
    html = """
        <!DOCTYPE html>
        <html lang="de">
        <head> <p>Hello Mitteldeutschland<p>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link rel="profile" href="http://gmpg.org/xfn/11">
        <link rel="pingback" href="https://easyrechtssicher.de/xmlrpc.php">
    """
    text = extract_plaintext(html)

    # expected result String without <script> tags
    expected_lines = ["Hello Mitteldeutschland"]
    assert text.split("\n") == expected_lines


def test_extract_plaintext_bs4_fallback(monkeypatch: MonkeyPatch) -> None:
    """
    test the fallback to BeautifulSoup by making lxml raise ParserError
    Args:
        monkeypatch monkeyPatch: used to simulate parser failure.

    Returns:
        None: Asserts that BeautifulSoup fallback works correctly.
    """

    def raise_error(*_: Any) -> None:
        """
        function to raise ParserError in lxml.html.fromstring
        Return: None just assert extracted text is 'Fallback'
        """
        raise ParserError("forced error")

    # set lxml fast path to cause ParserError
    # and fallback to BeautifulSoup
    monkeypatch.setattr(parser_fail.html, "fromstring", raise_error)

    broken_html = "<html><body><h1>Fallback</h1><script>"
    assert extract_plaintext(broken_html) == "Fallback"


def test_extract_correct_tax_no() -> None:
    """
    test if tax number is extracted correctly with whitespaces ant without white spaces
    Returns: None but asserts that tax numbers are extracted correctly as DE123456789 and nothing else.
    """
    # happy path
    a_tax_number_without_spaces = (
        "Lorem ipsum dolor sit amet, consetetur sadipscing elitr, DE123456789 sed diam."
    )
    a_tax_no = extract_tax_no(a_tax_number_without_spaces)
    b_tax_number_with_spaces = "Lorem ipsum dolor sit amet, consetetur sadipscing elitr,DE 123 456 789 050sed diam."
    b_tax_no = extract_tax_no(b_tax_number_with_spaces)

    c_tax_number_without_spaces = "DE123456789"
    c_tax_no = extract_tax_no(c_tax_number_without_spaces)
    d_tax_number_with_spaces = "DE 123 456 789"
    d_tax_no = extract_tax_no(d_tax_number_with_spaces)

    assert "DE123456789" == a_tax_no
    assert "DE123456789" == b_tax_no
    assert "DE123456789" == c_tax_no
    assert "DE123456789" == d_tax_no

    # sad path
    e_tax_number_too_long = "DE12345678900989887777 "
    e_tax_no = extract_tax_no(e_tax_number_too_long)

    f_tax_number_with_wrong_country_code = "RE123456789"
    f_tax_no = extract_tax_no(f_tax_number_with_wrong_country_code)

    g_tax_number_without_country_code = "CODE123456789"
    g_tax_no = extract_tax_no(g_tax_number_without_country_code)

    assert e_tax_no is None
    assert f_tax_no is None
    assert g_tax_no is None


class TestCentralGermanyZip(unittest.TestCase):
    """
    Unit tests for the `does_contain_central_german_zip() function,
    test if central german zip codes are recognized correctly.
    """

    def make_contact(self, zip_code: str) -> Contact:
        """creates contact with zip to test"""
        return Contact(zip=zip_code)

    def test_central_germany_zip(self) -> None:
        """contact with zip located in Leipzig"""
        contact = self.make_contact("04315")
        self.assertTrue(does_contain_central_germany_zip(contact))

    def test_central_germany_zip_with_words(self) -> None:
        """contact with zip located in Leipzig but with words"""
        contact = self.make_contact("Postleitzahl: 04315 Leipzig")
        self.assertTrue(does_contain_central_germany_zip(contact))


@patch("extractor.extractor.data_extraction.get_company_id_by_tax_no")
def test_extract_from_crawlresult_with(
    get_company_id_by_tax_no: AsyncMock,
    kupper_crawl_result: CrawlResult,
    monkeypatch: MonkeyPatch,
) -> None:
    """
    Test extraction from a valid CrawlResult that includes
    an imprint page and a central german postal code.
    Args:
        get_company_id_by_tax_no: Magic Mock for cid lookup function
        kupper_crawl_result: CrawlResult fixture
    Returns:
        Asserts expected values from extracted result.
    """

    get_company_id_by_tax_no.return_value = "123"

    def fake_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """mock function to return False for blacklist check.
        Args:
            _pages: list of extracted pages
        Returns:
            False
        """
        return False

    def fake_is_relevant_candidate(_pages: list[Page]) -> bool:
        """mock function to return True for relevance check.
        Args:
            _pages: list of extracted pages
        Returns:
            True
        """
        return True

    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fake_is_blacklist_candidate
    )
    monkeypatch.setattr(
        data_extraction, "is_relevant_candidate", fake_is_relevant_candidate
    )

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is not None
    assert isinstance(result.cid, str)
    assert result.cid == "123"
    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1
    page = result.pages[0]
    assert "Kupper IT GmbH" in page.content
    assert "04109" in page.content
    assert "Leipzig" in page.content
    assert "DE123456789" in result.tax_no or "DE123456789" in page.content


def test_does_contain_central_germany_zip() -> None:
    """
    test if central german zip codes are recognized correctly with and without spaces and extra text in the input.
    Returns:
        Asserts True for valid zip codes and False for invalid zip codes.
    """
    zip_central_germany = "04103 Leipzig"
    valid_zip = does_contain_central_germany_zip(Contact(zip=zip_central_germany))

    zip_central_germany_extra_text = "text 39104 Magdeburg"
    valid_zip_extra_text = does_contain_central_germany_zip(
        Contact(zip=zip_central_germany_extra_text)
    )
    zip_central_germany_no_space = "Lorum Ipsum 04103  Leipzig"

    valid_zip_central_germany_no_space = does_contain_central_germany_zip(
        Contact(zip=zip_central_germany_no_space)
    )

    assert valid_zip
    assert valid_zip_extra_text
    assert valid_zip_central_germany_no_space

    zip_not_central_germany = "21029 Leipzig"
    invalid_zip = does_contain_central_germany_zip(Contact(zip=zip_not_central_germany))

    zip_longer_than_5_digits = "0412312345 Leipzig"
    invalid_zip_longer = does_contain_central_germany_zip(
        Contact(zip=zip_longer_than_5_digits)
    )

    assert not invalid_zip
    assert not invalid_zip_longer


def test_extract_from_crawlresult_without_imprint_page(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when no imprint page is found in CrawlResult.
    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture
    Returns:
        Asserts that extraction returns None when imprint page is missing.
    """

    def fake_find_imprint_page_from_crawl_result(
        _self: Any, _crawl: CrawlResult
    ) -> None:
        """
        Mocked function to return None for imprint page lookup.
        Args:
            _self: PageClassifier instance
            _crawl: CrawlResult
        Returns:
            None: no imprint page found
        """
        return None

    monkeypatch.setattr(
        data_extraction.PageClassifier,
        "find_imprint_page_from_crawl_result",
        fake_find_imprint_page_from_crawl_result,
    )

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is None


def test_extract_from_crawlresult_without_central_germany_zip(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when imprint page exists but no central germany zip is present.
    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture
    Returns:
        Asserts that extraction returns None when zip is not central germany.
    """

    def fake_does_contain_central_germany_zip(_text: str) -> bool:
        """
        Mocked function to return False for central germany zip check.
        Args:
            _text: imprint page content
        Returns:
            bool: False means no central germany zip found
        """
        return False

    def fail_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to ensure blacklist check is not called in this path.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False
        """
        raise AssertionError("is_blacklist_candidate should not be called")

    def fail_is_relevant_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to ensure relevance check is not called in this path.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False
        """
        raise AssertionError("is_relevant_candidate should not be called")

    monkeypatch.setattr(
        data_extraction,
        "does_contain_central_germany_zip",
        fake_does_contain_central_germany_zip,
    )
    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fail_is_blacklist_candidate
    )
    monkeypatch.setattr(
        data_extraction, "is_relevant_candidate", fail_is_relevant_candidate
    )

    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is None


def test_extract_from_crawlresult_not_relevant_candidate(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when company is not a relevant candidate.
    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture
    Returns:
        Asserts that extraction returns None when relevance check fails.
    """

    def fake_get_company_id_by_tax_no(_tax_no: str) -> str | None:
        """
        Mocked function to return a fixed CID for tax_no lookup.
        Args:
            _tax_no: extracted tax number
        Returns:
            str: fixed cid
        """
        return None

    def fake_is_relevant_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return False for relevant check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False means not relevant candidate
        """
        return False

    def fake_is_blacklist_candidate(_pages: list[Page]) -> bool:
        """
        Mocked function to return False for blacklist check.
        Args:
            _pages: list of extracted pages
        Returns:
            bool: False
        """
        return False

    monkeypatch.setattr(
        data_extraction, "get_company_id_by_tax_no", fake_get_company_id_by_tax_no
    )
    monkeypatch.setattr(
        data_extraction, "is_relevant_candidate", fake_is_relevant_candidate
    )
    monkeypatch.setattr(
        data_extraction, "is_blacklist_candidate", fake_is_blacklist_candidate
    )
    result = extract_from_crawlresult(kupper_crawl_result, zip_mock_llm)
    assert result is None
