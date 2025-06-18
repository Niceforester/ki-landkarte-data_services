import argparse
import json
from .input import load_extractor_result
from .model import create_company_model, validate_extractor_result


def main():
    """
    Entry point for the Mock-Updater CLI.

    This function:
    - Parses command-line arguments.
    - Loads an ExtractorResult from a JSON file.
    - Validates the result.
    - Converts it to a CompanyModel if valid.
    - Prints the CompanyModel as JSON.
    """
    parser = argparse.ArgumentParser(
        description="Mock-Updater: Convert ExtractorResult to CompanyModel"
    )
    parser.add_argument("input_file", help="Path to JSON file with ExtractorResult")
    args = parser.parse_args()

    # Load extractor result
    extractor_result = load_extractor_result(args.input_file)

    # Validate input
    is_valid, errors = validate_extractor_result(extractor_result)
    if not is_valid:
        print("Validation failed:")
        for error in errors:
            print(f" - {error}")
        exit(1)

    # Create and print company model
    company_model = create_company_model(extractor_result)
    print(json.dumps(company_model, indent=2))


if __name__ == "__main__":
    main()
