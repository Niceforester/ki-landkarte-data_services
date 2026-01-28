import json
import logging
import re
from datetime import datetime

from json_repair import repair_json
from shared.address_recognition import address_recognition
from shared.constants import (
    MAX_COMPANY_NAME_LENGTH,
    MAX_KEY_FACTS_LENGTH,
    MAX_TAG_LENGTH,
    MAX_USE_CASE_LENGTH,
)
from shared.llm.instances.mistral_api import MistralLlmInstance
from shared.llm.llm_interface import LLMInterface
from shared.llm.page_selection import create_payload
from shared.llm.prompt_builder import PromptFactory
from shared.models.contact import Contact
from shared.models.extractor_result import ExtractorResult
from shared.models.llm_task import LLMTask
from shared.models.page import Page
from shared.models.updater_result import UpdaterResult
from shared.models.url_collection import URLCollection
from shared.models.use_case import UseCase
from shared.page_classifier import PageClassifier


def create_updater_result(
    extractor_result: ExtractorResult, llm: LLMInterface
) -> UpdaterResult:
    """
    Create a complete UpdaterResult dictionary from an ExtractorResult using a LLM.

    Args:
        extractor_result dict: ExtractorResult for website
        llm: LLMInterface for query building and model interaction.

    Returns:
        UpdaterResult: A populated `UpdaterResult` model containing validated
        and enriched company data.

    Raises:
        ValueError: If the provided `extractor_result` is missing required fields.
    """

    logging.info(
        f"Creating updater result for CID: {getattr(extractor_result, 'cid', 'unknown')}"
    )

    # fallback for ExtractorResult saved as dict
    if isinstance(extractor_result, dict):
        # convert to ExtractorResult-Model
        extractor_result = ExtractorResult(**extractor_result)

    pages = extractor_result.pages

    # classify url
    classifier = PageClassifier()
    category_map: dict = {}
    all_urls: list[str] = []
    logging.info("Classifying pages with rule-based and SVM-based methods")
    for page in pages:
        url = page.url
        all_urls.append(url)
        # categorize each page
        label = classifier.classify_url_regex(url)
        # label must be new to add page
        if label and label not in category_map:
            category_map[label] = url

    main_page = classifier.find_main_page(all_urls)
    category_map["main"] = main_page

    urls = URLCollection(**category_map)

    contact = Contact()
    # contact model
    contact_page = classifier.find_contact_page_from_extractor_result(extractor_result)
    if contact_page:
        contact = address_recognition(contact_page.content, llm)
    else:
        logging.warning("No contact page found")

    # description
    desc: tuple = generate_description(pages, llm)
    desc_long: str = desc[0]
    desc_short: str = desc[1]

    # tags
    tags: list[str] = generate_tags(pages, llm)

    # key facts
    key_facts: list[str] = generate_keyfacts(pages, llm)

    # use cases
    use_cases: list[UseCase] = generate_usecases(pages, llm)

    # company name with legal form
    company_name: str = generate_company_name(pages, llm)

    logging.info("Content information was extracted")

    # return populated UpdaterResult
    return UpdaterResult(
        cid=extractor_result.cid,
        tax_no=extractor_result.tax_no,
        urls=urls,
        logo="",
        name=company_name,
        tags=tags,
        description_long=desc_long,
        description_short=desc_short,
        use_cases=use_cases,
        references=[],
        contact=contact,
        last_update=datetime.today(),
        key_facts=key_facts,
    )


