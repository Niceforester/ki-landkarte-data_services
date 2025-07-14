import logging
from typing import Optional, Dict, Any, List
from shared.models.contact import Contact
from shared.models.extractor_result import ExtractorResult
from updater.updater.contactextraction.contact_extraction_utility import (
    extract_zip_code_and_city,
    extract_street_house_number,
    extract_contact_person,
    extract_phone_number,
    extract_email,
)
from updater.updater.contactextraction.extraction_helper_functions import (
    clean_format_page_content,
    add_missing_spaces,
)

# set up logging for failed extraction
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class ContactExtractor:
    """
    Extract structured contact details from raw HTML/text content.
    """

    @staticmethod
    def extract_contact_details_from_content(content: str) -> Contact | None:
        """
        Populate Contact Model with information from text content.

        Args:
            content str: raw content string

        Returns:
            contactmodel : contactmodel with extracted contact details from content string.
        """

        # clean content from spaces and format
        content = clean_format_page_content(content)
        content = add_missing_spaces(content)
        # split into meaningful segments for better extraction
        # run extractors directly into data dict
        contact_data: Dict[str, Optional[str]] = {
            "contact_partner": "",
            "Street": "",
            "No": "",
            "Zip": "",
            "City": "",
            "Phone": "",
            "Email": "",
        }
        extract_zip_code_and_city(content, contact_data)
        extract_street_house_number(content, contact_data)
        extract_contact_person(content, contact_data)
        extract_phone_number(content, contact_data)
        extract_email(content, contact_data)

        # map to Contact Model
        return Contact(
            contact_partner=contact_data["contact_partner"]
            or "No Contact Name given or found.",
            street=contact_data["Street"] or "No Street given or found.",
            no=contact_data["No"] or "No Number given or found.",
            zip=contact_data["Zip"] or "No Zipcode given or found.",
            city=contact_data["City"] or "No City given or found.",
            phone=contact_data["Phone"] or "No Phone Number given or found.",
            email=contact_data["Email"] or "No Email Address given or found.",
        )

    @staticmethod
    def score_page(
        page: Dict[str, Any], url_weights: Dict[str, int], content_keywords: List[str]
    ) -> int:
        """
        Create a numeric score for each page based on the url and content keywords
        to decide which is most likely to be the contact or imprint page to extract information from.
        A higher score means a likely chance of being a relevant page.
        Args:
            page dic: page with url and content.
            url_weights dic: url weights to score the page based on url.
            content_keywords: list of keywords to score the page based on.
        Returns:
            summed up score of the page
        """
        url = page.get("url", "").lower()
        content = page.get("content", "").lower()
        # url scoring
        url_score = 0
        for match_url, weight in url_weights.items():
            if match_url in url:
                url_score += weight

        # content scoring
        content_score = 0
        for match_url in content_keywords:
            if match_url in content:
                content_score += 2
        return url_score + content_score

    @staticmethod
    def extract_contact_from_extractorresult(cli, extractor_result: ExtractorResult):
        """
        Identify the contact page with URL and content scoring based on keywords.

        Args:
            extractor_result Dict[str, Any]: ExtractorResult containing list of pages with URL and content.

        Returns:
            Dict[str, Optional[str]]: A dictionary of extracted contact details for the company.
        """
        best_page: Optional[Dict[str, Any]] = {}

        if isinstance(extractor_result, ExtractorResult):
            pages_raw = [p.model_dump() for p in extractor_result.pages]
        else:
            pages_raw = extractor_result.get("pages", [])
        pages = [p for p in pages_raw if isinstance(p, dict)]
        url_weighted = {
            "impressum": 10,
            "imprint": 10,
            "kontakt": 6,
            "unternehmen": 5,
            "about": 4,
            "about-us": 4,
            "company": 4,
            "index": 4,
        }
        content_keywords = [
            "imprint",
            "impressum",
            "Straße",
            "str.",
            "telefon",
            "email",
            "postfach",
            "kontakt",
        ]
        best_content = ""
        best_score: int = -1
        for page in pages:
            # scoring page based on url and content
            score = cli.score_page(page, url_weighted, content_keywords)
            # take the best page if score is higher than the previous best page
            if score > best_score:
                best_score = score
                best_page = page

            if best_page:
                best_content = best_page.get("content", "")
                logger.info(f"chosen url for extraction: {best_page.get('url', '')}")

        return cli.extract_contact_details_from_content(best_content)
