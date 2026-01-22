import logging
from datetime import datetime
from typing import Final
from urllib.parse import urljoin, urlparse

import requests
import urllib3
import validators
from bs4 import BeautifulSoup, Tag
from requests.exceptions import ConnectionError, HTTPError, RequestException, Timeout
from robotexclusionrulesparser import RobotExclusionRulesParser
from shared.models.page import Page

robots_cache = {}
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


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
        # check content of request
        content_type = response.headers.get("Content-Type", "").lower()
        # only allow html-content
        if "text/html" not in content_type:
            logging.warning(
                f"Skipping non-HTML content from {url} (Content-Type: {content_type})"
            )
            return None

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
    """Checks if crawling is allowed by meta-tag.
    Takes "nofollow" or "noindex" to check if it is in the content of a robots-meta-tag

    Args:
        page: The page with meta-tag to check.
        check_for: "nofollow" or "noindex"
    Returns:
        True if there is no meta-tag or one ehich allows robots.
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
    for url in urls:
        if validators.url(url):
            urls_list_validated.append(url)
        else:
            logging.warning(f"URL {url} is not valid")
    # Do something with the invalid URLs? Feedback to the database?
    return urls_list_validated


def reduce_url(url: str) -> str | None:
    """Reduces url to scheme and hostname component to get the top-level-domain.

    Args:
      url: Url to reduce.

    Returns:
      str: Reduced url
      or None: No scheme or hostname in url
    """
    parsed_url = urlparse(url)
    if parsed_url.scheme and parsed_url.hostname:
        reduced_url = parsed_url.scheme + "://" + parsed_url.hostname
        return reduced_url
    logging.warning(f"Couldn't reduce {url}")
    return None


def find_links(page: Page) -> list[str]:
    """Extracts all hyperlinks from a given HTML page. Uses is_relevant_url to produce a relevant list of links.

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
    for link in soup.find_all("a", href=True):
        if isinstance(link, Tag):
            href = link.get("href")

            if not isinstance(href, str):
                logging.warning(
                    f"Link {href} is not valid: Found <a>-tag with non-string href"
                )
                continue
            if (
                href.startswith("#")
                or href.startswith("mailto:")
                or href.startswith("tel:")
                or href.startswith("javascript:")
            ):
                logging.info(f"Link {href} is not included: path is not of interest")
                continue
            # urljoin knows when its already how to combine, as long the url ends with a slash
            if not url.endswith("/"):
                url = url + "/"
            new_url = urljoin(url, href)

            if is_relevant_url(new_url):
                urls.add(new_url)

        else:
            logging.warning(
                f"Link {href} is not valid: Encountered non-tag element during link parsing"
            )

    return list(urls)


def is_relevant_url(url: str) -> bool:
    """Decides if url is relevant for crawling,
    by checking the format of the url, the length and way of the path
    and the file-format through endings.

    Args:
      url: Url to check

    Returns:
      bool: True if url is relevant

    Raises:
      Exception: If url could not be parsed to components
    """
    # Control how deep the path of an url can be
    max_path: int = 2

    try:
        parsed_url = urlparse(url)
        if (
            not parsed_url.scheme
            or not parsed_url.netloc
            or parsed_url.fragment
            or parsed_url.query
        ):
            logging.warning(f"Skipping malformed URL: {url}")
            return False
        path = parsed_url.path.strip("/")
    except Exception as e:
        logging.warning(f"Skipping malformed URL: {url} ({e})")
        return False

    if path.count("/") + 1 > max_path:
        return False

    blocked_paths = ("privacy", "cookie", "support", "help", "download")
    if any(bp in path.lower() for bp in blocked_paths):
        return False

    blocked_extensions = (
        ".pdf",
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".svg",
        ".zip",
        ".tar",
        ".gz",
        ".mp4",
        ".mp3",
        ".csv",
        ".json",
        ".xml",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
    )
    if any(path.endswith(ext) for ext in blocked_extensions):
        return False

    return True
