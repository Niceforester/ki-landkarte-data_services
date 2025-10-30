import logging
import re
import uuid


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


def does_contain_central_germany_zip(text: str) -> bool:
    """Checks if text contains a valid Central Germany zip code.

    Scans the given text for five-digit postal codes and determines whether
    any of them begin with known Central German prefixes.

    Args:
      text: The full page content as a string.

    Returns:
      True if the text contains at least one Central Germany zip code,
      otherwise False.
    """
    matches = re.findall(
        # catches format: zip code (beginning with 0 then 1 to 9 not 0 followed bei three digits) followed by the city within a few spaces or inverted order City zipcode
        r"\d{5}\s+[A-ZÄÖÜ]",
        text,
    )
    logging.info(f"Found {len(matches)} potential ZIP codes")
    result = any(
        # match first half with set of known part of the zip code
        plz[:2] in CENTRAL_GERMANY_ZIP_CODE_PATTERN
        for plz in matches
    )
    logging.info(
        "Contains Central Germany ZIP code: %s", f"{result}" if result else "None"
    )
    return result
