from shared.models.crawl_results import CrawlResult
from shared.models.page import Page as ExtractedPage
from shared.models.extractor_result import ExtractorResult
from .parser import extract_plaintext, find_imprint_in_crawlresult
from .extract_utility import (
    generate_cid,
    extract_tax_no,
    does_contain_central_germany_zip,
)
from extractor.extractor.company_id_extraction import get_company_id_by_tax_no


def extract_from_crawlresult(crawl: CrawlResult) -> ExtractorResult | None:
    """
    Extracts structured data from a CrawlResult if it's a middle german company and returns an ExtractorResult if the imprint page has a central germany zip code, or None otherwise.

     Args:
        crawl: full crawl of a website including all visited pages

    Returns:
        populated ExtractorResult if the imprint page has a central germany zip code, or None otherwise.
    """

    # check crawl for imprint
    # it`s not checked if imprint has any real relation with the company
    impressum_page = find_imprint_in_crawlresult(crawl)

    if impressum_page is None:
        return None

    impressum_page_content = extract_plaintext(impressum_page.content)
    if not does_contain_central_germany_zip(impressum_page_content):
        # return None for not middle german websites
        return None

    tax_no = extract_tax_no(impressum_page_content)
    if tax_no is None:
        return None

    cid = get_company_id_by_tax_no(tax_no)
    if cid is None:
        cid = generate_cid()

    extracted_pages = []
    # iterate through all searched subwebsites
    for page in crawl.pages:
        # remove HTML with lxml
        text_content = extract_plaintext(page.content)

        # each subpage with own url, date and content is saved
        extracted_pages.append(
            # list of subpages in CrawlResult is getting expanded
            ExtractedPage(url=page.url, date=page.date, content=text_content)
        )
    return ExtractorResult(
        cid=cid,
        tax_no=tax_no,
        pages=extracted_pages,
    )
