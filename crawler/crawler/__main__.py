import sys
import json
import requests
from datetime import date
import validators
from setuptools.package_index import distros_for_url


def main(input_file):
    """

    """

    print('crawling...')

    # The date of the crawling
    todayObj = date.today()
    today = todayObj.strftime('%Y-%m-%d')

    # Input-file is opened as a file
    with open(input_file, "r") as f:
        # Json is transformed to a dictionary
        urls_dict = json.load(f)

    # list of URLs is extracted from the dict
    urls_list = urls_dict['urls']
    urls_list_validated = []

    # Validate the URL and put it in a list of validated URLs
    for url in urls_list:
        if  validators.url(url):
            urls_list_validated.append(url)


    # List of CrawlResults is initialised
    CrawlResults = []

    # Going through the given URLs
    for url in urls_list_validated:
        # Making a new CrawResult-Json
        newCrawl = {   "tld": url, # Adding the Top-Level-Domain
                       "pages": []
                    }
        # Subpages are determined (further example: url + "newsletter")
        subPages = [url + "impressum"]
        # Going through the found subpages
        for suburl in subPages:
            # Making a new pages-Json
            page =  {"url": suburl, # Adding the Domain
                    "date": today, # Adding the date
                    "html": "str"
                    }
            # Adding the HTMl content from the subpage
            #html = requests.get('https://' + suburl) /// Check this !!!
            html = requests.get(suburl)
            page['html'] = html.text
            # Adding the subpage-Json to the List of pages in the CrawResult
            newCrawl['pages'].append(page)


        # Adding the CrawlResult to the list of CrawlResults
        CrawlResults.append(newCrawl)


    crawlResultString = []
    # Going through the list of CrawlResults
    for CrawlResult in CrawlResults:
        # Turning the CrawlResult into a Json-string
        crawlResultString.append(json.dumps(CrawlResult))

    return crawlResultString

if __name__ == '__main__':

    # Handover argument (Filename)
    # A Json file with a list of URLs
    if len(sys.argv) != 2:
        print("Usage: python -m crawler input.json")
    else:
        output = main(sys.argv[1])
        for element in output:
            print(element)
