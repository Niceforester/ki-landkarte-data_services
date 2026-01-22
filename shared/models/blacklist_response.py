from pydantic import BaseModel


class BlacklistResponse(BaseModel):
    """
    BlacklistResponse Model

    Attributes:
        urls (list[str]): List of URLs
    """

    urls: list[str]
