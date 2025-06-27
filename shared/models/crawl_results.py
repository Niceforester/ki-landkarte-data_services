from pydantic import BaseModel
from typing import List

from shared.models.page import Page


class CrawlResult(BaseModel):
    """
    represents the result of a crawl
    Attributes:
        tld: top-level domain the crawl performed on
        pages: list of crawled pages
    """

    tld: str
    pages: List[Page]
