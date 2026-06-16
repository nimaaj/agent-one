# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**agent-one** is a minimal LLM agent desktop application. Think "Claude Desktop but simpler" - Python FastAPI backend + Tauri (React/TypeScript) frontend for multi-LLM chat.

**Core Philosophy:**
- Synchronous over async (simpler)
- Hardcode sensible defaults
- JSON file storage (no database)
- Fail fast with clear errors
- Follow the spec in `agent-one-spec.md` for implementation details

## Quick Start Commands

### Backend (Python 3.12 + uv)
```bash
uv sync                          # Install dependencies from pyproject.toml
python -m backend.main           # Start server at http://localhost:8000

# Verify
curl http://localhost:8000/health
```

### Frontend (Tauri + React)
```bash
cd frontend
npm install                      # First time only
npm run tauri dev                # Dev mode with hot reload
npm run tauri build              # Production build
```

### API Testing
```bash
# Create conversation
curl -X POST http://localhost:8000/api/conversations -H "Content-Type: application/json" -d '{"title": "Test"}'

# Chat (get CONV_ID from response above)
curl -X POST http://localhost:8000/api/agent/chat -H "Content-Type: application/json" -d '{"conversation_id": "CONV_ID", "message": "Hello!"}'
```

## Architecture & Critical Patterns

### Backend Structure
```
backend/
├── main.py                      # Entry point (uvicorn server)
├── api/
│   ├── server.py                # FastAPI app + CORS config for Tauri
│   └── routes.py                # All endpoints in one file
├── storage/
│   ├── config.py                # Load .env + data/config.json
│   └── conversations.py         # Synchronous JSON file operations
└── core/
    ├── llm_client.py            # LiteLLM wrapper (multi-provider)
    ├── agent.py                 # Chat orchestration loop
    └── mcp_client.py            # MCP tools (optional, Claude only)
```

### Frontend Structure
```
frontend/src/
├── App.tsx                      # Main app + React Query setup
├── api.ts                       # Backend API client (axios)
├── types.ts                     # TypeScript interfaces
└── components/
    ├── Sidebar.tsx              # Conversation list
    └── ChatArea.tsx             # Chat UI + message input
```

### Data Storage (JSON files)
- `data/conversations/{uuid}.json` - Individual conversations with messages
- `data/index.json` - Conversation list metadata (auto-generated)
- `data/config.json` - App settings (default model, MCP servers)

### Key Design Decisions

**Synchronous Storage**: All file operations are synchronous with atomic writes (write to `.tmp`, then rename). No async complexity in storage layer. Performance is fine for local desktop use.

**LiteLLM Integration**: Single client supports Claude, GPT, Gemini via environment variable API keys. Model name determines provider routing.

**Simple Error Flow**: Backend returns errors in message responses. Frontend displays them inline. No retry logic - user retries manually.

**CORS for Tauri**: Server allows `http://localhost:1420` (dev) and `tauri://localhost` (prod) origins.

**MCP Tools (Optional)**: Only works with Claude models. Configured in `data/config.json`. Max 5 tool call iterations to prevent loops.

## Implementation Sequence

The project follows a checkpoint-based development model (see `agent-one-spec.md` for details):

1. **Backend Foundation** - FastAPI + config loading
2. **JSON Storage** - Conversation CRUD operations
3. **LLM Integration** - Multi-provider chat (no tools)
4. **Frontend** - Tauri app + React UI
5. **MCP Tools** - Optional tool calling support
6. **Polish** - Error handling + docs

**When implementing**: Follow checkpoints sequentially. Test each fully before proceeding. Refer to `agent-one-spec.md` for complete implementation code.

## Configuration

### Environment Variables (.env)
```bash
ANTHROPIC_API_KEY=sk-ant-xxxxx
OPENAI_API_KEY=sk-xxxxx
GOOGLE_API_KEY=xxxxx
```

### App Settings (data/config.json)
```json
{
  "default_model": "claude-3-5-sonnet-20241022",
  "temperature": 0.7,
  "max_tokens": 4096,
  "mcp_servers": [
    {
      "name": "filesystem",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
      "enabled": true
    }
  ]
}
```

## API Endpoints

- `GET /health` - Server health check
- `GET /api/conversations` - List all conversations (metadata only)
- `POST /api/conversations` - Create new conversation
- `GET /api/conversations/{id}` - Get full conversation with messages
- `DELETE /api/conversations/{id}` - Delete conversation
- `POST /api/agent/chat` - Send message, get response

## Troubleshooting

**Backend won't start:**
- Python version: `python --version` (need 3.12+)
- uv installed: `uv --version`
- API keys in `.env` file
- Check `data/` directory exists and is writable

**Frontend build fails:**
- Node.js 18+: `node --version`
- Arch Linux: Install `webkit2gtk base-devel` via pacman
- Run `npm install` in `frontend/` directory

**MCP tools not working:**
- Only Claude models support tools
- Check `data/config.json` has `mcp_servers` with `enabled: true`
- Verify MCP server command is accessible (e.g., `npx @modelcontextprotocol/server-filesystem`)
- Check backend logs for connection errors