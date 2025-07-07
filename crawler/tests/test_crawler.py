from unittest.mock import patch, MagicMock, Mock

from crawler.crawler.crawl import crawl
from datetime import datetime
import json

from crawler.crawler.visit_web import get_html, validate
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
    urls_list = {"urls": ["https://example.com/", "https://example2.com/"]}
    test_data = json.dumps(urls_list)
    result = crawl(test_data)

    assert isinstance(result, list)
    assert isinstance(result[0], str)
    assert len(result) == len(urls_list["urls"])

    result_dict = json.loads(result[0])

    # Check the top-level domain
    assert result_dict["tld"] == "https://example.com/"
    # Check pages
    for page in result_dict["pages"]:
        # Check the URL
        assert isinstance(page["url"], str)
        assert "https://example.com/" in page["url"]
        # Check the date of the crawl
        assert "date" in page
        page_date = datetime.fromisoformat(page["date"])
        now = datetime.today()
        assert abs((now - page_date).total_seconds()) < 5
        # Check if Mock-HTML was returned
        assert isinstance(page["content"], str)
        assert "Mock content" in page["content"]


def test_crawl_empty():
    # Tests the empty input
    test_data = """{
        "urls": []}"""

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
