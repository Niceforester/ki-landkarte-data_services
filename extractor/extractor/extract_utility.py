import re

"""Returns a static placeholder company ID later impelement in corrspondense with dtabaseteam"""


def generate_cid() -> str:
    return "1"


def generate_tax_no(text: str) -> str:
    """Extracts a German tax number (USt-ID) from text, if present and written in one of those two formats"""

    patterns = [
        r"DE\d{9}",
        r"DE\s*\d{3}\s*\d{3}\s*\d{3}",
    ]  # catches DE813788050  and DE813 788 050 writing style
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)  # return first matched part
    return "keine Stuernummer"


# known Mitteldeutschland beginning of post codes
MITTELDEUTSCHLAND_PLZ = {"04", "06", "07", "08", "09"}
"""Checks if text contains a valid Mitteldeutschland postcode."""


# search whole Websitetext for patern match on post code
def contains_mitteldeutschland_plz(text: str) -> bool:
    matches = re.findall(
        r"\b(0[1-9]\d{3})\b", text
    )  # catches format: begin 0 then 1 to 9 not 0 followed bei three digits
    return any(
        plz[:2] in MITTELDEUTSCHLAND_PLZ for plz in matches
    )  # match first half with set of known part of the code
