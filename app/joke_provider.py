"""Client for the public joke provider."""

import json

import httpx
from pydantic import ValidationError

from app.exceptions import ProviderError
from app.models import PublicJoke


class OfficialJokeClient:
    """Fetch and validate a single joke from official-joke-api."""

    def __init__(self, client: httpx.Client, url: str, timeout_seconds: float = 5.0) -> None:
        self._client = client
        self._url = url
        self._timeout_seconds = timeout_seconds

    def fetch(self) -> PublicJoke:
        try:
            response = self._client.get(self._url, timeout=self._timeout_seconds)
            response.raise_for_status()
            payload = response.json()
            return PublicJoke.model_validate(payload)
        except (httpx.HTTPError, json.JSONDecodeError, TypeError, ValidationError) as error:
            raise ProviderError("joke_provider_unavailable") from error
