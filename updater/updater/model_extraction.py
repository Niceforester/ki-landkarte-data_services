import json
import logging

from shared.constants import MAX_KEY_FACTS_LENGTH, MAX_TAG_LENGTH, MAX_USE_CASE_LENGTH
from shared.llm.llm_interface import LLMInterface
from shared.llm.page_selection import PagePicker, UrlClassifierStrategy
from shared.llm.prompt_builder import PromptFactory
from shared.models.llm_task import LLMTask
from shared.models.page import Page
from shared.models.use_case import UseCase


def generate_description(
    pages: list[Page], llm_instance: LLMInterface
) -> tuple[str, str]:
    """Generate long and short description from extractor result

    Args:
        pages (list[Page]): Sub-Pages belonging to extractor result
        llm_instance (LLMInterface): for query building and model interaction.

    Returns:
        tuple[str, str]: long description and short description as tuple
    """

    # Task specifications for company description
    description_spec = LLMTask(
        name="description_task",
        required_keywords={"about", "news", "haupt_url"},
        optional_keywords={
            "company",
            "press",
            "contact",
            "Kontakt",
            "Unternehmen",
            "about",
            "news",
        },
        max_chars=6000,
    )

    # create payload for description
    llm_payload = create_payload(description_spec, pages)

    desc_long = generate_llm_output(
        "description long",
        PromptFactory.Task.DESCRIPTION_LONG,
        llm_instance,
        llm_payload,
        {"summary": "string"},
    )

    desc_short = generate_llm_output(
        "description short",
        PromptFactory.Task.DESCRIPTION_SHORT,
        llm_instance,
        llm_payload,
        {"summary": "string"},
    )

    return desc_long, desc_short


def generate_tags(pages: list[Page], llm_instance: LLMInterface) -> list[str]:
    """Generates the prompt to extract tags from extractor result

    Args:
        pages (list[Page]): Sub-Pages belonging to extractor result
        llm_instance (LLMInterface): for query building and model interaction.

    Returns:
        list[str]: A list of Tags
    """
    # Task specifications for company tags
    tags_spec = LLMTask(
        name="tags_task",
        required_keywords={"about", "Unternehmen", "homepage", "services"},
        optional_keywords={"company", "press", "news", "products", "blog"},
        max_chars=6000,
    )

    # create payload for tags
    llm_payload = create_payload(tags_spec, pages)

    result = generate_llm_output(
        "tags", PromptFactory.Task.TAGS, llm_instance, llm_payload, {"tags": ["string"]}
    )

    return format_strings("tags", result, MAX_TAG_LENGTH)


def generate_keyfacts(pages: list[Page], llm_instance: LLMInterface) -> list[str]:
    """Generates the prompt to extract key facts from extractor result

    Args:
        pages (list[Page]): Sub-Pages belonging to extractor result
        llm_instance (LLMInterface): for query building and model interaction.

    Returns:
        list[str]: A list of key facts
    """
    # Task specifications for company key facts
    keyfacts_spec = LLMTask(
        name="keyfacts_task",
        required_keywords={"about", "Unternehmen", "homepage", "services"},
        optional_keywords={"company", "press", "news", "products", "blog"},
        max_chars=6000,
    )

    llm_payload = create_payload(keyfacts_spec, pages)

    result = generate_llm_output(
        "key facts",
        PromptFactory.Task.KEY_FACTS,
        llm_instance,
        llm_payload,
        {"key_facts": ["string"]},
    )

    return format_strings("key_facts", result, MAX_KEY_FACTS_LENGTH)


