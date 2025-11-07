from __future__ import annotations
from shared.models.llm_task import LLMTask
from typing import Protocol, Dict
from updater.updater.url_classification_methods import URLClassifier

Page = Dict[str, str]


class SelectorStrategy(Protocol):
    """
    Basic selection strategy for the page best fitting page for a given task.
    """

    def score(self, page: Page, task: LLMTask) -> float: ...


class UrlClassifierStrategy(SelectorStrategy):
    """
    use URLClassifier as a scoring strategy.
    """

    url_classifier = URLClassifier()

    def score(self, page: Page, task: LLMTask) -> float:
        """
        Score a page based on the url_classifier and keywords.
        Args:
            page: page to score
            task: task specifications

        Returns: float: score
        """
        label = self.url_classifier.classify_url_all_methods(page)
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
        self.strategies = strategies

    def pick(self, pages: list[Page], task: LLMTask) -> list[Page]:
        """
        Return pages sorted by composite score.
        Args: pages list[dict]: pages from ExtractorResult, task TaskSpec
              task TaskSpec: task specifications
        Returns list[dict]: selected pages for extraction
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
            snippet_len = len(page["content"])
            total += snippet_len
            selected.append({**page, "score": str(score)})
        return selected
