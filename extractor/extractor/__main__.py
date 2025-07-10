import argparse
import json
from json import JSONDecodeError

from .data_extraction import extract_from_crawlresult
from shared.models.crawl_results import CrawlResult
from shared.models.page import Page
import os


def main():
    """
    Load CrawlResult JSON, extract company data, print as JSON
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Path to JSON file", required=True)

    args, _ = parser.parse_known_args()

    if args.file is not None:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                data = json.load(f)
                tld = data["tld"]
                pages = [Page(**p) for p in data["pages"]]
                crawl = CrawlResult(tld=tld, pages=pages)

            result = extract_from_crawlresult(crawl)
            if result:
                json_output = result.model_dump(mode="json")
                print(json.dumps(json_output, indent=2))
                # override or create extracted_results.json file in extractor/extractor/ directory
                target_file = os.path.join(
                    os.path.dirname(__file__), "extracted_results.json"
                )

                # save in .json file
                with open(target_file, "w", encoding="utf-8") as f:
                    json.dump(json_output, f, indent=2, ensure_ascii=False)

        except JSONDecodeError as e:
            print(f"Error reading JSON: {e}")
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()
