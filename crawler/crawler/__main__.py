import asyncio

from shared.rabbitmq.data_service_logger import setup_logger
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
    """Asynchronous adapter for the `crawl` function.

    Converts a JSON-formatted input string into a crawl request,
    executes the crawling process, and returns the results as a JSON string.

    Args:
        input_str: JSON-formatted string containing URLs to crawl.

    Returns:
        A JSON-formatted string containing crawl results, including
        top-level domains, subpages, and their HTML content.

    Raises:
        Exception: If crawling fails or no data could be retrieved.
    """
    logging.info("CrawlRequest JSON received: " + input_str)
    try:
        results = crawl(input_str)

        if results:
            result_json = [
                json.loads(crawl_results.model_dump_json()) for crawl_results in results
            ]
            logging.info("CrawlResult JSON is about to return")
            return json.dumps(result_json, ensure_ascii=False)
        else:
            logging.error("Nothing was crawled")
            raise Exception("error: Nothing crawled.")
    except Exception as e:
        logging.error(f"Crawling failed: {e}")
        raise Exception(f"Crawling failed: {e}")


def main():
    """Main entry point for the crawler service.

    This function either:
      - Runs the crawler locally on a provided JSON file using `--file`, or
      - Starts the asynchronous worker loop that listens to RabbitMQ queues
        (`CRAWLER_INPUT_QUEUE` and `CRAWLER_OUTPUT_QUEUE`).

    Args:
        None. (Command-line arguments are parsed internally.)

    Returns:
        None. The function writes crawl results to a JSON file or sends
        them to the RabbitMQ output queue.

    Raises:
        JSONDecodeError: If the input file contains invalid JSON.
        Exception: For general runtime errors during crawling or file I/O.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Path to JSON file")

    args, _ = parser.parse_known_args()

    setup_logger()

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
            logging.error(f"Error reading JSON: {e}")
        except Exception as e:
            logging.error(f"Error: {e}")
    else:
        logging.info("RabbitMQ asynchronous worker loop started")
        asyncio.run(
            run_worker_loop(CRAWLER_INPUT, CRAWLER_OUTPUT, crawler_worker_function)
        )


if __name__ == "__main__":
    main()
