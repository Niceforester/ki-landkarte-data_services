from pydantic import BaseModel
from typing import List
from shared.models.page import Page as ExtractedPage


class ExtractorResult(BaseModel):
    """
    Extraction result for specific company and subdomains
    """

    cid: str
    tax_no: str
    pages: List[ExtractedPage]
