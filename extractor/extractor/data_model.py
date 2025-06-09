from dataclasses import dataclass
from typing import List


@dataclass
class Page:
    """A single web page."""

    url: str
    date: str
    html: str


@dataclass
class CrawlResult:
    """A single crawl result."""

    plain: str
    pages: List[Page]


@dataclass
class ExtractedPage:
    """Structured content from a crawled page."""

    url: str
    date: str
    content: str


@dataclass
class ExtractorResult:
    """Extraction result for spezific company and subdomains"""

    uid: str
    tax_no: str
    pages: List[ExtractedPage]
