import json
import logging
import os
import sys
from datetime import datetime
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI
from typing_extensions import override

from shared.constants import (
    IONOS_BASE_URL_ENV,
    IONOS_ENV_KEY_NAME,
    IONOS_MODEL_NAME_ENV,
)
from shared.llm.llm_interface import LLMInterface
from shared.llm.prompt_builder import PromptFactory

load_dotenv()


class MistralLlmInstance(LLMInterface):
    """
    LLMInterface-implementation for mistral-nemo-model on IONOS servers.
    Wrapper for OpenAI-Client.
    """

    __GERMAN_REINFORCEMENT_PROMPT = "ausschließlich auf deutsch antworten"

    def __init__(
        self,
        env_key_name: str = IONOS_ENV_KEY_NAME,
        template_dir: str = "shared/llm/templates",
    ) -> None:
        """
        Args:
            env_key_name: name of key in .env to find
            template_dir: directory with prompt templates.
        """
        super().__init__()

        self.logger = logging.getLogger(__name__)
        self.env_key_name = env_key_name

        self.IONOS_API_TOKEN = self._find_valid_key(env_key_name)

        # base url and model name from Kupper-it
        self.base_url = IONOS_BASE_URL_ENV
        if not self.base_url:
            self.logger.error(f"No {IONOS_BASE_URL_ENV} set in env")

        self.model_name = IONOS_MODEL_NAME_ENV
        self.logger.info(f"Using Mistral model: {self.model_name}")

        # OpenAI-Client on Ionos infrastructure
        self.client = OpenAI(
            api_key=self.IONOS_API_TOKEN,
            base_url=self.base_url,
        )

        # initialize prompt factory
        self.prompt_factory = PromptFactory(template_dir)

    def _find_valid_key(self, env_key_name: str) -> str:
        """Find a valid Kupper API key in the environment.

        Args:
            env_key_name: Name of the environment variable to read.

        Returns:
            The API key as a string.
            key if found else exit program with error message
        """
        api_key = os.getenv(env_key_name)
        if api_key:
            return api_key.strip()
        self.logger.error(f"No valid API token found in .env for {env_key_name}")
        sys.exit(f"No valid API token found in .env for {env_key_name}.")

    @override
    def log_llm_usage(self, tokens: int, valid: bool) -> None:
        """
        log usage of Gemini in the usage log for cost and request tracking
        Args:
            tokens: length of response
                  valid: true if response is valid
        """
        entry = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "tokens": tokens,
            "success": valid,
            "provider": "ionos-nemo-mistral",
            "model": self.model_name,
        }
        # log entry
        self._usage_log.append(entry)
        # log to separate file
        try:
            log_file = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "llm_log.json"
            )
            with open(log_file, "a", encoding="utf-8") as write:
                write.write(json.dumps(entry) + "\n")
        except Exception:
            self.logger.error("Failed to write usage to file")

    @override
    def query(self, prompt: str, temperature: float = 0.2) -> str:
        """
        send prompt to Mistral via the openai-client.
        Args:
        prompt: user prompt to send to Mistral
        temperature: model temperature, defines the degree of freedom in the model's output, value between 0 and 1, low is more deterministic, high is more creative
        Returns:
            LLM text response or None if error
        Raises:
            Exception: if Gemini API failed or response is invalid
        """
        try:
            open_ai_completion_stream = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self.__GERMAN_REINFORCEMENT_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                max_completion_tokens=2000,
                temperature=temperature,
                top_p=0.1,
            )

            if not open_ai_completion_stream.choices:
                self.logger.error("Mistral query returned nothing")
                self.log_llm_usage(0, False)
                return ""

            response_text = open_ai_completion_stream.choices[0].message.content or ""
            if response_text:
                self.log_llm_usage(len(response_text), True)
                return response_text

            self.logger.error("Mistral returned empty message content")
            self.log_llm_usage(0, False)
            return ""
        except Exception as e:
            raise Exception(f"Error while querying Mistral: {e}")

    def build_query(self, task: PromptFactory.Task, **prompt_args: Any) -> str:
        """
        Build the prompt via prompt-factory and prompt Mistral with task
        Args:
            task: task to decide which template to use.
             **prompt_args: keys for the builders,
             for example (schema, payload, example summary
        Returns:
            Mistral Answer string
        """
        prompt_obj = self.prompt_factory.create_prompt(task, **prompt_args)
        rendered = prompt_obj.render()
        return self.query(rendered)

    def __del__(self) -> None:
        """
        delete API token from memory.
        """
        try:
            del self.IONOS_API_TOKEN
        except Exception:
            pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    llm = MistralLlmInstance(IONOS_ENV_KEY_NAME, "../templates")
    answer = llm.query("schreibe ein Haiku über Monsterschnecken")
    print("Response:", answer)
