import os
import unittest
from typing import Any

from pytest import MonkeyPatch
from shared.constants import GEMINI_ENV_KEY_NAME, IONOS_ENV_KEY_NAME
from shared.llm.instances import gemini_api, mistral_api
from shared.llm.instances.gemini_api import GeminiLlmInstance
from shared.llm.instances.mistral_api import MistralLlmInstance

os.environ.setdefault(IONOS_ENV_KEY_NAME, "dummy")
os.environ.setdefault(GEMINI_ENV_KEY_NAME, "dummy")


# fake client
class FakeGenaiClient:
    """
    Mock class to simulate a successful response from the Gemini.
    Attributes:
    status_code (int): HTTP status code set to 200 to simulate success.
    Methods:
    gemini_valid_answer()
    """

    class FakeModels:
        """
        simulates a valid response from the Gemini.
        """

        def generate_content(
            self,
            model: str,  # noqa
            contents: list[str],  # noqa
            config: Any = None,  # noqa
        ) -> Any:
            """
            return a fake response with text "Mock Answer"
            Args:
                model: gemini model
                contents: content to be processed
                config: model config parameters (temperature, max_tokens)
            """

            class Resp:
                text = "Mock Answer"

            return Resp()

    def __init__(self, api_key: str | None = None) -> None:  # noqa
        """Initialize the fake Gemini client.

        This sets up the mock `models` attribute, which always produces 503-style errors when invoked.

        Args:
            api_key (str | None): Optional dummy API key for interface compatibility.
        """
        self.models = self.FakeModels()


# fake client without text
class FakeGenaiClientNoText:
    """
    simulates a 500 error response from the Gemini.
    """

    class FakeModels:
        def generate_content(
            self,
            model: str,  # noqa
            contents: list[str],  # noqa
            config: Any = None,  # noqa
        ) -> Any:
            """
            return a fake response without text
            Args:
                model: model name
                contents: cotent to be processed
                config: modelconfig parameters (temperature, max_tokens)
            """

            class Resp:
                text = None

            return Resp()

    def __init__(self, api_key: str | None = None) -> None:  # noqa
        """Initialize the fake Gemini client.

        This sets up the mock `models` attribute, which always produces 503-style errors when invoked.

        Args:
            api_key (str | None): Optional dummy API key for interface compatibility.
        """
        self.models = self.FakeModels()


# fake client response 503 COde
class FakeGenaiClient503:
    """
    simulate a 503 error response from the Gemini.
    """

    class FakeModels:
        def generate_content(
            self,
            model: str,  # noqa
            contents: list[str],  # noqa
            config: Any = None,  # noqa
        ) -> None:
            """
            raises a RuntimeError to simulate a 503 error response from the Gemini.
            Args:
                model: model name, e.g. "gemini-pro
                contents: list of strings to be processed by the model
                config: configuration parameters for the model, for example temperature, max_tokens.

            Raises: RuntimeError: always raises a RuntimeError
            """
            # so sieht es aus, wenn httpx / die API knallt
            raise RuntimeError("503 Service Unavailable (mock)")

    def __init__(self, api_key: str | None = None) -> None:  # noqa
        """Mock Gemini client that simulates a 503 Service Unavailable error.

        This client is used for testing error handling and retry logic by always raising a `RuntimeError` when content generation is invoked.

        Args:
            api_key (str | None): Optional API key placeholder for interface compatibility.
        """
        self.models = self.FakeModels()


# valid Response mock
def test_with_key_and_mock_url(monkeypatch: MonkeyPatch) -> None:
    """
    test that query() returns a testtext
    for local testing the Gemini API is call and the response are
    mocked with monkeypatch. Asserts that the result equals "Mock Answer"
    Args:
        monkeypatch : fixture to override requests.post and find_valid_key

    """

    monkeypatch.setattr(
        gemini_api.genai,
        "Client",
        lambda api_key=None: FakeGenaiClient(),  # noqa
    )

    # mock Promptfactory
    monkeypatch.setattr(
        gemini_api,
        "PromptFactory",
        lambda *_, **__: object(),
    )

    # mock find_valid_key(key_path, env_key_name) to just return KEY
    monkeypatch.setattr(
        GeminiLlmInstance,
        "find_valid_key",
        lambda self, env_key_name: "KEY",
    )

    # initialize LLM_Support with mock key and mock url
    support = GeminiLlmInstance("KEY", "template")
    assert support.GEMINI_API_KEY == "KEY"
    result = support.query("Hello there")
    assert result == "Mock Answer"


