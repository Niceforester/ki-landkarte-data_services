import asyncio
import json
import logging
from typing import List

from shared.constants import (
    LLM_DECISION_THRESHOLD,
    LLM_PAYLOAD_LENGTH,
    LLM_RELEVANCE_THRESHOLD,
)
from shared.llm.instances.mistral_api import MistralLlmInstance
from shared.llm.page_selection import PagePicker, UrlClassifierStrategy
from shared.llm.prompt_builder import PromptFactory
from shared.models.irrelevance_result import IrrelevanceResult
from shared.models.llm_task import LLMTask
from shared.models.page import Page
from shared.services.api_connection import post_to_blacklist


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
    relevant_content = build_payload(blacklist_task, extracted_pages)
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


def is_relevant_candidate(extracted_pages: List[Page]) -> bool:
    """
    Use relevance scoring to check if the company is a candidate for further processing.
    Args:
        extracted_pages: list of ExtractedPages
    Returns:
        bool: True if company is relevant for the project, False if company is irrelevant for the project
    """
    # prepare site content as payload for llm
    payload: str = json.dumps(
        {
            "pages": [page.model_dump(mode="json") for page in extracted_pages],
        },
        ensure_ascii=False,
    )
    # generate relevance score with llm
    relevance_result = score_company_relevance(payload)
    if relevance_result < LLM_RELEVANCE_THRESHOLD:
        logging.info("Company not relevant for further processing")
        return False
    else:
        logging.info("Company is relevant and will be further processed")
        return True


def score_company_relevance(scoring_payload: str) -> float:
    """
    Use a LLM to score the company on is relevant for the project.
    Args:
        scoring_payload: JSON string with all pages of the crawl
    Returns:
        result: `relevance_score` in [0.0, 1.0], 1.0 is highly relevant in the context of the project
    """
    llm_support = MistralLlmInstance()
    llm_response = llm_support.build_query(
        task=PromptFactory.Task.COMPANY_RELEVANCE_SCORING,
        payload=scoring_payload,
        schema={
            "relevance_score": "float  0.0 bis 1.0",
        },
    )
    llm_response = json.loads(llm_response)
    relevance_score: float = float(llm_response.get("relevance_score"))
    logging.info(f"relevance score for company: {relevance_score}")
    return relevance_score


def build_payload(task: LLMTask, pages: list[Page]) -> str:
    """Create payload for the llm
    Args:
        task : LLM Task with keywords
        pages : pages of Extractor Result

    Returns:
        payload : content from chosen pages
    """
    page_picker = PagePicker([UrlClassifierStrategy()])
    picked = page_picker.pick(pages, task)
    payload = "\n\n---\n\n".join(p.content for p in picked)
    logging.info(f"payload with length: {len(payload)} chars")
    return payload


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
