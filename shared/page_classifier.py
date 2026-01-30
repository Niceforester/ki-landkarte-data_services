import logging
import re
from typing import Dict, List, Optional
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from shared.constants import MIN_IMPRINT_INDICATORS
from shared.models.crawl_results import CrawlResult
from shared.models.extractor_result import ExtractorResult
from shared.models.page import Page


class PageClassifier:
    # Regex pattern
    CATEGORY_PATTERNS = {
        "ki": [
            r"/ki\b",
            r"/ai\b",
            r"/artificial-intelligence",
            r"/kuenstliche-intelligenz",
            r"/machine-learning",
            r"/automatisierung",
        ],
        "services": [
            r"/leistungen",
            r"/services",
            r"/portfolio",
            r"/loesungen",
            r"/solutions",
        ],
        "imprint": [
            r"/imprint\b",
            r"/impressum\b",
            r"/legal\b",
        ],
        "career": [
            r"/karriere\b",
            r"/jobs?\b",
            r"/stellenangebote\b",
            r"/bewerbung\b",
            r"/job\b",
            r"/team\b",
            r"/internship\b",
            r"/praktikum\b",
            r"/career\b",
        ],
        "news": [
            r"/news\b",
            r"/blog\b",
            r"/presse\b",
            r"aktuelles",
            r"press(\b|-release\b)",
            r"events?\b",
            r"veranstaltungen?\b",
            r"updates?",
            r"media\b",
        ],
    }

    # Functions used in updater

    @staticmethod
    def classify_url_regex(url: str) -> Optional[str]:
        """Classifies a URL based on predefined regex patterns.

        Args:
          url: The URL to classify.

        Returns:
          A string representing the detected category (e.g., 'career', 'news', 'main'),
          or None if no category matches.
        """
        for category, patterns in PageClassifier.CATEGORY_PATTERNS.items():
            for pattern in patterns:
                # search regex with defined patterns, upper and lower case
                if re.search(pattern, url, re.IGNORECASE):
                    logging.info(
                        f"Regex match: category={category}, pattern={pattern}, url={url}"
                    )
                    return category
        return None

    @staticmethod
    def find_main_page(urls: list[str]) -> str | None:
        """Finds main-page-url by comparing which hostname occurs the most.

        Args:
            urls: list of urls

        Returns:
            main-page url
        """
        host_counts: dict[str, int] = {}
        logging.info(f"Finding main page for {len(urls)} urls")
        for url in urls:
            parsed_url = urlparse(url)
            if parsed_url.scheme and parsed_url.hostname:
                host = parsed_url.scheme + "://" + parsed_url.hostname
                host_counts[host] = host_counts.get(host, 0) + 1
        if not host_counts:
            logging.info(f"Found no main page for {len(urls)} urls")
            return None
        # take the host with the highest frequency
        main_page = max(host_counts, key=lambda host: host_counts[host])
        logging.info(f"Found main page: {main_page}")
        return main_page

    def find_contact_page_from_extractor_result(
        self, extractor_result: ExtractorResult
    ) -> Page | None:
        """Identify the contact page with URL and content scoring based on keywords.

        Args:
            extractor_result: ExtractorResult containing list of pages with URL and content.

        Returns:
            Best page for contact information, or None if no contact found.
        """
        logging.info("Starting extraction of contact details")

        if isinstance(extractor_result, ExtractorResult):
            pages: list[Page] = extractor_result.pages
        else:
            raw_pages = extractor_result.get("pages", [])
            pages = [Page(**p) for p in raw_pages if isinstance(p, dict)]

        if not pages:
            logging.info(f"No contact-page found from {len(pages)} pages")
            return None

        url_weighted: dict[str, int] = {
            "impressum": 10,
            "imprint": 10,
            "kontakt": 6,
            "unternehmen": 5,
            "about": 4,
            "about-us": 4,
            "company": 4,
            "index": 4,
        }
        content_keywords: list[str] = [
            "imprint",
            "impressum",
            "Straße",
            "str.",
            "telefon",
            "email",
            "postfach",
            "kontakt",
        ]

        best_score: int = -1
        best_page: Page | None = None

        for page in pages:
            # scoring page based on url and content
            score = self.score_page(page, url_weighted, content_keywords)
            # take the best page if score is higher than the previous best page
            if score > best_score:
                best_score = score
                best_page = page
        if best_page:
            logging.info(f"Best contact page: {best_page.url}")
        return best_page

    @staticmethod
    def score_page(
        page: Page, url_weights: Dict[str, int], content_keywords: List[str]
    ) -> int:
        """Create a numeric score for each page based on the url and content keywords
        to decide which is most likely to be the contact or imprint page to extract information from.
        A higher score means a likely chance of being a relevant page.

        Args:
            page: Page with url and content.
            url_weights: url weights to score the page based on url.
            content_keywords: list of keywords to score the page based on.

        Returns:
            summed up score of the page
        """
        url = page.url.lower()
        content = page.content.lower()
        # url scoring
        url_score = 0
        for match_url, weight in url_weights.items():
            if match_url in url:
                url_score += weight

        # content scoring
        content_score = 0
        for match_url in content_keywords:
            if match_url in content:
                content_score += 2
        logging.info(f"Calculated Score for Page: {url} is {url_score + content_score}")
        return url_score + content_score

    @staticmethod
    def find_imprint_page_from_crawl_result(crawl: CrawlResult) -> Page | None:
        """Searches for an imprint ("Impressum" or "Imprint") page in a CrawlResult.

        Inspects all pages within a CrawlResult to identify the one that most
        likely contains the imprint information. The detection is based on
        URL matching, title, headings, and element IDs or classes.

        Args:
          crawl: A `CrawlResult` object representing the full website crawl.

        Returns:
          The `Page` object corresponding to the imprint page if found,
          otherwise None.
        """
        for page in crawl.pages:  # check URL
            if "impressum" in page.url.lower() or "imprint" in page.url.lower():
                logging.info(f"Found imprint page: {page.url}")
                return page

        # alternatively use BeautifulSoup to analyze the headings, titles
        logging.info("Using BeautifulSoup to search for imprint")
        for page in crawl.pages:
            soup = BeautifulSoup(page.content, "html.parser")
            title = soup.title.string if soup.title and soup.title.string else ""
            headings = " ".join(h.get_text() for h in soup.find_all(["h1", "h2"]))
            # find id,class with imprint
            impressum = (
                soup.find(["section", "div"], id="impressum")
                or soup.find(["section", "div"], class_="impressum")
                or soup.find(["section", "div"], class_="Impressum")
            )

            impressum_text = ""
            if impressum:
                impressum_text = impressum.get_text()
            content = f"{title} {headings} {impressum_text}".lower()
            if "impressum" in content or "imprint" in content:
                logging.info("Page with imprint found with BeautifulSoup")
                return page
        logging.warning("No imprint found for " + page.url)
        return None

    @staticmethod
    def identify_imprint_page(page_url: str, content: str) -> bool:
        """
        Identify if a page is likely an imprint page.

        Args:
            page_url: URL of the page
            content: Page content to analyze

        Returns:
            bool: True if page is likely an imprint page
        """
        # Check URL patterns
        url_lower = page_url.lower()
        imprint_url_patterns = [
            "impressum",
            "imprint",
            "legal",
            "kontakt",
            "contact",
            "about",
            "ueber-uns",
            "about-us",
            "unternehmen",
        ]

        if any(pattern in url_lower for pattern in imprint_url_patterns):
            logging.info("Imprint page identified via URL pattern")
            return True

        # Check content for imprint indicators
        content_lower = content.lower()
        imprint_indicators = [
            "impressum",
            "imprint",
            "rechtliche hinweise",
            "angaben gemäß",
            "verantwortlich für den inhalt",
            "handelsregister",
            "registergericht",
            "ustidnr",
            "ust-id",
            "amtsgericht",
            "hrb",
            "hra",
        ]

        indicator_count = sum(
            1 for indicator in imprint_indicators if indicator in content_lower
        )

        is_imprint = indicator_count >= MIN_IMPRINT_INDICATORS
        if is_imprint:
            logging.info(
                f"Imprint page identified via content indicators: {indicator_count} found"
            )
        return is_imprint

    @staticmethod
    def find_imprint_page(
        pages: list[Page],
    ) -> Page | None:
        """
        Find the imprint page from pages.

        Args:
            pages: Page objects representing pages

        Returns:
            Page object if imprint found
        """
        logging.info("Searching for imprint page in ExtractorResult")

        # Check URLs for obvious imprint indicators
        for page in pages:
            url_lower = page.url.lower()
            if any(
                keyword in url_lower
                for keyword in ["impressum", "imprint", "legal-notice"]
            ):
                logging.info(f"Found imprint page via URL: {page.url}")
                return page

        # Check content for imprint indicators
        imprint_candidates = []
        for page in pages:
            if page.content and PageClassifier.identify_imprint_page(
                page.url, page.content
            ):
                imprint_candidates.append(page)

        if imprint_candidates:
            # Return the first candidate
            logging.info(
                f"Found imprint page via content analysis: {imprint_candidates[0].url}"
            )
            return imprint_candidates[0]

        logging.warning("No imprint page found")
        return None
