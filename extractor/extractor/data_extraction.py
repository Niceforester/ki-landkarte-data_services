import asyncio
import json
import logging
from typing import List

from shared.address_recognition import address_recognition
from shared.constants import LLM_DECISION_THRESHOLD, LLM_PAYLOAD_LENGTH
from shared.llm.instances.mistral_api import MistralLlmInstance
from shared.llm.page_selection import create_payload
from shared.llm.prompt_builder import PromptFactory
from shared.models.crawl_results import CrawlResult
from shared.models.extractor_result import ExtractorResult
from shared.models.irrelevance_result import IrrelevanceResult
from shared.models.llm_task import LLMTask
from shared.models.page import Page
from shared.page_classifier import PageClassifier
from shared.services.api_connection import post_to_blacklist

from extractor.extractor.company_id_extraction import get_company_id_by_tax_no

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
    if cid is None:
        cid = generate_cid()
        logging.info(f"A new company ID {cid!r} for tax no: {tax_no!r} was created")
        if is_blacklist_candidate(extracted_pages):
            send_to_blacklist(tld)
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


def is_blacklist_candidate(extracted_pages: List[Page]) -> bool:
    """Use irrelevance scoring to check if the company is a blacklist candidate.
    Args:
        extracted_pages: list of Pages
    Returns:
        bool: True if company is irrelevant for the project, False if company is relevant for the project
    """
    # prepare site content as payload for llm
    blacklist_task = LLMTask(
        name="relevance_scoring",
        required_keywords={
            "about",
            "news",
            "haupt_url",
            "ki",
            "automatisierung",
            "computer vision",
            "deep learning",
            "anbieterkennzeichnung",
        },
        optional_keywords={
            "company",
            "press",
            "Unternehmen",
            "about",
            "news",
            "about us",
            "automatisierung",
            "künstliche intelligenz",
            "Prozesse",
            "leistungen",
            "services",
            "kompetenzen",
        },
        max_chars=LLM_PAYLOAD_LENGTH,
    )
    relevant_content = create_payload(blacklist_task, extracted_pages)
    payload: str = json.dumps(
        {
            "pages": relevant_content,
        },
        ensure_ascii=False,
    )

    # generate relevance score with llm
    irrelevance_result = score_company_irrelevance(payload)
    if irrelevance_result.irrelevance_score < LLM_DECISION_THRESHOLD:
        logging.info("Company is not a blacklist candidate")
        return False
    else:
        logging.info("Company is a blacklist candidate, will be sent to blacklist")
        return True


def send_to_blacklist(tld: str) -> None:
    """Add tld to backend blacklist
    Args:
        tld: tld of the company
    Returns:
        None
    """
    try:
        # post to running event loop
        loop = asyncio.get_running_loop()
    except RuntimeError:
        asyncio.run(post_to_blacklist(tld))
    else:
        loop.create_task(post_to_blacklist(tld))  # noqa: RUF006
    logging.info(f"Posted reference url {tld!r} to Blacklist")


def score_company_irrelevance(scoring_payload: str) -> IrrelevanceResult:
    """Use a LLM to score the company on its irrelevance for the project.
    Args:
        scoring_payload: JSON string with all pages of the crawl
    Returns:
        IrrelevanceResult: pydantic model with `irrelevance_score` in [0.0, 1.0], 0.0 is highly relevant in the context of the project
    """
    llm_support = MistralLlmInstance()
    llm_response = llm_support.build_query(
        task=PromptFactory.Task.IRRELEVANCE_SCORING,
        payload=scoring_payload,
        schema={
            "irrelevance_score": "float  0.0 bis 1.0",
        },
    )
    llm_response = json.loads(llm_response)
    irrelevance_score: float = float(llm_response.get("irrelevance_score"))
    logging.info(f"Irrelevance score for company: {irrelevance_score}")
    return IrrelevanceResult(irrelevance_score=irrelevance_score)
