import asyncio
import json
import logging
from json import JSONDecodeError
from typing import List

from pydantic_core import ValidationError
from shared.constants import (
    LLM_DECISION_THRESHOLD,
    LLM_PAYLOAD_LENGTH,
    LLM_RELEVANCE_THRESHOLD,
)
from shared.llm.instances.mistral_api import MistralLlmInstance
from shared.llm.page_selection import create_payload
from shared.llm.prompt_builder import PromptFactory
from shared.models.llm_score import LlmScoreResult
from shared.models.llm_task import LLMTask
from shared.models.page import Page
from shared.services.api_connection import post_to_blacklist


def create_scoring_task_payload(extracted_pages: List[Page]) -> str:
    """Use shared create_payload to create a payload for the scoring tasks.
    Args:
        extracted_pages: list of Pages
    Returns:
        payload: JSON string with all relevant pages of the crawl
    """
    # prepare site content as payload for llm
    task = LLMTask(
        name="scoring",
        required_keywords={
            "künstliche intelligenz",
            "ki",
            "machine learning",
            "maschinelles lernen",
            "deep learning",
            "tiefenlernen",
            "neuronale netze",
            "neural networks",
            "computer vision",
            "bildverarbeitung",
            "bilderkennung",
            "nlp",
            "natural language processing",
            "sprachverarbeitung",
            "predictive analytics",
            "prädiktive analyse",
            "automatisierung",
            "automation",
            "kognitive automatisierung",
            "intelligent automation",
            "about",
            "about us",
            "über uns",
            "unternehmen",
            "company",
            "company profile",
            "leistungen",
            "services",
            "lösungen",
            "solutions",
            "produkte",
            "products",
            "technologie",
            "technology",
            "innovation",
            "research",
            "entwicklung",
            "anbieterkennzeichnung",
            "impressum",
            "kontakt",
            "contact",
        },
        optional_keywords={
            "ai",
            "artificial intelligence",
            "ml",
            "data science",
            "datenwissenschaft",
            "algorithmen",
            "algorithms",
            "modell",
            "models",
            "training",
            "dataset",
            "chatbot",
            "bots",
            "assistenz",
            "assistant",
            "sprachassistent",
            "objekterkennung",
            "mustererkennung",
            "pattern recognition",
            "textanalyse",
            "text mining",
            "sentiment analyse",
            "empfehlungssystem",
            "recommendation system",
            "personalisierung",
            "digitalisierung",
            "digital transformation",
            "industrie 4.0",
            "smart factory",
            "iot",
            "internet der dinge",
            "big data",
            "cloud",
            "saas",
            "software",
            "plattform",
            "platform",
            "api",
            "schnittstelle",
            "integration",
            "kompetenz",
            "expertise",
            "know-how",
            "spezialisiert",
            "fokus",
            "news",
            "presse",
            "press",
            "blog",
            "case study",
            "referenzen",
            "projekte",
            "team",
            "karriere",
            "career",
            "standort",
            "locations",
        },
        max_chars=LLM_PAYLOAD_LENGTH,
    )
    relevant_content = create_payload(task, extracted_pages)
    payload: str = json.dumps(
        {
            "pages": relevant_content,
        },
        ensure_ascii=False,
    )
    return payload


def is_blacklist_candidate(extracted_pages: List[Page]) -> bool:
    """Use LLM scoring to check if the company is a blacklist candidate.
    Args:
        extracted_pages: list of Pages
    Returns:
        bool: True if company is irrelevant for the project, False if company is relevant for the project
    """
    payload = create_scoring_task_payload(extracted_pages)
    # generate relevance score with llm
    irrelevance_result = score_company(
        payload, PromptFactory.Task.IRRELEVANCE_SCORING, "irrelevance_score"
    )
    if irrelevance_result.score < LLM_DECISION_THRESHOLD:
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
    relevant_content = create_scoring_task_payload(extracted_pages)
    # prepare site content as payload for llm
    payload: str = json.dumps(
        {
            "pages": relevant_content,
        },
        ensure_ascii=False,
    )
    # generate relevance score with llm
    relevance_result = score_company(
        payload, PromptFactory.Task.COMPANY_RELEVANCE_SCORING, "relevance_score"
    )
    if relevance_result.score < LLM_RELEVANCE_THRESHOLD:
        logging.info("Company not relevant for further processing")
        return False
    else:
        logging.info("Company is relevant and will be further processed")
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


def score_company(
    scoring_payload: str, task: PromptFactory.Task, relevance_marking: str
) -> LlmScoreResult:
    """
    Use a LLM to score the company on website content for the project.
    Args:
        scoring_payload: JSON string with all pages of the crawl
        task: LLM task to use for scoring
        relevance_marking: name of the field in the llm response that contains the irrelevance score either, relevance or irrelevance
    Returns:
        LlmScoreResult: pydantic model with `score` in [0.0, 1.0]
        default score of 0.5 is returned if the LLM response cannot be parsed as JSON or does not contain a valid score
    Raises:
        TypeError: if the LLM response cannot be parsed as JSON
        ValueError: if the LLM response does not contain a valid score
        JsonDecodeError: if the LLM response cannot be decoded as JSON
        ValidationError: if the LLM response does not match the expected pydantic schema
    """
    try:
        llm_support = MistralLlmInstance()
        llm_response = llm_support.build_query(
            task=task,
            payload=scoring_payload,
            schema={
                relevance_marking: "float  0.0 bis 1.0",
            },
        )
        llm_response = json.loads(llm_response)
        try:
            company_score: float = float(llm_response.get(relevance_marking))
        except (TypeError, ValueError):
            logging.warning("LLM generated 'score' is not parseable as float")
            return LlmScoreResult(score=0.5)
        logging.info(f"{relevance_marking} for company generated: {company_score}")
        return LlmScoreResult(score=company_score)
    except (JSONDecodeError, ValidationError) as e:
        logging.warning(f"LLM failed to generate a valid json schema score: {e}")
        return LlmScoreResult(score=0.5)
