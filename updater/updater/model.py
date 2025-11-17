import logging
import os
import re
from datetime import datetime

from shared.constants import GEMINI_ENV_KEY_NAME
from shared.models.extractor_result import ExtractorResult
from shared.models.llm_task import LLMTask
from shared.models.updater_result import UpdaterResult
from shared.models.url_collection import URLCollection

from updater.updater.contactextraction.contact_extraction import ContactExtractor
from updater.updater.contactextraction.contact_extraction_utility import (
    extract_company_name,
)
from updater.updater.llm_support.gemini_api import GeminiLlmInstance
from updater.updater.llm_support.llm_interface import LLMInterface
from updater.updater.llm_support.page_selection import PagePicker, UrlClassifierStrategy
from updater.updater.llm_support.prompt_builder import PromptFactory
from updater.updater.url_classification_methods import URLClassifier


def create_updater_result(
    extractor_result: ExtractorResult, llm: LLMInterface
) -> UpdaterResult:
    """
    Create a complete UpdaterResult dictionary from an ExtractorResult.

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

    all_content = " ".join(p.content or "" for p in extractor_result.pages)

    # extract company name from content
    company_name = (
        extract_company_name(all_content, extractor_result.pages[0].url) or ""
    )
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
    # instances of url classifier and page picker
    # create payload for description
    page_picker = PagePicker([UrlClassifierStrategy()])

    # Page-Modelle to Dicts
    page_dicts = [p.model_dump() for p in pages]

    # create payload for description
    desc_pages = page_picker.pick(page_dicts, description_spec)

    # with separators ---- helps model with working in order
    llm_payload = "\n\n---\n\n".join(p["content"] for p in desc_pages)

    # classify url
    classifier = URLClassifier()
    category_map: dict = {}
    logging.info("Classifying pages with rule-based and SVM-based methods")
    for p in extractor_result.pages:
        # categorize each page
        label = classifier.classify_url_all_methods(p.model_dump())
        # label mus be new to add page
        if label and label not in category_map:
            category_map[label] = p.url
    urls = URLCollection(**category_map)

    # contact model
    contact = ContactExtractor.extract_contact_from_extractorresult(
        ContactExtractor(), extractor_result
    )
    assert contact is not None

    logging.info("Content information was extracted")

    # return populated UpdaterResult
    return UpdaterResult(
        cid=extractor_result.cid,
        tax_no=extractor_result.tax_no,
        urls=urls,
        logo="",
        name=company_name,
        tags=[],
        description_long=llm.build_query(
            task=PromptFactory.Task.DESCRIPTION_LONG,
            payload=llm_payload,
            schema={"summary": "string"},
            example={
                "input_example": "KUPPER IT ist ein IT-Dienstleister …",
                "output_example": {
                    "summary": "KUPPER IT GmbH ist ein etabliertes mittelständisches IT-Systemhaus mit Hauptsitz in Leipzig und weiteren Standorten in Berlin, Chemnitz, Ilmenau, Görlitz und Dresden. Seit der Gründung im Jahr 1993 bietet das Unternehmen umfassende IT-Dienstleistungen für Geschäftskunden in Mitteldeutschland. KUPPER IT betreibt eigene hochverfügbare Rechenzentren in Deutschland und ist spezialisiert auf Cloud-Lösungen, IT-Infrastruktur, IT-Sicherheit, Softwareentwicklung und Managed Services. Zum Leistungsangebot gehören unter anderem Cloud-Backup, virtuelle Server, Netzwerk- und Systemadministration, Security-Checks sowie die Digitalisierung von Geschäftsprozessen. Besonders im Bereich IT-Sicherheit setzt das Unternehmen auf zertifizierte Standards wie ISO 9001, ISO 27001 und ISO 27018. KUPPER IT arbeitet mit namhaften Technologiepartnern wie Cisco, Microsoft, Lenovo, Veeam und NetApp zusammen. Darüber hinaus engagiert sich das Unternehmen in regionalen Netzwerken wie dem Cluster IT Mitteldeutschland und dem eco-Verband der Internetwirtschaft. Mit rund 100 Mitarbeitenden versteht sich KUPPER IT als zuverlässiger IT-Versorger, der Unternehmen in der digitalen Transformation begleitet. Durch kontinuierliche Investitionen in Infrastruktur, Personal und Innovation stellt das Unternehmen moderne, skalierbare und sichere IT-Lösungen bereit, die an individuelle Kundenanforderungen angepasst sind. KUPPER IT steht für regionale Nähe, technische Kompetenz und langfristige Partnerschaften."
                },
            },
        )
        or "",
        description_short=llm.build_query(
            task=PromptFactory.Task.DESCRIPTION_SHORT,
            payload=llm_payload,
            schema={"summary": "string"},
            example={
                "input_example": "KUPPER IT ist ein IT-Dienstleister …",
                "output_example": {
                    "summary": "KUPPER IT GmbH ist ein etabliertes mittelständisches IT-Systemhaus mit Hauptsitz in Leipzig und weiteren Standorten in Berlin, Chemnitz, Ilmenau, Görlitz und Dresden. Seit der Gründung im Jahr 1993 bietet das Unternehmen umfassende IT-Dienstleistungen für Geschäftskunden in Mitteldeutschland. KUPPER IT betreibt eigene hochverfügbare Rechenzentren in Deutschland und ist spezialisiert auf Cloud-Lösungen, IT-Infrastruktur, IT-Sicherheit, Softwareentwicklung und Managed Services. Zum Leistungsangebot gehören unter anderem Cloud-Backup, virtuelle Server, Netzwerk- und Systemadministration, Security-Checks sowie die Digitalisierung von Geschäftsprozessen. Besonders im Bereich IT-Sicherheit setzt das Unternehmen auf zertifizierte Standards wie ISO 9001, ISO 27001 und ISO 27018. KUPPER IT arbeitet mit namhaften Technologiepartnern wie Cisco, Microsoft, Lenovo, Veeam und NetApp zusammen. Darüber hinaus engagiert sich das Unternehmen in regionalen Netzwerken wie dem Cluster IT Mitteldeutschland und dem eco-Verband der Internetwirtschaft. Mit rund 100 Mitarbeitenden versteht sich KUPPER IT als zuverlässiger IT-Versorger, der Unternehmen in der digitalen Transformation begleitet. Durch kontinuierliche Investitionen in Infrastruktur, Personal und Innovation stellt das Unternehmen moderne, skalierbare und sichere IT-Lösungen bereit, die an individuelle Kundenanforderungen angepasst sind. KUPPER IT steht für regionale Nähe, technische Kompetenz und langfristige Partnerschaften."
                },
            },
        )
        or "",
        use_cases=[],
        references=[],
        contact=contact,
        last_update=datetime.today(),
        key_facts=[],
    )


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
    template_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "llm_support", "templates"
    )

    # one instance of gemini
    gemini = GeminiLlmInstance(
        env_key_name=GEMINI_ENV_KEY_NAME,
        template_dir=template_dir,
    )
    updater_result: UpdaterResult = create_updater_result(extractor_result, gemini)
    logging.info("UpdaterResult successfully created")
    return updater_result
