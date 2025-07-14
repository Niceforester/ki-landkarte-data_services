import asyncio

from shared.rabbitmq.rabbitmq_ds import run_worker_loop
import argparse
import os
import json
from json import JSONDecodeError
import logging

from crawler.crawler.crawl import crawl


CRAWLER_INPUT = "CRAWLER_INPUT_QUEUE"
CRAWLER_OUTPUT = "CRAWLER_OUTPUT_QUEUE"


async def crawler_worker_function(input_str: str) -> str:
    """
    Async adapter for the crawl function to match (str) -> Awaitable[str] signature.
    Takes JSON input as string, returns JSON output as string.
    """
    try:
        results = crawl(input_str)

        if results:
            result_json = [
                json.loads(crawl_results.model_dump_json()) for crawl_results in results
            ]
            return json.dumps(result_json, ensure_ascii=False)
        else:
            raise Exception("error: Nothing crawled.")
    except Exception as e:
        raise Exception(f"Crawling failed: {e}")


def main():
    """
    Handover argument (Filename) before the crawl-method
    The argument: a Json file with a list of URLs (input.json)
    Prints the Result as a JSON in crawl_results.json
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Path to JSON file")
    parser.add_argument("--log", action="store_true", help="Enable logging output")

    args, _ = parser.parse_known_args()

    if args.log:
        logging.basicConfig(level=logging.INFO)
    else:
        logging.basicConfig(level=logging.WARNING)

    if args.file is not None:
        try:
            # Input-file is opened as a file
            with open(args.file, "r") as f:
                input_string = f.read()
            crawl_results = crawl(input_string)

            crawl_results_json = [
                json.loads(crawl_result.model_dump_json())
                for crawl_result in crawl_results
            ]

            # override or create extracted_results.json file in crawler/crawler/ directory
            target_file = os.path.join(os.path.dirname(__file__), "crawl_results.json")
            # save in .json file
            with open(target_file, "w", encoding="utf-8") as f:
                json.dump(crawl_results_json, f, indent=2, ensure_ascii=False)
        except JSONDecodeError as e:
            print(f"Error reading JSON: {e}")
        except Exception as e:
            print(f"Error: {e}")
    else:
        asyncio.run(
            run_worker_loop(CRAWLER_INPUT, CRAWLER_OUTPUT, crawler_worker_function)
        )


if __name__ == "__main__":
    main()
