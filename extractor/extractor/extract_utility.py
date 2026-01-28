import logging
import re
import uuid

from shared.models.contact import Contact


def generate_cid() -> str:
    """Generates a unique company identifier (CID).

    Uses a UUID4 to ensure that each generated company ID is globally unique.

    Returns:
      A string representing the generated company ID.
    """
    return str(uuid.uuid4())


def extract_tax_no(text: str) -> str | None:
    """Extracts a German tax number (USt-ID) from text.

    Searches for VAT identification numbers matching German formats,
    such as `DE813788050` or `DE813 788 050`, and returns the first match.

    Args:
      text: The full page content as a string.

    Returns:
      The first matched tax number (without spaces) if found,
      or None if no valid tax number is detected.
    """
    patterns = [
        r"\b(?=\w)DE\d{9}(?=\D|$)",
        r"\b(?=\w)DE\s*\d{3}\s*\d{3}\s*\d{3}(?=\D|$)",
    ]  # catches DE813788050  and DE813 788 050 writing styles
    logging.info("Starting tax no extraction")
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            logging.info(f"Found tax no: {match.group(0)}")
            return re.sub(
                r"\s+", "", match.group(0)
            )  # return first matched part in text without spaces
    logging.warning("No valid tax number found in text")
    return None


# known central german beginning of zip codes
CENTRAL_GERMANY_ZIP_CODE_PATTERN = {
    "01",
    "02",
    "03",
    "04",
    "06",
    "07",
    "08",
    "09",
    "14",
    "29",
    "37",
    "38",
    "39",
    "98",
    "99",
}

ZIP_REGEX = re.compile(r"\b\d{5}\b")


def does_contain_central_germany_zip(contact: Contact) -> bool:
    """Checks if the contact information contains a valid Central Germany zip code.

    Takes the postal codes in a contact and determines whether
    any of them begin with known Central German prefixes.

    Args:
      contact: The contact from the imprint page.

    Returns:
      True if the zip code belongs to Central Germany,
      otherwise False.
    """

    if not contact.zip:
        logging.info("No ZIP code found")
        return False

    # regex-match if the zip is in right format
    match = ZIP_REGEX.search(contact.zip)
    if not match:
        logging.info(f"ZIP code not parseable: {contact.zip}")
        return False

    zip_code = match.group()
    result = zip_code[:2] in CENTRAL_GERMANY_ZIP_CODE_PATTERN

    logging.info(f"Contains Central Germany ZIP code: {result}" if result else "None")
    return result
