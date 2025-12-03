from datetime import datetime

from shared.models.crawl_results import CrawlResult
from shared.models.extractor_result import ExtractorResult
from shared.models.page import Page
from shared.page_classifier import PageClassifier

classifier = PageClassifier()


def test_classify_url_regex() -> None:
    """Happy path for rule-based URL classification.
    Sad path for rule-based classification (no pattern hit).
    Asserts that each sample URL maps to the expected category.

    Returns:
        None
    """
    # happy path for rule-based classification
    pages = {
        "https://firma.com/career": "career",
        "https://firma.org/blog": "news",
    }
    for url, expected in pages.items():
        label = classifier.classify_url_regex(url)
        assert label == expected
    # sad path for rule-based classification (no pattern hit)
    url = "https://example.com/service"
    label = classifier.classify_url_regex(url)
    assert label is None


def test_find_main_page() -> None:
    """Should fail if there is no main page

    Returns: None
    """
    url_list = [
        "https://www.example.com/index",
        "https://www.example.com/impressum",
        "https://www.job.example.com/impressum",
    ]
    main_page = classifier.find_main_page(url_list)

    assert main_page is not None
    assert main_page == "https://www.example.com"

    empty_url_list: list[str] = []
    no_main_page = classifier.find_main_page(empty_url_list)
    assert no_main_page is None


def test_find_contact_page_from_extractor_result() -> None:
    """Should fail if there is no contact page

    Returns:
        None
    """
    mock_pages = [
        Page(
            url="https://www.example.com/impressum",
            date=datetime.today(),
            content="Impressum",
        ),
        Page(
            url="https://www.example.com/",
            date=datetime.today(),
            content="Kontaktieren sie uns!",
        ),
    ]

    extractor_mock = ExtractorResult(cid="111", tax_no="222", pages=mock_pages)
    contact_page = classifier.find_contact_page_from_extractor_result(extractor_mock)
    assert contact_page is not None
    assert contact_page.url == "https://www.example.com/impressum"

    extractor_mock.pages = []
    contact_page = classifier.find_contact_page_from_extractor_result(extractor_mock)
    assert contact_page is None


def test_score_page() -> None:
    """Tests the score system that is used in find_contact_page_from_extractor_result()

    Returns:
        None
    """
    good_page = Page(
        url="https://www.example.com/impressum",
        date=datetime.today(),
        content="Impressum",
    )
    bad_page = Page(
        url="https://www.example.com/interessum",
        date=datetime.today(),
        content="Unsere Interessen sind vielfältig",
    )
    no_page = Page(url="", date=datetime.today(), content="")

    url_weighted = {
        "impressum": 10,
        "imprint": 10,
        "kontakt": 6,
        "unternehmen": 5,
        "about": 4,
        "about-us": 4,
        "company": 4,
        "index": 4,
    }
    content_keywords = [
        "imprint",
        "impressum",
        "Straße",
        "str.",
        "telefon",
        "email",
        "postfach",
        "kontakt",
    ]
    score_high = classifier.score_page(good_page, url_weighted, content_keywords)
    score_low = classifier.score_page(bad_page, url_weighted, content_keywords)
    assert score_high > score_low

    score_none = classifier.score_page(no_page, url_weighted, content_keywords)
    assert score_none == 0


# test extractor methods for imprint search


def test_imprint_in_headings() -> None:
    """Tests if “Impressum” is found in HTML headings tags.

    Returns:
        None
    """
    page = Page(
        url="https://kupper.com/about",
        date=datetime.fromisoformat("2025-06-12T17:45:50"),
        content="<html><body><h1>Unser Impressum</h1></body></html>",
    )
    crawl = CrawlResult(tld="example.com", pages=[page])
    assert crawl
    result = PageClassifier().find_imprint_page_from_crawl_result(crawl)
    assert result is not None


def test_imprint_in_title() -> None:
    """Test should detect the word “Impressum” in the example page title
    in an HTML `<title>` tag.

    Returns:
        None
    """
    page = Page(
        url="https://company.com/about",
        date=datetime.fromisoformat("2025-06-12T17:45:50"),
        content="<html><head><title>Impressum</title></head><body></body></html>",
    )
    crawl = CrawlResult(tld="example.com", pages=[page])
    result = PageClassifier().find_imprint_page_from_crawl_result(crawl)
    assert result is not None
