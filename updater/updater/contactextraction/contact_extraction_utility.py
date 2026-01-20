import logging
import re

import phonenumbers
import spacy
from phonenumbers import PhoneNumberFormat
from shared.models.contact import Contact
from spacy.cli import download
from spacy.language import Language

from updater.updater.contactextraction.extraction_helper_functions import (
    add_missing_spaces,
    clean_street_house_number,
    contact_search_window,
    has_pre_excluded_term,
)
from updater.updater.contactextraction.validation_contact import (
    check_reasonable_city_name,
    validate_reasonable_person_name,
)


def get_german_nlp() -> Language:
    """
    Loads and returns the German spaCy language model.

    The function tries to load the ``de_core_news_md`` model. If the model
    is not installed, it will be downloaded automatically and then loaded.

    Returns:
        spacy.language.Language: The loaded German spaCy NLP pipeline.
    """
    try:
        nlp = spacy.load("de_core_news_md")
        return nlp
    except OSError:
        download("de_core_news_md")
        nlp = spacy.load("de_core_news_md")
        return nlp


# regex pattern for zip code and city extraction
ZIP_CODE_PATTERNS = [r"\b(?P<plz>\d{5})\s+(?P<city>[A-ZÄÖÜ][a-zäöüßÄÖÜ-]+)\b"]

# list of known email @ types
AT_TOKENS = [
    r"\(\s*at\s*\)",  # (at) with or without spaces
    r"\[\s*at\s*\]",  # [at] with or without spaces
    r"\{\s*at\s*\}",  # {at} with or without spaces
    r"@",  # normal @
    r"\(ät\)",  # ät with german Umlaut
]

# regex pattern for @ token extraction
AT_REGEX = "|".join(AT_TOKENS)

# regex patterns for email extraction, first is for at, second for @
EMAIL_PATTERNS = [
    rf"\b([\w\.-]+)\s*(?:{AT_REGEX})\s*([\w\.-]+\.[\w\.-]{{2,}})\b",
]

# list of street suffixes
STREET_SUFFIXES = (
    "Straße",
    "strasse",
    "straße",
    "str\\.",
    "str",
    "weg",
    "allee",
    "platz",
    "gasse",
    "ring",
    "chaussee",
    "ufer",
    "steig",
    "stieg",
    "damm",
    "brücke",
    "markt",
    "tor",
)

# known street identifier
KNOWN_STREET_REFERENCES = ["strasse", "straße", "str\\.", r"\bstr\b"]

# street suffixes for a regex pattern
SUFFIX_RE = "|".join(STREET_SUFFIXES)

# regex pattern for street name and house number extraction, group street and number are defined in the regex
STREET_REGEX = re.compile(
    rf"(?P<street>[\wÄÖÜäöüß \s-]+(?:{SUFFIX_RE}))\s+(?P<number>\d{{1,4}})",
    flags=re.IGNORECASE | re.DOTALL,
)

# list for street name and house number extraction with preposition
STREET_PREFIXES = [
    r"Am",
    r"An(?:\s+der)?",
    r"Auf(?:\s+der)?",
    r"Im",
    r"In\s+den",
    r"Unter\s+den",
    r"Zur",
    r"Zum",
    r"Von\s+der",
    r"Bei\s+der",
]

# regex pattern for street name and house number extraction with preposition
PREFIX_STREET_RE = re.compile(
    rf"(?P<street>(?:{'|'.join(STREET_PREFIXES)})\s+[A-ZÄÖÜ][\wÄÖÜäöüß-]+)"
    r"\s+(?P<number>\d{1,4}[A-Za-z]?)",
    flags=re.IGNORECASE,
)


def extract_zip_code_and_city(content_clean: str, res: Contact) -> Contact:
    """
    Extracts the zip code and city from cleaned content using regular expressions.

    Args:
        content_clean str: The cleaned textual content to search in.
        res Contact: Contact object to update with zip and city

    Returns:
      Updated ContactData with zip and city
    """
    logging.info("Starting to extract zip code and city")
    for pattern in ZIP_CODE_PATTERNS:
        # match zip code and city in content
        matches = re.findall(pattern, content_clean)
        for match in matches:
            # it's assumed that the city is always the second element right behind the zip code
            zip_code, city = match[0], match[1]
            # city must be greater 2 and no number
            if check_reasonable_city_name(city):
                if has_pre_excluded_term(city.lower()):
                    continue

                res.zip = zip_code
                res.city = city
                logging.info(f"Extracted zip code: {zip_code} and city: {city}")
                break
        # city found in zip code stop search
        if res.city:
            return res
    return res


