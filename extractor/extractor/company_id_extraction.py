import os

import requests

from fastapi import status  # type: ignore
from requests.exceptions import Timeout, ConnectionError, HTTPError, RequestException

import logging

logger = logging.getLogger(__name__)
BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")


def get_company_id_by_tax_no(tax_no: str) -> str | None:
    """
    Sends a POST request to the local API to retrieve the company ID based on the tax number.

    :param tax_no: Tax number as a string
    :return: JSON response as a dict, or None in case of an error
    """
    url = f"{BASE_URL}/data/company/search/id_by_tax_no"
    payload = {"tax_no": tax_no}

    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == status.HTTP_204_NO_CONTENT:
            # company not stored in database
            print("company not stored in db")
            return None
        response.raise_for_status()
        return response.json().get("cid")
    except (Timeout, ConnectionError) as e:
        logger.warning(f"Network error while contacting {url}: {e}")
    except HTTPError as e:
        logger.error(f"HTTP error from API at {url}: {e}")
    except RequestException as e:
        logger.error(f"General requests exception at {url}: {e}")
    except Exception as e:
        logger.exception(f"Unexpected error in get_company_id_by_tax_no: {e}")

    return None
