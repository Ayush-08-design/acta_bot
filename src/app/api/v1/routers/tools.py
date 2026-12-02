from fastapi import APIRouter, HTTPException, status

from src.app.models.schemas.tools import ToolInfo, ToolListResponse
from src.app.tools import tool_registry

router = APIRouter(prefix="/tools", tags=["tools"])


# Tool Catalog Endpoints (Read-Only).


@router.get("/", response_model=ToolListResponse)
async def get_tools():
    """Return all available tools and their schemas for the UI."""
    tools = [
        ToolInfo(
            name=tool.name,
            description=tool.description,
            parameters=(
                tool.args_schema.model_json_schema() if tool.args_schema else None
            ),
        )
        for tool in tool_registry.get_all_tools()
    ]
    return ToolListResponse(tools=tools)


@router.get("/{tool_name}", response_model=ToolInfo)
async def get_tool_detail(tool_name: str):
    """Return metadata and parameter schema for a single tool."""
    tools_by_name = {t.name: t for t in tool_registry.get_all_tools()}
    tool = tools_by_name.get(tool_name)

    if tool is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_name}' not found.",
        )

    return ToolInfo(
        name=tool.name,
        description=tool.description,
        parameters=tool.args_schema.model_json_schema() if tool.args_schema else None,
    )
