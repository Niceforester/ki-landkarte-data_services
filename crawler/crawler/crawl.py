import json
from crawler.crawler.visit_web import get_html, validate
from typing import List
from shared.models.crawl_results import CrawlResult


def crawl(input_urls: str) -> List[str]:
    """
    Takes a list of URLs (json formatted string) and crawls them.
    Gives back a list of CrawlResults (json formatted string).
    Before crawling the URLs are validated.
    The CrawlResult holds the top-level-domain, the date of the crawl and
    a list of Pages, where the sub-url and the crawled HTML is saved.
    :param input_urls: URLs to crawl in a JSON formatted string
    :return: List of CrawlResults as a string
    """

    # Json Input is transformed to a dictionary
    urls_dict = json.loads(input_urls)

    if "urls" not in urls_dict:
        return []

    # list of URLs is extracted from the dictionary
    urls_list: List[str] = urls_dict["urls"]

    # check the url syntax and put it in a list of validated URLs
    urls_valid: List[str] = validate(urls_list)

    # List of CrawlResults is initialised
    crawl_results_list: List[CrawlResult] = []

    # Going through the given URLs
    for top_url in urls_valid:
        # For #17 we need the HTML of the tld to find the subpages in it
        first_page = get_html(top_url)
        if first_page is not None:
            new_crawl = CrawlResult(tld=top_url, pages=[])
            # Adding the subpage-Json to the List of pages in the CrawResult
            new_crawl.pages.append(first_page)
            # Mock implementation: subpages are determined (further example: url + "newsletter") implemented in #17
            sub_urls: List[str] = [top_url + "impressum"]
            # check the url syntax and put it in a list of validated URLs
            sub_urls_valid: List[str] = validate(sub_urls)
            # Going through the sub-urls
            for sub_url in sub_urls_valid:
                # Getting the HTMl content from the subpage
                sub_page = get_html(sub_url)
                if sub_page is not None:
                    # Adding the subpage-Json to the List of pages in the CrawResult
                    new_crawl.pages.append(sub_page)

            # Adding not empty CrawlResult to the list of CrawlResults
            crawl_results_list.append(new_crawl)

    crawl_results_string: List[str] = []
    # Going through the list of CrawlResults
    for crawl_result in crawl_results_list:
        # Turning the CrawlResult into a Json-string
        crawl_results_string.append(crawl_result.model_dump_json())

    return crawl_results_string
