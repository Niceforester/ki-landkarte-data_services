from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List

from updater.updater.llm_support.prompt_builder import PromptFactory


class LLMInterface(ABC):
    """
    generic interface for large language models used for updating the CompanyModel

    concrete classes (Gemini, Mistral) must subclass LLMInterface
    """

    def __init__(self) -> None:
        """Generic interface for LLMs used to update the CompanyModel.

        Concrete implementations (e.g., Gemini, Mistral) must subclass this interface.

        Args:
            _usage_log (List[Dict[str, Any]]): Internal log of model usage events.
        """
        self._usage_log: List[Dict[str, Any]] = []

    @abstractmethod
    def query(self, prompt: str, temperature: float = 0.2) -> str | None:
        """
        send prompt to LLM and return response
        Args: prompt: task input for LLM
              temperature float: set temperature for model default ist 0.2 for natural response
        Return str: model response for given prompt
        """
        raise NotImplementedError

    def log_llm_usage(self, tokens: int, success: bool) -> None:
        """
        log usage of model in the usage log for cost and request tracking
        Args: tokens int: length of response
              success bool: true if response is valid
        Returns: key if found else None
        """
        entry = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "tokens": tokens,
            "success": success,
        }
        self._usage_log.append(entry)

    def build_query(self, task: PromptFactory.Task, **prompt_args: Any) -> str | None:
        """
        Build the prompt via prompt-factory and prompt LLM with task

        Args:
            task: task to decide which template to use.
            **prompt_args: keys for the builders,
                           for example (schema, payload, example summary
        Returns:
            LLM Answer string
        """
        raise NotImplementedError
