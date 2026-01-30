from pydantic import BaseModel, Field


class LlmScoreResult(BaseModel):
    """
    Result of the LLM-based scoring.
    Dataclass that corresponds to the JSON-Schema of the Prompt.
    Attributes
        score (float): score between 0.0 and 1.0
    """

    # value only can be within [0.0,1.0]
    score: float = Field(ge=0.0, le=1.0)
