import re
from datetime import datetime
from typing import List

import lorem  # type: ignore

from shared.models.extractor_result import ExtractorResult
from shared.models.reference import Reference
from shared.models.updater_result import UpdaterResult
from shared.models.url_collection import URLCollection
from shared.models.use_case import UseCase
from updater.updater.contactextraction.contact_extraction import ContactExtractor
from updater.updater.contactextraction.contact_extraction_utility import (
    extract_company_name,
)
from updater.updater.url_classification_methods_url import URLClassifier


def map_category_key(classified: dict) -> dict:
    """
    Translate urls from URLClassifier → URLCollection-Schema.

    Args:
        classified: returns from URLClassifier

    Returns:
        Dict with keys 'main', 'career', 'news'
    """
    return {
        "main": classified.get("main") or "https://example.com/main",
        "career": classified.get("karriere") or "https://example.com/main",
        "news": classified.get("news") or "https://example.com/main",
    }


def create_updater_result(extractor_result: ExtractorResult) -> UpdaterResult:
    """
    Create a complete UpdaterResult dictionary from an ExtractorResult.

    Args:
    extractor_result dict: ExtractorResult for website

    Returns:
    dict: UpdaterResult with extracted and mocked data.
    """
    # fallback for ExtractorResult saved as dict
    if isinstance(extractor_result, dict):
        # convert to ExtractorResult-Model
        extractor_result = ExtractorResult(**extractor_result)

    all_content = " ".join(p.content or "" for p in extractor_result.pages)

    # extract company name from content
    company_name = (
        extract_company_name(all_content, extractor_result.pages[0].url) or ""
    )

    # classify url
    classifier = URLClassifier()
    category_map: dict = {}
    for p in extractor_result.pages:
        # categorize each page
        label = classifier.classify_url_all_methods(p.model_dump())
        # label mus be new to add page
        if label and label not in category_map:
            category_map[label] = p.url
    urls = URLCollection(**map_category_key(category_map))

    # Immer gültige Strings übergeben
    urls = URLCollection(**map_category_key(category_map))
    # contact model
    contact = ContactExtractor.extract_contact_from_extractorresult(
        ContactExtractor, extractor_result
    )

    # mock
    use_cases: List[UseCase] = [
        UseCase(
            title=lorem.get_word(count=3),
            description=lorem.get_paragraph(),
            references=[
                Reference(
                    url="https://www.example.com/referenzen",
                    company_name=lorem.get_word(count=2),
                ),
            ],
        )
    ]

    # return populated UpdaterResult
    return UpdaterResult(
        cid=extractor_result.cid,
        tax_no=extractor_result.tax_no,
        urls=urls,
        logo="https://www.example.com/logo.png",
        name=company_name,
        tags=[
            lorem.get_word(count=1),
            lorem.get_word(count=1),
            lorem.get_word(count=1),
        ],
        description_long=lorem.get_paragraph(),
        description_short=lorem.get_paragraph(),
        use_cases=use_cases,
        references=[
            Reference(
                url="https://www.example.com/referenzen",
                company_name=lorem.get_word(count=2),
            )
        ],
        contact=contact,
        last_update=datetime.today(),
        key_facts=[
            lorem.get_word(count=2),
            lorem.get_word(count=2),
        ],
    )


def validate_extractor_result(
    extractor_result: ExtractorResult,
) -> tuple[bool, list[str]]:
    """
    Validate the structure and content of an ExtractorResult dictionary.

    Args:
        extractor_result (dict): ExtractorResult to validate.

    Returns:
        tuple: (is_valid, errors)
            - is_valid (bool): True if valid, False otherwise.
            - errors: List of error messages if invalid, None if valid.
    """
    errors = []

    # 1. check CID
    cid = extractor_result.cid
    if not cid:
        errors.append("error: 'cid' is empty.")

    # 2. check Tax number (Format: DE + 9 Numbers)
    tax_no = extractor_result.tax_no
    if not re.match(r"^DE\d{9}$", tax_no):
        errors.append(f"error: 'tax_no' is invalid – '{extractor_result.tax_no}'")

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
        return False, errors
    return True, []
