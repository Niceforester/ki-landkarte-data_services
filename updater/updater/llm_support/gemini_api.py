import json
import logging
import os
import sys
from datetime import datetime
from typing import Any

from dotenv import load_dotenv
from google import genai  # type: ignore[import-untyped]
from google.genai import types  # type: ignore[import-untyped]
from shared.constants import GEMINI_ENV_KEY_NAME, GENAI_MODEL_NAME
from typing_extensions import override

from updater.updater.llm_support.llm_interface import LLMInterface
from updater.updater.llm_support.prompt_builder import PromptFactory

# use dotenv to find .env file
load_dotenv()
# initialize logger
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")


class GeminiLlmInstance(LLMInterface):
    """
    implementation of LLMInterface for Google Gemini 2.5 Flash API
    """

    # enforce response in german
    __GERMAN_REINFORCEMENT_PROMPT = "ausschließlich auf deutsch antworten"
    GEMINI_API_KEY: str | None

    def __init__(self, env_key_name: str, template_dir: str = "templates") -> None:
        """
        Args:
              env_key_name: name of key in .env to find
        """
        super().__init__()
        self.env_key_name = env_key_name
        # init logger
        self.logger = logging.getLogger(__name__)
        self.GEMINI_API_KEY = self.find_valid_key(env_key_name)
        self.logger.info("LLM API key found")
        self.client = genai.Client(api_key=self.GEMINI_API_KEY)
        self.model_name = GENAI_MODEL_NAME
        # Prompt factory for most deterministic extraction with llm
        self.prompt_factory = PromptFactory(template_dir)

    def find_valid_key(self, env_key_name: str) -> str:
        """
        find a valid Gemini API key in .env file
        Args:
            env_key_name str: name of key in .env to find
        Return str: key if found else exit program with error message
        """
        found_key_name = os.getenv(env_key_name)
        if found_key_name:
            return found_key_name.strip()
        else:
            self.logger.error("No valid Gemini API key found in .env file")
            # TODO: add fallback logic
            sys.exit("No valid Gemini API key found in .env file. Exiting.")

    @override
    def log_llm_usage(self, tokens: int, valid: bool) -> None:
        """
        log usage of Gemini in the usage log for cost and request tracking
        Args: tokens: length of response
              valid: true if response is valid
        Returns: key if found else None
        """
        entry = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "response length": tokens,
            "valid try": valid,
        }
        # save log
        try:
            log_file = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "llm_log.json"
            )
            with open(log_file, "a") as write:
                write.write(json.dumps(entry) + "\n")
        except Exception:
            self.logger.error("Failed to write to log file")

    @override
    def query(self, prompt: str, temperature: float = 0.2) -> str | None:
        """
        send prompt to Google Gemini via the google-genai client
        Args:
            prompt: user prompt to send to Gemini
            temperature: model temperature, defines the degree of freedom in the model's output, value between 0 and 1,
                         low is more deterministic, high is more creative
        Returns:
            LLM text response or None if error
        Raises:
            Exception: if Gemini API call fails or response is invalid
        """

        resp = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                automatic_function_calling=types.AutomaticFunctionCallingConfig()
            ),
        )
        response_text = resp.text
        if response_text:
            self.log_llm_usage(len(response_text), True)
            return response_text
        else:
            self.logger.error("Failed to generate content")
            self.log_llm_usage(0, False)
            return None

    def build_query(self, task: PromptFactory.Task, **prompt_args: Any) -> str | None:
        """
        Build the prompt via prompt-factory and prompt Gemini with task

        Args:
            task: task to decide which template to use.
            **prompt_args: keys for the builders,
               for example (schema, payload, example summary
        Returns:
            Gemini Answer string
        """
        prompt_obj = self.prompt_factory.create_prompt(task, **prompt_args)
        # prompts gemini with a rendered jinja file
        return self.query(self.__GERMAN_REINFORCEMENT_PROMPT + prompt_obj.render())

    def __del__(self) -> None:
        """
        remove api key from memory
        """
        self.GEMINI_API_KEY = None
        del self.GEMINI_API_KEY


if __name__ == "__main__":
    try:
        # Test
        gemini = GeminiLlmInstance(
            GEMINI_ENV_KEY_NAME,
        )

        result = gemini.query("Why should humans surrender to machines")
        logging.info(f"Response: {result}")

    except Exception as e:
        logging.error(f"failure to execute prompt: {e}")
