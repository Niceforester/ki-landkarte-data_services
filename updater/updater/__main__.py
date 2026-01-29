import argparse
import asyncio
import json
import logging
import os

from shared.models.extractor_result import ExtractorResult
from shared.models.reference_object import ReferenceObject
from shared.models.updater_result import UpdaterResult
from shared.services.api_connection import (
    get_extractor_result,
    post_updater_result,
)
from shared.services.data_service_logger import setup_logger
from shared.services.rabbitmq_ds import run_worker_loop

from updater.updater.input import load_extractor_result
from updater.updater.model import update

UPDATER_INPUT = "UPDATER_INPUT_QUEUE"
UPDATER_OUTPUT = "UPDATER_OUTPUT_QUEUE"


async def updater_worker_function(input_str: str) -> str:
    """Asynchronous adapter for the updater service.

    Converts a JSON-formatted ExtractorResult into a validated and
    transformed UpdaterResult.

    Args:
        input_str: A JSON-formatted string representing an ReferenceObject to an ExtractorResult.

    Returns:
        A JSON-formatted string containing the resulting UpdaterResult.

    Raises:
        Exception: If validation or conversion fails, or if input data
        is malformed.
    """
    logging.info(f"Updater received ReferenceObject JSON: {input_str}")

    try:
        # Step 1: Retrieve ExtractorResult from API
        extractor_reference_object: ReferenceObject = (
            ReferenceObject.model_validate_json(input_str)
        )
        logging.info("Fetching ExtractorResult from API...")
        extractor_result: ExtractorResult = await get_extractor_result(
            extractor_reference_object
        )

        loop = asyncio.get_running_loop()
        updater_result: UpdaterResult = await loop.run_in_executor(
            None, update, extractor_result
        )

        # Step 3: Post result to API
        logging.info("Posting UpdaterResult to API...")
        updater_reference_object: ReferenceObject = await post_updater_result(
            updater_result
        )

        # Return as JSON string
        return updater_reference_object.model_dump_json()

    except Exception as e:
        logging.error(f"Updater worker failed: {e}")
        raise Exception(f"Updater worker failed: {e}")


def main() -> None:
    """Main entry point for the Updater service.

    Parses optional command-line arguments and either:
      - Runs the updater locally on a provided JSON file (`--file`), or
      - Starts the asynchronous worker loop that listens to RabbitMQ queues
        (`UPDATER_INPUT_QUEUE` and `UPDATER_OUTPUT_QUEUE`).

    Args:
        None. Command-line arguments are parsed internally.

    Behavior:
        - If `--file` is provided, loads the JSON file, validates it, runs
          the updater, and prints the UpdaterResult.
        - If `--use-api` is provided, the worker uses the API-based
          reference handling wrapper (`id_wrapper`).
        - Otherwise, runs the updater directly via RabbitMQ.

    Raises:
        Exception: If loading, validation, or processing fails.
    """
    parser = argparse.ArgumentParser(
        description="Mock-Updater: Convert ExtractorResult to UpdaterResult"
    )
    parser.add_argument("--file", help="Path to JSON file with ExtractorResult")
    parser.add_argument(
        "--use-api",
        action="store_true",
        help="Use API mode (fetch ExtractorResult by reference ID)",
    )
    args, _ = parser.parse_known_args()

    setup_logger()

    logging.info("Updater service started")

    if args.file is not None:
        # Load extractor result for testing
        try:
            extractor_result: ExtractorResult = load_extractor_result(args.file)

            # only update if extractor_result is a valid json
            if extractor_result:
                updater_result: UpdaterResult = update(extractor_result)

                updater_result_json = updater_result.model_dump(mode="json")
                logging.info(
                    f"Update succeeded for ExtractorResult with CID {extractor_result.cid}"
                )
                # override or create extracted_results.json file in updater/updater/ directory
                target_file = os.path.join(
                    os.path.dirname(__file__), "updated_results.json"
                )
                logging.info(f"Writing updated results to {target_file}...")
                # save in .json file
                with open(target_file, "w", encoding="utf-8") as f:
                    json.dump(updater_result_json, f, indent=2, ensure_ascii=False)
                print(updater_result_json)
                if args.use_api:
                    logging.info("Uploading updater results to API...")
                    reference_object: ReferenceObject = asyncio.run(
                        post_updater_result(updater_result)
                    )
                    logging.info(
                        f"Collected and posted reference to API: {reference_object}"
                    )
        except Exception as e:
            logging.error(f"Failed to load extractor result: {e}")
    else:
        logging.info(
            f"RabbitMQ Updater loop started (mode={'API' if args.use_api else 'Direct'})"
        )
        asyncio.run(
            run_worker_loop(UPDATER_INPUT, UPDATER_OUTPUT, updater_worker_function)
        )


if __name__ == "__main__":
    main()
