from __future__ import annotations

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


class UrlClassifierStrategy(SelectorStrategy):
    """
    use URLClassifier as a scoring strategy.
    """

    def score(self, page: Page, task: LLMTask) -> float:
        """Score a page based on the page classifier and keywords.

        Args:
            page: page to score
            task: task specifications

        Returns:
            float: score
        """
        classifier = PageClassifier()
        label = classifier.classify_url_regex(page.url)
        # required_keywords is more important than optional_keywords
        if label in task.required_keywords:
            return 2.0
        if label in task.optional_keywords:
            return 1.0
        return 0.0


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
