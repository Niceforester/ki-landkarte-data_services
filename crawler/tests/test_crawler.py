import logging
from datetime import datetime
from typing import Any, List
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from _pytest.logging import LogCaptureFixture
from requests.exceptions import ConnectionError, HTTPError, RequestException, Timeout
from shared.models.crawl_request import CrawlRequest
from shared.models.crawl_results import CrawlResult
from shared.models.page import Page

from crawler.crawler.crawl import crawl
from crawler.crawler.visit_web import (
    allowed_by_meta,
    allowed_by_robots,
    find_links,
    get_html,
    robots_cache,
    validate,
)


def mock_response(url: str, *_: Any, **__: Any) -> MagicMock:
    """
    Gives a Mock HTML response for specific URLs
    """
    mock_html = f"<html><head><title>Mock page for {url}</title></head><body>Mock content</body></html>"
    mock_resp = MagicMock()
    mock_resp.raise_for_status = Mock()
    mock_resp.text = mock_html
    return mock_resp


@patch("crawler.crawler.visit_web.requests.get")
def test_crawl_mocked_requests(mock_get: AsyncMock) -> None:
    """Should fail if valid json does not produce a valid response.

    Args:
        mock_get: A mock override of the GET request

    Returns:
        None
    """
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


def test_crawl_empty() -> None:
    """Should fail if empty urls list returns a not empty result.

    Returns:
        None
    """
    # Tests the empty input
    test_data: CrawlRequest = CrawlRequest(urls=[])

    result = crawl(test_data)

    assert isinstance(result, list)
    assert len(result) == 0


def test_crawl_invalid_json() -> None:
    """Should fail if invalid json is accepted.

    Returns:
        None
    """
    # Tests the empty input
    result = crawl(CrawlRequest(urls=[]))

    assert isinstance(result, list)
    assert len(result) == 0


def test_validate() -> None:
    """Should fail if not exactly one valid link is found.

    Returns:
        None
    """
    # Tests the validation of the URLs
    # URL without http... or other protocol will not work
    test_data = ["https://example.com/", "www.invalid.com/", "foo"]

    result = validate(test_data)

    assert isinstance(result, list)
    assert len(result) == 1
    assert isinstance(result[0], str)
    assert result[0] == "https://example.com/"


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_mocked_requests(mock_get: AsyncMock) -> None:
    """Should fail if result is None on request success.

    Args:
        mock_get: A mock override of the GET request

    Returns:
        None
    """
    # Tests with a mocked requests. No internet connection
    mock_get.side_effect = mock_response

    url = "https://example.com/"
    result = get_html(url)

    assert result is not None
    assert result.url == url
    assert "Mock content" in result.content


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_timeout(mock_get: AsyncMock, caplog: LogCaptureFixture) -> None:
    """Should fail if result is not None on request timeout.

    Args:
        mock_get: A mock override of the GET request
        caplog: A LogCaptureFixture instance

    Returns:
        None
    """
    mock_get.side_effect = Timeout

    with caplog.at_level(logging.WARNING):
        result = get_html("https://timeout.com")

    assert "HTTPS request timeout for: https://timeout.com" in caplog.text

    assert result is None


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_connection_error(
    mock_get: AsyncMock, caplog: LogCaptureFixture
) -> None:
    """Should fail if result is not None on request error.

    Args:
        mock_get: A mock override of the GET request
        caplog: A LogCaptureFixture instance

    Returns:
        None
    """
    mock_get.side_effect = ConnectionError("Failed to connect")

    with caplog.at_level(logging.ERROR):
        result = get_html("https://example.com/connectionerror")

    assert (
        "Connection error fetching https://example.com/connectionerror" in caplog.text
    )

    assert result is None


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_http_error(mock_get: AsyncMock, caplog: LogCaptureFixture) -> None:
    """Should fail if result is not None on request error.

    Args:
        mock_get: A mock override of the GET request
        caplog: A LogCaptureFixture instance

    Returns:
        None
    """
    mock_err = MagicMock()
    mock_err.raise_for_status.side_effect = HTTPError(response=Mock(status_code=500))
    mock_get.return_value = mock_err

    with caplog.at_level(logging.ERROR):
        result = get_html("https://example.com/servererror")

    assert "HTTP error (500) for https://example.com/servererror" in caplog.text

    assert result is None


