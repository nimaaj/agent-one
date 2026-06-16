# agent-one

Minimal LLM agent desktop application - a simple, functional alternative to Claude Desktop.

## Features

- **Multi-LLM Support**: Chat with Claude, GPT, or Gemini via LiteLLM
- **Desktop App**: Native desktop experience with Tauri + React
- **Persistent Storage**: JSON-based conversation storage (no database needed)
- **Clean Architecture**: Simple, readable code with synchronous operations
- **Optional MCP Tools**: Model Context Protocol integration (for Claude models)

## Quick Start

### Prerequisites

- **Python 3.12+** with `uv` package manager
- **Node.js 18+** with npm
- **Arch Linux**: Install Tauri dependencies: `sudo pacman -S webkit2gtk base-devel`

### Setup

```bash
# 1. Install Python dependencies
/home/nima/.local/bin/uv sync

# 2. Configure API keys
cp .env.example .env
# Edit .env with your API keys:
# ANTHROPIC_API_KEY=sk-ant-xxxxx
# OPENAI_API_KEY=sk-xxxxx
# GOOGLE_API_KEY=xxxxx

# 3. Install frontend dependencies
cd frontend
npm install
cd ..
```

### Running the Application

**Terminal 1 - Backend:**
```bash
.venv/bin/python -m backend.main
# Server starts at http://localhost:8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run tauri dev
```

The desktop app will launch and connect to the backend automatically.

## Development

### Project Structure

```
agent-one/
├── backend/              # Python FastAPI backend
│   ├── api/             # API routes and server
│   ├── core/            # LLM client, agent, MCP
│   └── storage/         # JSON storage + config
├── frontend/            # Tauri + React frontend
│   └── src/
│       ├── components/  # React components
│       ├── api.ts       # Backend API client
│       └── types.ts     # TypeScript types
├── data/                # JSON storage (gitignored)
│   ├── conversations/   # Conversation files
│   ├── config.json      # App configuration
│   └── index.json       # Conversation index
└── pyproject.toml       # Python dependencies
```

### API Endpoints

- `GET /health` - Health check
- `GET /api/conversations` - List all conversations
- `POST /api/conversations` - Create new conversation
- `GET /api/conversations/{id}` - Get conversation
- `DELETE /api/conversations/{id}` - Delete conversation
- `POST /api/agent/chat` - Send message to agent

### Testing Backend API

```bash
# Create conversation
curl -X POST http://localhost:8000/api/conversations \
  -H "Content-Type: application/json" \
  -d '{"title": "Test Chat"}'

# Chat (replace CONV_ID)
curl -X POST http://localhost:8000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"conversation_id": "CONV_ID", "message": "Hello!"}'
```

## Configuration

### Model Settings (data/config.json)

```json
{
  "default_model": "claude-3-5-sonnet-20240620",
  "temperature": 0.7,
  "max_tokens": 4096
}
```

**Available Models:**
- Claude: `claude-3-5-sonnet-20240620`, `claude-3-opus-20240229`, `claude-3-sonnet-20240229`, `claude-3-haiku-20240307`
- OpenAI: `gpt-4`, `gpt-4-turbo`, `gpt-3.5-turbo`
- Google: `gemini-pro`, `gemini-1.5-pro`

### MCP Tools (Optional)

To enable MCP tools (works with Claude models only):

1. Update `data/config.json`:
```json
{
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

2. Restart the backend

MCP tools are disabled by default (`enabled: false`) to keep the setup simple.

## Building for Production

```bash
cd frontend
npm run tauri build
# Binary: src-tauri/target/release/bundle/
```

## Project Status

**Completed:**
- ✅ Checkpoint 1: Backend Foundation (FastAPI + config)
- ✅ Checkpoint 2: JSON Storage (conversation CRUD)
- ✅ Checkpoint 3: LLM Integration (multi-provider chat)
- ✅ Checkpoint 4: Frontend (Tauri + React UI)
- ✅ Checkpoint 5: MCP Tools (optional, disabled by default)
- ✅ Checkpoint 6: Polish & Documentation

**The application is fully functional!**

## Architecture

See [CLAUDE.md](CLAUDE.md) for architecture details and development guidance.

See [agent-one-spec.md](agent-one-spec.md) for complete implementation specification with code examples.

## Troubleshooting

**Backend won't start:**
- Check Python version: `python --version` (need 3.12+)
- Verify uv: `/home/nima/.local/bin/uv --version`
- Check API keys in `.env`

**Frontend build fails:**
- Node.js 18+: `node --version`
- Arch Linux: Install `webkit2gtk base-devel`
- Run `npm install` in `frontend/`

**Chat errors:**
- Verify backend is running: `curl http://localhost:8000/health`
- Check API keys are valid
- Review backend logs for errors

**MCP tools not working:**
- Only works with Claude models
- Must set `enabled: true` in `data/config.json`
- Verify MCP server is accessible: `npx @modelcontextprotocol/server-filesystem`

## License

MIT
