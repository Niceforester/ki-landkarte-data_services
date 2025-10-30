import json
from crawler.crawler.visit_web import get_html, validate, find_links
from typing import List
from shared.models.crawl_results import CrawlResult
import logging


def crawl(input_urls: str) -> List[CrawlResult]:
    """Crawls a list of given URLs and their subpages.

    The function takes a JSON-formatted string containing URLs, validates them,
    fetches their HTML content, extracts subpage links, validates and crawls
    those subpages as well. The result is a list of `CrawlResult` objects,
    each containing the top-level domain (TLD), crawl date, and a list of
    successfully fetched pages.

    Args:
        input_urls: A JSON-formatted string containing a key `"urls"` with a list of URLs to crawl.

    Returns:
        A list of `CrawlResult` objects. Each object contains the top-level domain and
        a list of successfully crawled `Page` instances.

    Raises:
        json.JSONDecodeError: If the input string is not valid JSON.
        KeyError: If the JSON does not contain the `"urls"` key.
        Exception: For unexpected errors during crawling or network requests.
    """
    # Json Input is transformed to a dictionary
    urls_dict = json.loads(input_urls)

    if "urls" not in urls_dict:
        return []

    # list of URLs is extracted from the dictionary
    urls_list: List[str] = urls_dict["urls"]

    # check the url syntax and put it in a list of validated URLs
    urls_valid: List[str] = validate(urls_list)
    logging.info(f"Valid URLs: {len(urls_valid)}")

    # List of CrawlResults is initialized
    crawl_results_list: List[CrawlResult] = []

    # Going through the given URLs
    for top_url in urls_valid:
        # For #17 we need the HTML of the tld to find the subpages in it
        first_page = get_html(top_url)
        if first_page is not None:
            new_crawl = CrawlResult(tld=top_url, pages=[])

            # Adding the main-page to the List of pages in the CrawResult
            new_crawl.pages.append(first_page)

            # Subpages are determined (further example: url + "newsletter") implemented in #17
            sub_urls: List[str] = find_links(first_page)

            logging.info(f"Found Sub-URLs of {top_url}: {len(sub_urls)}")

            # check the url syntax and put it in a list of validated URLs
            sub_urls_valid: List[str] = validate(sub_urls)

            logging.info(f"Valid Sub-URLs of {top_url}: {len(sub_urls_valid)}")

            # Going through the sub-urls
            for sub_url in sub_urls_valid:
                # Getting the HTMl content from the subpage
                sub_page = get_html(sub_url)
                if sub_page is not None:
                    # Adding the subpage-Json to the List of pages in the CrawResult
                    new_crawl.pages.append(sub_page)

            logging.info(f"All Crawled Pages of {top_url}: {len(new_crawl.pages)}")

            # Adding not empty CrawlResult to the list of CrawlResults
            crawl_results_list.append(new_crawl)
        else:
            logging.warning("The content for " + top_url + " is empty")
    return crawl_results_list
