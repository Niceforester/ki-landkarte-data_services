import logging
import os

import requests

# from pydantic import Json
from requests.exceptions import ConnectionError, Timeout

from shared.models.crawl_results import CrawlResult
from shared.models.extractor_result import ExtractorResult
from shared.models.reference_object import ReferenceObject
from shared.models.updater_result import UpdaterResult

# Base configuration
BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
TIMEOUT = 10


async def post_crawl_result(crawl_result: CrawlResult) -> ReferenceObject:
    """Posts a CrawlResult to the backend and returns a ReferenceObject."""
    url: str = f"{BASE_URL}/data/crawl_result"
    try:
        res = requests.post(
            url, json=crawl_result.model_dump(mode="json"), timeout=TIMEOUT
        )
        res.raise_for_status()
        reference_object: ReferenceObject = ReferenceObject.model_validate(res.json())
        return reference_object
    except Timeout as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e
    except ConnectionError as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e


async def get_crawl_result(reference_object: ReferenceObject) -> CrawlResult:
    """Fetches a CrawlResult from the backend using a ReferenceObject."""
    url: str = f"{BASE_URL}/data/crawl_result/{reference_object.id}"
    try:
        res = requests.get(url, timeout=TIMEOUT)
        res.raise_for_status()
        crawl_result: CrawlResult = CrawlResult.model_validate(res.json())
        return crawl_result
    except Timeout as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e
    except ConnectionError as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e


async def delete_crawl_result(reference_object: ReferenceObject) -> None:
    """Deletes a CrawlResult from the backend using a ReferenceObject."""
    url: str = f"{BASE_URL}/data/crawl_result/{reference_object.id}"
    try:
        res = requests.delete(url, timeout=TIMEOUT)
        res.raise_for_status()
        return None
    except Timeout as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e
    except ConnectionError as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e


async def post_extractor_result(extractor_result: ExtractorResult) -> ReferenceObject:
    """Posts an ExtractorResult to the backend and returns a ReferenceObject."""
    url: str = f"{BASE_URL}/data/extractor_result"
    try:
        res = requests.post(
            url, json=extractor_result.model_dump(mode="json"), timeout=TIMEOUT
        )
        res.raise_for_status()
        reference_object: ReferenceObject = ReferenceObject.model_validate(res.json())
        return reference_object
    except Timeout as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e
    except ConnectionError as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e


async def get_extractor_result(reference_object: ReferenceObject) -> ExtractorResult:
    """Fetches an ExtractorResult from the backend using a ReferenceObject."""
    url: str = f"{BASE_URL}/data/extractor_result/{reference_object.id}"
    try:
        res = requests.get(url, timeout=TIMEOUT)
        res.raise_for_status()
        extractor_result: ExtractorResult = ExtractorResult.model_validate(res.json())
        return extractor_result
    except Timeout as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e
    except ConnectionError as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e


async def post_updater_result(updater_result: UpdaterResult) -> ReferenceObject:
    """Posts an UpdaterResult to the backend and returns a ReferenceObject."""
    url: str = f"{BASE_URL}/data/updater_result"
    try:
        res = requests.post(
            url, json=updater_result.model_dump(mode="json"), timeout=TIMEOUT
        )
        res.raise_for_status()
        reference_object: ReferenceObject = ReferenceObject.model_validate(res.json())
        return reference_object
    except Timeout as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e
    except ConnectionError as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e


async def post_to_blacklist(extractor_result: ExtractorResult) -> ReferenceObject:
    """Posts an ExtractorResult to the backend into a specific List depending on the classification as relevant or not relevant
    Args:
        extractor_result: ExtractorResult to be posted
    """
    url: str = f"{BASE_URL}/data/blacklist"
    try:
        res = requests.post(
            url, extractor_result.model_dump().get("url", ""), timeout=TIMEOUT
        )
        res.raise_for_status()
        reference_object: ReferenceObject = ReferenceObject.model_validate(res.json())
        return reference_object
    except Timeout as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e
    except ConnectionError as e:
        logging.error(f"Network error contacting {url}: {e}")
        raise e


# async def get_blacklisted_companys() -> Json:
# """Fetches the List of irrelevant Companies from the backend"""
#  url: str = f"{BASE_URL}/data/blacklist"
#  try:
#     res = requests.get(url, timeout=TIMEOUT)
#     res.raise_for_status()
#     return res.json()
#  except Timeout as e:
#      logging.error(f"Network error contacting {url}: {e}")
#      raise e
#  except ConnectionError as e:
#      logging.error(f"Network error contacting {url}: {e}")
#       raise e
