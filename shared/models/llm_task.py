from dataclasses import field

from pydantic import BaseModel


class LLMTask(BaseModel):
    """
    Specifications for a large language model task.
    Attributes:
        name: name of task
        required_keywords: keywords that must be contained in the page
        optional_keywords: keywords that should be contained in the page
        max_chars: maximum number of characters to extract from the content
    """

    name: str
    required_keywords: set[str] = field(default_factory=set)
    optional_keywords: set[str] = field(default_factory=set)
    max_chars: int = 6000
