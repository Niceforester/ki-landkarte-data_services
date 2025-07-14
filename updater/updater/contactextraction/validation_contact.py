import re

GERMAN_NOBLITY_TITLES = {"von", "van", "de", "der", "den"}


def validate_reasonable_person_name(parts):
    """
    Check if person name is valid.
    Name must be at least two words long and first letter of each word must be uppercase.
    Args:
        parts: list of strings

    Returns: True if name is valid, False otherwise.

    """
    # at least two words long
    if not 2 <= len(parts) <= 6:
        return False
    for p in parts:
        # nobility titles like Max von Mustermann are accepted
        if p.lower() in GERMAN_NOBLITY_TITLES:
            continue
        # check if first letter is uppercase
        if not p[0].isupper():
            return False
    return True


def check_reasonable_city_name(city):
    """
    Test city name for validity. At least two letters and no digits.
    Args:
        city: name of city

    Returns: True if city name is valid, False otherwise.

    """

    if len(city) >= 2 and not re.search(r"\d", city):
        return True
    return False


def check_reasonable_company_name(parts):
    """
    Return true if a Company name is reasonable.
    Args:
        parts: list of strings, company name parts

    Returns: True if company name is reasonable, False otherwise.

    """
    return 1 <= len(parts) <= 4
