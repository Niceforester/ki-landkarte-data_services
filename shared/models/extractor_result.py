from typing import List

from pydantic import BaseModel

from shared.models.page import Page as ExtractedPage


class ExtractorResult(BaseModel):
    """
    Extraction result for specific company and subdomains

    Attributes:
      cid (str): Company ID of the company.
      tax_no (str): Tax number of the company.
      pages (list[Page]): A list of Page objects associated with the company.
          Refer to the Page class for details.
    """

    cid: str
    tax_no: str
    pages: List[ExtractedPage]
