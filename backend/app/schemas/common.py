from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(word.capitalize() for word in rest)


class SchemaBase(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class ApiResponse(SchemaBase, Generic[T]):
    success: bool = True
    data: T
    message: str | None = None


class ApiError(SchemaBase):
    code: str
    message: str
    details: Any | None = None


class ApiFailure(SchemaBase):
    success: bool = False
    data: None = None
    error: ApiError


class HealthData(SchemaBase):
    status: str
