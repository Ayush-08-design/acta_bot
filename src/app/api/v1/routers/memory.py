from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from src.app.api.deps import CurrentUser, StoreDep
from src.app.memory.long_term.episodic import (
    delete_episodic_memory,
    fetch_episodic_memory,
)
from src.app.memory.long_term.semantic import (
    SemanticKeyType,
    delete_semantic_memory,
    fetch_semantic_memory,
)
from src.app.models.schemas.memory import (
    EpisodicMemoryResponse,
    SemanticMemoryResponse,
)

router = APIRouter(prefix="/memory", tags=["memory"])

SemanticKey = Annotated[
    SemanticKeyType,
    Path(
        ..., min_length=3, max_length=20, description="Semantic memory key to look up."
    ),
]


@router.get(
    "/semantic/{key}",
    response_model=SemanticMemoryResponse,
    summary="Get semantic memory by key",
    description="Retrieves structured long-term facts or preferences stored under a specific key for the authenticated user.",
)
async def get_semantic_memory(
    user: CurrentUser,
    store: StoreDep,
    key: SemanticKey,
):
    memories = await fetch_semantic_memory(user.user_id, key, store)
    return SemanticMemoryResponse(key=key, memories=memories)


@router.delete(
    "/semantic/{key}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete semantic memory by key",
)
async def remove_semantic_memory(
    user: CurrentUser,
    store: StoreDep,
    key: SemanticKey,
):
    try:
        await delete_semantic_memory(user.user_id, key, store)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Semantic memory with key '{key}' not found.",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete semantic memory.",
        ) from e


@router.get(
    "/episodic",
    response_model=EpisodicMemoryResponse,
    summary="Search episodic memories",
    description="Performs a semantic search across past user interactions and events.",
)
async def get_episodic_memory(
    user: CurrentUser,
    store: StoreDep,
    query: str = Query(
        ..., min_length=1, max_length=500, description="Natural-language search query."
    ),
):
    episodes = await fetch_episodic_memory(user.user_id, query, store)
    return EpisodicMemoryResponse(
        query=query,
        total=len(episodes),
        memories=episodes,
    )


@router.delete(
    "/episodic/{episode_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an episodic memory",
)
async def remove_episodic_memory(
    user: CurrentUser,
    store: StoreDep,
    episode_id: str = Path(
        ..., min_length=1, description="Unique ID of the episodic memory to delete."
    ),
):
    await delete_episodic_memory(user.user_id, episode_id, store)