def test_error_handling(monkeypatch: MonkeyPatch) -> None:
    """
    Test that query() returns the fallback string when
    the Gemini API responds with Code  HTTP 500. Asserts that the result equals the expected error message.
    for local testing request.post is mocked with monkeypatch
    Args:
        monkeypatch: fixture to override requests.post and find_valid_key
    """
    monkeypatch.setattr(
        gemini_api.genai,
        "Client",
        lambda api_key=None: FakeGenaiClientNoText(),  # noqa
    )
    # mock Promptfactory
    monkeypatch.setattr(
        gemini_api,
        "PromptFactory",
        lambda *_, **__: object(),
    )
    monkeypatch.setenv("KEY", "KEY")

    support = GeminiLlmInstance("KEY", "template")
    assert support.GEMINI_API_KEY == "KEY"
    result = support.query("Prompt")
    assert result is None


# mocked 503 response
def test_service_unavailable_503(monkeypatch: MonkeyPatch) -> None:
    """
    test handling of 503 error
    Asserts that the result equals the expected error message or None.
    Args:
        monkeypatch: fixture to override requests.post and find_valid_key
    """
    monkeypatch.setattr(
        gemini_api.genai,
        "Client",
        lambda api_key=None: FakeGenaiClient503(),  # noqa
    )
    monkeypatch.setattr(
        GeminiLlmInstance,
        "find_valid_key",
        lambda _, __: "KEY",
    )
    # mock Promptfactory
    monkeypatch.setattr(
        gemini_api,
        "PromptFactory",
        lambda *_, **__: object(),
    )
    support = GeminiLlmInstance("KEY", "template")
    was_exception_raised = False
    try:
        _ = support.query("Hello there")
    except RuntimeError:
        was_exception_raised = True
    assert was_exception_raised is True


class FakeOpenAiClient:
    """
    Mock class to simulate a successful response from the Mistral model.

    Attributes:
    chat : Simulated chat endpoint with a completions.create() method.
    """

    class FakeChatCompletions:
        """
        Simulates a valid response from the OpenAI chat.completions API.
        """

        class FakeCompletion:
            """
            Fake completion object with a single choice and message content.
            """

            class Choice:
                """
                Fake choice object for the completion.
                """

                class Message:
                    """
                    Fake message object that holds the completion text.
                    """

                    def __init__(self) -> None:
                        """
                        Mocked Answer
                        """
                        self.content = "Mock Answer"

                def __init__(self) -> None:
                    """
                    Mocked Message object.
                    """
                    self.message = self.Message()

            def __init__(self) -> None:
                """
                Mocked Choice
                """
                self.choices = [self.Choice()]

        def create(
            self,
            model: str,
            messages: list[dict[str, str]],
            max_completion_tokens: int | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
        ) -> Any:
            """
            Returns a fake completion with text "Mock Answer".

            Args:
                model: model name
                messages: chat messages for the model
                max_completion_tokens: maximum number of tokens in the response
                temperature: temperature for sampling
                top_p: nucleus sampling parameter
            """
            return self.FakeCompletion()

    class FakeClient:
        """
        Container for chat.completions to match the OpenAI client structure.
        """

        def __init__(self) -> None:
            """
            Mocked Completion
            """
            self.completions = FakeOpenAiClient.FakeChatCompletions()

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        """
        Initialize the fake OpenAI client for Mistral.

        Args:
            api_key: dummy API key for interface compatibility.
            base_url: dummy base URL for interface compatibility.
        """
        self.chat = self.FakeClient()


class FakeOpenAiClientNoText:
    """
    Simulates a response from the Mistral model without message content.
    """

    class FakeChatCompletions:
        class FakeCompletion:
            class Choice:
                class Message:
                    def __init__(self) -> None:
                        """
                        Mocked Content
                        """
                        # empty string to simulate missing content
                        self.content = ""

                def __init__(self) -> None:
                    """
                    Mocked Message object.
                    """
                    self.message = self.Message()

            def __init__(self) -> None:
                """
                Mocked Choice
                """
                self.choices = [self.Choice()]

        def create(
            self,
            model: str,
            messages: list[dict[str, str]],
            max_completion_tokens: int | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
        ) -> Any:
            """
            Return a fake completion with an empty message content.

            Args:
                model: model name
                messages: chat messages for the model
                max_completion_tokens: maximum number of tokens in the response
                temperature: temperature for sampling
                top_p: nucleus sampling parameter
            """
            return self.FakeCompletion()

    class FakeChat:
        def __init__(self) -> None:
            """
            Mocked Chat endpoint with a completions.create() method that returns an empty message.
            """
            self.completions = FakeOpenAiClientNoText.FakeChatCompletions()

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        """
        Initialize the fake OpenAI client without content.

        Args:
            api_key: dummy API key
            base_url: dummy base URL
        """
        self.chat = self.FakeChat()


