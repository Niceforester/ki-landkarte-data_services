from datetime import datetime
from typing import List

from pydantic import BaseModel

from shared.models.contact import Contact
from shared.models.reference import Reference
from shared.models.url_collection import URLCollection
from shared.models.use_case import UseCase


class UpdaterResult(BaseModel):
    """
    Result of the updater, i.e. a company representation.

    Attributes
        cid (str): Company ID.
        tax_no (str): Tax number.
        urls (URLCollection): collection of URLs.
        logo (str): logo URL.
        name (str): company name.
        tags (List[str]): list of tags.
        description_long (str): company description to be displayed on details page.
        description_short (str): company description to be displayed on overview.
        use_cases (List[UseCase]): list of use cases for the company.
        references (List[Reference]): list of references for the company.
        contacts (Contact): Contact to the company.
        last_updated (datetime): last updated date of the company information.
        key_facts (List[str]): list of key facts for the company.
    """

    cid: str
    tax_no: str
    urls: URLCollection
    logo: str
    name: str
    tags: List[str]
    description_long: str
    description_short: str
    use_cases: List[UseCase]
    references: List[Reference]
    contact: Contact
    last_update: datetime
    key_facts: List[str]
