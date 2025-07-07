import requests
from requests.exceptions import Timeout, ConnectionError, HTTPError, RequestException
import logging
from shared.models.page import Page
from datetime import datetime
import validators

logger = logging.getLogger(__name__)


def get_html(url) -> Page | None:
    """
    Get html from url. Returns Page with url, date and html(str). Using requests library.
    Return nothing and errormessage when the request fails.
    :param url: URL to crawl
    :return: Page or None
    """
    try:
        response = requests.get(url, timeout=2)
        response.raise_for_status()
        if response.text:
            page = Page(
                url=url,
                date=datetime.today(),
                content=response.text,
            )
            return page
    except Timeout:  # Timeout-Handling after 20s
        logger.warning(f"HTTPS request timeout for: {url}")
    except ConnectionError:
        logger.error(f"Connection error fetching {url}")
    except HTTPError as e:
        logger.error(f"HTTP error ({e.response.status_code}) for {url}")
    except RequestException as e:
        logger.exception(f"Unexpected request exception for {url}: {e}")
    except Exception as e:
        logger.exception(f"Unexpected general error for {url}: {e}")

    return None


def validate(urls: list[str]) -> list[str]:
    """
    Validates the syntax of a list of URLs.
    Gives back a list of valid URLs.
    :param urls: List of URLs to validate
    :return: List of valid URLs
    """
    urls_list_validated: list[str] = []
    # check the url syntax and put it in a list of validated URLs
    for url in urls:
        if validators.url(url):
            urls_list_validated.append(url)
    # Do something with the invalid URLs? Feedback to the database?
    return urls_list_validated
