import os
import unittest
from typing import Any

from pytest import MonkeyPatch
from shared.constants import GEMINI_ENV_KEY_NAME

from updater.updater.llm_support import gemini_api
from updater.updater.llm_support.gemini_api import GeminiLlmInstance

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


if __name__ == "__main__":
    unittest.main()
