import argparse
import asyncio
import json
import logging
from json import JSONDecodeError

from shared.rabbitmq.data_service_logger import setup_logger
from shared.rabbitmq.rabbitmq_ds import run_worker_loop
from .data_extraction import extract_from_crawlresult
from shared.models.crawl_results import CrawlResult
from shared.models.page import Page
import os

EXTRACTOR_INPUT = "EXTRACTOR_INPUT_QUEUE"
EXTRACTOR_OUTPUT = "EXTRACTOR_OUTPUT_QUEUE"


async def extractor_worker_function(input_str: str) -> str:
    """Processes a JSON-encoded CrawlResult and extracts company data.

    Args:
      input_str: A JSON string representing a CrawlResult, including
        the top-level domain ('tld') and a list of pages.

    Returns:
      A JSON string containing the extracted company data.

    Raises:
      Exception: If JSON decoding, data extraction, or model conversion fails.
    """
    logging.info("CrawlResult JSON recieved, starting extraction")
    try:
        data = json.loads(input_str)
        tld = data["tld"]
        pages = [Page(**p) for p in data["pages"]]
        crawl = CrawlResult(tld=tld, pages=pages)

        result = extract_from_crawlresult(crawl)
        if result:
            logging.info(
                f"company data from CrawlResult with TLD {tld} was successfully extracted"
            )
            return json.dumps(result.model_dump(mode="json"), ensure_ascii=False)
        else:
            logging.error(f"No data extracted for TLD: {tld}")
            raise Exception("error: No data extracted")
    except Exception as e:
        logging.error(f"Extraction failed: {e}")
        raise Exception(f"Extraction failed: {e}")


def main():
    """Main entry point for the extractor service.

    Parses command-line arguments and determines whether to process
    a JSON file locally or start the asynchronous worker loop.

    Behavior:
      - If '--file' is provided, loads the JSON file, performs extraction,
        prints the result, and writes it to 'extracted_results.json'.
      - If no file is provided, starts the RabbitMQ worker loop.

    Raises:
      JSONDecodeError: If the input JSON file is invalid.
      Exception: For general runtime or I/O errors.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Path to JSON file")

    args, _ = parser.parse_known_args()

    setup_logger()

    logging.info("Extractor service started")

    if args.file is not None:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                data = json.load(f)
                tld = data["tld"]
                pages = [Page(**p) for p in data["pages"]]
                crawl = CrawlResult(tld=tld, pages=pages)
                logging.info("Starting extraction process...")
            result = extract_from_crawlresult(crawl)
            if result:
                json_output = result.model_dump(mode="json")
                logging.info(f"Extraction succeeded for CrawlResult with TLD {tld}")
                # override or create extracted_results.json file in extractor/extractor/ directory
                target_file = os.path.join(
                    os.path.dirname(__file__), "extracted_results.json"
                )
                logging.info(f"Writing extracted results to {target_file}")
                # save in .json file
                with open(target_file, "w", encoding="utf-8") as f:
                    json.dump(json_output, f, indent=2, ensure_ascii=False)
                logging.info(f"Extraction succeeded for {target_file}")
        except JSONDecodeError as e:
            logging.error(f"Error reading JSON: {e}")
        except Exception as e:
            logging.error(f"Error: {e}")

    else:
        logging.info("RabbitMQ asynchronous worker loop started")
        asyncio.run(
            run_worker_loop(
                EXTRACTOR_INPUT, EXTRACTOR_OUTPUT, extractor_worker_function
            )
        )


if __name__ == "__main__":
    main()
