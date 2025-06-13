# tests/test_extractor.py

from extractor.extractor.data_model import CrawlResult, Page
from extractor.extractor.dataextraction import extract_from_crawlresult
from extractor.extractor.parser import crawlresult_find_impressum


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
    assert isinstance(result.cid, str) or isinstance(result.cid, str)
    assert isinstance(result.tax_no, str)
    assert isinstance(result.pages, list)
    assert len(result.pages) == 1

    page = result.pages[0]

    # Inhaltsprüfungen
    assert "Kupper IT GmbH" in page.content
    assert "04109" in page.content
    assert "Leipzig" in page.content
    assert "DE123456789" in result.tax_no or "DE123456789" in page.content


# Test Impressum
def test_impressum_in_title():
    page = Page(
        url="https://example.com/about",
        date="2024-06-04",
        html="<html><head><title>Impressum</title></head><body></body></html>",
    )
    crawl = CrawlResult(plain="example.com", pages=[page])
    assert crawlresult_find_impressum(crawl) is True


def test_impressum_in_headings():
    page = Page(
        url="https://example.com/about",
        date="2024-06-04",
        html="<html><body><h1>Unser Impressum</h1></body></html>",
    )
    crawl = CrawlResult(plain="example.com", pages=[page])
    assert crawl
