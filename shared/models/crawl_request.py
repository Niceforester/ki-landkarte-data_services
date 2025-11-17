from typing import List

from pydantic import BaseModel


class CrawlRequest(BaseModel):
    """
    represents list of urls for crawler

    Attributes:
        urls: list of urls
    """

    urls: List[str]
