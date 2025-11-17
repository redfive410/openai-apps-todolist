"""Todo MCP server implemented with the Python FastMCP helper.

This server mirrors the Node.js example and implements a todo list with
add_todo and complete_todo tools. The tools return structured content with
the current todo list that gets rendered in a widget UI."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

import mcp.types as types
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field, ValidationError


# Todo state management
todos: List[Dict[str, Any]] = []
next_id: int = 1


@dataclass(frozen=True)
class WidgetConfig:
    template_uri: str
    html: str


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


@lru_cache(maxsize=None)
def _load_widget_html(component_name: str) -> str:
    html_path = ASSETS_DIR / f"{component_name}.html"
    if html_path.exists():
        return html_path.read_text(encoding="utf8")

    fallback_candidates = sorted(ASSETS_DIR.glob(f"{component_name}-*.html"))
    if fallback_candidates:
        return fallback_candidates[-1].read_text(encoding="utf8")

    raise FileNotFoundError(
        f'Widget HTML for "{component_name}" not found in {ASSETS_DIR}. '
        "Run `pnpm run build` to generate the assets before starting the server."
    )


# Widget configuration
TODO_WIDGET = WidgetConfig(
    template_uri="ui://widget/todo.html",
    html=_load_widget_html("todo"),
)


MIME_TYPE = "text/html+skybridge"


class AddTodoInput(BaseModel):
    """Schema for add_todo tool."""

    title: str = Field(
        ...,
        min_length=1,
        description="The title of the todo item",
    )

    model_config = ConfigDict(populate_by_name=True, extra="forbid")


class CompleteTodoInput(BaseModel):
    """Schema for complete_todo tool."""

    id: str = Field(
        ...,
        min_length=1,
        description="The id of the todo item to complete",
    )

    model_config = ConfigDict(populate_by_name=True, extra="forbid")


mcp = FastMCP(
    name="todo-app",
    stateless_http=True,
)


ADD_TODO_INPUT_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {
            "type": "string",
            "minLength": 1,
            "description": "The title of the todo item",
        }
    },
    "required": ["title"],
    "additionalProperties": False,
}

COMPLETE_TODO_INPUT_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "id": {
            "type": "string",
            "minLength": 1,
            "description": "The id of the todo item to complete",
        }
    },
    "required": ["id"],
    "additionalProperties": False,
}


def _tool_meta(tool_name: str) -> Dict[str, Any]:
    """Generate metadata for tools."""
    if tool_name == "add_todo":
        return {
            "openai/outputTemplate": TODO_WIDGET.template_uri,
            "openai/toolInvocation/invoking": "Adding todo",
            "openai/toolInvocation/invoked": "Added todo",
        }
    elif tool_name == "complete_todo":
        return {
            "openai/outputTemplate": TODO_WIDGET.template_uri,
            "openai/toolInvocation/invoking": "Completing todo",
            "openai/toolInvocation/invoked": "Completed todo",
        }
    return {}


def _embedded_widget_resource() -> types.EmbeddedResource:
    """Create embedded widget resource for todo widget."""
    return types.EmbeddedResource(
        type="resource",
        resource=types.TextResourceContents(
            uri=TODO_WIDGET.template_uri,
            mimeType=MIME_TYPE,
            text=TODO_WIDGET.html,
        ),
    )


@mcp._mcp_server.list_tools()
async def _list_tools() -> List[types.Tool]:
    """List available tools."""
    return [
        types.Tool(
            name="add_todo",
            title="Add todo",
            description="Creates a todo item with the given title.",
            inputSchema=deepcopy(ADD_TODO_INPUT_SCHEMA),
            _meta=_tool_meta("add_todo"),
        ),
        types.Tool(
            name="complete_todo",
            title="Complete todo",
            description="Marks a todo as done by id.",
            inputSchema=deepcopy(COMPLETE_TODO_INPUT_SCHEMA),
            _meta=_tool_meta("complete_todo"),
        ),
    ]


@mcp._mcp_server.list_resources()
async def _list_resources() -> List[types.Resource]:
    """List available resources."""
    return [
        types.Resource(
            name="todo-widget",
            title="Todo Widget",
            uri=TODO_WIDGET.template_uri,
            description="Todo widget markup",
            mimeType=MIME_TYPE,
            _meta={"openai/widgetPrefersBorder": True},
        )
    ]


async def _handle_read_resource(req: types.ReadResourceRequest) -> types.ServerResult:
    """Handle resource read requests."""
    if str(req.params.uri) != TODO_WIDGET.template_uri:
        return types.ServerResult(
            types.ReadResourceResult(
                contents=[],
                _meta={"error": f"Unknown resource: {req.params.uri}"},
            )
        )

    contents = [
        types.TextResourceContents(
            uri=TODO_WIDGET.template_uri,
            mimeType=MIME_TYPE,
            text=TODO_WIDGET.html,
            _meta={"openai/widgetPrefersBorder": True},
        )
    ]

    return types.ServerResult(types.ReadResourceResult(contents=contents))


def _reply_with_todos(message: str = "") -> types.CallToolResult:
    """Helper to create a tool result with current todos."""
    global todos

    content = []
    if message:
        content.append(types.TextContent(type="text", text=message))

    widget_resource = _embedded_widget_resource()
    meta: Dict[str, Any] = {
        "openai.com/widget": widget_resource.model_dump(mode="json"),
        "openai/outputTemplate": TODO_WIDGET.template_uri,
        "openai/widgetAccessible": True,
        "openai/resultCanProduceWidget": True,
    }

    return types.CallToolResult(
        content=content,
        structuredContent={"tasks": todos},
        _meta=meta,
    )


async def _call_tool_request(req: types.CallToolRequest) -> types.ServerResult:
    """Handle tool call requests."""
    global todos, next_id

    tool_name = req.params.name
    arguments = req.params.arguments or {}

    if tool_name == "add_todo":
        try:
            payload = AddTodoInput.model_validate(arguments)
        except ValidationError as exc:
            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Input validation error: {exc.errors()}",
                        )
                    ],
                    isError=True,
                )
            )

        title = payload.title.strip()
        if not title:
            return types.ServerResult(_reply_with_todos("Missing title."))

        todo = {
            "id": f"todo-{next_id}",
            "title": title,
            "completed": False,
        }
        next_id += 1
        todos.append(todo)

        return types.ServerResult(_reply_with_todos(f'Added "{todo["title"]}".'))

    elif tool_name == "complete_todo":
        try:
            payload = CompleteTodoInput.model_validate(arguments)
        except ValidationError as exc:
            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Input validation error: {exc.errors()}",
                        )
                    ],
                    isError=True,
                )
            )

        todo_id = payload.id
        if not todo_id:
            return types.ServerResult(_reply_with_todos("Missing todo id."))

        # Find the todo
        todo = next((t for t in todos if t["id"] == todo_id), None)
        if not todo:
            return types.ServerResult(_reply_with_todos(f"Todo {todo_id} was not found."))

        # Mark as completed
        for t in todos:
            if t["id"] == todo_id:
                t["completed"] = True
                break

        return types.ServerResult(_reply_with_todos(f'Completed "{todo["title"]}".'))

    else:
        return types.ServerResult(
            types.CallToolResult(
                content=[
                    types.TextContent(
                        type="text",
                        text=f"Unknown tool: {tool_name}",
                    )
                ],
                isError=True,
            )
        )


mcp._mcp_server.request_handlers[types.CallToolRequest] = _call_tool_request
mcp._mcp_server.request_handlers[types.ReadResourceRequest] = _handle_read_resource


app = mcp.streamable_http_app()

try:
    from starlette.middleware.cors import CORSMiddleware
    from starlette.routing import Route, Mount
    from starlette.responses import PlainTextResponse, FileResponse
    from starlette.staticfiles import StaticFiles

    # Add a simple home route
    async def home(request):
        """Simple home route to verify server is running."""
        return PlainTextResponse("Todo MCP server")

    # Serve static assets from the assets directory
    assets_path = Path(__file__).resolve().parent.parent / "assets"

    # Serve individual asset files from root for widget loading
    async def serve_js(request):
        """Serve JS asset files."""
        filename = request.path_params.get("filename")
        file_path = assets_path / f"{filename}.js"
        if file_path.exists() and file_path.is_file():
            response = FileResponse(file_path, media_type="application/javascript")
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "*"
            return response
        return PlainTextResponse("Not found", status_code=404)

    async def serve_css(request):
        """Serve CSS asset files."""
        filename = request.path_params.get("filename")
        file_path = assets_path / f"{filename}.css"
        if file_path.exists() and file_path.is_file():
            response = FileResponse(file_path, media_type="text/css")
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "*"
            return response
        return PlainTextResponse("Not found", status_code=404)

    # Handle OPTIONS preflight requests
    async def handle_options(request):
        """Handle CORS preflight requests."""
        response = PlainTextResponse("", status_code=200)
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS, HEAD"
        response.headers["Access-Control-Allow-Headers"] = "*"
        response.headers["Access-Control-Max-Age"] = "86400"
        return response

    # Add the routes to the app
    app.routes.insert(0, Route("/", home))
    app.routes.insert(1, Route("/{filename}.js", serve_js, methods=["GET", "HEAD"]))
    app.routes.insert(2, Route("/{filename}.css", serve_css, methods=["GET", "HEAD"]))
    app.routes.insert(3, Route("/{filename}.js", handle_options, methods=["OPTIONS"]))
    app.routes.insert(4, Route("/{filename}.css", handle_options, methods=["OPTIONS"]))

    # Add CORS middleware BEFORE routes
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "OPTIONS", "HEAD"],
        allow_headers=["*"],
        allow_credentials=False,
        expose_headers=["*"],
    )
except Exception:
    pass


if __name__ == "__main__":
    import os
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    print(f"Todo MCP server listening on http://localhost:{port}/mcp")
    uvicorn.run("main:app", host="0.0.0.0", port=port)
