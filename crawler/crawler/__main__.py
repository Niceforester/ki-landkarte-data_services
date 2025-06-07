import sys
import json
import requests
from datetime import date
import validators
from setuptools.package_index import distros_for_url

'''
Hallo Amalia, dein To Do!
Pull den origin von data_service in dein main branch 
dann rebase main-branch und feature-branch
und lege den Unit-Test in dem test ordner an...
hä rebase ich die main in mein feature
oder mein feature in die main und dann neue feature branch?
Test ist nicht schwer einfach nur die main 
        test_data = {
            "urls": ["www.example.com"]
        }

        result = main(test_data)
Jetzt auch geändert das sie einen String als argument bekommt die main 
Datei auspacken passiert beim Aufruf
Bis Sonntag fertig werden nicht...
Aber auch in Berlin sein...
'''


def main(input_string):
    """
Hier doch genau dokumentieren
    """

    print('crawling...')

    # The date of the crawling
    todayObj = date.today()
    today = todayObj.strftime('%Y-%m-%d')

    # Json is transformed to a dictionary
    urls_dict = json.loads(input_string)

    # list of URLs is extracted from the dictionary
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
        # Input-file is opened as a file
        with open(sys.argv[1], "r") as f:
            input_string = f.read()
        output = main(input_string)
        for element in output:
            print(element)
