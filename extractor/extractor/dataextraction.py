from extractor.extractor.data_model import CrawlResult, ExtractorResult, ExtractedPage
from .parser import extract_plaintext, crawlresult_find_impressum
from .extract_utility import (
    generate_cid,
    generate_tax_no,
    contains_mitteldeutschland_plz,
)


def extract_from_crawlresult(crawl: CrawlResult) -> ExtractorResult:
    """Extracts structured data from a CrawlResult if it's a middle german company."""
    extracted_pages = []
    all_text = " ".join(page.html for page in crawl.pages)

    if crawlresult_find_impressum(
        crawl
    ):  # check all for craled Impressum attention: no check if impressum has any real relation with the other sites
        if not contains_mitteldeutschland_plz(
            all_text
        ):  # default return for not middle german websites
            return ExtractorResult(
                cid="not Mitteldeutschland",
                tax_no="not Mitteldeutschland",
                pages=[],
            )

        # iterate through all searched subwebsites
        for page in crawl.pages:
            # remove Html Syntax
            text_content = extract_plaintext(page.html)
            # each subpage with own url, date and content is safed
            extracted_pages.append(
                # list of subpages in crawlresult
                ExtractedPage(url=page.url, date=page.date, content=text_content)
            )
        return ExtractorResult(
            cid=generate_cid(),
            # tax number is selected from plain Text not "generated"
            tax_no=generate_tax_no(all_text),
            pages=extracted_pages,
        )
    # Endresult of Extractor Service

    else:
        return ExtractorResult(cid="no_impressum", tax_no="no_impressum", pages=[])
