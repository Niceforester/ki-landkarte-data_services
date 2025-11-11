import logging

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
    """Extracts structured company data from a website crawl.

    Analyzes a full website crawl to identify the imprint page, extract text,
    and determine whether the company belongs to the Central Germany region.
    If a valid tax number and ZIP code are found, an `ExtractorResult` is
    returned; otherwise, the function returns None.

    Args:
      crawl: A `CrawlResult` object containing the top-level domain and
        all crawled pages of a website.

    Returns:
      An `ExtractorResult` object containing the extracted company data,
      or None if no imprint is found, the ZIP code is not from Central Germany,
      or no tax number could be extracted.

    Raises:
      Exception: If internal extraction or ID generation fails unexpectedly.
    """
    # check crawl for imprint
    # it`s not checked if imprint has any real relation with the company
    impressum_page = find_imprint_in_crawlresult(crawl)
    tld = crawl.tld
    if impressum_page is None:
        logging.warning(f"No impressum page found for crawl with TLD: {tld!r}")
        return None

    impressum_page_content = extract_plaintext(impressum_page.content)
    if not does_contain_central_germany_zip(impressum_page_content):
        logging.warning(
            f"Company with TLD: {tld!r} does not provide a Central Germany zip code"
        )
        return None

    tax_no = extract_tax_no(impressum_page_content)
    if tax_no is None:
        logging.warning(f"Company with TLD: {tld!r} does not provide any tax number")
        return None

    cid = get_company_id_by_tax_no(tax_no)
    if cid is None:
        logging.info(f"Company with tax no {tax_no!r} does not have a company ID")
        cid = generate_cid()
        logging.info(f"A new company ID {cid!r} for tax no: {tax_no!r} was created")

    extracted_pages = []
    # iterate through all searched subwebsites
    for page in crawl.pages:
        logging.info(f"Processing page {page.url!r}...")
        # remove HTML with lxml
        text_content = extract_plaintext(page.content)
        if text_content == "":
            logging.warning(
                f"Empty text for {page.url!r}, will not be part of ExtractorResult."
            )
            continue
        logging.info(f"Plain text for TLD: {tld!r} was extracted")

        # each subpage with own url, date and content is saved
        extracted_pages.append(
            # list of subpages in CrawlResult is getting expanded
            ExtractedPage(url=page.url, date=page.date, content=text_content)
        )
        logging.info(f"{len(extracted_pages)} extracted subpages were found and saved")
        logging.info(
            f"CrawlResult with Company ID: {cid!r} is returned from data extraction"
        )
    return ExtractorResult(
        cid=cid,
        tax_no=tax_no,
        pages=extracted_pages,
    )
