from bs4 import BeautifulSoup
from .data_model import CrawlResult


def extract_plaintext(html: str) -> str:
    """Converts raw HTML to cleaned plain text for extraction"""
    soup = BeautifulSoup(html, "html.parser")


    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    return "".join(line.strip() for line in text.splitlines() if line.strip())



def crawlresult_find_impressum(crawl: CrawlResult) -> bool:
    """"Checks the whole Crawlreuslt given to Extractor Page for Page and if no Impressum is found returns the Information that we dont know of the Crawl is from Mitteldeutschland"""

    for page in crawl.pages: # check URL
        if "impressum" in page.url.lower():
            return True
        #alternatively use BeautifulSoup to analyse the headings, titles
        soup = BeautifulSoup(page.html, "html.parser")
        stringimpressum = "impressum"

        title = soup.title.string if soup.title and soup.title.string else ""
        headings = " ".join(h.get_text() for h in soup.find_all(["h1", "h2"]))
        #find id with impressum
        impressum = (
                soup.find(["section", "div"], id="impressum") or
                soup.find(["section", "div"], class_="impressum") or soup.find(["section", "div"], class_="Impressum")
        )


        # Todo diskuss possible Elements to add with someone wo knows better
        if impressum:
            # only returns when imppressum in on section
            impressum_text = impressum.get_text()
        else:
            impressum_text = "Nothing Found"

        content = f"{title} {headings} {impressum_text}".lower()
        if "impressum" in content:
            return True

    return False
