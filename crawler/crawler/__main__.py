import sys
import json

import requests
from requests.exceptions import Timeout, ConnectionError
from datetime import date
import validators


def main(input_string):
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

    print("crawling...")

    # The date of the crawling
    todayObj = date.today()
    today = todayObj.strftime("%Y-%m-%d")

    # Json is transformed to a dictionary
    urls_dict = json.loads(input_string)

    # list of URLs is extracted from the dictionary
    urls_list = urls_dict["urls"]

    urls_list_validated = []
    # Validate the URL and put it in a list of validated URLs
    for url in urls_list:
        if validators.url(url):
            urls_list_validated.append(url)

    # List of CrawlResults is initialised
    CrawlResults = []

    # Going through the given URLs
    for url in urls_list_validated:
        # Making a new CrawResult-Json
        newCrawl = {
            "tld": url,  # Adding the Top-Level-Domain
            "pages": [],
        }
        # Subpages are determined (further example: url + "newsletter")
        subPages = [url + "impressum"]
        # Going through the found subpages
        for suburl in subPages:
            # Making a new pages-Json
            page = {
                "url": suburl,  # Adding the Domain
                "date": today,  # Adding the date
                "html": "str",
            }
            # Adding the HTMl content from the subpage
            try:
                html = requests.get(suburl, timeout=20)
                page["html"] = html.text
            except Timeout:  # Timeout-Handling after 20s
                print(f"HTTPS request timeout for: {suburl}")
            except ConnectionError:
                print(f"Connection error fetching {suburl}")
            # Adding the subpage-Json to the List of pages in the CrawResult
            newCrawl["pages"].append(page)

        # Adding the CrawlResult to the list of CrawlResults
        CrawlResults.append(newCrawl)

    crawlResultString = []
    # Going through the list of CrawlResults
    for CrawlResult in CrawlResults:
        # Turning the CrawlResult into a Json-string
        crawlResultString.append(json.dumps(CrawlResult))

    return crawlResultString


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
