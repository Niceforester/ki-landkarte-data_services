import json
import logging
import os
import sys
from datetime import datetime
from typing import Any

from dotenv import load_dotenv
from json_repair import repair_json
from openai import OpenAI
from typing_extensions import override

from shared.constants import (
    GERMAN_REINFORCEMENT_PROMPT,
    IONOS_BASE_URL_ENV,
    IONOS_ENV_KEY_NAME,
    IONOS_MODEL_NAME_ENV,
    LLM_LOG_FILE,
    LLM_TEMPLATE_PATH,
    MAX_RESPONSE_ROUNDS,
)
from shared.llm.llm_interface import LLMInterface
from shared.llm.prompt_builder import PromptFactory

load_dotenv()


class MistralLlmInstance(LLMInterface):
    """
    LLMInterface-implementation for mistral-nemo-model on IONOS servers.
    Wrapper for OpenAI-Client.
    """

    def __init__(
        self,
        env_key_name: str = IONOS_ENV_KEY_NAME,
        template_dir: str = LLM_TEMPLATE_PATH,
    ) -> None:
        """
        Args:
            env_key_name: name of key in .env to find
            template_dir: directory with prompt templates.
        """
        super().__init__()

        self.env_key_name = env_key_name

        self.IONOS_API_TOKEN = self._find_valid_key(env_key_name)

        # base url and model name
        self.base_url = IONOS_BASE_URL_ENV
        if not self.base_url:
            sys.exit("No base url defined in constants")

        self.model_name = IONOS_MODEL_NAME_ENV
        logging.info(f"Using Mistral model: {self.model_name}")

        # OpenAI-Client on Ionos infrastructure
        self.client = OpenAI(
            api_key=self.IONOS_API_TOKEN,
            base_url=self.base_url,
        )

        # initialize prompt factory
        self.prompt_factory = PromptFactory(template_dir)

    def _find_valid_key(self, env_key_name: str) -> str:
        """Find a valid IONOS API key in the environment.

        Args:
            env_key_name: Name of the environment variable to read.

        Returns:
            The API key as a string.
            key if found else exit program with error message
        """
        api_key = os.getenv(env_key_name)
        if api_key:
            return api_key.strip()
        logging.error(f"No valid API token found in .env for {env_key_name}")
        sys.exit(f"No valid API token found in .env for {env_key_name}.")

    @override
    def log_llm_usage(self, tokens: int, valid: bool) -> None:
        """log usage of Mistral in the usage log for cost and request tracking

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
                os.path.dirname(os.path.abspath(__file__)), LLM_LOG_FILE
            )
            with open(log_file, "a", encoding="utf-8") as write:
                write.write(json.dumps(entry) + "\n")
        except Exception:
            logging.error("Failed to write usage to file")

    @override
    def query(
        self, prompt: str, temperature: float = 0.2, is_json: bool = False
    ) -> str:
        """Send prompt to Mistral via OpenAI.

        Args:
            prompt: user prompt to send to Mistral
            temperature: model temperature, defines the degree of freedom in the model's output, value between 0 and 1,
                         low is more deterministic, high is more creative
            is_json: whether the expected response is JSON format
        Returns:
            LLM text response or None if error
        Raises:
            Exception: if LLM API failed or response is invalid
        """
        full_response = ""
        current_prompt = prompt

        for res_round in range(MAX_RESPONSE_ROUNDS):
            open_ai_completion_stream = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": GERMAN_REINFORCEMENT_PROMPT},
                    {"role": "user", "content": current_prompt},
                ],
                max_completion_tokens=8000,
                temperature=temperature,
                top_p=0.1,
            )

            if not open_ai_completion_stream.choices:
                logging.error("Mistral query returned nothing")
                self.log_llm_usage(0, False)
                return ""

            choice = open_ai_completion_stream.choices[0]
            chunk = choice.message.content or ""
            full_response += chunk

            if is_json and self._needs_continuation(full_response):
                logging.warning(
                    f"Response json incomplete, triggering continuation on stop: Round {res_round}"
                )
                continuation_prompt = f"Die bisherige unvollständige JSON-Antwort ist: {full_response}\nFahre exakt an der letzten Stelle fort und vervollständige die JSON-Struktur. Gib NUR den fehlenden Teil aus, der direkt an das Ende der vorherigen Antwort angehängt werden kann, um eine gültige JSON zu bilden. Keine Wiederholungen, keine zusätzlichen Texte außer dem fehlenden JSON-Teil."
                current_prompt = continuation_prompt
                continue
            else:
                break

        self.log_llm_usage(len(full_response), True)
        return full_response

    def _needs_continuation(self, text: str) -> bool:
        """Check if JSON is incomplete by trying to parse and repair it.

        Args:
            text str: the llm output to be checked
        Returns:
             bool: True if the response is incomplete
        """
        text = text.strip()
        if not text:
            return True
        try:
            json.loads(text)
            return False
        except json.JSONDecodeError:
            logging.warning(f"Llm result is not a valid JSON string: {text}")
            try:
                json.loads(repair_json(text))
                logging.info("Llm result could be repaired")
                return False
            except json.JSONDecodeError:
                logging.info("Llm result could not be repaired. Continuing Response...")
                return True

    def build_query(
        self,
        task: PromptFactory.Task,
        is_json: bool = False,
        temperature: float = 0.2,
        **prompt_args: Any,
    ) -> str:
        """Build the prompt via prompt-factory and prompt Mistral with task

        Args:
            task: task to decide which template to use.
            is_json bool: whether the expected llm output is a json, default is False
            temperature float: set temperature for model default ist 0.2 for natural response
            **prompt_args: keys for the builders,
             for example (schema, payload, example summary
        Returns:
            Mistral Answer string
        """
        prompt_obj = self.prompt_factory.create_prompt(task, **prompt_args)
        rendered = prompt_obj.render()
        return self.query(rendered, temperature, is_json)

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
    answer = llm.query("Write a haiku about a happy monstersnail")
    print("Response:", answer)
