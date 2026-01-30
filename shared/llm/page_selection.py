from __future__ import annotations

import logging
from typing import Protocol

from shared.models.llm_task import LLMTask
from shared.models.page import Page
from shared.page_classifier import PageClassifier


class SelectorStrategy(Protocol):
    """
    Basic selection strategy for the page best fitting page for a given task.
    """

    def score(self, page: Page, task: LLMTask) -> float:
        """Score a page based on the url_classifier and keywords.

        Args:
            page: page to score
            task: task specifications

        Returns:
            float: score
        """
        ...


class ClassifierStrategy(SelectorStrategy):
    """
    Classifier for a scoring strategy.
    """

    def score(self, page: Page, task: LLMTask) -> float:
        """Score a page based on the page classifier and keywords.

        Args:
            page: page to score
            task: task specifications

        Returns:
            float: score
        """
        score = 0.0
        required = {k.lower() for k in task.required_keywords}
        optional = {k.lower() for k in task.optional_keywords}
        content = (page.content or "").lower()
        # check url
        classifier = PageClassifier()
        label = (classifier.classify_url_regex(page.url) or "").lower()
        # required_keywords is more important than optional_keywords
        if label in required:
            score += 3.0
        elif label in optional:
            score += 1.5

        # check content
        for k in required:
            if k in content:
                score += 1.0
        for k in optional:
            if k in content:
                score += 0.5

        return score


class PagePicker:
    """
    Pick pages based on a chosen Task.
    """

    def __init__(self, strategies: list[SelectorStrategy]) -> None:
        """Selects pages based on a chosen task using configured strategies.

        Args:
            strategies (list[SelectorStrategy]): A list of page-selection strategies used to determine which pages to pick.
        """
        self.strategies = strategies

    def pick(self, pages: list[Page], task: LLMTask) -> list[Page]:
        """Return pages sorted by composite score.

        Args:
            pages: list[Page]: pages from ExtractorResult
            task: task specifications

        Returns
            list[Page]: selected pages for extraction
        """
        scored = []
        for p in pages:
            score = sum(s.score(p, task) for s in self.strategies)
            scored.append((score, p))
        # sort by score desc, keep input
        scored.sort(key=lambda sp: sp[0], reverse=True)

        selected, total = [], 0
        for score, page in scored:
            if total >= task.max_chars:
                break
            snippet_len = len(page.content)
            if (snippet_len == 0) or ((snippet_len + total) > task.max_chars):
                continue
            total += snippet_len
            selected.append(page)
        return selected


def create_payload(specs: LLMTask, pages: list[Page]) -> str:
    """Creates payload from specified pages for task

    Args:
        specs (LLMTask): specified pages to be used as payload in LLM Task
        pages (list[Page]): pages of Extractor Result

    Returns:
        str: payload from specified pages
    """
    # instances of url classifier and page picker
    page_picker = PagePicker([ClassifierStrategy()])

    # create payload for description
    desc_pages = page_picker.pick(pages, specs)

    # with separators ---- helps model with working in order
    payload = "\n\n---\n\n".join(p.content for p in desc_pages)
    logging.info(f"payload has length: {len(payload)} chars")

    return payload
