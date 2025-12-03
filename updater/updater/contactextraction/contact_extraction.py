import logging

from shared.models.contact import Contact

from updater.updater.contactextraction.contact_extraction_utility import (
    extract_contact_person,
    extract_email,
    extract_phone_number,
    extract_street_house_number,
    extract_zip_code_and_city,
)
from updater.updater.contactextraction.extraction_helper_functions import (
    add_missing_spaces,
    clean_format_page_content,
)


def extract_contact_details_from_content(content: str) -> Contact | None:
    """Populate Contact Model with information from text content.

    Args:
        content: raw content string

    Returns:
        ContactModel with extracted contact details from content string.
    """
    logging.info("Starting detail extraction from content")
    # clean content from spaces and format
    content = clean_format_page_content(content)
    content = add_missing_spaces(content)
    # contact data object
    contact_data = Contact()

    extract_zip_code_and_city(content, contact_data)
    extract_street_house_number(content, contact_data)
    extract_contact_person(content, contact_data)
    extract_phone_number(content, contact_data)
    extract_email(content, contact_data)

    return contact_data
