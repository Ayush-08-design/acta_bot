from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ToolInfo(BaseModel):
    """Metadata and JSON schema definition for an available agent tool."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "search_episodic_memory",
                "description": "Searches past user conversations for relevant context",
                "parameters": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
            }
        }
    )

    name: str = Field(
        ..., min_length=1, description="Unique registered name of the tool"
    )
    description: str = Field(
        ..., description="Human- and LLM-readable explanation of what the tool does."
    )
    parameters: dict[str, Any] | None = Field(
        default=None,
        description="JSON Schema object defining the tool's input arguments.",
    )


class ToolListResponse(BaseModel):
    """Response payload listing all available tools."""

    tools: list[ToolInfo] = Field(
        default_factory=list,
        description="Collection of available tools and their parameter schemas.",
    )
