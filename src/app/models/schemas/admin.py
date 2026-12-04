from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from src.app.models.orm.user import UserRole

# User Management Schemas 

class UserSummary(BaseModel):
    """Summary of a user account visible to administrators."""

    user_id: str = Field(..., description="Unique database ID of the user.")
    username: str = Field(..., description="Username of the user.")
    role: UserRole = Field(..., description="Current access role of the user.")
    created_at: datetime | None = Field(
        default=None, description="Account creation timestamp."
    )


class UserListResponse(BaseModel):
    """Paginated list of users for the admin dashboard."""

    users: list[UserSummary] = Field(default_factory=list)
    total: int = Field(..., ge=0, description="Total number of registered users.")
    limit: int = Field(..., ge=1, le=100)
    offset: int = Field(..., ge=0)


class UserRoleUpdateRequest(BaseModel):
    """Payload for changing a user's role."""

    role: UserRole = Field(..., description="Target role to assign to the user.")


# Configuration (.env) Schemas


class AppConfigResponse(BaseModel):
    """Current runtime configuration loaded from .env (with sensitive keys masked)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "app_name": "AgentMemoryAPI",
                "environment": "production",
                "default_model": "gpt-4o",
                "max_tokens": 4096,
                "openai_api_key": "sk-proj-********9x2A",
            }
        }
    )

    values: dict[str, Any] = Field(
        ...,
        description="Key-value map of active environment settings. Secret fields are masked.",
    )


class AppConfigUpdateRequest(BaseModel):
    """Partial update payload for runtime and .env configuration variables."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "updates": {
                    "DEFAULT_MODEL": "gpt-4o-mini",
                    "MAX_TOKENS": "2048",
                },
                "persist_to_env": True,
            }
        }
    )

    updates: dict[str, str | int | float | bool] = Field(
        ...,
        min_length=1,
        description="Dictionary of environment variable keys and their new values.",
    )
    persist_to_env: bool = Field(
        default=True,
        description="If True, writes updated values back to the .env file in addition to os.environ.",
    )
