import json
import logging

from pydantic import ValidationError

from shared.llm.llm_interface import LLMInterface
from shared.llm.prompt_builder import PromptFactory
from shared.models.contact import Contact


def address_recognition(page_content: str, llm_instance: LLMInterface) -> Contact:
    """Finds all contact information of a company

    Args:
        page_content: Impressum or contact page's content of the company
        llm_instance (LLMInterface): for query building and model interaction.

    Returns:
        contact information

    Raises:
        JSONDecodeError: if LLM returned invalid JSON
        ValidationError: if LLM returned invalid contact schema
        Exception: Unexpected error in address_recognition
    """
    contact = Contact()
    llm_payload = page_content
    try:
        logging.info("Requesting address...")
        result: str = (
            llm_instance.build_query(
                task=PromptFactory.Task.ADDRESS,
                payload=llm_payload,
                schema={
                    "contact": {
                        "contact_partner": "string",
                        "street": "string",
                        "no": "string",
                        "zip": "string",
                        "city": "string",
                        "phone": "string",
                        "email": "string",
                    }
                },
            )
            or ""
        )
        if result != "":
            logging.info("Address successfully found")
            data = json.loads(result)
            if "contact" in data:
                contact = Contact.model_validate(data["contact"])
            else:
                logging.warning("No contact format - fallback to empty contact")
        else:
            logging.warning("No address found - fallback to empty contact")

    except json.JSONDecodeError as e:
        logging.warning(f"LLM returned invalid JSON: {e}")

    except ValidationError as e:
        logging.warning(f"LLM returned invalid contact schema: {e}")

    except Exception as e:
        logging.error(f"Unexpected error in address_recognition: {e}")
        return contact
    return contact
