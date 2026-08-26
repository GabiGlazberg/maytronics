"""Bedrock Nova scoring with a small, explicit failure policy."""

import json
from collections.abc import Mapping
from time import perf_counter
from typing import Any, Protocol

from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    NoCredentialsError,
    ParamValidationError,
    PartialCredentialsError,
)
from pydantic import ValidationError

from app.exceptions import _RetryableScoringFault, _TerminalScoringFault, ScoringError
from app.models import EvaluationMetadata, NovaScore


class BedrockConverseClient(Protocol):
    def converse(self, **kwargs: Any) -> Mapping[str, Any]: ...


class JokeScorer(Protocol):
    def score(self, setup: str, punchline: str) -> EvaluationMetadata: ...


class DisabledScorer:
    def __init__(self, model_id: str) -> None:
        self._model_id = model_id

    def score(self, setup: str, punchline: str) -> EvaluationMetadata:
        return EvaluationMetadata(status="skipped", model_id=self._model_id)


class NovaScorer:
    """Score a joke with at most one retry for transient/model-output failures."""

    _TERMINAL_AUTH_CODES = {
        "AccessDeniedException",
        "ExpiredTokenException",
        "InvalidSignatureException",
        "UnrecognizedClientException",
    }
    _TERMINAL_CONFIGURATION_CODES = {
        "ResourceNotFoundException",
        "ValidationException",
    }

    def __init__(self, client: BedrockConverseClient, model_id: str) -> None:
        self._client = client
        self._model_id = model_id

    def score(self, setup: str, punchline: str) -> EvaluationMetadata:
        for attempt in range(2):
            try:
                return self._score_once(setup, punchline)
            except _TerminalScoringFault as error:
                raise ScoringError(error.code) from error
            except _RetryableScoringFault as error:
                if attempt == 1:
                    raise ScoringError(error.code) from error

        raise AssertionError("the scoring loop always returns or raises")

    def _score_once(self, setup: str, punchline: str) -> EvaluationMetadata:
        started = perf_counter()
        try:
            response = self._client.converse(
                modelId=self._model_id,
                messages=[{"role": "user", "content": [{"text": self._prompt(setup, punchline)}]}],
                inferenceConfig={"maxTokens": 80, "temperature": 0.1},
            )
        except ClientError as error:
            raise self._classify_client_error(error) from error
        except (NoCredentialsError, PartialCredentialsError) as error:
            raise _TerminalScoringFault("bedrock_configuration_error") from error
        except ParamValidationError as error:
            raise _TerminalScoringFault("bedrock_configuration_error") from error
        except BotoCoreError as error:
            raise _RetryableScoringFault("bedrock_transport_error") from error

        try:
            response_text = self._response_text(response)
            usage = self._nested_mapping(response, "usage", default={})
            metrics = self._nested_mapping(response, "metrics", default={})
            input_tokens = self._nonnegative_int(usage.get("inputTokens", 0))
            output_tokens = self._nonnegative_int(usage.get("outputTokens", 0))
            latency_ms = self._nonnegative_int(
                metrics.get("latencyMs", round((perf_counter() - started) * 1000))
            )
        except (KeyError, TypeError, ValueError) as error:
            raise _RetryableScoringFault("bedrock_invalid_response") from error

        try:
            # Nova sometimes wraps its output in ```json ... ``` fences — strip them.
            clean_text = response_text.strip()
            if clean_text.startswith("```"):
                clean_text = clean_text.split("```", 2)[1]
                if clean_text.startswith("json"):
                    clean_text = clean_text[4:]
                clean_text = clean_text.strip()
            score = NovaScore.model_validate_json(clean_text)
        except (ValidationError, TypeError, json.JSONDecodeError) as error:
            raise _RetryableScoringFault("bedrock_model_output_invalid") from error

        return EvaluationMetadata(
            status="scored",
            model_id=self._model_id,
            score=score.score,
            critique=score.critique,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
        )

    @staticmethod
    def _prompt(setup: str, punchline: str) -> str:
        return (
            "Evaluate this joke for humor. Return only strict JSON with exactly these "
            'fields: {"score": integer from 1 through 10, "critique": short '
            "non-empty critique of at most 280 characters}.\n"
            f"Setup: {setup}\nPunchline: {punchline}"
        )

    @classmethod
    def _response_text(cls, response: object) -> str:
        response_mapping = cls._require_mapping(response)
        output = cls._nested_mapping(response_mapping, "output")
        message = cls._nested_mapping(output, "message")
        content = message.get("content")
        if not isinstance(content, list) or len(content) != 1:
            raise TypeError("expected exactly one content block")
        content_block = cls._require_mapping(content[0])
        text = content_block.get("text")
        if not isinstance(text, str):
            raise TypeError("expected text content")
        return text

    @staticmethod
    def _require_mapping(value: object) -> Mapping[str, Any]:
        if not isinstance(value, Mapping):
            raise TypeError("expected a mapping")
        return value

    @classmethod
    def _nested_mapping(
        cls,
        parent: Mapping[str, Any],
        key: str,
        *,
        default: object = None,
    ) -> Mapping[str, Any]:
        if key in parent:
            value = parent[key]
        elif default is not None:
            value = default
        else:
            raise KeyError(key)
        return cls._require_mapping(value)

    @classmethod
    def _classify_client_error(cls, error: ClientError) -> Exception:
        code = str(error.response.get("Error", {}).get("Code", ""))
        if code in cls._TERMINAL_AUTH_CODES:
            return _TerminalScoringFault("bedrock_authorization_error")
        if code in cls._TERMINAL_CONFIGURATION_CODES:
            return _TerminalScoringFault("bedrock_configuration_error")
        return _RetryableScoringFault("bedrock_request_failed")

    @staticmethod
    def _nonnegative_int(value: object) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError("must be a non-negative integer")
        return value
