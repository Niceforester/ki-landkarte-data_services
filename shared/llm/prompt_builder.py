from __future__ import annotations

import json
import logging
import os
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, Mapping, MutableMapping, Type

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from shared.models.prompt import Prompt


class PromptBuilder(ABC):
    def __init__(self, env: Environment) -> None:
        """Loads a Jinja template and fills it with context variables.

        Args:
            env (Environment): A Jinja2 environment used to load and render templates.
        """
        self._env: Environment = env
        self._context: MutableMapping[str, Any] = {}

    # standard prompt engineering techniques
    def add_example(  # noqa
        self, *, input_example: str, output_example: Mapping[str, Any]
    ) -> PromptBuilder:
        """
        Add a few-shot example.
        Args:
            input_example: Example input.
            output_example: Example output (snake_case).
        Returns:
            assign context to self
        """
        self._context["example"] = {
            "input": input_example,
            "output": json.dumps(output_example, indent=2),
        }
        return self

    def add_payload(self, payload: str) -> PromptBuilder:  # noqa
        """
        Set the concrete payload to process.
        Args:
            payload: Raw input that the LLM should handle.
        Returns:
            assign payload to self
        """
        self._context["payload"] = payload
        return self

    def add_schema(self, schema: Mapping[str, str]) -> PromptBuilder:  # noqa
        """
        Define the target JSON schema.

        Args:
            schema: Mapping of field → description / datatype.
        Returns:
             assign schema to self
        """
        self._context["schema"] = json.dumps(schema, indent=2)
        return self

    def build(self) -> Prompt:
        """
        Build a ` Prompt ` instance.
        Returns:
            Prompt instance with the built template
        Raises:
           ValueError if required context keys are missing
        """
        template = self._env.get_template(self._get_template_name())
        missing = [k for k in self.required_context() if k not in self._context]
        if missing:
            raise ValueError(f"Missing context keys: {missing}")
        return Prompt(template=template, context=self._context)

    def _get_template_name(self) -> str:
        """
        Select the template
        Returns:
            template name
        """
        base_name = self.template_name()
        self._env.get_template(base_name)
        return base_name

    @abstractmethod
    def template_name(self) -> str:
        """
        Return the base Jinja template filename
        Returns:
            raise error if not implemented in child class
        """
        raise NotImplementedError

    @abstractmethod
    def required_context(self) -> tuple[str, ...]:
        """
        Returns:
            the tuple of required context keys.
        Raises:
             NotImplementedError error if not implemented in a child class
        """
        raise NotImplementedError


class JsonExtractionPromptBuilder(PromptBuilder):
    """
    Builder for structured JSON extraction tasks.
    """

    def template_name(self) -> str:
        """Return the template for Json extraction prompt

        Returns:
            explicit template name json_extraction.j2
        """
        return "json_extraction.j2"

    def required_context(self) -> tuple[str, ...]:
        """Return the required context keys for Json Extraktion task

        Returns:
            Schema and Payload as tuple
        """
        return ("schema", "payload")


class UrlClassificationPromptBuilder(PromptBuilder):
    """
    Builder for URL classification tasks.
    """

    def template_name(self) -> str:
        """Return the template for Page Classification prompt

        Returns:
             explicit template name url_classification.j2
        """
        return "url_classification.j2"

    def required_context(self) -> tuple[str, ...]:
        """Return the required context keys for Json URL classification task

        Returns:
            Schema and Payload as tuple
        """
        return ("schema", "payload")


class DescriptionPromptBuilder(PromptBuilder):
    """
    Builder for company description long prompt.
    """

    def template_name(self) -> str:
        """Return the template for description long prompt

        Returns:
            explicit template name description_long.j2
        """
        return "description_long.j2"

    def required_context(self) -> tuple[str, ...]:
        """Return the required context keys for content description

        Returns:
            Schema and Payload
        """
        return ("schema", "payload")


class DescriptionShortPromptBuilder(PromptBuilder):
    """
    Builder for company description short prompt
    """

    def template_name(self) -> str:
        """Return the template for short description prompt

        Returns:
            explicit template name description_short.j2
        """
        return "description_short.j2"

    def required_context(self) -> tuple[str, ...]:
        """Return the required context keys for content description task

        Returns:
             Schema and Payload as tuple
        """
        return ("schema", "payload")


class TagsPromptBuilder(PromptBuilder):
    """
    Builder for tags prompt.
    """

    def template_name(self) -> str:
        """Return the template for tag generation prompt

        Returns:
            str: explicit template name tags.j2
        """
        return "tags.j2"

    def required_context(self) -> tuple[str, ...]:
        """Return the required context keys for tags-generation task

        Returns:
            Schema and Payload
        """
        return ("schema", "payload")


class CompanyIrrelevanceScoring(PromptBuilder):
    """
    Builder for irrelevance scoring of company in the context of artificial intelligence.
    """

    def template_name(self) -> str:
        """
        Return the template name
        Returns:
            explicit template name irrelevance_scoring.j2
        """
        return "irrelevance_scoring.j2"

    def required_context(self) -> tuple[str, ...]:
        """
        Return the required context keys for scoring Task Example Schema and Payload
        Returns:
            Schema and Payload as tuple
        """
        return ("schema", "payload")


