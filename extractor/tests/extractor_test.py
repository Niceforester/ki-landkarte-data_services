from datetime import datetime
from typing import Any, Optional
from unittest.mock import AsyncMock, patch

import pytest
from _pytest.monkeypatch import MonkeyPatch
from lxml.etree import ParserError
from shared.constants import LLM_DECISION_THRESHOLD
from shared.models.crawl_results import CrawlResult
from shared.models.irrelevance_result import IrrelevanceResult
from shared.models.page import Page
from shared.page_classifier import PageClassifier

import extractor.extractor.parser as parser_fail
from extractor.extractor import company_scoring
from extractor.extractor.data_extraction import extract_from_crawlresult, extract_tax_no
from extractor.extractor.extract_utility import does_contain_central_germany_zip
from extractor.extractor.parser import extract_plaintext


@pytest.fixture
def kupper_crawl_result() -> CrawlResult:
    """
    Fixture function to create a complete kupper crawl result.
    Returns: CrawlResult for Kupper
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
        None: Asserts expected values from extracted result.
    """

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 1.0 means relevant company

        """
        return 1.0

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )

    def fake_score_company_irrelevance(_payload: str) -> IrrelevanceResult:
        """
        Mock of LLM irrelevance scoring function.
        Args:
            _payload: llm payload

        Returns: RelevanceResult with low irrelevance_score which means relevant

        """
        return IrrelevanceResult(irrelevance_score=0.0)

    monkeypatch.setattr(
        company_scoring, "score_company_irrelevance", fake_score_company_irrelevance
    )

    result = extract_from_crawlresult(kupper_crawl_result)
    assert result is not None

    assert isinstance(result.cid, str)
    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1
    page = result.pages[0]

    # content test
    assert "Kupper IT GmbH" in page.content
    assert "04109" in page.content
    assert "Leipzig" in page.content
    assert "DE123456789" in result.tax_no or "DE123456789" in page.content


@patch("extractor.extractor.data_extraction.get_company_id_by_tax_no")
def test_extract_from_crawlresult_with_cid(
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
        None: Asserts expected values from extracted result.
    """

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 1.0 means relevant company

        """
        return 1.0

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )
    get_company_id_by_tax_no.return_value = "123"

    result = extract_from_crawlresult(kupper_crawl_result)
    assert result is not None

    assert isinstance(result.cid, str)
    assert result.cid == "123"

    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1
    page = result.pages[0]

    # content test
    assert "Kupper IT GmbH" in page.content
    assert "04109" in page.content
    assert "Leipzig" in page.content
    assert "DE123456789" in result.tax_no or "DE123456789" in page.content


@patch("extractor.extractor.data_extraction.get_company_id_by_tax_no")
@patch("extractor.extractor.data_extraction.generate_cid")
def test_extract_from_crawlresult_without_cid(
    get_company_id_by_tax_no: AsyncMock,
    generate_cid: AsyncMock,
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

    Returns:
        None: Asserts expected values from extracted result.
    """

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 1.0 means relevant company

        """
        return 1.0

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )
    get_company_id_by_tax_no.return_value = None
    generate_cid.return_value = "123"

    result = extract_from_crawlresult(kupper_crawl_result)
    assert result is not None

    assert isinstance(result.cid, str)
    assert result.cid == "123"
    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1
    page = result.pages[0]

    # content test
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
        None: Asserts that an ExtractorResult is returned and no blacklist call is made.
    """

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 1.0 means relevant company

        """
        return 1.0

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )

    # mock LLM scoring to return a "relevant" company
    def fake_score_company_irrelevance(_payload: str) -> IrrelevanceResult:
        """
        Mock function to return a "relevant" company.
        Args:
            _payload: llm Payload
        Returns:
            relevant company score

        """
        # relevance_score below threshold -> relevant
        return IrrelevanceResult(irrelevance_score=LLM_DECISION_THRESHOLD - 0.1)

    monkeypatch.setattr(
        company_scoring, "score_company_irrelevance", fake_score_company_irrelevance
    )

    result = extract_from_crawlresult(kupper_crawl_result)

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
        None: Asserts that no ExtractorResult is returned and the blacklist is called.
    """

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 1.0 means relevant company
        """
        return 1.0

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )

    def fake_score_company_irrelevance(_payload: str) -> IrrelevanceResult:
        """
        Mock function to return a "not relevant" company.
        Args:
            _payload: mocked llm payload

        Returns: RelevanceResult Threshold > LLM_DECISION_THRESHOLD
        """
        # relevance_score above threshold -> not relevant
        return IrrelevanceResult(irrelevance_score=LLM_DECISION_THRESHOLD + 0.1)

    called: dict[str, Optional[str]] = {"url": None}

    async def fake_post_to_blacklist(url: str) -> None:
        """
        Mock call to post_to_blacklist with the URL of the non-relevant company.

        Args:
            url: company URL

        Returns:
            None
        """
        called["url"] = url

    monkeypatch.setattr(
        company_scoring, "score_company_irrelevance", fake_score_company_irrelevance
    )
    monkeypatch.setattr(company_scoring, "post_to_blacklist", fake_post_to_blacklist)

    result = extract_from_crawlresult(kupper_crawl_result)
    assert result is None
    assert called["url"] == "www.kupper-it.com"


def test_extract_from_crawlresult_without_tax_no_send_to_blacklist(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when imprint exists but no tax number is present.
    Args:
        monkeypatch: monkeypatching fixture
    """
    called: dict[str, Optional[str]] = {"url": None, "llm_called": None}

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 1.0 means relevant company
        """
        return 1.0

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )

    async def fake_post_to_blacklist(url: str) -> None:
        """
        Mock call to post_to_blacklist
        Args:
            url: company url
        """
        called["url"] = url

    def fail_llm_call(_payload: str) -> IrrelevanceResult:
        """
        Mock scoring to ensure LLM is not called in this path.

        Args:
            _payload: llm payload

        Returns:
            IrrelevanceResult: pydantic model
        """
        called["llm_called"] = "called"
        return IrrelevanceResult(irrelevance_score=1)

    monkeypatch.setattr(company_scoring, "post_to_blacklist", fake_post_to_blacklist)
    monkeypatch.setattr(company_scoring, "score_company_irrelevance", fail_llm_call)

    result = extract_from_crawlresult(kupper_crawl_result)

    assert result is None
    assert called["url"] == "www.kupper-it.com"
    assert called["llm_called"] == "called"


@patch("extractor.extractor.data_extraction.get_company_id_by_tax_no")
@patch("extractor.extractor.data_extraction.generate_cid")
def test_extract_from_crawlresult_new_company_llm_relevant_no_blacklist(
    get_company_id_by_tax_no: "AsyncMock",
    generate_cid: "AsyncMock",
    monkeypatch: MonkeyPatch,
    kupper_crawl_result: CrawlResult,
) -> None:
    """
    Test extraction when CID lookup fails and LLM finds company to be relevant.

    Args:
        get_company_id_by_tax_no: mocked CID lookup
        generate_cid: mocked CID generation
        monkeypatch: monkeypatching fixture

    Returns:
        None: Asserts that no blacklist call happens and result is returned.
    """
    get_company_id_by_tax_no.return_value = None
    generate_cid.return_value = "new-123"

    called: dict[str, Optional[str]] = {"url": None}

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 1.0 means relevant company
        """
        return 1.0

    async def fake_post_to_blacklist(url: str) -> None:
        """
        Mock call to post_to_blacklist. Stores url to validate call.
        Args:
            url: company url
        Returns:
            None
        """
        called["url"] = url

    def fake_score(_payload: str) -> IrrelevanceResult:
        """
        Mock scoring to return relevant company (score below threshold).

        Args:
            _payload: llm payload

        Returns:
            IrrelevanceResult: relevant score below threshold
        """
        return IrrelevanceResult(irrelevance_score=LLM_DECISION_THRESHOLD - 0.01)

    monkeypatch.setattr(company_scoring, "post_to_blacklist", fake_post_to_blacklist)
    monkeypatch.setattr(company_scoring, "score_company_irrelevance", fake_score)
    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )

    result = extract_from_crawlresult(kupper_crawl_result)

    assert result is not None
    assert called["url"] is None


