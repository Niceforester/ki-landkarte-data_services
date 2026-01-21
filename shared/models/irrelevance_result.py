from pydantic import BaseModel, Field


class IrrelevanceResult(BaseModel):
    """
    Result of the LLM-based irrelevance scoring.
    Dataclass that corresponds to the JSON-Schema of the Prompt.
    Attributes
        irrelevance_score (float): irrelevance score between 0.0 and 1.0
    """

    # value only can be within [0.0,1.0]
    irrelevance_score: float = Field(ge=0.0, le=1.0)
