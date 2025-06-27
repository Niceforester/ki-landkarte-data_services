import json
import requests
from requests.exceptions import Timeout, ConnectionError
from datetime import datetime
import validators
from typing import List
from shared.models.crawl_results import CrawlResult
from shared.models.page import Page


def crawl(input_url: str):
    """
    This is the Crawler Mock API
    Before main an input.json document is unpacked.
    The main gets the unpacked Json formatted string as an argument.
    The URLs are validated.
    For each URL a new CrawlResult (pydantic data model) is created.
    Then a list of subpages (Mock)
    For each subpage a new Page (pydantic data model) in 'pages' is created.
    The CrawlResult is appended to the list of C.R.
    The CrawlResults get transformed to a Json formatted string.
    """

    today = datetime.today()

    # Json Input is transformed to a dictionary
    urls_dict = json.loads(input_url)

    # list of URLs is extracted from the dictionary
    urls_list: List[str] = urls_dict["urls"]

    urls_list_validated: List[str] = []
    # Validate the URL and put it in a list of validated URLs
    for url in urls_list:
        if validators.url(url):
            urls_list_validated.append(url)

    # List of CrawlResults is initialised
    crawl_results_list: List[CrawlResult] = []

    # Going through the given URLs
    for url in urls_list_validated:
        new_crawl = CrawlResult(tld=url, pages=[])
        # Subpages are determined (further example: url + "newsletter")
        pages_to_crawl: List[str] = [url + "impressum"]
        # Going through the found subpages
        for sub_url in pages_to_crawl:
            # Adding the HTMl content from the subpage
            try:
                html = requests.get(sub_url, timeout=20)
                page = Page(
                    url=sub_url,  # Adding the Domain
                    date=today,
                    content=html.text,
                )
                # Adding the subpage-Json to the List of pages in the CrawResult
                new_crawl.pages.append(page)
            except Timeout:  # Timeout-Handling after 20s
                print(f"HTTPS request timeout for: {sub_url}")
            except ConnectionError:
                print(f"Connection error fetching {sub_url}")

        # Adding the CrawlResult to the list of CrawlResults
        crawl_results_list.append(new_crawl)

    crawl_results_string: List[str] = []
    # Going through the list of CrawlResults
    for crawl_result in crawl_results_list:
        # Turning the CrawlResult into a Json-string
        crawl_results_string.append(crawl_result.model_dump_json())

    return crawl_results_string
