from typing import List, Any, cast
from lxml import etree, html
from bs4 import BeautifulSoup
from shared.models.crawl_results import CrawlResult
from shared.models.page import Page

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
    """
    Attempts to extract visible plain text from raw HTML using lxml.
    Falls back to BeautifulSoup if lxml parsing fails.

    Args:
        raw_html str: The raw HTML content.

    Returns:
        Cleaned plain text content.
    """
    try:
        return extract_plaintext_lxml(raw_html)
    except (etree.ParserError, ValueError):
        return extract_plaintext_beautifulsoup(raw_html)


def extract_plaintext_lxml(raw_html: str) -> str:
    """
    Extracts visible plain text from HTML using lxml (fast and efficient).

    Args:
        raw_html str: The raw HTML content.

    Returns:
        Cleaned plain text.

    Raises:
        etree.ParserError, ValueError: If parsing fails.
    """
    root = html.fromstring(raw_html)
    etree.strip_elements(root, MANUAL_TAGS_TO_IGNORE, with_tail=False)

    lines: List[str] = []
    for node in cast(List[Any], root.xpath("//body//text()")):
        if isinstance(node, (str, bytes)):
            stripped = node.strip()
            if stripped:
                lines.append(
                    stripped.decode() if isinstance(stripped, bytes) else stripped
                )

    return "\n".join(lines)


def extract_plaintext_beautifulsoup(raw_html: str) -> str:
    """
    Extracts visible plain text from HTML using BeautifulSoup.
    Used as a fallback if lxml fails.

    Args:
        raw_html str: The raw HTML content.

    Returns:
        Cleaned plain text.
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
    return "\n".join(lines)


def find_imprint_in_crawlresult(crawl: CrawlResult) -> Page | None:
    """
    Check the whole CrawlResult given page for page and if imprint is found, return the related page or None.
     Args:
        raw_html str: Raw HTML content as string.

    Returns:
        imprint page or None if no Impressum found in CrawlResult.
    """
    for page in crawl.pages:  # check URL
        if "impressum" or "imprint" in page.url.lower():
            return page

    # alternatively use BeautifulSoup to analyze the headings, titles
    for page in crawl.pages:
        soup = BeautifulSoup(page.content, "html.parser")
        title = soup.title.string if soup.title and soup.title.string else ""
        headings = " ".join(h.get_text() for h in soup.find_all(["h1", "h2"]))
        # find id,class with imprint
        impressum = (
            soup.find(["section", "div"], id="impressum")
            or soup.find(["section", "div"], class_="impressum")
            or soup.find(["section", "div"], class_="Impressum")
        )

        impressum_text = ""
        if impressum:
            impressum_text = impressum.get_text()
        content = f"{title} {headings} {impressum_text}".lower()
        if "impressum" or "imprint" in content:
            return page

    return None
