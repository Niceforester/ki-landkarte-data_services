import json


def load_extractor_result(file_path: str) -> dict | None:
    """
    Load an ExtractorResult from a JSON file.

    Args:
        file_path (str): Path to the JSON file.

    Returns:
        ExtractorResult as a Python dictionary, or None if an error occurs.
    """
    try:
        with open(file_path, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")
        return None
    except json.JSONDecodeError as e:
        print(f"Error reading JSON: {e}")
        return None
