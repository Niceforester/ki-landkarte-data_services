import logging
from typing import Any, List, cast

from bs4 import BeautifulSoup
from lxml import etree, html

MANUAL_TAGS_TO_IGNORE: List[str] = [
    "script",
    "style",
    "noscript",
    "header",
    "footer",
    "nav",
    "form",
    "svg",
    "canvas",
    "iframe",
]


def extract_plaintext(raw_html: str) -> str:
    """Extracts visible plain text from raw HTML content.

    Attempts to extract readable text using `lxml`.
    Falls back to `BeautifulSoup` if `lxml` parsing fails.

    Args:
      raw_html: The raw HTML source code as a string.

    Returns:
      A cleaned plain-text string containing only visible content.
    """
    logging.info("Extracting plain-text from HTML has started...")
    try:
        return extract_plaintext_lxml(raw_html)
    except (etree.ParserError, ValueError):
        logging.error(
            "Failed to extract plain-text from HTML using `lxml`. Falling back to BeautifulSoup..."
        )
        plain_text_beautifulsoup = extract_plaintext_beautifulsoup(raw_html)
        logging.info("Extraction of plain-text using BeautifulSoup was successful")
        return plain_text_beautifulsoup


def extract_plaintext_lxml(raw_html: str) -> str:
    """Extracts visible plain text from HTML using lxml.

    Removes unwanted tags (e.g. scripts, styles, navigation) and returns
    the cleaned text content in a structured format.

    Args:
      raw_html: The raw HTML content.

    Returns:
      A plain-text version of the page content.

    Raises:
      etree.ParserError: If HTML parsing fails.
      ValueError: If the provided HTML cannot be processed.
    """
    logging.info("Extracting plain-text from HTML using lxml has started...")
    try:
        root = html.fromstring(raw_html)
    except (etree.ParserError, ValueError):
        logging.error("Failed to parse HTML with lxml")
        raise

    etree.strip_elements(root, MANUAL_TAGS_TO_IGNORE, with_tail=False)

    lines: List[str] = []
    for node in cast(List[Any], root.xpath("//body//text()")):
        if isinstance(node, (str, bytes)):
            stripped = node.strip()
            if stripped:
                lines.append(
                    stripped.decode() if isinstance(stripped, bytes) else stripped
                )
    result = "\n".join(lines)
    logging.info("Succesfully extracted %s lines of plain-text", len(lines))
    return result


def extract_plaintext_beautifulsoup(raw_html: str) -> str:
    """Extracts visible plain text from HTML using BeautifulSoup.

    Acts as a fallback parser when `lxml` fails.
    Removes unwanted tags and inserts line breaks after heading tags
    to improve readability.

    Args:
      raw_html: The raw HTML content.

    Returns:
      A cleaned plain-text version of the HTML content.
    """
    soup = BeautifulSoup(raw_html, "html.parser")

    for tag in soup(MANUAL_TAGS_TO_IGNORE):
        tag.decompose()

    # range for depth to insert a line break into the result after headings
    start = 1  # to read h1,
    stop = 6  # to read h1, h2, h3, h4, h5, h6

    for level in range(start, stop + 1):
        for tag in soup.find_all(f"h{level}"):
            tag.insert_after(soup.new_string("\n"))

    lines = [ln.strip() for ln in soup.get_text("\n").splitlines() if ln.strip()]
    result = "\n".join(lines)
    logging.info("Extraction of plain-text using BeautifulSoup was successful")
    return result
