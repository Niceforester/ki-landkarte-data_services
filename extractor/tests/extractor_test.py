from unittest.mock import patch

import json


from extractor.extractor.data_extraction import extract_from_crawlresult
from shared.models.crawl_results import CrawlResult
from shared.models.page import Page
from extractor.extractor.parser import extract_plaintext
import extractor.extractor.parser as parser_fail
from lxml.etree import ParserError
from extractor.extractor.parser import find_imprint_in_crawlresult
from extractor.extractor.data_extraction import extract_tax_no
from extractor.extractor.extract_utility import does_contain_central_germany_zip


def test_extract_from_crawlresult_with_valid_data():
    """
    Test extraction from a valid CrawlResult that includes
    an imprint page and a central german postal code.
    Args:
        None

    Returns:
        None: Asserts expected values from extracted result.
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

    crawl = CrawlResult(
        tld="www.kupper-it.com",
        pages=[
            Page(
                url="https://www.kupper-it.com/impressum",
                date="2025-06-12T17:45:50",
                content=html,
            )
        ],
    )

    result = extract_from_crawlresult(crawl)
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
def test_extract_from_crawlresult_with_cid(get_company_id_by_tax_no):
    """
    Test extraction from a valid CrawlResult that includes
    an imprint page and a central german postal code.s
    Args:
        None

    Returns:
        None: Asserts expected values from extracted result.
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

    get_company_id_by_tax_no.return_value = "123"

    crawl = CrawlResult(
        tld="www.kupper-it.com",
        pages=[
            Page(
                url="https://www.kupper-it.com/impressum",
                date="2025-06-12T17:45:50",
                content=html,
            )
        ],
    )

    result = extract_from_crawlresult(crawl)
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
def test_extract_from_crawlresult_without_cid(get_company_id_by_tax_no, generate_cid):
    """
    Test extraction from a valid CrawlResult that includes
    an imprint page and a central german postal code.s
    Args:
        None

    Returns:
        None: Asserts expected values from extracted result.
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

    get_company_id_by_tax_no.return_value = None
    generate_cid.return_value = "123"

    crawl = CrawlResult(
        tld="www.kupper-it.com",
        pages=[
            Page(
                url="https://www.kupper-it.com/impressum",
                date="2025-06-12T17:45:50",
                content=html,
            )
        ],
    )

    result = extract_from_crawlresult(crawl)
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


def test_imprint_in_title():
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
        date="2025-06-12T17:45:50",
        content="<html><head><title>Impressum</title></head><body></body></html>",
    )
    crawl = CrawlResult(tld="example.com", pages=[page])
    result = find_imprint_in_crawlresult(crawl)
    assert result is not None


def test_imprint_in_headings():
    """
    tests if “Impressum” is found in HTML headings tags
    Args:
        None

    Returns:
        None: Asserts that `find_imprint_in_crawlresult` returns a non-None result.
    """
    page = Page(
        url="https://kupper.com/about",
        date="2025-06-12T17:45:50",
        content="<html><body><h1>Unser Impressum</h1></body></html>",
    )
    crawl = CrawlResult(tld="example.com", pages=[page])
    assert crawl
    result = find_imprint_in_crawlresult(crawl)
    assert result is not None


def test_extract_plaintext_lxml_path():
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


def test_extract_plaintext_bs4_fallback(monkeypatch):
    """
    test the fallback to BeautifulSoup by making lxml raise ParserError
    Args:
        monkeypatch monkeyPatch: used to simulate parser failure.

    Returns:
        None: Asserts that BeautifulSoup fallback works correctly.
    """

    def raise_error(*_a, **_kw):
        """
        function to raise ParserError in lxml.html.fromstring
        Args *_a, **_kw: ignored arguments.
        Return: None just assert extracted text is 'Fallback'
        """
        raise ParserError("forced error")

    # set lxml fast path to cause ParserError
    # and fallback to BeautifulSoup
    monkeypatch.setattr(parser_fail.html, "fromstring", raise_error)

    broken_html = "<html><body><h1>Fallback</h1><script>"
    assert extract_plaintext(broken_html) == "Fallback"


def test_extract_correct_tax_no():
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


def test_does_contain_central_germany_zip():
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


def mock_crawlresult(tld="example.com"):
    """
    Creates a valid serialized CrawlResult object.
    """
    return json.dumps(
        {
            "tld": tld,
            "pages": [
                {
                    "url": f"https://{tld}",
                    "date": "2025-06-12T17:45:50",
                    "content": "<html>Example</html>",
                },
                {
                    "url": f"https://{tld}/about",
                    "date": "2025-06-12T17:45:50",
                    "content": "<html>About</html>",
                },
            ],
        }
    )


def mock_post_success(endpoint, data):
    """
    Simulates a successful post returning a reference string.
    """
    return f"ref_for_{endpoint}"


def mock_post_fail(endpoint, data):
    """
    Simulates a failed post.
    """
    raise Exception(f"POST failed for {endpoint}")
