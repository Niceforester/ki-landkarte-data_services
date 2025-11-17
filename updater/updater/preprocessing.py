from typing import Dict


def normalize_url(url: str) -> str:
    """Normalize a raw URL string for consistent feature extraction.

    This function trims whitespace and converts the URL to lowercase
    to ensure uniform comparison and processing.

    Args:
        url (str): The raw input URL.

    Returns str: approved Url without formatting spaces
    """
    url = url.strip()
    return url.lower()


def cut_text_snippet(page: Dict, max_words: int = 100) -> str:
    """Extract a short text snippet from a given web page dictionary.

    The function retrieves the page URL and the first `max_words` words of its
    content to form a short textual representation that can be used for
    feature extraction or classification.

    Args:
        page (Dict): A dictionary representing a page (usually from an ExtractorResult).
        max_words (int, optional): Maximum number of words to include in the snippet.
                                   Defaults to 100.

    Returns str: feature string containing url and snippet
    """
    url = normalize_url(page.get("url", ""))
    content = page.get("content", "")
    words = content.split()
    snippet = " ".join(words[:max_words])
    return f"{url} {snippet}"
