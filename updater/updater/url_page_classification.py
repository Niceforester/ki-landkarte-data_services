import logging

from updater.updater.url_classification_methods import URLClassifier

# instance of used url classifier
url_classifier = URLClassifier()


def classify_pages_by_url(pages: list[dict]) -> dict[str, str]:
    """
    Classify the given pages from the ExtractorResult into the categories of the UpdaterResult.
    Args:
    pages list[dict]: pages from ExtractorResult

    Returns dict: url mapping on categories
    """
    # get urls from the pages and populate array with them
    urls = []
    for p in pages:
        urls.append(p["url"])
    logging.info(f"{len(urls)} pages were found to classify")
    # get decision from classification method
    results = [url_classifier.classify_url_all_methods(p) for p in pages]

    category_map = {
        "main": "",
        "career": "",
        "news": "",
    }
    # match categories to a category map
    for i, url_category in enumerate(results):
        if isinstance(url_category, str) and url_category in category_map:
            category_map[url_category] = urls[i]
    logging.info(f"Final category map for {len(category_map)} pages was determined")
    return category_map
