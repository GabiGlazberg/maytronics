"""Validated API and persistence models."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=280)]
JokeText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2_000)]
SafeErrorCode = Annotated[
    str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")
]


class SourceMetadata(BaseModel):
    provider: Literal["official-joke-api"]
    external_id: int
    joke_type: JokeText


class EvaluationMetadata(BaseModel):
    status: Literal["scored", "failed", "skipped"]
    model_id: str | None = None
    score: int | None = Field(default=None, ge=1, le=10)
    critique: ShortText | None = None
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    latency_ms: int | None = Field(default=None, ge=0)
    error_code: SafeErrorCode | None = None


class JokeRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    joke_id: str = Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
    created_at: datetime
    setup: JokeText
    punchline: JokeText
    source: SourceMetadata
    evaluation: EvaluationMetadata


class JokeList(BaseModel):
    items: list[JokeRecord] = Field(max_length=100)


class PublicJoke(BaseModel):
    """The subset of the public provider response that this app accepts."""

    id: int
    type: JokeText
    setup: JokeText
    punchline: JokeText


class NovaScore(BaseModel):
    """The strict JSON contract requested from Nova."""

    model_config = ConfigDict(extra="forbid", strict=True)

    score: int = Field(ge=1, le=10)
    critique: ShortText