def generate_usecases(pages: list[Page], llm_instance: LLMInterface) -> list[UseCase]:
    """Generates the prompt to extract use cases from extractor result

    Args:
        pages (list[Page]): Sub-Pages belonging to extractor result
        llm_instance (LLMInterface): for query building and model interaction.

    Returns:
        list[UseCase]: A list of UseCase objects
    """
    # Task specifications for company key facts
    usecase_spec = LLMTask(
        name="usecase_task",
        required_keywords={"about", "Unternehmen", "homepage", "services"},
        optional_keywords={"company", "press", "news", "products", "blog"},
        max_chars=6000,
    )

    llm_payload = create_payload(usecase_spec, pages)

    result = generate_llm_output(
        "use cases",
        PromptFactory.Task.USE_CASES,
        llm_instance,
        llm_payload,
        {"use_cases": ["string"]},
    )

    return format_use_cases("use_cases", result, MAX_USE_CASE_LENGTH)


def generate_llm_output(
    key: str,
    task: PromptFactory.Task,
    llm_instance: LLMInterface,
    payload: str,
    schema: dict,
) -> str:
    """Helper function that generates the prompt to handle attribute extraction

    Args:
        task PromptFactory.Task: the corresponding PromptFactory task object
        payload str: the pages relevant to the task
        schema dict: the schema of the output
        key str: the name of the attribute:
        llm_instance (LLMInterface): for query building and model interaction.

    Returns:
        str: the llm output of the task
    """
    try:
        logging.info(f"Requesting {key}...")
        result: str = (
            llm_instance.build_query(
                task=task,
                payload=payload,
                schema=schema,
            )
        ) or ""
        if result != "":
            logging.info(f"llm result for {key} generated")
        else:
            logging.warning(f"llm result for {key} is empty")
    except Exception as e:
        logging.warning(f"LLM failed to generate {key}: {e}")
        return ""
    return result


def format_strings(key: str, result: str, max_length: int) -> list[str]:
    """Format a string to the corresponding list attribute containing strings

    Args:
        key: the attribute name
        result: llm output
        max_length: max length of the attribute

    Returns:
        list[str]: list of strings
    """
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except json.JSONDecodeError:
            logging.warning("Llm result is not a valid JSON string")

    output: list[str] = []

    if isinstance(result, dict):
        value = result.get(key)
        if isinstance(value, list):
            output = [
                k.strip()
                for k in value
                if isinstance(k, str) and len(k.strip()) < max_length
            ]
    elif isinstance(result, list):
        output = [
            k.strip()
            for k in result
            if isinstance(k, str) and len(k.strip()) < max_length
        ]
    elif isinstance(result, str):
        # fallback: comma-split
        output = [
            t.strip() for t in result.split(",") if len(t.strip()) < MAX_TAG_LENGTH
        ]
    else:
        logging.warning(f"Result could not be extracted: {result}")

    return output


def format_use_cases(key: str, result: str, max_length: int) -> list[UseCase]:
    """Format a string to the corresponding list attribute containing UseCases

    Args:
        key: the attribute name
        result: llm output
        max_length: max length of the attribute

    Returns:
        list[UseCase]: list of UseCase objects
    """
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except json.JSONDecodeError:
            logging.warning("Llm result is not a valid JSON string")

    output: list[UseCase] = []
    if isinstance(result, dict) and key in result and isinstance(result[key], list):
        for u in result[key]:
            if isinstance(u, dict) and len(json.dumps(u)) < max_length:
                uc = UseCase(**u)
                uc.references = []
                output.append(uc)
    elif isinstance(result, list):
        for u in result:
            if isinstance(u, dict) and len(json.dumps(u)) < max_length:
                uc = UseCase(**u)
                uc.references = []
                output.append(uc)
    else:
        logging.warning(f"Result could not be extracted: {result}")
    return output


def create_payload(specs: LLMTask, pages: list[Page]) -> str:
    """Creates payload from specified pages for task

    Args:
        specs (LLMTask): specified pages to be used as payload in LLM Task
        pages (list[Page]): pages of Extractor Result

    Returns:
        str: payload from specified pages
    """
    # instances of url classifier and page picker
    page_picker = PagePicker([UrlClassifierStrategy()])

    # create payload for description
    desc_pages = page_picker.pick(pages, specs)

    # with separators ---- helps model with working in order
    payload = "\n\n---\n\n".join(p.content for p in desc_pages)
    logging.info(f"payload has length: {len(payload)} chars")

    return payload
