from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, List


class LLMInterface(ABC):
    """
    generic interface for large language models used for updating the CompanyModel

    concrete classes (Gemini, Mistral) must subclass LLMInterface
    """

    def __init__(self) -> None:
        self._usage_log: List[Dict[str, Any]] = []

    @abstractmethod
    def query(self, prompt: str, temperature: float = 0.2) -> str:
        """
        send prompt to LLM and return response
        Args: prompt: task input for LLM
              temperature float: set temperature for model default ist 0.2 for natural response
        Return str: model response for given prompt
        """

    def log_llm_usage(self, tokens: int, success: bool) -> None:
        """
        log usage of model in the usage log for cost and request tracking
        Args: tokens int: length of response
              success bool: true if response is valid
        Return: key if found else None
        """
        entry = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "tokens": tokens,
            "success": success,
        }
        self._usage_log.append(entry)