@patch("crawler.crawler.visit_web.requests.get")
def test_get_html_request_exception(
    mock_get: AsyncMock, caplog: LogCaptureFixture
) -> None:
    """Should fail if result is not None on request error.

    Args:
        mock_get: A mock override of the GET request.
        caplog: A LogCaptureFixture instance

    Returns:
          None
    """
    mock_get.side_effect = RequestException("Something went wrong")

    with caplog.at_level(logging.ERROR):
        result = get_html("https://example.com/requesterror")

    assert (
        "Unexpected request exception for https://example.com/requesterror"
        in caplog.text
    )
    assert result is None


def test_find_links() -> None:
    """Should fail if no links are found.

    Returns:
        None
    """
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


def mock_response_robots(*_: Any, **__: Any) -> MagicMock:
    """Gives a Mock robots.txt response

    Returns:
          MagicMock robots.txt response
    """

    mock_resp = MagicMock()
    mock_resp.text = (
        "User-agent: *\nDisallow: /private\n"
        """User-agent: "Mitteldeutsche-KI-Landkarte" \nAllow: /about"""
    )
    mock_resp.status_code = 200
    return mock_resp


@patch("crawler.crawler.visit_web.requests.get")
def test_allowed_by_robots(mock_get: MagicMock, caplog: LogCaptureFixture) -> None:
    """Tests that `allowed_by_robots` correctly evaluates URLs based on a mocked robots.txt response.

    Args:
        mock_get: A mock override of the GET request.
        caplog: A LogCaptureFixture instance

    Returns:
          None
    """
    mock_get.side_effect = mock_response_robots
    allowed_url: str = "https://www.example.com/about"
    result = allowed_by_robots(allowed_url)
    assert isinstance(result, bool)
    assert result is True
    assert robots_cache["https://www.example.com"] is not None

    forbidden_url: str = "https://www.example.com/private"
    result = allowed_by_robots(forbidden_url)
    assert result is False

    mock_get.assert_called_once_with(
        "https://www.example.com/robots.txt",
        timeout=5,
        verify=False,
        headers={"User-Agent": "Mitteldeutsche-KI-Landkarte"},
    )


def test_allowed_by_meta() -> None:
    """Tests that `allowed_by_meat` correctly evaluates URLs.

    Returns:
          None
    """
    nofollow = "nofollow"
    noindex = "noindex"
    page_not_allowed = Page(
        url="https://www.example.com",
        date=datetime(2001, 2, 3, 4, 5, 6),
        content="""<html><head><meta name="robots" content="noindex,nofollow" /></head><body>Mock content</body></html>""",
    )
    result = allowed_by_meta(page_not_allowed, nofollow)
    assert isinstance(result, bool)
    assert result is False
    result = allowed_by_meta(page_not_allowed, noindex)
    assert result is False

    page_no_meta = Page(
        url="https://www.example.com",
        date=datetime(2001, 2, 3, 4, 5, 6),
        content="""<html><head></head><body>Mock content</body></html>""",
    )
    result = allowed_by_meta(page_no_meta, nofollow)
    assert result is True

    page_allowed = Page(
        url="https://www.example.com",
        date=datetime(2001, 2, 3, 4, 5, 6),
        content="""<html><head><meta name="robots" content="all" /></head><body>Mock content</body></html>""",
    )
    result = allowed_by_meta(page_allowed, nofollow)
    assert result is True
    result = allowed_by_meta(page_allowed, noindex)
    assert result is True

    no_result = allowed_by_meta(page_allowed, "nomeaning")
    assert no_result is None
