import requests

"""Nimm eine Liste an URLs Rückgabe: Liste an CrawlResult."""

def main():

    print('crawling...')
    eingabe = input('Gib eine Liste an URLs (mit Kommas getrennt): ')

    urls = eingabe.split(',')

    htmls = []
    for url in urls:
        html = requests.get('https://' + url)
        htmls.append(html.text)


    print(htmls)


if __name__ == "__main__":
    main()
