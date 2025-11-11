import json

from shared.models.extractor_result import ExtractorResult


def load_extractor_result(file_path: str) -> ExtractorResult:
    """
    Load an ExtractorResult from a JSON file.

    Args:
        file_path (str): Path to the JSON file.

    Returns:
        ExtractorResult as a Python dictionary, or None if an error occurs.
    """
    try:
        with open(file_path, "r") as f:
            input_string = f.read()
        return ExtractorResult.model_validate_json(input_string)
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")
        raise FileNotFoundError
    except json.JSONDecodeError as e:
        print(f"Error reading JSON: {e}")
        raise e
