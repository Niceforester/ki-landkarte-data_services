from pydantic import BaseModel


class URLCollection(BaseModel):
    """
    A collection of URLs

    Attributes
        main (str): the main URL
        career (str): the career URL
        news (str): the news URL
    """

    main: str = ""
    career: str = ""
    news: str = ""
