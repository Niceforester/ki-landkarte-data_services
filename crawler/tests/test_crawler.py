import json
from crawler.crawler.crawl import crawl


def test_main_kupper():
    test_data = """{
        "urls": ["https://www.kupper-it.com/"]}"""

    result = crawl(test_data)

    # is the result a list
    assert isinstance(result, list)
    # is the list not empty
    assert len(result) > 0

    # Turn the first element to a dictionary, to test the elements of it
    result_dict = json.loads(result[0])

    # test the entries of the crawl result
    assert result_dict["tld"] == "https://www.kupper-it.com/"
    assert result_dict["pages"][0]["url"] == "https://www.kupper-it.com/impressum"
    # Tests if part of the html is in the string
    assert (
        """<!DOCTYPE html>\n<html lang=\"de\" dir=\"ltr\">\n<head>\n\n<meta charset=\"utf-8\">\n<!-- \n\t/////////////////////////////////////////////////////////////////////////////////////\n\t// TYPO3 implementation by KUPPER IT GmbH - https://www.kupper-it.com/websolutions"""
        in result_dict["pages"][0]["content"]
    )


def test_main_invalid():
    # URL without http... or other protocol will not work
    test_data = """{
        "urls": ["www.invalid.com/"]}"""

    result = crawl(test_data)

    # Is it a list?
    assert isinstance(result, list)
    # Is it an empty list?
    assert len(result) == 0
