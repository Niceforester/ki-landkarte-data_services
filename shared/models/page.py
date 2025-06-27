from datetime import datetime
from pydantic import BaseModel


# ==data models==
class Page(BaseModel):
    """
    represents single crawled web page

    Attributes:
        url: URL of page
        date: crawl date and time of page
        content: HTML content of page
    """

    url: str
    date: datetime
    content: str
