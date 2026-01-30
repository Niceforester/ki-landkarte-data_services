import logging

from shared.address_recognition import address_recognition
from shared.llm.instances.mistral_api import MistralLlmInstance
from shared.models.crawl_results import CrawlResult
from shared.models.extractor_result import ExtractorResult
from shared.models.page import Page
from shared.page_classifier import PageClassifier

from extractor.extractor.company_id_extraction import get_company_id_by_tax_no
from extractor.extractor.company_scoring import (
    is_blacklist_candidate,
    is_relevant_candidate,
    send_to_blacklist,
)

from .extract_utility import (
    does_contain_central_germany_zip,
    extract_tax_no,
    generate_cid,
)
from .parser import extract_plaintext


def extract_from_crawlresult(
    crawl: CrawlResult, llm_instance: MistralLlmInstance
) -> ExtractorResult | None:
    """Extracts structured company data from a website crawl.

    Analyzes a full website crawl to identify the imprint page, extract text,
    and determine whether the company belongs to the Central Germany region.
    If a valid tax number and ZIP code are found and a LLM model filtered out
    irrelevant companies, an `ExtractorResult` is
    returned; otherwise, the function returns None.

    Args:
      crawl: A `CrawlResult` object containing the top-level domain and
        all crawled pages of a website.
      llm_instance: A `MistralLlmInstance` object containing the LLM

    Returns:
      An `ExtractorResult` object containing the extracted company data,
        or None if no imprint is found, the ZIP code is not from Central Germany,
        no tax number could be extracted, or a LLM model filtered out
        the company as irrelevant.

    Raises:
      Exception: If internal extraction or ID generation fails unexpectedly.
    """
    # check crawl for imprint
    page_classifier = PageClassifier()
    extracted_pages = extract_pages(crawl)
    # it`s not checked if imprint has any real relation with the company
    imprint_page = page_classifier.find_imprint_page_from_crawl_result(crawl)
    tld = crawl.tld

    if imprint_page is None:
        logging.warning(f"No imprint page found for crawl with TLD: {tld!r}")
        return None

    imprint_page_content = extract_plaintext(imprint_page.content)
    tax_no = extract_tax_no(imprint_page_content)
    if tax_no is None:
        logging.warning(
            f"Company with TLD: {tld!r} does not contain any tax number and will be sent to blacklist"
        )
        send_to_blacklist(tld)
        return None

    # extract contact information (like zip) with llm instance
    contact = address_recognition(imprint_page_content, llm_instance)
    # check if the zip of the imprint page is located in central germany
    if not does_contain_central_germany_zip(contact):
        logging.warning(
            f"Company with TLD: {tld!r} does not contain Central Germany zip code"
        )
        return None

    cid = get_company_id_by_tax_no(tax_no)
    if not cid:
        cid = generate_cid()
        logging.info(f"A new company ID {cid!r} for tax no: {tax_no!r} was created")
        if is_blacklist_candidate(extracted_pages):
            send_to_blacklist(tld)
            return None

        if not is_relevant_candidate(extracted_pages):
            return None

    return ExtractorResult(
        cid=cid,
        tax_no=tax_no,
        pages=extracted_pages,
    )


def extract_pages(crawl: CrawlResult) -> list[Page]:
    """Extracts text from a list of pages and saves them in a list of Pages.
    Args:
        crawl: CrawlResult object
    Returns:
        list of Pages
    """
    extracted_pages = []
    for page in crawl.pages:
        logging.info(f"Processing page {page.url!r}...")
        # remove HTML with lxml
        text_content = extract_plaintext(page.content)
        if text_content == "":
            logging.warning(
                f"Empty text for {page.url!r}, will not be part of ExtractorResult."
            )
            continue
        # each subpage with own url, date and content is saved
        extracted_pages.append(
            # list of subpages in CrawlResult is getting expanded
            Page(url=page.url, date=page.date, content=text_content)
        )
    logging.info(f"Plain text for TLD: {crawl.tld!r} was extracted")
    logging.info(f"{len(extracted_pages)} extracted subpages were found")
    return extracted_pages
