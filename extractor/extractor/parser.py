
from typing import List
from lxml import etree, html
from bs4 import BeautifulSoup

manual_tags_to_ignore: List[str] = [
    "script", "style", "noscript",
    "header", "footer", "nav", "form",
    "svg", "canvas", "iframe"]

def extract_plaintext(raw_html: str) -> str:
    """Return visible plain textfast via lxml - research by Tien fallback is because known good from experimentation BeautifulSoup."""

    """Return plain text for ExtractorResult"""
    try:
        root = html.fromstring(raw_html)
        etree.strip_elements(root, *manual_tags_to_ignore, with_tail=False)


        lines = []
        #parse through body of website
        for line in root.xpath("//body//text()"):
            #strip spaces
            del_space = line.strip()
            if del_space:
                lines.append(del_space)
            #every line brak /n
            text = "\n".join(lines)
        return text
        #possible errors to add Xml, Javascript
    except (etree.ParserError, ValueError):
        # BeautifulSoup-Fallback
        soup = BeautifulSoup(raw_html, "html.parser")
        for tag in soup(manual_tags_to_ignore):
            tag.decompose()

        # heading equvivalent to enter/line break
        for i in range(1, 7):
            for tag in soup.find_all(f"h{i}"):
                tag.insert_after(soup.new_string("\n"))

        lines = [
            ln.strip() for ln in soup.get_text("\n").splitlines()
            if ln.strip()
        ]
        return "\n".join(lines)
