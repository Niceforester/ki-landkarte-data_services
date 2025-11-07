import argparse
import asyncio
import json
import os

from shared.constants import GEMINI_ENV_KEY_NAME
from shared.models.extractor_result import ExtractorResult
from shared.models.updater_result import UpdaterResult
from shared.rabbitmq.rabbitmq_ds import run_worker_loop
from updater.updater.input import load_extractor_result
from updater.updater.llm_support.gemini_api import GeminiLlmInstance
from updater.updater.model import create_updater_result, validate_extractor_result


UPDATER_INPUT = "UPDATER_INPUT_QUEUE"
UPDATER_OUTPUT = "UPDATER_OUTPUT_QUEUE"


async def update(task: str) -> str:
    """
    Process the extractor result to an UpdaterResult.
    :param task: The task message given from rabbit mq.
    :return: The updater result as a JSON string.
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

    template_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "llm_support", "templates"
    )

    # one instance of gemini
    gemini = GeminiLlmInstance(
        env_key_name=GEMINI_ENV_KEY_NAME,
        template_dir=template_dir,
    )
    updater_result: UpdaterResult = create_updater_result(extractor_result, gemini)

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
                print(updater_result)
        except Exception as e:
            print("Failed to load extractor result:", e)
    else:
        asyncio.run(run_worker_loop(UPDATER_INPUT, UPDATER_OUTPUT, update))


if __name__ == "__main__":
    main()
