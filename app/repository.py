"""DynamoDB persistence boundary for joke records."""

from typing import Any, Protocol

from botocore.exceptions import BotoCoreError, ClientError
from pydantic import ValidationError

from app.exceptions import StorageError
from app.models import JokeRecord


class DynamoTable(Protocol):
    def put_item(self, **kwargs: Any) -> dict[str, Any]: ...

    def scan(self, **kwargs: Any) -> dict[str, Any]: ...

    def get_item(self, **kwargs: Any) -> dict[str, Any]: ...


class DynamoJokeRepository:
    """Store and retrieve validated records; scans are deliberately unordered."""

    def __init__(self, table: DynamoTable) -> None:
        self._table = table

    def put(self, joke: JokeRecord) -> None:
        try:
            self._table.put_item(Item=joke.model_dump(mode="json"))
        except (ClientError, BotoCoreError) as error:
            raise StorageError("storage_unavailable") from error

    def list(self, limit: int) -> list[JokeRecord]:
        bounded_limit = min(max(limit, 1), 100)
        try:
            response = self._table.scan(Limit=bounded_limit)
            items = response.get("Items", [])
            return [JokeRecord.model_validate(item) for item in items[:bounded_limit]]
        except (ClientError, BotoCoreError, ValidationError, TypeError) as error:
            raise StorageError("storage_unavailable") from error

    def get(self, joke_id: str) -> JokeRecord | None:
        try:
            response = self._table.get_item(
                Key={"joke_id": joke_id}, ConsistentRead=True
            )
            item = response.get("Item")
            return JokeRecord.model_validate(item) if item is not None else None
        except (ClientError, BotoCoreError, ValidationError, TypeError) as error:
            raise StorageError("storage_unavailable") from error
