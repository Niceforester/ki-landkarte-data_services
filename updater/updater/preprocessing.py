from typing import Dict


def normalize_url(url: str) -> str:
    """
    Clean a raw URL string for feature extraction.
    Args: url str: Url

    Returns: str: approved Url without formatting spaces
    """
    # strip spaces
    url = url.strip()
    # search only in lowercase
    return url.lower()


def cut_text_snippet(page: Dict, max_words: int = 100):
    """
    Extract text snippet from content
    Args:
        page dict: Page Basemodel
        max_words int, optional: number of words to extract, default is 100

    Returns: str: feature string containing url and snippet
    """
    url = normalize_url(page.get("url", ""))
    content = page.get("content", "")
    words = content.split()
    snippet = " ".join(words[:max_words])
    return f"{url} {snippet}"
