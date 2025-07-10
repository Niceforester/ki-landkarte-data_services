import argparse
from crawler.crawler.crawl import crawl


def main():
    """
    Handover argument (Filename) before the crawl-method
    The argument: a Json file with a list of URLs (input.json)
    argparse maybe implement several arguments
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Path to JSON file", required=True)
    args, _ = parser.parse_known_args()

    if args.file is not None:
        # Input-file is opened as a file
        with open(args.file, "r") as f:
            input_string = f.read()
        output = crawl(input_string)
        for element in output:
            print(element)


if __name__ == "__main__":
    main()
