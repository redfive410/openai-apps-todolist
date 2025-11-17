# Todo MCP server (Python)

This directory contains a Python implementation of the Todo MCP server using the `FastMCP` helper from the official Model Context Protocol SDK. It mirrors the Node.js example and implements a todo list with `add_todo` and `complete_todo` tools.

## Prerequisites

- Python 3.10+
- A virtual environment (recommended)

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> **Heads up:** There is a similarly named package named `modelcontextprotocol`
> on PyPI that is unrelated to the official MCP SDK. The requirements file
> installs the official `mcp` distribution with its FastAPI extra so that the
> `mcp.server.fastmcp` module is available. If you previously installed the
> other project, run `pip uninstall modelcontextprotocol` before reinstalling
> the requirements.

## Run the server

```bash
python main.py
```

This boots a Starlette app with uvicorn on `http://127.0.0.1:8787` by default (or use `PORT=8000 python main.py` to customize the port). The endpoints include:

- `GET /` - Simple health check that returns "Todo MCP server"
- `GET /mcp` - SSE endpoint for MCP connections
- `POST /mcp` - Handle MCP requests
- `OPTIONS /mcp` - CORS preflight support

Cross-origin requests are allowed so you can drive the server from local tooling or the MCP Inspector. The server implements two tools:

### Tools

1. **add_todo** - Creates a new todo item
   - Input: `{ "title": "string" }`
   - Returns: Confirmation message and updated task list via `structuredContent`

2. **complete_todo** - Marks a todo as complete
   - Input: `{ "id": "string" }`
   - Returns: Confirmation message and updated task list via `structuredContent`

### Resources

- **todo-widget** (`ui://widget/todo.html`) - The HTML widget template for rendering the todo list UI

Each tool returns structured content with the current todo list in the format `{ "tasks": [...] }` which gets rendered in the widget UI.

## Next steps

Use this implementation as a starting point for building more complex MCP servers. The structure demonstrates how to:

1. Register UI resources that load HTML widget templates
2. Associate tools with widgets via `_meta.openai/outputTemplate`
3. Return structured JSON content alongside human-readable messages
4. Maintain stateful data (the todo list) across tool invocations
