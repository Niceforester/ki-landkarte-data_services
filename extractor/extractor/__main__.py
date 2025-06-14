import argparse
import json
from .dataextraction import extract_from_crawlresult
from extractor.extractor.data_model import CrawlResult, Page
from dataclasses import asdict




def main():
    """Load CrawlResult JSON, extract company data, print as JSON."""
    print("extracting...")
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input", nargs="+", required=True, help="Eine oder mehrere JSON-Dateien"
    )  # take more than one file nargs='+'

    args = parser.parse_args()

    all_pages = []
    first_tld = None

    for input_file in args.input:
        with open(input_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if first_tld is None:
                first_tld = data["tld"]
            all_pages.extend([Page(**p) for p in data["pages"]])

    crawl = CrawlResult(plain=first_tld, pages=all_pages)
    result_ExtractorResult = [extract_from_crawlresult(crawl)]

    print(json.dumps([asdict(r) for r in result_ExtractorResult], indent=2))
    # save to file
    with open("extracted_results.json", "w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in result_ExtractorResult], f, indent=2)


if __name__ == "__main__":
    main()
