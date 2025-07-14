from typing import List

from pydantic import BaseModel

from shared.models.reference import Reference


class UseCase(BaseModel):
    """
    represents a use case for a company

    Attributes:
            title (str): the title of the use case
            description (str): the description of the use case
            references (Reference): the references that prove the use case
    """

    title: str
    description: str
    references: List[Reference]
