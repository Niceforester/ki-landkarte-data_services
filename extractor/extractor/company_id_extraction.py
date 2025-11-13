import os

import requests

from fastapi import status  # type: ignore
from requests.exceptions import Timeout, ConnectionError, HTTPError, RequestException

import logging

BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")


def get_company_id_by_tax_no(tax_no: str) -> str | None:
    """Retrieves a company ID from the backend API using a given tax number.

    Sends a POST request to the configured backend endpoint to look up
    the company ID associated with the provided tax number.

    Args:
      tax_no: The tax number to query, as a string.

    Returns:
      The company ID as a string if found, otherwise None.

    Raises:
      Timeout: If the request to the backend times out.
      ConnectionError: If the connection to the backend fails.
      HTTPError: If the backend returns an unsuccessful HTTP status code.
      RequestException: For any general requests-related error.
      Exception: For any unexpected runtime error.
    """
    url = f"{BASE_URL}/data/company/search/id_by_tax_no"
    payload = {"tax_no": tax_no}
    logging.info(f"Requesting company ID for tax no: {tax_no}")
    logging.info(f"POST {url}")
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == status.HTTP_204_NO_CONTENT:
            logging.info(f"No company stored in DB for tax no: {tax_no}")
            return None
        response.raise_for_status()
        cid = response.json().get("cid")
        logging.info(f"Retrieved company ID {cid!r} for tax no: {tax_no}")
        return cid
    except (Timeout, ConnectionError) as e:
        logging.warning(f"Network error while contacting {url}: {e}")
    except HTTPError as e:
        logging.error(f"HTTP error from API at {url}: {e}")
    except RequestException as e:
        logging.error(f"General requests exception at {url}: {e}")
    except Exception as e:
        logging.error(f"Unexpected error in get_company_id_by_tax_no: {e}")

    return None
