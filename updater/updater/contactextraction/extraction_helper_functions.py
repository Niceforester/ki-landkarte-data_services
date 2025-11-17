import logging
import re

from spacy.tokens import Span

# legal company forms
GERMAN_LEGAL_FORMS = [
    r"\bGmbH?\s*\b",
    r"\bAG\s*\b",
    r"\bCo\.?\s*KG\s*\b",
    r"\be\.?V\.?\s*\b",
    r"\bGmb\s*\b",
    r"\bUG\b",
    r"\bAG\b",
    r"\bSE\b",
    r"\bKGaA\b",
    r"\bKG\b",
    r"\bOHG\b",
    r"\bGbR\b",
]

REPLACEMENTS_WITH_SPACES = [
    ("Telefon:", " Telefon: "),
    ("Telefon", " Telefon "),
    ("Telefax", " Telefax "),
    ("E-Mail", " E-Mail "),
    ("E-Mail:", " E-Mail: "),
    ("Email", " Email "),
]

PRE_EXCLUDED_TERMS = {
    "absatz",
    "artikel",
    "anlage",
    "postfach",
    "eingang",
    "haus",
    "gebäude",
    "nummer",
    "nr",
    "telefon",
    "tel",
    "fax",
    "blog",
    "absatz",
    "gmbh",
    "karriere",
    "Message",
    "Name",
    "Social",
    "geschäftsführer",
    "impressum",
    "hauptmenü",
    "hauptmenue",
    "contact",
}

# list of contact identifiers
CONTACT_ITEMS = [
    r"/impressum",
    r"/kontakt",
    r"/about(?:-us)?",
    r"/legal",
    r"/datenschutz",
    r"kontakt(?:formular)?",
    r"anschrift",
    r"adresse",
    r"reach-us",
    r"kontaktieren",
    r"imprint",
    r"vertreten",
]

# contact identifier regex pattern
CONTACT_PATTERN = r"(?:" + "|".join(CONTACT_ITEMS) + r")"

COMMON_ENCODING_BUGS = {
    "StraÃ\x9fe": "Straße",
    "Ã¼": "ü",
    "Ã¶": "ö",
    "Ã¤": "ä",
    "Ãœ": "Ü",
    "Ã-": "Ö",
    "Ã„": "Ä",
    "Ã\x9f": "ß",
}


def get_german_legal_form() -> list[str]:
    """
    Retrieve the list of recognized German legal company forms.

    Returns:
        list[str]: A list of regex patterns for German company legal forms.
    """
    logging.info("Getting german company legal forms")
    return GERMAN_LEGAL_FORMS


def dot_to_space(content_clean: str) -> str:
    """
    Replace dots or slashes between alphanumeric characters with spaces.

    Args:
        content_clean (str): Input text to process.

    Returns:
        str: Text with dots or slashes replaced by spaces.
    """
    return re.sub(r"(?<=\w)[\./](?=\w)", " ", content_clean)


def clean_format_page_content(content: str) -> str:
    """
    Clean and standardize page content for further text extraction.

    - Replaces specific tokens (e.g. "Telefon:") with versions that include spaces.
    - Removes excess whitespace.
    - Fixes common encoding errors such as “Ã¶” → “ö”.

    Args:
        content (str): Raw page content.

    Returns:
        str: Cleaned and standardized content string.
    """
    logging.info("Starting page content cleaning")
    for old, preformatted in REPLACEMENTS_WITH_SPACES:
        content = content.replace(old, preformatted)
    # clean content
    content = re.sub(r"\s+", " ", content)
    lines = [line.strip() for line in content.splitlines() if line.strip()]

    # join lines to one string for further processing
    content_clean = " ".join(lines)

    # fix common text encoding errors like Ã¶
    content_clean = fix_common_encoding_errors(content_clean)

    logging.info("Returning cleaned page content")
    return content_clean


def add_missing_spaces(text: str) -> str:
    """
    Prevent logic failures by adding missing spaces between words.
    For all lowercase char followed by uppercase char space is added between them, example, HelloThere --> Hello There.

    Args:
        text: raw text string

    Returns:
        the same text with added spaces between words.
    """
    # lowercase char followed by uppercase char --> inject space HelloThere --> Hello There
    return re.sub(r"([a-zäöüß])([A-ZÄÖÜ])", r"\1 \2", text)


def has_pre_excluded_term(text: str) -> bool:
    """
    Check if a result contains any of the pre-excluded terms.
    These are known terms that are not relevant for extraction.

    Args:
        text: text to check for pre-excluded terms

    Returns:
        True if text contains any of the pre-excluded terms, False otherwise.

    """
    return any(term in text.lower() for term in PRE_EXCLUDED_TERMS)


def clean_street_house_number(street: str) -> str:
    """
    Clean Legal forms and common nonsense from street name.

    Args:
        street: str: street name to clean

    Returns:
        cleaned street name with legal forms removed.
    """
    for legal_form in GERMAN_LEGAL_FORMS:
        # match legal form in street name
        legal_match = re.search(legal_form, street, re.IGNORECASE)
        if legal_match:
            # rule: street is text after the last legal form element
            after_legal_form_cut = street[legal_match.end() :].strip()
            # H often occurs in legal forms could be left behind, therefore, it's removed
            after_legal_form_cut = re.sub(r"H", " ", after_legal_form_cut)
            after_legal_form_cut = re.sub(r" ", "", after_legal_form_cut)
            return after_legal_form_cut
    return street


def contact_search_window(match_ent: Span, content_clean: str) -> bool:
    """
    Search for contact identifier near to entity position.

    Args:
        match_ent: spacy doc entity found
        content_clean: page content

    Returns:
        True if contact pattern in tail of entity is found, False otherwise.
    """
    start, end = match_ent.start_char, match_ent.end_char
    # +150 -150 search window
    left = max(0, start - 150)
    right = min(len(content_clean), end + 150)
    # only use content snippet in vicinity of entity
    tail = content_clean[left:right]
    if re.search(rf"\s*{CONTACT_PATTERN}\b", tail, flags=re.IGNORECASE):
        return True
    return False


def fix_common_encoding_errors(text: str) -> str:
    """
    Correct frequent encoding errors (mojibake) in German-language text.

    For example:
        "StraÃ\x9fe" → "Straße"
        "Ã¶" → "ö"

    Args:
        text (str): Input text potentially containing encoding errors.

    Returns:
        str: Text with encoding issues fixed.
    """
    logging.info("Fixing encoding errors")
    for wrong_encoding, bug_removed in COMMON_ENCODING_BUGS.items():
        text = text.replace(wrong_encoding, bug_removed)
    return text
