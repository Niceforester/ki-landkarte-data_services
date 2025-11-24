from pydantic import BaseModel, Field


class RelevanceResult(BaseModel):
    """
    Result of the LLM-based relevance scoring.
    Dataclass that corresponds to the JSON-Schema of the Prompt.
    """

    is_ai_relevant: bool
    # value only can right only be within [0,1]
    relevance_score: float = Field(ge=0.0, le=1.0)
