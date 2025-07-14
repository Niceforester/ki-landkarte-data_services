import argparse
import asyncio
import json
from shared.models.company_model import CompanyModel
from shared.models.extractor_result import ExtractorResult
from .input import load_extractor_result
from .model import create_company_model, validate_extractor_result
from shared.rabbitmq.rabbitmq_ds import run_worker_loop

UPDATER_INPUT = "UPDATER_INPUT_QUEUE"
UPDATER_OUTPUT = "UPDATER_OUTPUT_QUEUE"


async def update(task: str) -> str:
    """
    Entry point for the Mock-Updater CLI.

    This function:
    - Parses command-line arguments.
    - Loads an ExtractorResult from a JSON file.
    - Validates the result.
    - Converts it to a CompanyModel if valid.
    - Prints the CompanyModel as JSON.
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

    # Create and print company model
    company_model: CompanyModel = create_company_model(extractor_result)

    return company_model.model_dump_json()


def main():
    """
    Check whether optional input was provided. Start worker loop in case it was not provided.
    """
    parser = argparse.ArgumentParser(
        description="Mock-Updater: Convert ExtractorResult to CompanyModel"
    )
    parser.add_argument("--file", help="Path to JSON file with ExtractorResult")
    args, _ = parser.parse_known_args()

    if args.file is not None:
        # Load extractor result for testing
        try:
            extractor_result = load_extractor_result(args.file)

            # only update if extractor_result is a valid json
            if extractor_result:
                cm: str = asyncio.run(update(json.dumps(extractor_result)))
                print(json.dumps(cm, indent=2, ensure_ascii=False))
        except Exception as e:
            print("Failed to load extractor result:", e)
    else:
        asyncio.run(run_worker_loop(UPDATER_INPUT, UPDATER_OUTPUT, update))


if __name__ == "__main__":
    main()
