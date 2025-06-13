# tests/test_extractor.py

from extractor.extractor.data_model import CrawlResult, Page
from extractor.extractor.dataextraction import extract_from_crawlresult
from extractor.extractor.parser import extract_plaintext
import extractor.extractor.parser as parser_fail
from lxml.etree import ParserError


def test_extract_from_crawlresult_with_valid_data():
    """
    Test extraction from a valid CrawlResult that includes
    an Impressum page and a Mitteldeutschland postal code.
    """
    html = """
    <html>
      <head><title>Impressum</title></head>
      <body>
        <p>Firma: Kupper IT GmbH</p>
        <p>Adresse: Prager Straße 15</p>
        <p>04109 Leipzig</p>
        <p>USt-ID: DE123456789</p>
        <p>Branche: IT-Dienstleistungen</p>
      </body>
    </html>
    """

    crawl = CrawlResult(
        plain="www.kupper-it.com",
        pages=[
            Page(
                url="https://www.kupper-it.com/impressum",
                date="2024-06-01",
                html=html,
            )
        ],
    )

    result = extract_from_crawlresult(crawl)
    assert result is not None
    assert isinstance(result.uid, str) or isinstance(result.cid, str)
    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1

    page = result.pages[0]

    # Inhaltsprüfungen
    assert "Kupper IT GmbH" in page.content
    assert "04109" in page.content
    assert "Leipzig" in page.content
    assert "DE123456789" in result.tax_no or "DE123456789" in page.content


def test_extract_plaintext_lxml_path():
    html = """
    <!DOCTYPE html>
<html lang="de">
<head> <p>Hello Mitteldeutschland<p>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="profile" href="http://gmpg.org/xfn/11">
<link rel="pingback" href="https://easyrechtssicher.de/xmlrpc.php">
    """
    text = extract_plaintext(html)

    # Erwartete Zeilenabfolge ohne <script>-Inhalt
    expected_lines = ["Hello Mitteldeutschland"]
    assert text.split("\n") == expected_lines


## Attention: KI generiert um fehler wirklich zuverlässig auszulösen
def test_extract_plaintext_bs4_fallback(monkeypatch):
    """Force BeautifulSoup fallback by making lxml raise ParserError."""

    # Ersatzfunktion, die immer den Error imer wirft
    def raise_error(*_a, **_kw):
        raise ParserError("forced error")

    # lxml-Fast-Path außer Kraft setzen
    monkeypatch.setattr(parser_fail.html, "fromstring", raise_error)

    broken_html = "<html><body><h1>Fallback</h1><script>"
    assert extract_plaintext(broken_html) == "Fallback"
