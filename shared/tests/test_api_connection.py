import logging
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from _pytest.logging import LogCaptureFixture
from requests.exceptions import ConnectionError, Timeout

from shared.constants import REQUEST_TIMEOUT
from shared.services.api_connection import (
    BASE_URL,
    delete_crawl_result,
    get_blacklist,
    get_crawl_result,
    get_extractor_result,
    post_crawl_result,
    post_extractor_result,
    post_to_blacklist,
    post_updater_result,
)


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.post")
async def test_post_crawl_result_success(mock_post: AsyncMock) -> None:
    """Test successful posting of a CrawlResult."""
    fake_response = MagicMock()
    fake_response.json.return_value = {"id": "123"}
    fake_response.raise_for_status.return_value = None
    mock_post.return_value = fake_response

    mock_crawl_result = AsyncMock()
    mock_crawl_result.model_dump.return_value = {"some": "data"}

    with patch(
        "shared.services.api_connection.ReferenceObject.model_validate",
        return_value="validated",
    ) as mock_validate:
        result = await post_crawl_result(mock_crawl_result)
        mock_post.assert_called_once()
        mock_validate.assert_called_once()
        assert result == "validated"


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.post", side_effect=Timeout("timeout"))
async def test_post_crawl_result_timeout(
    mock_post: AsyncMock, caplog: LogCaptureFixture
) -> None:
    """Test timeout handling when posting a CrawlResult."""
    caplog.set_level(logging.ERROR)
    mock_crawl_result = AsyncMock()
    mock_crawl_result.model_dump.return_value = {"some": "data"}

    with pytest.raises(Timeout):
        await post_crawl_result(mock_crawl_result)
    assert "Network error contacting" in caplog.text


@pytest.mark.asyncio
@patch(
    "shared.services.api_connection.requests.post",
    side_effect=ConnectionError("connection"),
)
async def test_post_crawl_result_connection_error(
    mock_post: AsyncMock, caplog: LogCaptureFixture
) -> None:
    """Test connection error handling when posting a CrawlResult."""
    caplog.set_level(logging.ERROR)
    mock_crawl_result = AsyncMock()
    mock_crawl_result.model_dump.return_value = {"some": "data"}

    with pytest.raises(ConnectionError):
        await post_crawl_result(mock_crawl_result)
    assert "Network error contacting" in caplog.text


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.get")
async def test_get_crawl_result_success(mock_get: AsyncMock) -> None:
    """Test successful fetching of a CrawlResult."""
    fake_response = MagicMock()
    fake_response.json.return_value = {"crawl": "ok"}
    mock_get.return_value = fake_response

    mock_reference = AsyncMock()
    mock_reference.id = "abc"

    with patch(
        "shared.services.api_connection.CrawlResult.model_validate",
        return_value="validated",
    ) as mock_validate:
        result = await get_crawl_result(mock_reference)
        mock_get.assert_called_once_with(
            f"{BASE_URL}/data/crawl_result/abc", timeout=REQUEST_TIMEOUT
        )
        assert result == "validated"
        mock_validate.assert_called_once()


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.delete")
async def test_delete_crawl_result_success(mock_delete: AsyncMock) -> None:
    """Test successful deletion of a CrawlResult."""
    mock_delete.return_value = MagicMock()
    mock_reference = AsyncMock()
    mock_reference.id = "xyz"

    await delete_crawl_result(mock_reference)
    mock_delete.assert_called_once_with(
        f"{BASE_URL}/data/crawl_result/xyz", timeout=REQUEST_TIMEOUT
    )


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.post")
async def test_post_extractor_result_success(mock_post: AsyncMock) -> None:
    """Test successful posting of an ExtractorResult."""
    fake_response = MagicMock()
    fake_response.json.return_value = {"id": "999"}
    mock_post.return_value = fake_response

    mock_extractor = AsyncMock()
    mock_extractor.model_dump.return_value = {"some": "data"}

    with patch(
        "shared.services.api_connection.ReferenceObject.model_validate",
        return_value="ref",
    ) as mock_validate:
        result = await post_extractor_result(mock_extractor)
        mock_post.assert_called_once()
        mock_validate.assert_called_once()
        assert result == "ref"


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.get")
async def test_get_extractor_result_success(mock_get: AsyncMock) -> None:
    """Test successful fetching of an ExtractorResult."""
    fake_response = MagicMock()
    fake_response.json.return_value = {"extractor": "result"}
    fake_response.raise_for_status.return_value = None
    mock_get.return_value = fake_response

    mock_reference = AsyncMock()
    mock_reference.id = "id123"

    with patch(
        "shared.services.api_connection.ExtractorResult.model_validate",
        return_value="validated",
    ) as mock_validate:
        result = await get_extractor_result(mock_reference)
        assert result == "validated"
        mock_validate.assert_called_once()


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.post")
async def test_post_updater_result_success(mock_post: AsyncMock) -> None:
    """Test successful posting of an UpdaterResult."""
    fake_response = MagicMock()
    fake_response.json.return_value = {"id": "updater123"}
    fake_response.raise_for_status.return_value = None
    mock_post.return_value = fake_response

    mock_updater = AsyncMock()
    mock_updater.model_dump.return_value = {"key": "value"}

    with patch(
        "shared.services.api_connection.ReferenceObject.model_validate",
        return_value="reference",
    ) as mock_validate:
        result = await post_updater_result(mock_updater)
        mock_post.assert_called_once()
        mock_validate.assert_called_once()
        assert result == "reference"


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.get")
async def test_get_blacklist_success(mock_get: AsyncMock) -> None:
    """Test for the GET blacklist endpoint when the blacklist is populated.

    Check if in case of the backend is returning a BlacklistResponse,
    then a populated set of the given URLs is returned.

    Args:
        mock_get: A mocked instance of requests.get

    Returns:
        None
    """
    fake_response = MagicMock()
    fake_response.json.return_value = {
        "urls": ["www.kupper-it.com", "www.sedenius.com"]
    }
    fake_response.raise_for_status.return_value = None
    mock_get.return_value = fake_response

    result = await get_blacklist()
    assert result == {"www.kupper-it.com", "www.sedenius.com"}


@pytest.mark.asyncio
@patch("shared.services.api_connection.requests.post")
async def test_post_to_blacklist_success(mock_post: AsyncMock) -> None:
    """Test for the POST blacklist endpoint.

    Args:
        mock_post: A mocked instance of requests.post

    Returns:
        None"""
    mock_post.return_value = MagicMock()

    company_url = "www.kupper-it.com"

    await post_to_blacklist(company_url)
    mock_post.assert_called_once()
    mock_post.assert_called_once_with(
        f"{BASE_URL}/data/blacklist",
        data=company_url,
        headers={"Content-Type": "text/plain"},
        timeout=REQUEST_TIMEOUT,
    )
