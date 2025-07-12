from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Tag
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
    headers = {"User-Agent": "Mitteldeutsche-KI-Landkarte"}

    try:
        response = requests.get(url, headers=headers, timeout=2)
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


def find_links(page: Page) -> list[str]:
    """
    Gets all the links from a page. Collects them in a set, so there are no duplicates.
    :param page: Page to get links from
    :return: List of links
    """
    html = page.content
    url = page.url
    # Collection as a set, for no duplicates
    urls = set()

    soup = BeautifulSoup(html, "html.parser")
    for link in soup.find_all("a"):
        if isinstance(link, Tag):
            path = link.get("href")
            if isinstance(path, str):
                if path and path.startswith("/"):
                    path = urljoin(url, path)
                urls.add(path)
    return list(urls)
