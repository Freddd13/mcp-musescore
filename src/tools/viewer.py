"""Score viewer tool: renders the current score as sheet music inside MCP Apps hosts."""

import json
from pathlib import Path
from typing import Annotated, Optional

from fastmcp.apps import AppConfig, ResourceCSP
from fastmcp.exceptions import ToolError
from fastmcp.tools import ToolResult
from mcp.types import ImageContent, TextContent

from ..client import MuseScoreClient
from ..client.responses import unwrap_response
from ..context.service import ContextError

VIEWER_URI = "ui://musescore/score-viewer.html"
VIEWER_HTML = Path(__file__).resolve().parent.parent / "ui" / "score_viewer.html"
DEFAULT_MEASURE_TICKS = 1920


def _unwrap(response: dict) -> dict:
    """Return the plugin's result payload or raise ToolError."""
    result = unwrap_response(response)
    if not isinstance(result, dict) or "error" in result:
        message = result.get("error") if isinstance(result, dict) else "Unexpected plugin response"
        raise ToolError(message)
    return result


def setup_viewer_tools(mcp, client: MuseScoreClient, context_service=None):
    """Setup the score viewer (an MCP App: tool plus ui:// resource)."""

    async def read_native(context, image_index, whole_system=False):
        request = {"snapshotId": context["snapshotId"], "scope": context["scope"],
                   "imageIndex": image_index}
        if whole_system:
            request["wholeSystem"] = True
        try:
            result = await context_service.command("arrangementImage", request)
        except ContextError as error:
            raise ToolError(str(error)) from error
        if result.get("snapshotId") != context["snapshotId"] or not result.get("pngBase64"):
            raise ToolError("请更新 MuseScore 后重新读取这一段的谱图。")
        metadata = {key: value for key, value in result.items() if key != "pngBase64"}
        if "contextId" in context:
            metadata["contextId"] = context["contextId"]
        measures = result["measures"]
        title = result.get("identity", {}).get("displayTitle", "当前乐谱")
        caption = (f"{title} · 第{measures[0]['firstMeasure']}—{measures[-1]['lastMeasure']}小节"
                   f" · 谱图{image_index + 1}/{result['imageCount']}")
        return ToolResult(content=[TextContent(text=caption),
            ImageContent(data=result["pngBase64"], mimeType="image/png")], structured_content=metadata)

    @mcp.tool(
        description=(
            "读取当前窗口在 AI 协作中钉选的段落、改动要求、上轮基准、原曲关联和 MIDI 轨概况，"
            "同时取得 MuseScore 原图、音符 ref 和 contextId。提交完整新版本请用 submit_arrangement_options。"
            "不随临时选音改变。长段落用 get_arrangement_context 和 get_score_image 继续读。"
        ),
        tags={"score"},
        annotations={"readOnlyHint": True},
    )
    async def read_pinned_passage(
        purpose: Annotated[str, "analysis、performance 或 engraving"] = "analysis",
        whole_system: Annotated[bool, "同时看所在整行"] = False,
    ) -> ToolResult:
        if context_service is None:
            raise ToolError("请从随包 AI 连接重新连接 Codex。")
        try:
            state = await context_service.command("arrangementState", {"includePin": True})
            pin = state.get("pin")
            if not pin or not pin.get("scope"):
                raise ToolError("在谱面选中音符或小节，右键选“钉选这段给 AI”。")
            context = await context_service.capture({
                "scope": pin["scope"], "taskBrief": pin["taskBrief"], "purpose": purpose,
                "expectedScoreSessionId": state["scoreSessionId"],
            })
            if state["snapshotId"] != context["snapshotId"]:
                raise ToolError("读取中乐谱有改动，请再读一次钉选段落。")
            image = await read_native(context, 0, whole_system)
            latest = await context_service.command("arrangementState", {"includePin": True})
            if (latest.get("pin", {}).get("requestId") != pin["requestId"]
                    or latest.get("snapshotId") != context["snapshotId"]):
                raise ToolError("段落、乐谱或要求已变，请重新读取。")
        except ContextError as error:
            raise ToolError(str(error)) from error
        snapshot = context["scoreSnapshot"]
        notes = snapshot.get("notes", [])
        # Cap only this first view. The retained context includes every voice.
        detail = {
            "contextId": context["contextId"], "snapshotId": context["snapshotId"],
            "title": context["title"], "scoreSessionId": state["scoreSessionId"],
            "scope": context["scope"], "pin": pin, "playing": latest.get("playing"),
            "notes": notes[:128], "noteCount": len(notes), "moreNotes": len(notes) > 128,
            "imageCount": image.structured_content["imageCount"],
            "ticksPerQuarter": context["ticksPerQuarter"],
        }
        for key in ("rests", "keys", "hands", "harmonies", "pedals", "occurrences", "boundaryRelations"):
            detail[key] = snapshot.get(key, [])[:64]
        if "performance" in context:
            detail["attacksAndPedal"] = context["performance"].get("events", [])[:128]
        return ToolResult(content=[TextContent(text=pin["prompt"]), *image.content],
                          structured_content=detail)

    @mcp.resource(
        VIEWER_URI,
        app=AppConfig(csp=ResourceCSP(resource_domains=["https://unpkg.com"])),
    )
    def score_viewer() -> str:
        """Sheet music viewer used by show_score."""
        return VIEWER_HTML.read_text(encoding="utf-8")

    @mcp.tool(
        app=AppConfig(resource_uri=VIEWER_URI),
        description=(
            "查看当前选段或指定小节的 MuseScore 原生谱图。whole_system 可展开到原生整行。"
            "长选段使用 nextImage 分页。format=schematic 可显式查看简略示意图。"
        ),
        tags={"score"},
        annotations={"readOnlyHint": True},
    )
    async def show_score(
        first_measure: Annotated[Optional[int], "起始小节，从 1 开始。省略时使用当前选段。"] = None,
        last_measure: Annotated[Optional[int], "末小节，包含该小节。"] = None,
        image_index: Annotated[int, "从 0 开始的图片序号"] = 0,
        whole_system: Annotated[bool, "展开为当前原生整行"] = False,
        format: Annotated[str, "native 或 schematic"] = "native",
    ) -> ToolResult:
        if format == "native":
            if context_service is None:
                raise ToolError("请使用支持原生谱图的 MuseScore 连接。")
            request = {}
            if first_measure is not None or last_measure is not None:
                request["firstMeasure"] = first_measure if first_measure is not None else 1
                request["lastMeasure"] = last_measure if last_measure is not None else first_measure
            try:
                context = await context_service.command("arrangementState", request)
            except ContextError as error:
                raise ToolError(str(error)) from error
            if not context.get("snapshotId") or not context.get("scope"):
                raise ToolError("请打开乐谱后重试。")
            return await read_native(context, image_index, whole_system)
        if format != "schematic":
            raise ToolError("谱图格式请选择 native 或 schematic。")
        analysis = _unwrap(await client.send_command("getScore")).get("analysis")
        if not isinstance(analysis, dict):
            raise ToolError("MuseScore returned no score data")

        measures = analysis.get("measures", [])
        measure_ticks = DEFAULT_MEASURE_TICKS
        if len(measures) > 1:
            measure_ticks = measures[1]["startTick"] - measures[0]["startTick"] or measure_ticks

        shown = [
            m for m in measures
            if m["measure"] >= (first_measure or 1) and (last_measure is None or m["measure"] <= last_measure)
        ]
        payload = {**analysis, "measures": shown, "measureTicks": measure_ticks, "format": "schematic"}

        title = analysis.get("title") or "Untitled"
        summary = (
            f'Schematic score "{title}": showing {len(shown)} of {len(measures)} measure(s), '
            f'{len(analysis.get("staves", []))} staff/staves.'
        )
        return ToolResult(content=summary, structured_content=json.loads(json.dumps(payload)))

    @mcp.tool(app=AppConfig(resource_uri=VIEWER_URI),
              description="读取已获取选段的MuseScore原生谱图，包含实际延音、连音组、字体和手动位置。返回PNG及音符在图中的位置，共用context_id对应的音符引用。较长范围分图，image_index从0开始。",
              tags={"score"}, annotations={"readOnlyHint": True})
    async def get_score_image(
        context_id: Annotated[str, "read_arrangement_context返回的contextId"],
        image_index: Annotated[int, "从0开始的图片序号；按返回的nextImage继续读取"] = 0,
        whole_system: Annotated[bool, "展开为当前原生整行"] = False,
    ) -> ToolResult:
        if context_service is None:
            raise ToolError("请先读取要查看的谱段。")
        try:
            context = context_service.context_result(context_id)
        except ContextError as error:
            raise ToolError(str(error)) from error
        return await read_native(context, image_index, whole_system)