class CompanyRelevanceScoring(PromptBuilder):
    """
    Builder for relevance scoring of company ai competences.
    """

    def template_name(self) -> str:
        """
        Return the template name
        Returns:
            explicit template name relevance_scoring.j2
        """
        return "relevance_scoring.j2"

    def required_context(self) -> tuple[str, ...]:
        """
        Return the required context keys for scoring Task Example Schema and Payload
        Returns:
            Schema and Payload as tuple
        """
        return ("schema", "payload")


class KeyFactsPromptBuilder(PromptBuilder):
    """Builder for company key facts prompt."""

    def template_name(self) -> str:
        """Return the template for key fact generation prompt

        Returns:
             str: explicit template name key_facts.j2
        """
        return "key_facts.j2"

    def required_context(self) -> tuple[str, ...]:
        """Return the required context keys for key facts generation task

        Returns:
            Schema and Payload
        """
        return ("schema", "payload")


class CompanyNameAndLegalFormPromptBuilder(PromptBuilder):
    """
    Builder for company name and legal form prompt.
    """

    def template_name(self) -> str:
        """
        Returns the required template for company name and legal form generation prompt
        Returns:
            explicit template name task.j2
        """
        return "company_name_and_legal_form.j2"

    def required_context(self) -> tuple[str, ...]:
        """
        Return the required context keys for content company name and legal form task Example, Schema and Payload
        Returns:
            Schema and Payload as tuple
        """
        return ("schema", "payload")


class UseCasesPromptBuilder(PromptBuilder):
    """Builder for company use cases prompt."""

    def template_name(self) -> str:
        """Return the template for use cases generation prompt

        Returns:
             str: explicit template name use_cases.j2
        """
        return "use_cases.j2"

    def required_context(self) -> tuple[str, ...]:
        """Return the required context keys for use cases generation task

        Returns:
            Schema and Payload
        """
        return ("schema", "payload")


class AddressPromptBuilder(PromptBuilder):
    """Builder for company address prompt."""

    def template_name(self) -> str:
        """Return the template for address generation prompt

        Returns:
             str: explicit template name address.j2
        """
        return "address.j2"

    def required_context(self) -> tuple[str, ...]:
        """Return the required context keys for address recognition task

        Returns:
            Schema and Payload
        """
        return ("schema", "payload")


class PromptFactory:
    """
    Create the appropriate builder/prompt for a given task name.
    """

    class Task(Enum):
        JSON_EXTRACTION = "json_extraction"
        URL_CLASSIFICATION = "url_classification"
        DESCRIPTION_LONG = "description_long"
        DESCRIPTION_SHORT = "description_short"
        IRRELEVANCE_SCORING = "relevance_scoring"
        TAGS = "tags"
        KEY_FACTS = "key_facts"
        ADDRESS = "address"
        COMPANY_NAME_AND_LEGAL_FORM = "company_name_and_legal_form"
        USE_CASES = "use_cases"
        COMPANY_RELEVANCE_SCORING = "company_relevance_scoring"

    # task's for which the llm has a pre-build prompt
    _TASK_REGISTRY: Dict[Task, Type[PromptBuilder]] = {
        Task.JSON_EXTRACTION: JsonExtractionPromptBuilder,
        Task.URL_CLASSIFICATION: UrlClassificationPromptBuilder,
        Task.DESCRIPTION_LONG: DescriptionPromptBuilder,
        Task.DESCRIPTION_SHORT: DescriptionShortPromptBuilder,
        Task.TAGS: TagsPromptBuilder,
        Task.KEY_FACTS: KeyFactsPromptBuilder,
        Task.IRRELEVANCE_SCORING: CompanyIrrelevanceScoring,
        Task.COMPANY_NAME_AND_LEGAL_FORM: CompanyNameAndLegalFormPromptBuilder,
        Task.USE_CASES: UseCasesPromptBuilder,
        Task.ADDRESS: AddressPromptBuilder,
        Task.COMPANY_RELEVANCE_SCORING: CompanyRelevanceScoring,
    }

    def __init__(self, template_dir: str) -> None:
        """
        Args:
            template_dir: directory that contains all Jinja templates
        """
        if not os.path.isdir(template_dir):
            raise FileNotFoundError(template_dir)
        self._env = Environment(
            loader=FileSystemLoader(template_dir),
            undefined=StrictUndefined,
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def __new_builder(self, task: Task) -> PromptBuilder:
        """
        Return a pre-configured builder for the chosen task.
        Args:
            task: task to decide which template to use.
        Returns:
            builder instance with the chosen template
        """
        builder_task = self._TASK_REGISTRY.get(task)
        if builder_task is None:
            raise ValueError(
                f"Unknown task '{task}' list of valid task for LLM: {list(self._TASK_REGISTRY)}"
            )
        return builder_task(self._env)

    def create_prompt(self, task: Task, **context: Any) -> Prompt:
        """
        Build the prompt in a single function call.

        Args:
            task: task to decide which template to use.
            **context: Context arguments picked by the chosen builder.

        Returns:
            Prompt instance with the built template
        """
        builder = self.__new_builder(task)
        # match the context to the builders
        for method_name, value in context.items():
            # try to call the builder's method with the same name as the context key
            method = getattr(builder, f"add_{method_name}", None)
            if method is None:
                logging.warning(f"Unknown context key '{method_name}'")
                continue
            # method takes multiple values in case of examples
            if method_name == "example":
                method(**value)
            else:
                method(value)
        return builder.build()
