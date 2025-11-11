from typing import List
from unittest.mock import patch, MagicMock, Mock

from crawler.crawler.crawl import crawl
from crawler.crawler.visit_web import get_html, validate, find_links
from shared.models.crawl_request import CrawlRequest
from shared.models.crawl_results import CrawlResult
from shared.models.page import Page

from datetime import datetime
import json
from requests.exceptions import Timeout, ConnectionError, HTTPError, RequestException
import logging


def mock_response(url, *args, **kwargs):
    """
    Gives a Mock HTML response for specific URLs
    """
    mock_html = f"<html><head><title>Mock page for {url}</title></head><body>Mock content</body></html>"
    mock_resp = MagicMock()
    mock_resp.text = mock_html
    return mock_resp


@patch("crawler.crawler.visit_web.requests.get")
def test_crawl_mocked_requests(mock_get):
    # Tests with a mocked requests. No internet connection
    mock_get.side_effect = mock_response
    test_data: CrawlRequest = CrawlRequest(
        urls=["https://example.com/", "https://example2.com/"]
    )
    result: List[CrawlResult] = crawl(test_data)

    assert isinstance(result, list)
    assert isinstance(result[0], CrawlResult)
    assert len(result) == len(test_data.urls)

    crawl_result = result[0]
    # Check the top-level domain
    assert crawl_result.tld == "https://example.com/"
    # Check pages
    for page in crawl_result.pages:
        # Check the URL
        assert isinstance(page.url, str)
        assert "https://example.com/" in page.url
        # Check the date of the crawl
        assert page.date is not None
        now = datetime.today()
        assert abs((now - page.date).total_seconds()) < 5
        # Check if Mock-HTML was returned
        assert isinstance(page.content, str)
        assert "Mock content" in page.content


def test_crawl_empty():
    # Tests the empty input
    test_data: CrawlRequest = CrawlRequest(urls=[])

    result = crawl(test_data)

    assert isinstance(result, list)
    assert len(result) == 0


def test_validate():
    # Tests the validation of the URLs
    # URL without http... or other protocol will not work
    test_data = ["https://example.com/", "www.invalid.com/", "foo"]

    result = validate(test_data)

    assert isinstance(result, list)
    assert len(result) == 1
    assert isinstance(result[0], str)
    assert result[0] == "https://example.com/"


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_mocked_requests(mock_get):
    # Tests with a mocked requests. No internet connection
    mock_get.side_effect = mock_response

    url = "https://example.com/"
    result = get_html(url)

    assert result is not None
    assert result.url == url
    assert "Mock content" in result.content


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_timeout(mock_get, caplog):
    mock_get.side_effect = Timeout

    with caplog.at_level(logging.WARNING):
        result = get_html("https://timeout.com")

    assert "HTTPS request timeout for: https://timeout.com" in caplog.text

    assert result is None


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_connection_error(mock_get, caplog):
    mock_get.side_effect = ConnectionError("Failed to connect")

    with caplog.at_level(logging.ERROR):
        result = get_html("https://example.com/connectionerror")

    assert (
        "Connection error fetching https://example.com/connectionerror" in caplog.text
    )

    assert result is None


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_http_error(mock_get, caplog):
    mock_err = MagicMock()
    mock_err.raise_for_status.side_effect = HTTPError(response=Mock(status_code=500))
    mock_get.return_value = mock_err

    with caplog.at_level(logging.ERROR):
        result = get_html("https://example.com/servererror")

    assert "HTTP error (500) for https://example.com/servererror" in caplog.text

    assert result is None


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_request_exception(mock_get, caplog):
    mock_get.side_effect = RequestException("Something went wrong")

    with caplog.at_level(logging.ERROR):
        result = get_html("https://example.com/requesterror")

    assert (
        "Unexpected request exception for https://example.com/requesterror"
        in caplog.text
    )
    assert result is None


def test_find_links():
    test_data: Page = Page(
        url="https://www.example.com",
        date=datetime(2001, 2, 3, 4, 5, 6),
        content="""<a href="https://www.example.com/impressum">Impressum</a>
                            <a href="/news">News</a> 
                            <a href="/news">News</a> 
                            <a href="/news">News</a> 
                            <a href="invalid">Invalid</a> """,
    )
    urls = find_links(test_data)
    assert isinstance(urls, list)

    # Check if there are no duplicates
    urls_set = set(urls)
    assert len(urls_set) == len(urls)

    assert "https://www.example.com/impressum" in urls
    assert "https://www.example.com/news" in urls
    assert "invalid" in urls


def mock_crawler_output(urls):
    """
    Returns mocked crawler output as JSON list.
    Each entry mimics a CrawlResult's serialized form.
    """
    return json.dumps([{"url": url, "html": f"<html>{url}</html>"} for url in urls])


def mock_post_success(endpoint, data):
    """
    Returns a fake API reference ID.
    """
    return f"ref_for_{data['url']}"


def mock_post_fail(endpoint, data):
    """
    Simulates a failed upload.
    """
    raise Exception(f"Upload failed for {data['url']}")
