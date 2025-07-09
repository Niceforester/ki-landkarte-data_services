import re
import uuid


def generate_cid() -> str:
    """
    Returns an individual uuid for the company ID
    """
    return str(uuid.uuid4())


def extract_tax_no(text: str) -> str | None:
    """
    Extracts a German tax number (USt-ID) from text, if present and formatted as DE813788050 or DE813 788 050 for example.
     Args:
        text str: full page content as string.

    Returns:
        first matched tax number in the text, or None if no tax number is found.
    """

    patterns = [
        r"\b(?=\w)DE\d{9}(?=\D|$)",
        r"\b(?=\w)DE\s*\d{3}\s*\d{3}\s*\d{3}(?=\D|$)",
    ]  # catches DE813788050  and DE813 788 050 writing styles
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return re.sub(
                r"\s+", "", match.group(0)
            )  # return first matched part in text without spaces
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
    """
    Checks if text contains a valid central germany zipcode.
    Search the whole website text for pattern match on zip codes.
    Args:
        text: full page content as string

    Returns:
        bool: True if text contains a valid central germany zipcode, False otherwise.
    """
    matches = re.findall(
        # catches format: zip code (beginning with 0 then 1 to 9 not 0 followed bei three digits) followed by the city within a few spaces or inverted order City zipcode
        r"\d{5}\s+[A-ZÄÖÜ]",
        text,
    )
    return any(
        # match first half with set of known part of the zip code
        plz[:2] in CENTRAL_GERMANY_ZIP_CODE_PATTERN
        for plz in matches
    )
