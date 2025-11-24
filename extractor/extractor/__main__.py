import argparse
import asyncio
import json
import logging
import os
from json import JSONDecodeError

from pydantic import Json
from shared.llm.instances.mistral_api import MistralLlmInstance
from shared.llm.prompt_builder import PromptFactory
from shared.models.crawl_results import CrawlResult
from shared.models.extractor_result import ExtractorResult
from shared.models.reference_object import ReferenceObject
from shared.models.relevance_result import RelevanceResult
from shared.services.api_connection import (
    delete_crawl_result,
    get_crawl_result,
    post_extractor_result,
    post_to_blacklist,
)
from shared.services.data_service_logger import setup_logger
from shared.services.rabbitmq_ds import run_worker_loop

from .data_extraction import extract_from_crawlresult

EXTRACTOR_INPUT = "EXTRACTOR_INPUT_QUEUE"
EXTRACTOR_OUTPUT = "EXTRACTOR_OUTPUT_QUEUE"

LLMDECISIONTHRESHOLD = 0.85


async def extractor_worker_function(input_str: str) -> str:
    """Processes a JSON-encoded CrawlResult and extracts company data.

    Args:
      input_str: A JSON string representing a ReferenceObject of a CrawlResult, including
        the top-level domain ('tld') and a list of pages.

    Returns:
      A JSON string containing a ReferenceObject of a CrawlResult.

    Raises:
      Exception: If JSON decoding, data extraction, or model conversion fails.
    """
    logging.info(
        f"ReferenceObject {input_str} to CrawlResult received, starting extraction..."
    )
    crawl_reference_object: ReferenceObject | None = None

    try:
        # Step 1: Retrieve crawl result from API
        crawl_reference_object = ReferenceObject.model_validate_json(input_str)
        crawl_result: CrawlResult = await get_crawl_result(crawl_reference_object)

        # Step 2: Run standard extraction process
        extractor_result: ExtractorResult | None = extract_from_crawlresult(
            crawl_result
        )
        if extractor_result:
            logging.info(
                f"company data from CrawlResult with TLD {crawl_result.tld} was successfully extracted"
            )

            # Step 3: Post extracted result to API
            logging.info("Posting extracted result to API...")
            extractor_reference_object: ReferenceObject = await post_extractor_result(
                extractor_result
            )

            return extractor_reference_object.model_dump_json()
        else:
            logging.error(f"No data extracted for TLD: {crawl_result.tld}")
            raise Exception("error: No data extracted")
    except Exception as e:
        logging.error(f"Extraction failed: {e}")
        raise Exception(f"Extraction failed: {e}")
    finally:
        # Step 4: Always delete processed crawl result
        if crawl_reference_object:
            try:
                logging.info("Deleting processed CrawlResult from API...")
                await delete_crawl_result(crawl_reference_object)
            except Exception as e:
                logging.error(f"Failed to delete CrawlResult: {e}")


# todo Linterbedingugen für Main erfüllen
def main() -> None:  # noqa: PLR0912, PLR0915
    """Main entry point for the extractor service.

    This function either:
      - Runs the extractor locally on a provided JSON file using `--file`, or
      - Starts the asynchronous worker loop that listens to RabbitMQ queues
        (`EXTRACTOR_INPUT_QUEUE` and `EXTRACTOR_OUTPUT_QUEUE`).

    Args:
        None. (Command-line arguments are parsed internally.)

    Behavior:
      - If '--file' is provided, loads the JSON file, performs extraction,
        prints the result, and writes it to 'extracted_results.json'.
      - If `--use-api` is provided, the worker uses the API-based
        reference handling wrapper (`id_wrapper`).
      - Otherwise, it runs the extractor directly via RabbitMQ.

    Raises:
        JSONDecodeError: If the input JSON file is invalid.
        Exception: For general runtime or I/O errors during extraction.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Path to JSON file")
    parser.add_argument(
        "--use-api",
        action="store_true",
        help="Use API wrapper instead of direct JSON processing",
    )

    args, _ = parser.parse_known_args()

    setup_logger()

    logging.info("Extractor service started")
    if args.file is not None:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                parsed = json.load(f)
            if isinstance(parsed, list):
                crawl_results = [CrawlResult.model_validate(item) for item in parsed]
            else:
                crawl_results = [CrawlResult.model_validate(parsed)]

            all_results: list[ExtractorResult] = []

            for crawl_result in crawl_results:
                logging.info(
                    f"Starting extraction process for CrawlResult with TLD {crawl_result.tld}..."
                )
                result = extract_from_crawlresult(crawl_result)

                if not result:
                    logging.warning(
                        f"CrawlResult for TLD {crawl_result.tld} produced no ExtractorResult"
                    )
                    continue

                all_results.append(result)

            if not all_results:
                logging.warning("No ExtractorResults were created")
                return None

            for result in all_results:
                relevant_company = False
                extractor_result_json = result.model_dump(mode="json")
                company_relevancy_result = score_company_relevance(
                    extractor_result_json
                )
                if company_relevancy_result.relevance_score > LLMDECISIONTHRESHOLD:
                    relevant_company = True
                    logging.info("Company is relevant for the project")
                else:
                    logging.info("Company is not relevant for the project")
                logging.info(
                    f"Extraction succeeded for CrawlResult with TLD {crawl_result.tld}"
                )
                # override or create extracted_results.json file in extractor/extractor/ directory
                target_file = os.path.join(
                    os.path.dirname(__file__), "extracted_results.json"
                )
                logging.info(f"Writing extracted results to {target_file}...")
                # save in .json file
                with open(target_file, "w", encoding="utf-8") as f:
                    json.dump(extractor_result_json, f, indent=2, ensure_ascii=False)

                if args.use_api:
                    if relevant_company:
                        logging.info("Uploading extractor results to API...")
                        reference_object: ReferenceObject = asyncio.run(
                            post_extractor_result(result)
                        )
                        logging.info(
                            f"Collected and posted reference to API: {reference_object}"
                        )
                    else:
                        logging.info("Uploading Url to Blacklist...")
                        reference_object = asyncio.run(post_to_blacklist(result))
                        logging.info(
                            f"Collected and posted reference url to Blacklist: {reference_object}"
                        )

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


def score_company_relevance(extractorResult: Json) -> RelevanceResult:
    """ "
    Use a LLM to score the company on its AI competences.
    Args:
        extractorResult: ExtractorResult object
    Returns:
        llm_response: float between 0 and 1, 1 being highly relevant in the context of the project
    """
    llm_support = MistralLlmInstance()
    llm_response = llm_support.build_query(
        task=PromptFactory.Task.RELEVANCE_SCORING,
        payload=extractorResult,
        schema={
            "is_ai_relevant": "boolean true/false",
            "relevance_score": "float  0.0 bis 1.0",
        },
    )
    llm_response = json.loads(llm_response)
    is_ai_relevant: bool = bool(llm_response.get("is_ai_relevant"))
    relevance_score: float = float(llm_response.get("relevance_score"))
    result = RelevanceResult(
        is_ai_relevant=bool(is_ai_relevant), relevance_score=relevance_score
    )
    print(relevance_score, is_ai_relevant)
    # return RelevanceResult(is_ai_relevant=bool(is_ai_relevant), relevance_score=0.95)
    return result


if __name__ == "__main__":
    main()
