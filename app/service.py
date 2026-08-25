"""Application orchestration for joke creation and retrieval."""

from datetime import datetime, timezone
from uuid import uuid4

from app.exceptions import ScoringError
from app.joke_provider import OfficialJokeClient
from app.models import EvaluationMetadata, JokeRecord
from app.repository import DynamoJokeRepository
from app.scoring import JokeScorer


class JokeService:
    def __init__(
        self,
        provider: OfficialJokeClient,
        scorer: JokeScorer,
        repository: DynamoJokeRepository,
    ) -> None:
        self._provider = provider
        self._scorer = scorer
        self._repository = repository

    def create(self) -> JokeRecord:
        public_joke = self._provider.fetch()
        try:
            evaluation = self._scorer.score(public_joke.setup, public_joke.punchline)
        except ScoringError as error:
            evaluation = EvaluationMetadata(
                status="failed", error_code=error.code
            )

        joke = JokeRecord(
            joke_id=str(uuid4()),
            created_at=datetime.now(timezone.utc),
            setup=public_joke.setup,
            punchline=public_joke.punchline,
            source={
                "provider": "official-joke-api",
                "external_id": public_joke.id,
                "joke_type": public_joke.type,
            },
            evaluation=evaluation,
        )
        self._repository.put(joke)
        return joke

    def list(self, limit: int) -> list[JokeRecord]:
        return self._repository.list(limit)

    def get(self, joke_id: str) -> JokeRecord | None:
        return self._repository.get(joke_id)
