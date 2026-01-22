import logging
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from typing import List

from shared.constants import (
    MAX_DEPTH,
    MAX_DEPTH_PER_COMPANY,
    MAX_THREADS,
)
from shared.models.crawl_request import CrawlRequest
from shared.models.crawl_results import CrawlResult
from shared.models.page import Page

from crawler.crawler.visit_web import (
    find_links,
    get_html,
    reduce_url,
    robots_cache,
    validate,
)


class CrawlState:
    """
    Class to handle all states about the current crawl
    """

    def __init__(
        self,
        visited_sites: set,
        in_progress: set,
        visited_companies: dict[str, int],
        lock: Lock,
        queue: deque,
    ) -> None:
        """Initalizes the CrawlState

        Args:
            visited_sites: site that are already visited
            in_progress: sites that are currently being crawled
            visited_companies: Visited companies with top-level-domain and depth per company
            lock: Lock against race-conditions
            queue: with the urls to crawl

        Returns:
            None
        """
        self.visited_sites = visited_sites
        self.in_progress = in_progress
        self.visited_companies = visited_companies
        self.lock = lock
        self.queue = queue


def crawl(request: CrawlRequest, blacklist: set[str]) -> List[CrawlResult]:
    """Crawls a list of given URLs and their subpages.

    The function takes a JSON-formatted string containing URLs, validates them,
    fetches their HTML content, extracts subpage links, validates and crawls
    those subpages as well. The result is a list of `CrawlResult` objects,
    each containing the top-level domain (TLD), crawl date, and a list of
    successfully fetched pages.

    Args:
       request: A CrawlRequest Object containing the urls to crawl.
       blacklist: A Set of URLs that are not the be crawled.

    Returns:
        A list of `CrawlResult` objects. Each object contains the top-level domain and
        a list of successfully crawled `Page` instances.

    Raises:
        json.JSONDecodeError: If the input string is not valid JSON.
        KeyError: If the JSON does not contain the `"urls"` key.
        Exception: For unexpected errors during crawling or network requests.
    """
    if not request.urls:
        return []

    # check the url syntax and put it in a list of validated URLs
    urls_valid: List[str] = validate(request.urls)
    if len(urls_valid) == 0:
        logging.warning("No valid URLs received")
        return []
    logging.info(f"Valid URLs: {len(urls_valid)}")

    # check start URLs not in blacklist
    reduced_valid: List[str] = [
        r_url for r_url in (reduce_url(url) for url in urls_valid) if r_url is not None
    ]
    urls_valid = [url for url in reduced_valid if url not in blacklist]
    if len(urls_valid) == 0:
        logging.warning("All validated URLs blacklisted")
        return []
    logging.info(f"Starting crawl with {len(urls_valid)} URLs queued")

    # Initialise the list for results
    crawl_results_list: List[CrawlResult] = []

    # Initialise and bring all crawl states together
    state = CrawlState(
        visited_sites=set(),
        in_progress=set(),
        visited_companies={},
        lock=Lock(),
        # Adding the given URLs to the queue
        queue=deque((url, 0) for url in urls_valid),  # (url, depth)
    )
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        while state.queue:
            batch = prepare_batch(state)
            if not batch:
                # To refill the batch
                continue

            future_to_url = {
                executor.submit(get_html, url): (url, depth) for url, depth in batch
            }
            for future in as_completed(future_to_url):
                url, depth = future_to_url[future]
                page: Page | None = future.result()

                if page is None:
                    logging.warning("The content for " + url + " is empty")
                    continue
                logging.info(f"Processing {url}: {depth}")

                with state.lock:
                    state.visited_sites.add(url)
                    state.in_progress.discard(url)

                crawl_results_list = create_or_add_crawl_result(
                    page, depth, crawl_results_list, state
                )

                new_urls = find_links(page)
                logging.info(f"Found Sub-URLs of {page.url}: {len(new_urls)}")
                enqueue_new_urls(new_urls, depth, state, blacklist)

    # Delete the Cache for robots-exclusion
    robots_cache.clear()
    logging.info(f"Crawled {len(crawl_results_list)} companies")
    logging.info(f"Visited {len(state.visited_sites)} sites")
    return crawl_results_list


def prepare_batch(state: CrawlState) -> list[tuple[str, int]]:
    """Prepares batch for the ThreadPoolExecutor. Adds urls from queue which where not visited and did not reach max depth.

    Args:
        state: to get the queue and visited sites of the crawl

    Returns:
        batch: a list with (url, depth) of pages to visit. With up to MAX_THREADS elements.
    """
    batch: list[tuple[str, int]] = []
    # Fill the batch until its full or the queue is empty
    while state.queue and len(batch) < MAX_THREADS:
        url, depth = state.queue.popleft()
        if url in state.visited_sites:
            continue
        if depth > MAX_DEPTH:
            continue
        batch.append((url, depth))

    logging.info(f"Prepared {len(batch)} urls")
    return batch


def create_or_add_crawl_result(
    page: Page, depth: int, crawl_results_list: list[CrawlResult], state: CrawlState
) -> list[CrawlResult]:
    """Creates a `CrawlResult` object and `visited_company` entry for the given `page`, if the company was never visited.
        Or adds the page to a fitting `CrawlResult` object.

    Args:
        page: the page to add
        depth: where the page was found
        crawl_results_list: all crawl results
        state: to get the visited companies

    Returns:
        crawl_results_list: actualised list of `CrawlResult` objects

    """
    reduced_url = reduce_url(page.url)
    if not reduced_url:
        return crawl_results_list
    # If the company of the url was never visited a new CrawlResult gets created
    if reduced_url not in state.visited_companies:
        state.visited_companies[reduced_url] = depth
        new_crawl = CrawlResult(tld=reduced_url, pages=[page])
        crawl_results_list.append(new_crawl)
        logging.info(
            f"Creates new CrawlResult for tld: {reduced_url} and page: {page.url}"
        )
    # Else the page gets added to the existing CrawlResult of the company
    else:
        for crawl in crawl_results_list:
            if crawl.tld == reduced_url:
                crawl.pages.append(page)
                logging.info(
                    f"Added page {page.url} to CrawlResult with tld: {crawl.tld}"
                )
                break
    return crawl_results_list


def enqueue_new_urls(
    new_urls: list[str], depth: int, state: CrawlState, blacklist: set[str]
) -> None:
    """Checks a url and adds it to the queue for further crawl,
       if it was never visited, is not in progress (in the queue)
       and not on the blacklist or the company is not visited to max depth.

    Args:
        new_urls: urls that would be added to the queue
        depth: the depth of the page where the urls where found
        state: to get visited sites, visited companies, sites in progress and queue of the crawl
        blacklist: urls that are not to be crawled

    Returns:
        None
    """
    added_urls: list[str] = []
    next_depth = depth + 1
    for new_url in new_urls:
        reduced_new_url = reduce_url(new_url)

        # Check if the side was already visited
        if new_url in state.visited_sites:
            continue

        # Check if side is blacklisted
        if reduced_new_url in blacklist:
            logging.warning(f"Found URL in Blacklist: {reduced_new_url}")
            continue

        # Check if the depth per company is not reached yet
        if reduced_new_url in state.visited_companies:
            if (
                next_depth - state.visited_companies[reduced_new_url]
                > MAX_DEPTH_PER_COMPANY
            ):
                continue

        # Check atomic if the side is in progress
        with state.lock:
            if new_url in state.in_progress:
                continue
            state.in_progress.add(new_url)
        state.queue.append((new_url, next_depth))
        added_urls.append(new_url)
    logging.info(f"Added {len(added_urls)} to queue")
