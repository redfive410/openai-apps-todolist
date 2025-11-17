# Todo Widget - Apps SDK Example

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

This repository contains a simple Todo widget example for use with the Apps SDK and MCP (Model Context Protocol).

## What's included

- **Todo Widget** (`src/todo/`) - A React-based todo list widget
- **Python MCP Server** (`todo_server_python/`) - MCP server that exposes todo tools
- **Build System** (`build-all.mts`) - Vite-based build that produces versioned bundles

## Quick Start

### 1. Install dependencies

```bash
pnpm install
```

### 2. Build the widget

```bash
pnpm run build

BASE_URL=https://unrestricted-nuptially-gage.ngrok-free.dev pnpm run build
```

This creates versioned `.html`, `.js`, and `.css` files in the `assets/` directory.

### 3. Start the asset server

```bash
pnpm run serve
```

The assets will be available at `http://localhost:4444` with CORS enabled.

### 4. Run the MCP server

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r todo_server_python/requirements.txt

# Start the server
uvicorn todo_server_python.main:app --port 8000

uvicorn todo_server_python.main:app --port 8000 --log-level debug
```

## Testing in ChatGPT

1. Enable [developer mode](https://platform.openai.com/docs/guides/developer-mode) in ChatGPT
2. Expose your local server using [ngrok](https://ngrok.com/):
   ```bash
   ngrok http 8000
   ```
3. Add the connector in ChatGPT Settings > Connectors using the ngrok URL:
   ```
   https://<your-endpoint>.ngrok-free.app/mcp
   ```
4. Add the app to your conversation using the "More" options
5. Try asking: "Show me my todos" or "Add a new todo"

## Development

### Available scripts

- `pnpm run build` - Build production bundles
- `pnpm run serve` - Serve built assets on port 4444
- `pnpm run tsc` - Type check all TypeScript files

## Repository structure

```
.
├── src/
│   ├── todo/           # Todo widget source code
│   ├── index.css       # Global styles
│   ├── types.ts        # Shared TypeScript types
│   └── use-*.ts        # Shared React hooks
├── assets/             # Built widget bundles (generated)
├── todo_server_python/ # Python MCP server
├── build-all.mts       # Build orchestrator
└── package.json        # Dependencies and scripts
```

## How it works

### MCP + Apps SDK

The Model Context Protocol (MCP) connects ChatGPT to your tools and UI:

1. **List tools** - Server advertises available tools with JSON schemas
2. **Call tools** - Model invokes tools with user-provided arguments
3. **Return widgets** - Server includes widget metadata in responses (`_meta.openai/outputTemplate`)

The widget is rendered inline in ChatGPT using the built assets.

## Deploying

To deploy to production:

1. Build the widgets with your production URL:
   ```bash
   BASE_URL=https://your-server.com pnpm run build

   BASE_URL=https://unrestricted-nuptially-gage.ngrok-free.dev pnpm run build
   ```

2. Deploy the MCP server with the same `BASE_URL` environment variable

3. Host the `assets/` directory at the specified base URL

4. Add your production MCP endpoint to ChatGPT

## Customizing

- **Widget UI** - Edit files in `src/todo/`
- **MCP tools** - Modify `todo_server_python/main.py`
- **Add new widgets** - Create a new directory in `src/` with an `index.tsx` entry point

The build script automatically detects new widgets.

## License

This project is licensed under the MIT License. See [LICENSE](./LICENSE) for details.