def extract_street_house_number(content_clean: str, res: Contact) -> Contact:
    """
    Extracts the street name and house number from content using Spacy and regex rules.
    Args:
        content_clean str: cleaned page content
        res Contact: Contact object to populate with street and house number

    Returns:
        Contact: updated Contact with Street and 'No'
    """
    logging.info("Starting to extract street and house number")
    # search for street name and house number using regex
    street_match = STREET_REGEX.search(content_clean)
    if not street_match:
        # fallback for non conventional street names with preposition
        street_match = PREFIX_STREET_RE.search(content_clean)
    if street_match:
        # street group defined in STREET_REGEX
        street = street_match.group("street").strip()
        # search for legal forms like GmbH
        street = clean_street_house_number(street)
        # assign number, number group defined in STREET_REGEX
        nr = street_match.group("number").strip()
        # format Street Name Street for example Prager Straße
        res.street = add_missing_spaces(street)
        res.no = nr
        logging.info(f"Extracted street and house number: {street} {nr}")
        return res
    # if nothing found try Spacy fallback
    logging.warning("No street number found")
    return extract_street_housenumber_fallback(content_clean, res)


def extract_street_housenumber_fallback(content_clean: str, res: Contact) -> Contact:
    """
    Spacy fallback for street name and house number extraction via named entity recognition.
    Args:
        content_clean str: cleaned page content
        res Contact: to populate with street and house number

    Returns:
        Contact: updated with Street and 'No'
    """
    logging.info("Starting fallback extraction for street and house number")
    nlp = get_german_nlp()
    doc = nlp(content_clean)
    found = False

    for entity in doc.ents:
        # entity label location, facility/factory, state/country group, organization
        if entity.label_ in {"LOC", "FAC", "GPE", "ORG"}:
            txt = entity.text.strip()
            lower_text = txt.lower()
            for f in KNOWN_STREET_REFERENCES:
                if (f in lower_text) and not has_pre_excluded_term(lower_text):
                    # remove leading random char
                    txt = re.sub(r"^[A-ZÄÖÜ]\s+(?=[A-ZÄÖÜ])", "", txt)
                    # get house number from text
                    nr_match = re.search(r"\b(\d{1,4}[A-Za-z]?)\b", txt)
                    res.no = nr_match.group(1) if nr_match else ""
                    # just street without house number
                    street_str = txt
                    if nr_match:
                        street_str = street_str.replace(nr_match.group(1), "").strip()

                    res.street = add_missing_spaces(res.street)
                    found = True
                    break
    if found:
        logging.info("Extracted address via fallback: %s %s", res.street, res.no)
    else:
        logging.warning(
            "No street name or house number could be extracted via fallback"
        )
    return res


def extract_contact_person(content_clean: str, res: Contact) -> Contact:
    """
    Extract the company contact person's name from the text.

    Args:
        content_clean str: cleaned content from the page.
        res Contact: to populate with the person's name

    Returns:
        Contact: Updated result with contact populated, if found.
    """
    # use spacy for person recognition, if no match found for Company is contact name
    logging.info("Starting to extract contact person's name")
    nlp = get_german_nlp()
    doc = nlp(content_clean)
    for ent in doc.ents:
        # entity label PER is person, example: Max Mustermann
        if ent.label_ == "PER":
            name = ent.text.strip()
            parts = name.split()
            # 2 words for example, Max Mustermann
            if not validate_reasonable_person_name(parts):
                continue
            # no pre-excluded-terms in name
            lower = name.lower()
            if has_pre_excluded_term(lower):
                continue
            # search for contact identifier in near to name
            if not contact_search_window(ent, content_clean):
                continue
            res.contact_partner = name
            if res.contact_partner:
                logging.info(f"Extracted contact person's name: {name}")
                return res
    logging.info("No contact person found")
    res.contact_partner = ""
    return res


def extract_phone_number(content_clean: str, res: Contact) -> Contact:
    """
    Extracts phone number from the cleaned content using the PhoneNumberMatcher library.
    Args:
        content_clean str: cleaned content
        res Contact: Contact object to update with number

    Returns:
        Contact: Updated with number
    """
    logging.info("Starting to extract phone number")
    for match in phonenumbers.PhoneNumberMatcher(content_clean, "DE"):
        number = match.number
        if phonenumbers.is_valid_number(number):
            formatted = phonenumbers.format_number(
                number, PhoneNumberFormat.INTERNATIONAL
            )
            res.phone = formatted
            break
    logging.info(
        "Extracted phone number: %s",
        res.phone if getattr(res, "phone", None) else "None",
    )
    return res


def extract_email(content_clean: str, res: Contact) -> Contact:
    """
    Extract an email address from the cleaned content using a regex pattern and normalize to @, when not already.
    Args:
        content_clean str: cleaned content
        res Contact: result Contact to update with extracted email

    Returns:
        Contact: Updated with Email.
    """
    logging.info("Starting to extract email")
    for pattern in EMAIL_PATTERNS:
        match = re.search(pattern, content_clean, re.IGNORECASE)
        if match:
            # common anti-scraping in email is caught and normalized to @
            m = re.search(EMAIL_PATTERNS[0], content_clean, flags=re.I)
            if m:
                res.email = f"{m.group(1)}@{m.group(2)}"
                break
    logging.info(
        "Extracted email: %s", res.email if getattr(res, "email", None) else "None"
    )
    return res
