import argparse
import asyncio
import json

from shared.models.extractor_result import ExtractorResult
from shared.models.updater_result import UpdaterResult
from shared.rabbitmq.rabbitmq_ds import run_worker_loop
from updater.updater.input import load_extractor_result
from updater.updater.model import create_updater_result, validate_extractor_result

UPDATER_INPUT = "UPDATER_INPUT_QUEUE"
UPDATER_OUTPUT = "UPDATER_OUTPUT_QUEUE"


async def update(task: str) -> str:
    """
    Entry point for the Mock-Updater CLI.

    This function:
    - Parses command-line arguments.
    - Loads an ExtractorResult from a JSON file.
    - Validates the result.
    - Converts it to a UpdaterResult if valid.
    - Prints the UpdaterResult as JSON.
    :param task: The task message given from rabbit mq.
    :return: The updater output.
    """

    task_json: dict = json.loads(task)
    extractor_result = ExtractorResult(**task_json)
    # Validate input
    is_valid, errors = validate_extractor_result(extractor_result)
    if not is_valid:
        print("Validation failed:")
        for error in errors:
            print(f" - {error}")
        raise Exception("Validation failed.")

    # Create and print updater result
    updater_result: UpdaterResult = create_updater_result(extractor_result)

    return updater_result.model_dump_json()


def main():
    """
    Check whether optional input was provided. Start worker loop in case it was not provided.
    """
    parser = argparse.ArgumentParser(
        description="Mock-Updater: Convert ExtractorResult to UpdaterResult"
    )
    parser.add_argument("--file", help="Path to JSON file with ExtractorResult")
    args, _ = parser.parse_known_args()

    if args.file is not None:
        # Load extractor result for testing
        try:
            extractor_result = load_extractor_result(args.file)

            # only update if extractor_result is a valid json
            if extractor_result:
                updater_result: str = asyncio.run(update(json.dumps(extractor_result)))
                print(json.dumps(updater_result, indent=2, ensure_ascii=False))
        except Exception as e:
            print("Failed to load extractor result:", e)
    else:
        asyncio.run(run_worker_loop(UPDATER_INPUT, UPDATER_OUTPUT, update))


if __name__ == "__main__":
    main()
