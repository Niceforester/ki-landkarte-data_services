from pydantic import BaseModel


class ReferenceObject(BaseModel):
    """
    Reference Object Model

    Args:
        id (str): Reference Object ID

    """

    id: str
