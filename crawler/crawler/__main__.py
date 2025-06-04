import sys
import json
import requests
from datetime import date

def main():

    print('crawling...')

    # The date of the crawling
    todayObj = date.today()
    today = todayObj.strftime('%Y-%m-%d')

    # Handover argument (Filename)
    # A Json file with a list of URLs
    if len(sys.argv) != 2:
        print("Usage: python script.py input.json")
        return

    json_file = sys.argv[1]
    with open(json_file, 'r') as f:
        # Json is transformed to a dictionary
        urls_dict = json.load(f)

    # list of URLs is extracted from the dict
    urls_list = urls_dict['urls']

    # List of CrawlResults is initialised
    CrawlResults = []

    # Going through the given URLs
    for url in urls_list:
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
            html = requests.get('https://' + suburl)
            page['html'] = html.text
            # Adding the subpage-Json to the List of pages in the CrawResult
            newCrawl['pages'].append(page)


        # Adding the CrawlResult to the list of CrawlResults
        CrawlResults.append(newCrawl)




    # Going through the list of CrawlResults
    for CrawlResult in CrawlResults:
        # Turning the CrawlResult into a Json-string
        crawlResultString = json.dumps(CrawlResult)

        print(crawlResultString)

    return CrawlResults

if __name__ == '__main__':
    main()
