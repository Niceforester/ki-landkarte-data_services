import re

GERMAN_NOBLITY_TITLES = {"von", "van", "de", "der", "den"}


def validate_reasonable_person_name(parts):
    """Validates whether a given list of name parts represents a reasonable person name.

    A valid name must:
      - Contain between 2 and 6 parts.
      - Start with an uppercase letter in each part (excluding known nobility titles such as "von" or "de").

    Args:
        parts (list[str]): The list of name components (e.g., ["Max", "von", "Mustermann"]).

    Returns:
        bool: True if the name appears valid, False otherwise.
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
    """Checks whether a city name appears reasonable.

    A valid city name must:
      - Contain at least two characters.
      - Not include any digits.

    Args:
        city (str): The city name to validate.

    Returns:
        bool: True if the city name appears valid, False otherwise.
    """
    if len(city) >= 2 and not re.search(r"\d", city):
        return True
    return False


def check_reasonable_company_name(parts):
    """Validates whether a given list of words forms a reasonable company name.

    A valid company name must:
      - Contain between 1 and 4 parts.

    Args:
        parts (list[str]): The list of company name parts (e.g., ["OpenAI", "Research"]).

    Returns:
        bool: True if the company name appears valid, False otherwise.
    """
    return 1 <= len(parts) <= 4
