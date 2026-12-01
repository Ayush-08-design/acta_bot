from collections.abc import AsyncGenerator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from langgraph.graph.state import CompiledStateGraph
from langgraph.store.base import BaseStore
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.app.core.config import get_settings
from src.app.core.logging_config import user_id_ctx
from src.app.db.repositories.user import get_user_by_id
from src.app.models.orm.user import User

settings = get_settings()

# DATABASE configuration (postgresSql)
DB_URL = settings.DB.URL
POOL_SIZE = settings.DB.POOL_SIZE

# AUTH configuration
SECRET_KEY = settings.AUTH.SECRET_KEY.get_secret_value()
ALGORITHM = settings.AUTH.ALGORITHM.get_secret_value()
ACCESS_TOKEN_EXPIRE_MINUTES = settings.AUTH.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = settings.AUTH.REFRESH_TOKEN_EXPIRE_DAYS

engine = create_async_engine(url=DB_URL, pool_size=POOL_SIZE, echo=False)
async_session = async_sessionmaker(engine, expire_on_commit=False)


# Database Dependency
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session


DbSession = Annotated[AsyncSession, Depends(get_db)]


# Redis Store Dependency
def get_store(request: Request) -> BaseStore:
    return request.app.state.store


StoreDep = Annotated[BaseStore, Depends(get_store)]


# Workflow Dependency
def get_workflow(request: Request) -> CompiledStateGraph:
    workflow = getattr(request.app.state, "workflow", None)
    if workflow is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Workflow graph is not initialized.",
        )
    return workflow


WorkflowDep = Annotated[CompiledStateGraph, Depends(get_workflow)]

# OAuth2PasswordBearer is a security class used to extract Bearer tokens from incoming HTTP requests
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

# OAuth Dependency
oauth2_dependency = Annotated[str, Depends(oauth2_scheme)]


# JWT Dependency
async def get_current_user(
    token: oauth2_dependency,
    db: DbSession,
) -> AsyncGenerator[User, None]:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or token expired",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str | None = payload.get("sub")
        token_type: str | None = payload.get("type")

        if user_id is None or token_type != "access":
            raise credentials_exception

    except jwt.InvalidTokenError:
        raise credentials_exception

    # Verify user still exists in database
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise credentials_exception

    ctx_token = user_id_ctx.set(str(user.user_id))
    try:
        yield user
    finally:
        user_id_ctx.reset(ctx_token)


# User dependency
CurrentUser = Annotated[User, Depends(get_current_user)]
