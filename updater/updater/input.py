import json
import logging

from shared.models.extractor_result import ExtractorResult


def load_extractor_result(file_path: str) -> ExtractorResult:
    """
    Load an ExtractorResult from a JSON file.

    Args:
        file_path (str): Path to the JSON file.

    Returns:
        ExtractorResult as a Python dictionary, or None if an error occurs.
    """
    logging.info(f"Loading extractor result from {file_path}")
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            input_string = f.read()
            logging.info("The parsed ExtractorResult will be returned")
        return ExtractorResult.model_validate_json(input_string)
    except FileNotFoundError:
        logging.error(f"Error: File '{file_path}' not found.")
        raise FileNotFoundError
    except json.JSONDecodeError as e:
        logging.error(f"Error reading JSON: {e}")
        raise e
