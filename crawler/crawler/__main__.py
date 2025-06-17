import sys
import json

import requests
from requests.exceptions import Timeout, ConnectionError
from datetime import date
import validators
from typing import List, Dict, Any

PageType = Dict[str, str]
CrawlType = Dict[str, Any]


def main(input_url: str):
    """
    This is the Crawler Mock API
    Before main an input.json document is unpacked.
    The main gets the unpacked Json formatted string as an argument.
    The URLs are validated.
    For each URL a new CrawlResult (dictionary) is created.
    Then a list of subpages (Mock)
    For each subpage a new entry (dictionary) in 'pages' is created.
    The CrawlResult is appended to the list of C.R.
    The CrawlResults get formatted to a Json formatted string.
    """

    today_obj = date.today()
    today = today_obj.strftime("%Y-%m-%d")

    # Json Input is transformed to a dictionary
    urls_dict = json.loads(input_url)

    # list of URLs is extracted from the dictionary
    urls_list = urls_dict["urls"]

    urls_list_validated: List[str] = []
    # Validate the URL and put it in a list of validated URLs
    for url in urls_list:
        if validators.url(url):
            urls_list_validated.append(url)

    # List of CrawlResults is initialised
    crawl_results: List[Dict] = []

    # Going through the given URLs
    for url in urls_list_validated:
        new_crawl: CrawlType = {
            "tld": url,
            "pages": [],
        }
        # Subpages are determined (further example: url + "newsletter")
        sub_pages = [url + "impressum"]
        # Going through the found subpages
        for suburl in sub_pages:
            # Adding the HTMl content from the subpage
            try:
                html = requests.get(suburl, timeout=20)
                page: PageType = {
                    "url": suburl,  # Adding the Domain
                    "date": today,  # Adding the date
                    "html": "",
                }
                page["html"] = html.text
            except Timeout:  # Timeout-Handling after 20s
                print(f"HTTPS request timeout for: {suburl}")
            except ConnectionError:
                print(f"Connection error fetching {suburl}")
            # Adding the subpage-Json to the List of pages in the CrawResult
            new_crawl["pages"].append(page)

        # Adding the CrawlResult to the list of CrawlResults
        crawl_results.append(new_crawl)

    crawl_result_string = []
    # Going through the list of CrawlResults
    for CrawlResult in crawl_results:
        # Turning the CrawlResult into a Json-string
        crawl_result_string.append(json.dumps(CrawlResult))

    return crawl_result_string


if __name__ == "__main__":
    # Handover argument (Filename)
    # A Json file with a list of URLs
    if len(sys.argv) != 2:
        print("Usage: python -m crawler input.json")
    else:
        # Input-file is opened as a file
        with open(sys.argv[1], "r") as f:
            input_string = f.read()
        output = main(input_string)
        for element in output:
            print(element)
