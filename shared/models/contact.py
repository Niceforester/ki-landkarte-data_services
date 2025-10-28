from pydantic import BaseModel


class Contact(BaseModel):
    """
    Class describing a contact.

    Attributes
        contact_partner (str): name of the contact partner.
        street (str): street name.
        no (str): street number.
        zip (str): zip code.
        city (str): city name.
        phone (str): phone number.
        email (str): email address.
    """

    contact_partner: str = ""
    street: str = ""
    no: str = ""
    zip: str = ""
    city: str = ""
    phone: str = ""
    email: str = ""
