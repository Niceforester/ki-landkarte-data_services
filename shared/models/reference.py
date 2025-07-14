from pydantic import BaseModel


class Reference(BaseModel):
    """
    represents a company that is used as reference for another company.
    """

    url: str
    company_name: str
