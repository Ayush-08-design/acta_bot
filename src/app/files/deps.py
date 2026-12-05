from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.app.api.deps import CurrentUser
from src.app.files.doc_manager import DocumentRepository
from src.app.models.orm.user import User

# Configuration
DAILY_UPLOAD_LIMIT = 5 

# Async Engine & Session Setup
DATABASE_URL = "sqlite+aiosqlite:///./documents.db"

sqlite_engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(sqlite_engine, expire_on_commit=False)


# Sqlite dependency
async def get_sqlite() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


SqliteDb = Annotated[AsyncSession, Depends(get_sqlite)]


# Repository dependency
def get_doc_repo(
    session: SqliteDb,
) -> DocumentRepository:
    return DocumentRepository(session)


DocRepoDep = Annotated[DocumentRepository, Depends(get_doc_repo)]


async def enforce_daily_upload_limit(
    user: CurrentUser,
    repo: DocRepoDep,
):
    """Checks if the user has reached their N documents/day limit"""

    todays_count = await repo.count_uploaded_today(user.user_id)

    if todays_count >= DAILY_UPLOAD_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily upload limit of {DAILY_UPLOAD_LIMIT} documents reached. Try again tomorrow",
        )
    return user


UserFileDep = Annotated[User, Depends(enforce_daily_upload_limit)]
