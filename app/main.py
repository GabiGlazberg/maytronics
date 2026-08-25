"""FastAPI entrypoint and dependency wiring."""

from collections.abc import Iterator
from typing import Annotated

import boto3
import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, status

from app.config import Settings, get_settings
from app.exceptions import ProviderError, StorageError
from app.joke_provider import OfficialJokeClient
from app.models import JokeList, JokeRecord
from app.repository import DynamoJokeRepository
from app.scoring import DisabledScorer, JokeScorer, NovaScorer
from app.service import JokeService

app = FastAPI(title="Funny Jokes API", version="1.0.0")


def get_joke_provider(
    settings: Annotated[Settings, Depends(get_settings)],
) -> Iterator[OfficialJokeClient]:
    with httpx.Client(timeout=settings.joke_request_timeout_seconds) as client:
        yield OfficialJokeClient(
            client=client,
            url=settings.joke_api_url,
            timeout_seconds=settings.joke_request_timeout_seconds,
        )


def get_scorer(settings: Annotated[Settings, Depends(get_settings)]):
    if not settings.bedrock_scoring_enabled:
        return DisabledScorer(settings.bedrock_model_id)
    client = boto3.client("bedrock-runtime", region_name=settings.aws_region)
    return NovaScorer(client, settings.bedrock_model_id)


def get_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> DynamoJokeRepository:
    resource = boto3.resource("dynamodb", region_name=settings.aws_region)
    return DynamoJokeRepository(resource.Table(settings.dynamodb_table_name))


def get_joke_service(
    provider: Annotated[OfficialJokeClient, Depends(get_joke_provider)],
    scorer: Annotated[JokeScorer, Depends(get_scorer)],
    repository: Annotated[DynamoJokeRepository, Depends(get_repository)],
) -> JokeService:
    return JokeService(provider=provider, scorer=scorer, repository=repository)


@app.post("/jokes", response_model=JokeRecord, status_code=status.HTTP_201_CREATED)
def create_joke(
    service: Annotated[JokeService, Depends(get_joke_service)],
) -> JokeRecord:
    try:
        return service.create()
    except ProviderError as error:
        raise HTTPException(status_code=502, detail="joke provider unavailable") from error
    except StorageError as error:
        raise HTTPException(status_code=503, detail="storage unavailable") from error


@app.get("/jokes", response_model=JokeList)
def list_jokes(
    service: Annotated[JokeService, Depends(get_joke_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> JokeList:
    try:
        return JokeList(items=service.list(limit))
    except StorageError as error:
        raise HTTPException(status_code=503, detail="storage unavailable") from error


@app.get("/jokes/{joke_id}", response_model=JokeRecord)
def get_joke(
    joke_id: str,
    service: Annotated[JokeService, Depends(get_joke_service)],
) -> JokeRecord:
    try:
        joke = service.get(joke_id)
    except StorageError as error:
        raise HTTPException(status_code=503, detail="storage unavailable") from error
    if joke is None:
        raise HTTPException(status_code=404, detail="joke not found")
    return joke


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run("app.main:app", host=settings.app_host, port=settings.app_port)
