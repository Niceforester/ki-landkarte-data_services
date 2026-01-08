import json
import logging

from shared.constants import MAX_TAG_LENGTH, MAX_KEY_FACTS_LENGTH, MAX_USE_CASE_LENGTH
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

    logging.info("Requesting long description...")
    desc_long: str = (
        llm_instance.build_query(
            task=PromptFactory.Task.DESCRIPTION_LONG,
            payload=llm_payload,
            schema={"summary": "string"},
        )
        or ""
    )
    if desc_long != "":
        logging.info("Long description llm result generated")
    else:
        logging.warning("No Long description generated")

    logging.info("Requesting short description...")
    desc_short: str = (
        llm_instance.build_query(
            task=PromptFactory.Task.DESCRIPTION_SHORT,
            payload=llm_payload,
            schema={"summary": "string"},
        )
        or ""
    )
    if desc_short != "":
        logging.info("Short description successfully generated")
    else:
        logging.warning("No Short description generated")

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

    tags: list[str] = []

    try:
        logging.info("Requesting Tags...")
        result: str = (
            llm_instance.build_query(
                task=PromptFactory.Task.TAGS,
                payload=llm_payload,
                schema={"tags": ["string"]},
            )
            or ""
        )
        if result != "":
            logging.info("Tags llm result generated.")
        else:
            logging.warning("No Tags generated - fallback to empty list")
    except Exception as e:
        logging.warning(f"LLM failed to generate tags: {e}")
        return tags

    if isinstance(result, str):
        try:
            result = json.loads(result)
        except json.JSONDecodeError:
            # fallback: comma-split
            tags = [
                t.strip() for t in result.split(",") if len(t.strip()) < MAX_TAG_LENGTH
            ]
            return tags

    match result:
        case {"tags": list(tag_list)}:
            tags = [
                t.strip()
                for t in tag_list
                if isinstance(t, str) and len(t.strip()) < MAX_TAG_LENGTH
            ]

        case list() as lst:
            tags = [
                t.strip()
                for t in lst
                if isinstance(t, str) and len(t.strip()) < MAX_TAG_LENGTH
            ]

        case _:
            # Unknown format → empty list
            pass

    return tags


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

    key_facts: list[str] = []

    try:
        logging.info("Requesting Key Facts...")
        result: str = (
            llm_instance.build_query(
                task=PromptFactory.Task.KEY_FACTS,
                payload=llm_payload,
                schema={"key_facts": ["string"]},
            )
        ) or ""
        if result != "":
            logging.info("Key Facts llm result generated.")
        else:
            logging.warning("No Key Facts generated - fallback to empty list")
    except Exception as e:
        logging.warning(f"LLM failed to generate Key Facts: {e}")
        return key_facts

    if isinstance(result, str):
        try:
            result = json.loads(result)
        except json.JSONDecodeError:
            # fallback: comma-split
            key_facts = [
                k.strip()
                for k in result.split(",")
                if len(k.strip()) < MAX_KEY_FACTS_LENGTH
            ]
            return key_facts

    match result:
        case {"key_facts": list(key_facts)}:
            key_facts = [
                k.strip()
                for k in key_facts
                if isinstance(k, str) and len(k.strip()) < MAX_KEY_FACTS_LENGTH
            ]

        case list() as lst:
            key_facts = [
                k.strip()
                for k in lst
                if isinstance(k, str) and len(k.strip()) < MAX_KEY_FACTS_LENGTH
            ]

        case _:
            # Unknown format → empty list
            pass

    return key_facts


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

    use_cases: list[UseCase] = []

    try:
        logging.info("Requesting Use Cases...")
        result: str = (
            llm_instance.build_query(
                task=PromptFactory.Task.USE_CASES,
                payload=llm_payload,
                schema={"use_cases": ["string"]},
            )
        ) or ""
        if result != "":
            logging.info("Use Cases llm result generated.")
        else:
            logging.warning("No Use Cases generated - fallback to empty list")
    except Exception as e:
        logging.warning(f"LLM failed to generate Use Cases: {e}")
        return use_cases

    if isinstance(result, str):
        try:
            result = json.loads(result)
        except json.JSONDecodeError:
            logging.warning("Llm result is not a valid JSON string.")

    match result:
        case {"use_cases": list(use_case)}:
            for u in use_case:
                if isinstance(u, dict) and len(json.dumps(u)) < MAX_USE_CASE_LENGTH:
                    uc = UseCase(**u)
                    uc.references = []
                    use_cases.append(uc)

        case list() as lst:
            for u in lst:
                if isinstance(u, dict) and len(json.dumps(u)) < MAX_USE_CASE_LENGTH:
                    uc = UseCase(**u)
                    uc.references = []
                    use_cases.append(uc)

        case _:
            # Unknown format → empty list
            logging.warning("No Use Cases generated - fallback to empty list")
            pass

    return use_cases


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
