import logging
from datetime import datetime
from urllib.parse import urljoin

import requests
import validators
from bs4 import BeautifulSoup, Tag
from requests.exceptions import ConnectionError, HTTPError, RequestException, Timeout
from shared.models.page import Page


def get_html(url: str) -> Page | None:
    """Fetches the HTML content from a given URL using the `requests` library.

    Args:
        url: The URL to crawl.

    Returns:
        A `Page` object containing the URL, fetch date, and HTML content if successful.
        Returns `None` if the request fails.

    Raises:
        Timeout: If the HTTP request times out.
        ConnectionError: If the connection to the server fails.
        HTTPError: If the server responds with an error status code.
        RequestException: For unexpected errors raised by the `requests` library.
        Exception: For any other unhandled exceptions.
    """
    headers = {"User-Agent": "Mitteldeutsche-KI-Landkarte"}
    logging.info("Crawling " + url)
    try:
        response = requests.get(url, headers=headers, timeout=2)
        response.raise_for_status()
        if response.text:
            page = Page(
                url=url,
                date=datetime.today(),
                content=response.text,
            )
            logging.info("Crawled " + page.url)
            return page
    except Timeout:  # Timeout-Handling after 20s
        logging.warning(f"HTTPS request timeout for: {url}")
    except ConnectionError:
        logging.error(f"Connection error fetching {url}")
    except HTTPError as e:
        logging.error(f"HTTP error ({e.response.status_code}) for {url}")
    except RequestException as e:
        logging.error(f"Unexpected request exception for {url}: {e}")
    except Exception as e:
        logging.error(f"Unexpected general error for {url}: {e}")
    logging.warning("Nothing was returned for " + url)
    return None


def validate(urls: list[str]) -> list[str]:
    """Validates the syntax of URLs and returns only the valid ones.

    Args:
        urls: A list of URLs to validate.

    Returns:
        A list containing only valid URLs.
    """
    urls_list_validated: list[str] = []
    # check the url syntax and put it in a list of validated URLs
    logging.info(f"URL list: {len(urls)}")
    for url in urls:
        if validators.url(url):
            urls_list_validated.append(url)
        else:
            logging.warning(f"URL {url} is not valid")
    # Do something with the invalid URLs? Feedback to the database?
    logging.info(f"validated URL list: {len(urls_list_validated)}")
    return urls_list_validated


def find_links(page: Page) -> list[str]:
    """Extracts all hyperlinks from a given HTML page.

    Args:
        page: A `Page` object containing the HTML content and base URL.

    Returns:
        A list of absolute URLs found in the page.
    """
    html = page.content
    url = page.url
    # Collection as a set, for no duplicates
    urls = set()
    logging.info("Collecting links from " + url)
    soup = BeautifulSoup(html, "html.parser")
    for link in soup.find_all("a"):
        if isinstance(link, Tag):
            path = link.get("href")
            if isinstance(path, str):
                if path and path.startswith("/"):
                    logging.info(f"Valid link path: {path!r} was added from " + url)
                    path = urljoin(url, path)
                else:
                    logging.warning(
                        f"Link {path} is not valid: Found <a> tag with empty href"
                    )
                urls.add(path)
            else:
                logging.warning(
                    f"Link {path} is not valid: Found <a> tag with non-string href"
                )
        else:
            logging.warning(
                f"Link {path} is not valid: Encountered non-Tag element during link parsing"
            )

    return list(urls)
