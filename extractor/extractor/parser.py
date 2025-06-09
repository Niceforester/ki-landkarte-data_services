from bs4 import BeautifulSoup


def extract_plaintext(html: str) -> str:
    """Converts raw HTML to cleaned plain text for extraction"""
    soup = BeautifulSoup(html, "html.parser")

    # plain_text = html_to_text(raw_html)
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    return "".join(line.strip() for line in text.splitlines() if line.strip())
