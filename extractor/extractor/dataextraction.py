from extractor.extractor.data_model import CrawlResult, ExtractorResult, ExtractedPage
from extractor.extractor.parser import extract_plaintext
from extractor.extractor.extract_utility import (
    generate_cid,
    generate_tax_no,
    contains_mitteldeutschland_plz,
)


def extract_from_crawlresult(crawl: CrawlResult) -> ExtractorResult:
    """Extracts structured data from a CrawlResult if it's a middle german company."""
    extracted_pages = []
    all_text = " ".join(page.html for page in crawl.pages)

    is_impressum = any(
        "impressum" in page.url.lower()  # covers ower and uppercase
        for page in crawl.pages
    )
    # Mitteldeutschland test todo: nicht so lassen kein wirklicher Typ
    if is_impressum:  # nur wenn Referez auf ein Impressum ist abfragen
        if not contains_mitteldeutschland_plz(
            all_text
        ):  # default return for not middle german websites
            return ExtractorResult(uid="false", tax_no="false", pages=[])
    # iterate through all searched subwebsites
    for page in crawl.pages:
        # remove Html Syntax
        text_content = extract_plaintext(page.html)
        # each subpage with own url, date and content is safed
        extracted_pages.append(
            ExtractedPage(url=page.url, date=page.date, content=text_content)
        )
    # Endresult of Extractor Service
    return ExtractorResult(
        uid=generate_cid(),
        # tax number is selected from plain Text
        tax_no=generate_tax_no(all_text),
        pages=extracted_pages,
    )
