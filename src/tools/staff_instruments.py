"""Staff and instrument tools for MuseScore MCP."""

from typing import Annotated

from ..client import MuseScoreClient


def setup_staff_instruments_tools(mcp, client: MuseScoreClient):
    """Setup staff and instrument tools."""
    
    @mcp.tool(
        description="Add a new staff/instrument to the score.",
        tags={"staff"},
    )
    async def add_instrument(
        instrument_id: Annotated[str, "ID of the instrument to add"],
    ):
        return await client.send_command("addInstrument", {
            "instrumentId": instrument_id
        })

    @mcp.tool(
        description="查看当前谱表、乐器和声部编号。静音请使用 MuseScore 混音器。",
        tags={"staff"}, annotations={"readOnlyHint": True},
    )
    async def list_score_staves():
        from ..client.responses import unwrap_response
        from fastmcp.exceptions import ToolError
        result = unwrap_response(await client.send_command("arrangementState", {"whole": True}))
        if not isinstance(result, dict) or "staves" not in result:
            raise ToolError(result.get("error", "请先打开乐谱。") if isinstance(result, dict) else "请先打开乐谱。")
        return {key: result.get(key) for key in ("title", "staves", "parts", "scoreSessionId")}

    @mcp.tool(
        description="打开 MuseScore 的乐器对话框，由用户选择乐器。更换钢琴插件请使用音源与效果面板。",
        tags={"staff"},
    )
    async def open_instrument_dialog():
        # Existing 3.x bridges require both placeholder fields to open this dialog.
        return await client.send_command("setInstrumentSound", {"staff": 0, "instrumentId": "manual"})
