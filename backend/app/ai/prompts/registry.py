from types import MappingProxyType
from typing import Mapping

from app.ai.errors import AIPromptVersionNotFoundError

from .models import PromptDefinition
from .question_generation_v1 import QUESTION_GENERATION_V1


class PromptRegistry:
    def __init__(self, definitions: tuple[PromptDefinition, ...] | None = None) -> None:
        registered = definitions or (QUESTION_GENERATION_V1,)
        self._definitions: Mapping[str, PromptDefinition] = MappingProxyType({
            definition.version: definition for definition in registered
        })

    def get(self, version: str) -> PromptDefinition:
        try:
            return self._definitions[version]
        except KeyError as error:
            raise AIPromptVersionNotFoundError(
                f"Prompt version not found: {version}"
            ) from error
