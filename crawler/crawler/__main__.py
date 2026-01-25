import argparse
import asyncio
import json
import logging
import os
from json import JSONDecodeError
from typing import List

from shared.models.crawl_request import CrawlRequest
from shared.models.crawl_results import CrawlResult
from shared.models.reference_object import ReferenceObject
from shared.services.api_connection import get_blacklist, post_crawl_result
from shared.services.data_service_logger import setup_logger
from shared.services.rabbitmq_ds import run_worker_loop

from crawler.crawler.crawl import crawl

CRAWLER_INPUT = "CRAWLER_INPUT_QUEUE"
CRAWLER_OUTPUT = "CRAWLER_OUTPUT_QUEUE"


async def crawler_worker_function(input_str: str) -> str | None:
    """Asynchronous adapter for the `crawl` function.

    Converts a JSON-formatted input string into a crawl request,
    executes the crawling process, and returns the results as a JSON string.
    Receives a JSON-formatted CrawlRequest from RabbitMQ (a list of URLs),
    executes the crawling process, posts each CrawlResult to the API,
    and returns references to the uploaded results as a JSON string.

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
        request: CrawlRequest = CrawlRequest.model_validate_json(input_str)

        if not request.urls:
            logging.warning("CrawlRequest included no URLs")
            return None

        blacklist: set[str] = await get_blacklist()

        references: List[ReferenceObject] = []
        for start_url in request.urls:
            loop = asyncio.get_running_loop()
            results: List[CrawlResult] = await loop.run_in_executor(
                None, crawl, start_url, blacklist
            )

            for result in results:
                try:
                    reference_object = await post_crawl_result(result)
                    references.append(reference_object)
                    logging.info(f"Uploaded CrawlResult (Ref: {reference_object.id})")
                except Exception as upload_err:
                    logging.error(f"Failed to upload CrawlResult: {upload_err}")

        logging.info(f"Returned ReferenceObjects to RabbitMQ: {references}")
        return json.dumps([ref.model_dump() for ref in references], ensure_ascii=True)

    except Exception as e:
        logging.error(f"Crawling failed: {e}")
        raise Exception(f"Crawling failed: {e}")


def main() -> None:
    """Main entry point for the crawler service.

    Parses optional command-line arguments and either:
      1. Runs the crawler locally on a provided JSON file (`--file`), or
      2. Starts the asynchronous worker loop that listens to RabbitMQ queues
         (`CRAWLER_INPUT_QUEUE` and `CRAWLER_OUTPUT_QUEUE`).

    If `--use-api` is provided, crawl results are automatically uploaded to the API
    instead of only being written locally.

    Args:
        None. (Command-line arguments are parsed internally.)

    Returns:
        None. The function either writes crawl results to a local JSON file
        or uploads them to the API, depending on the provided flags.

    Raises:
        JSONDecodeError: If the input file contains invalid JSON.
        Exception: If an error occurs during crawling, file I/O, or API interaction.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Path to JSON file")
    parser.add_argument(
        "--use-api",
        action="store_true",
        help="Enable API mode to upload crawl results automatically.",
    )
    args, _ = parser.parse_known_args()

    setup_logger()

    logging.info("Crawler service started")

    if args.file is not None:
        try:
            # Input-file is opened as a file
            with open(args.file, "r") as f:
                input_string = f.read()
            crawl_request: CrawlRequest = CrawlRequest.model_validate_json(input_string)

            if not crawl_request.urls:
                logging.warning("CrawlRequest included no URLs")
                return None

            blacklist = set[str]()
            if args.use_api:
                blacklist = asyncio.run(get_blacklist())

            collected_crawl_results: list[CrawlResult] = []
            for start_url in crawl_request.urls:
                crawl_results: list[CrawlResult] = crawl(start_url, blacklist)

                for crawl_result in crawl_results:
                    collected_crawl_results.append(crawl_result)

                if args.use_api:
                    logging.info("Uploading crawl results to API...")
                    references = []
                    for result in crawl_results:
                        try:
                            reference_object = asyncio.run(post_crawl_result(result))
                            references.append(reference_object)
                            logging.info(
                                f"Uploaded CrawlResult (Ref: {reference_object.id})"
                            )
                        except Exception as upload_err:
                            logging.error(f"Failed to upload CrawlResult: {upload_err}")
                    logging.info(f"Collected references: {references}")
                    logging.info(f"Posted {len(references)} results to API")

            crawl_results_json = [
                json.loads(crawl_result.model_dump_json())
                for crawl_result in collected_crawl_results
            ]

            # override or create extracted_results.json file in crawler/crawler/ directory
            target_file = os.path.join(os.path.dirname(__file__), "crawl_results.json")
            # save in .json file
            with open(target_file, "w", encoding="utf-8") as f:
                json.dump(crawl_results_json, f, indent=2, ensure_ascii=False)

            logging.info(f"Crawling succeeded for {args.file}")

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