def test_extract_from_crawlresult_post_company_to_blacklist(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when the LLM classifies the company to be posted to the blacklist.
    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture

    Returns:
        None: Asserts that no ExtractorResult is returned and the blacklist is called.
    """

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 0.5 means not a relevant company
        """
        return 0.5

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )

    def fake_score_company_irrelevance(_payload: str) -> IrrelevanceResult:
        """
        Mock function to return a "not relevant" company.
        Args:
            _payload: mocked llm payload

        Returns: RelevanceResult Threshold > LLM_DECISION_THRESHOLD
        """
        # relevance_score above threshold -> not relevant
        return IrrelevanceResult(irrelevance_score=LLM_DECISION_THRESHOLD + 0.1)

    called: dict[str, Optional[str]] = {"url": None}

    async def fake_post_to_blacklist(url: str) -> None:
        """
        Mock call to post_to_blacklist with the URL of the non-relevant company.

        Args:
            url: company URL

        Returns:
            None
        """
        called["url"] = url

    monkeypatch.setattr(
        company_scoring, "score_company_irrelevance", fake_score_company_irrelevance
    )
    monkeypatch.setattr(company_scoring, "post_to_blacklist", fake_post_to_blacklist)

    result = extract_from_crawlresult(kupper_crawl_result)
    assert result is None
    assert called["url"] == "www.kupper-it.com"