def generate_description(
    pages: list[Page], llm_instance: LLMInterface
) -> tuple[str, str]:
    """Generate long and short description from extractor result using a LLM.

    For that prompts are generated and sent.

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
    """Generates tags from extractor result using a LLM.

    For that a prompt is generated and sent.
    Result is formatted.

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
                is_json=True,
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
    """Generates key facts from extractor result using a LLM.

    For that a prompt is generated and sent.
    Result is formatted.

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
                is_json=True,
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
    """Generates use cases from extractor result using a LLM.

    For that a prompt is generated and sent.
    Result is formatted.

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
        max_chars=5000,
    )

    llm_payload = create_payload(usecase_spec, pages)

    use_cases: list[UseCase] = []

    try:
        logging.info("Requesting Use Cases...")
        result: str = (
            llm_instance.build_query(
                task=PromptFactory.Task.USE_CASES,
                is_json=True,
                payload=llm_payload,
                schema={
                    "use_cases": [
                        {
                            "title": "string",
                            "description": "string",
                            "references": [{"url": "str", "company_name": "str"}],
                        }
                    ]
                },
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
            fixed = repair_json(result)
            result = json.loads(fixed)
        except json.JSONDecodeError:
            logging.warning(f"Llm result is not a valid JSON string: {result}")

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


def generate_company_name(pages: list[Page], llm_instance: LLMInterface) -> str:
    """Generates the company name with legal form from extractor result using a LLM.

    Args:
        pages (list[Page]): Sub-Pages belonging to extractor result
        llm_instance (LLMInterface): for query building and model interaction.

    Returns:
        str: payload from specified pages
    """
    logging.info(
        "Starting LLM-based company name and legal form extraction from ExtractorResult"
    )

    imprint_page = PageClassifier.find_imprint_page(pages)

    if imprint_page is None:
        logging.warning("No imprint page found")
        return ""

    company_name_spec = LLMTask(
        name="company_name_task",
        required_keywords={"Impressum", "Imprint", "Legal", "Company", "Firma"},
        optional_keywords={
            "Legal notice",
            "About us",
            "Über uns",
            "Anschrift",
        },
        max_chars=10000,
    )

    llm_payload = create_payload(company_name_spec, [imprint_page])

    try:
        logging.info("Requesting Company Name...")
        result: str = (
            llm_instance.build_query(
                task=PromptFactory.Task.COMPANY_NAME_AND_LEGAL_FORM,
                payload=llm_payload,
                schema={"company_name": "string"},
            )
            or ""
        )

        company_name = result.strip()

        if not company_name or company_name.upper() == "NONE":
            logging.warning("LLM did not return a valid company name")
            return ""
        if len(company_name.strip()) > MAX_COMPANY_NAME_LENGTH:
            logging.warning("Company name is too long")
            return ""

        logging.info(f"Successfully extracted company name: {company_name}")
        return company_name

    except Exception as e:
        logging.warning(f"LLM failed to generate Company Name: {e}")
        return ""


def validate_extractor_result(
    extractor_result: ExtractorResult,
) -> tuple[bool, list[str]]:
    """Validates the structure and required fields of an `ExtractorResult`.

    This function checks whether:
      - The company ID (`cid`) is present.
      - The tax number follows the format `DE` + 9 digits.
      - The `pages` field is not empty and each page contains content.

    Args:
        extractor_result: The `ExtractorResult` instance to validate.

    Returns:
        tuple[bool, list[str]]: A tuple containing:
            - `True` and an empty list if validation succeeds.
            - `False` and a list of error messages if validation fails.

    Raises:
        AttributeError: If required attributes are missing in the `extractor_result`.
    """
    errors = []

    # 1. check CID
    cid = extractor_result.cid
    if not cid:
        errors.append("error: 'cid' is empty.")

    # 2. check Tax number (Format: DE + 9 Numbers)
    tax_no = extractor_result.tax_no
    if not re.match(r"^DE\d{9}$", tax_no):
        errors.append(f"error: 'tax_no' is invalid - '{extractor_result.tax_no}'")

    # 3. check Pages and Content
    pages = extractor_result.pages
    if not pages:
        errors.append("error: 'pages' is empty.")
    else:
        for i, page in enumerate(pages):
            content = page.content
            if not content:
                errors.append(f"error: 'content' on page {i + 1} is empty.")

    if errors:
        logging.error(f"ExtractorResult validation failed: {errors}")
        return False, errors
    return True, []


def update(extractor_result: ExtractorResult) -> UpdaterResult:
    """Validate an `ExtractorResult` and generate an `UpdaterResult`.

    The extractor result is validated, and an exception is raised if validation
    fails. On success, a Gemini LLM instance is created and used to construct the
    `UpdaterResult`.

    Args:
        extractor_result (ExtractorResult): Data produced by the extractor.

    Returns:
        UpdaterResult: The generated updater result.

    Raises:
        Exception: If validation fails.
    """

    # Validate input
    is_valid, errors = validate_extractor_result(extractor_result)
    if not is_valid:
        logging.error(f"Validation failed with {len(errors)} errors.")
        for err in errors:
            logging.error(f" - {err}")
        raise Exception("Validation failed.")

    # Create UpdaterResult

    updater_result: UpdaterResult = create_updater_result(
        extractor_result, MistralLlmInstance()
    )
    logging.info("UpdaterResult successfully created")
    return updater_result
