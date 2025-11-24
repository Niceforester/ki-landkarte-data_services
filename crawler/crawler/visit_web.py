import logging
from datetime import datetime
from typing import Final
from urllib.parse import urljoin, urlparse

import requests
import validators
from bs4 import BeautifulSoup, Tag
from requests.exceptions import ConnectionError, HTTPError, RequestException, Timeout
from robotexclusionrulesparser import RobotExclusionRulesParser
from shared.models.page import Page

robots_cache = {}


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

    if not allowed_by_robots(url):
        logging.info(f"Skipping {url} due to robots.txt restrictions")
        return None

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
            if not allowed_by_meta(page, "noindex"):
                logging.info(f"Skipping {url} due to meta-tag restrictions")
                return None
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


def allowed_by_robots(url: str) -> bool:
    """Checks if crawling is allowed by robots.txt restrictions.
    Works with cache of parsed robots.txt responses.

    Args:
        url: The URL to check.

    Returns:
        True if the URL is allowed, False otherwise.

    Raises:
        Exception: If the robots.txt cannot be parsed and returns True.
    """
    ERROR_CODE: Final[int] = 400
    parsed = urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    logging.info(f"Starting to analyze {url} with robots.txt")
    if base_url not in robots_cache:
        robots_url = f"{base_url}/robots.txt"
        try:
            response = requests.get(
                robots_url,
                timeout=5,
                verify=False,
                headers={"User-Agent": "Mitteldeutsche-KI-Landkarte"},
            )
            if response.status_code < ERROR_CODE:
                text = response.text
                rp = RobotExclusionRulesParser()
                rp.parse(text)
                robots_cache[base_url] = rp
            else:
                return True
        except Exception:
            logging.info(f"Exception raised: {base_url}")
            return True

    rp = robots_cache.get(base_url)
    if rp is None:
        return True
    return rp.is_allowed("Mitteldeutsche-KI-Landkarte", url)


def allowed_by_meta(page: Page, check_for: str) -> bool | None:
    """Checks if crawling is allowed by meta tag.
    Takes "nofollow" or "noindex" to check if it is in the content of a robots-meta-tag

    Args:
        page: The page with meta tag to check.
        check_for: "nofollow" or "noindex"
    Returns:
        True if there is no meta tag or one ehich allows robots.
        False if "nofollow" or "noindex" is in the content of a robots-meta-tag.
        None if check_fot is not "nofollow" or "noindex"
    """
    if check_for in {"nofollow", "noindex"}:
        html = page.content
        soup = BeautifulSoup(html, "html.parser")
        meta = soup.find("meta", attrs={"name": "robots"})
        if not meta or not isinstance(meta, Tag) or "content" not in meta.attrs:
            return True

        content_attr = meta["content"]
        content = (
            content_attr if isinstance(content_attr, str) else " ".join(content_attr)
        )
        content = content.lower()

        if check_for in content:
            return False
        else:
            return True
    else:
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
    if not allowed_by_meta(page, "nofollow"):
        logging.info(f"No links from {page.url} due to meta-tag restrictions")
        return []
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