class FakeOpenAiClientException:
    """
    Simulates an exception from the Mistral / OpenAI client (e.g. 503 error).
    """

    class FakeChatCompletions:
        def create(
            self,
            model: str,
            messages: list[dict[str, str]],
            max_completion_tokens: int | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
        ) -> Any:
            """
            raise a RuntimeError to simulate a backend failure.

            Args:
                model: model name
                messages: chat messages for the model
                max_completion_tokens: maximum number of tokens in the response
                temperature: temperature for sampling
                top_p: nucleus sampling parameter

            Raises:
                RuntimeError: always raised to simulate a 5xx error.
            """
            raise RuntimeError("503 Service Unavailable (mock)")

    class FakeChat:
        def __init__(self) -> None:
            """
            Mocked Chat endpoint with a completions.create() method that raises an error.
            """
            self.completions = FakeOpenAiClientException.FakeChatCompletions()

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        """
        Initialize the fake OpenAI client that always raises an error.

        Args:
            api_key: dummy API key
            base_url: dummy base URL
        """
        self.chat = self.FakeChat()


def test_mistral_with_key_and_mock_client(monkeypatch: MonkeyPatch) -> None:
    """
    Test that MistralLlmInstance.query() returns a mock text.
    For local testing the OpenAI client is mocked via monkeypatch.
    Asserts that the result equals "Mock Answer".
    Args:
        monkeypatch: fixture to override OpenAI client and find_valid_key.
    """
    # mock OpenAI client
    monkeypatch.setattr(
        mistral_api, "OpenAI", lambda api_key=None, base_url=None: FakeOpenAiClient()
    )

    # mock PromptFactory
    monkeypatch.setattr(
        mistral_api,
        "PromptFactory",
        lambda *args, **kwargs: object(),
    )

    # mock _find_valid_key(env_key_name) to just return KEY
    monkeypatch.setattr(
        MistralLlmInstance,
        "_find_valid_key",
        lambda self, env_key_name: "KEY",
    )

    support = MistralLlmInstance("KEY", "template")
    assert support.IONOS_API_TOKEN == "KEY"
    result = support.query("Hello there")
    assert result == "Mock Answer"


def test_mistral_empty_response(monkeypatch: MonkeyPatch) -> None:
    """
    Test that query() returns an empty string when
    the Mistral API responds without message content.
    Args:
        monkeypatch: fixture to override OpenAI client and environment.
    """
    # mock OpenAI client without content
    monkeypatch.setattr(
        mistral_api,
        "OpenAI",
        lambda api_key=None, base_url=None: FakeOpenAiClientNoText(),
    )
    # mock PromptFactory
    monkeypatch.setattr(
        mistral_api,
        "PromptFactory",
        lambda *args, **kwargs: object(),
    )
    monkeypatch.setenv("KEY", "KEY")

    support = MistralLlmInstance("KEY", "template")
    assert support.IONOS_API_TOKEN == "KEY"
    result = support.query("Prompt")
    # current implementation returns empty string on empty content
    assert result == ""


def test_mistral_service_unavailable(monkeypatch: MonkeyPatch) -> None:
    """
    Test handling of backend errors

    Asserts that an Exception is raised when the client fails.

    Args:
        monkeypatch: fixture to override OpenAI client and _find_valid_key.
    """
    # mock OpenAI client that always raises RuntimeError
    monkeypatch.setattr(
        mistral_api,
        "OpenAI",
        lambda api_key=None, base_url=None: FakeOpenAiClientException(),
    )

    monkeypatch.setattr(
        MistralLlmInstance,
        "_find_valid_key",
        lambda self, env_key_name: "KEY",
    )

    # mock PromptFactory
    monkeypatch.setattr(
        mistral_api,
        "PromptFactory",
        lambda *args, **kwargs: object(),
    )

    support = MistralLlmInstance("KEY", "template")
    was_exception_raised = False
    try:
        _ = support.query("Hello there")
    except Exception:
        was_exception_raised = True
    assert was_exception_raised is True


if __name__ == "__main__":
    unittest.main()