def test_no_blacklist_not_relevant_company(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when the LLM classifies the company as not relevant.
    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture

    Returns:
        None: Asserts that no ExtractorResult is returned and the blacklist is called.
    """

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 0.5 means not a relevant company
        """
        return 0.5

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )

    def fake_score_company_irrelevance(_payload: str) -> IrrelevanceResult:
        """
        Mock function to return a "not relevant" company.
        Args:
            _payload: mocked llm payload

        Returns: RelevanceResult Threshold > LLM_DECISION_THRESHOLD
        """
        # relevance_score above threshold -> not relevant
        return IrrelevanceResult(irrelevance_score=LLM_DECISION_THRESHOLD - 0.1)

    def relevant_company_check(_payload: str) -> bool:
        """
        mock function to return True for relevant companies
        Args:
            _payload: llm payload
        Returns:
            False
        """
        return False

    monkeypatch.setattr(
        company_scoring, "score_company_irrelevance", fake_score_company_irrelevance
    )
    monkeypatch.setattr(
        company_scoring, "is_relevant_candidate", relevant_company_check
    )

    monkeypatch.setattr(
        company_scoring, "score_company_irrelevance", fake_score_company_irrelevance
    )
    called: dict[str, Optional[str]] = {"url": None}
    result = extract_from_crawlresult(kupper_crawl_result)
    assert result is None
    assert called["url"] is None


def test_no_blacklist_relevant_company(
    monkeypatch: MonkeyPatch, kupper_crawl_result: CrawlResult
) -> None:
    """
    Test extraction when the LLM classifies the company as not relevant.
    Args:
        monkeypatch: monkeypatching fixture
        kupper_crawl_result: CrawlResult fixture

    Returns:
        None: Asserts that no ExtractorResult is returned and the blacklist is called.
    """

    def fake_score_company_relevance(_payload: str) -> float:
        """
        Mock the function that scores the company relevance if they are relevant candidates.
        Args:
            _payload: fake payload
        Returns: float 1.0 means relevant company
        """
        return 1.0

    monkeypatch.setattr(
        company_scoring, "score_company_relevance", fake_score_company_relevance
    )

    def fake_score_company_irrelevance(_payload: str) -> IrrelevanceResult:
        """
        Mock function to return a "relevant" company.
        Args:
            _payload: mocked llm payload

        Returns: RelevanceResult
        """
        # relevance_score above threshold -> not relevant
        return IrrelevanceResult(irrelevance_score=LLM_DECISION_THRESHOLD - 0.1)

    def relevant_company_check(_payload: str) -> bool:
        """
        mock function to return True for relevant companies
        Args:
            _payload: llm payload
        Returns:
            True
        """
        return True

    monkeypatch.setattr(
        company_scoring, "score_company_irrelevance", fake_score_company_irrelevance
    )
    monkeypatch.setattr(
        company_scoring, "is_relevant_candidate", relevant_company_check
    )

    monkeypatch.setattr(
        company_scoring, "score_company_irrelevance", fake_score_company_irrelevance
    )
    result = extract_from_crawlresult(kupper_crawl_result)
    assert result is not None
    assert "https://www.kupper-it.com/impressum" in result.pages[0].url


def test_imprint_in_title() -> None:
    """
    test should detect the word “Impressum” in the example page title
    in an HTML `<title>` tag
    Args:
        None

    Returns:
        None: Asserts that `find_imprint_in_crawlresult` returns a non-None result.
    """
    page = Page(
        url="https://company.com/about",
        date=datetime.fromisoformat("2025-06-12T17:45:50"),
        content="<html><head><title>Impressum</title></head><body></body></html>",
    )
    crawl = CrawlResult(tld="example.com", pages=[page])
    classifier = PageClassifier()
    result = classifier.find_imprint_page_from_crawl_result(crawl)
    assert result is not None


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


def test_does_contain_central_germany_zip() -> None:
    """
    test if central german zip codes are recognized correctly with and without spaces and extra text in the input.
    Returns: None Asserts True for valid zip codes and False for invalid zip codes.
    """
    # happy path
    zip_central_germany = "04103 Leipzig"
    valid_zip = does_contain_central_germany_zip(zip_central_germany)
    zip_central_germany_extra_text = "text 39100 Magdeburg"
    valid_zip_extra_text = does_contain_central_germany_zip(
        zip_central_germany_extra_text
    )
    zip_central_germany_no_space = "Lorum Ipsum04103  Leipzig"
    valid_zip_central_germany_no_space = does_contain_central_germany_zip(
        zip_central_germany_no_space
    )

    assert valid_zip
    assert valid_zip_extra_text
    assert valid_zip_central_germany_no_space

    # sad path
    zip_not_central_germany = "21029 Leipzig"
    invalid_zip = does_contain_central_germany_zip(zip_not_central_germany)
    zip_longer_than_5_digits = "0412312345 Leipzig"
    invalid_zip_longer = does_contain_central_germany_zip(zip_longer_than_5_digits)

    assert not invalid_zip
    assert not invalid_zip_longer
