"""API routes."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional

from backend.storage import conversations
from backend.storage.config import CONFIG, update_config as update_config_file
from backend.core.agent import Agent
from backend.core.mcp_client import test_mcp_server
from backend.core.mcp_discovery import discover_mcp_servers
import asyncio

router = APIRouter(prefix="/api")

# Initialize agent
agent = Agent()

# --- Models ---

class CreateConversationRequest(BaseModel):
    title: str = "New Conversation"
    model: Optional[str] = None

class ConversationSummary(BaseModel):
    id: str
    title: str
    updated_at: str
    message_count: int

class Message(BaseModel):
    id: str
    role: str
    content: str
    timestamp: str
    metadata: dict

class Conversation(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    model: str
    messages: List[Message]

# --- Conversation Routes ---

@router.get("/conversations", response_model=List[ConversationSummary])
def get_conversations():
    """List all conversations."""
    return conversations.list_conversations()

@router.post("/conversations", response_model=Conversation)
def create_conversation(request: CreateConversationRequest):
    """Create a new conversation."""
    return conversations.create_conversation(request.title, request.model)

@router.get("/conversations/{conv_id}", response_model=Conversation)
def get_conversation(conv_id: str):
    """Get a specific conversation."""
    conv = conversations.load_conversation(conv_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv

@router.delete("/conversations/{conv_id}")
def delete_conversation(conv_id: str):
    """Delete a conversation."""
    if not conversations.delete_conversation(conv_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "deleted"}

class UpdateConversationRequest(BaseModel):
    title: Optional[str] = None
    model: Optional[str] = None

@router.patch("/conversations/{conv_id}")
def update_conversation(conv_id: str, request: UpdateConversationRequest):
    """Update conversation metadata."""
    conv = conversations.update_conversation(conv_id, request.title, request.model)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv

class AddMessageRequest(BaseModel):
    role: str
    content: str
    metadata: Optional[dict] = None

@router.post("/conversations/{conv_id}/messages", response_model=Message)
def add_message(conv_id: str, request: AddMessageRequest):
    """Add a message to a conversation."""
    try:
        message = conversations.add_message(
            conv_id,
            request.role,
            request.content,
            request.metadata
        )
        return message
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

class UpdateMessageRequest(BaseModel):
    content: str

@router.patch("/conversations/{conv_id}/messages/{message_id}")
def update_message(conv_id: str, message_id: str, request: UpdateMessageRequest):
    """Update a message's content."""
    try:
        success = conversations.update_message(conv_id, message_id, request.content)
        if not success:
            raise HTTPException(status_code=404, detail="Message not found")
        return {"status": "updated"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/conversations/{conv_id}/messages/{message_id}")
def delete_message(conv_id: str, message_id: str):
    """Delete a message from conversation."""
    try:
        success = conversations.delete_message(conv_id, message_id)
        if not success:
            raise HTTPException(status_code=404, detail="Message not found")
        return {"status": "deleted"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# --- Agent Routes ---

class ChatRequest(BaseModel):
    conversation_id: str
    message: str
    model: Optional[str] = None


class ChatResponse(BaseModel):
    message_id: str
    content: str
    model: str
    metadata: dict


@router.post("/agent/chat/stream")
async def chat_stream(request: Request):
    """Stream a message to the agent."""
    body = await request.json()
    conv_id = body.get("conversation_id")
    message = body.get("message")
    model = body.get("model")

    # Get agent and conversation
    # This assumes agent.llm_client.complete_stream exists and yields text chunks
    try:
        agent_obj = agent
        conversation = conversations.load_conversation(conv_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        # Add user message
        conversations.add_message(conv_id, "user", message)

        # Build message history
        messages = agent_obj._build_message_history(conversation["messages"])
        messages.append({"role": "user", "content": message})

        def stream_gen():
            # This should yield text chunks from the LLM client
            # Replace with your actual streaming LLM implementation
            for chunk in agent_obj.llm_client.complete_stream(
                model=model or conversation["model"],
                messages=messages,
                temperature=CONFIG["temperature"],
                max_tokens=CONFIG["max_tokens"]
            ):
                yield chunk

        return StreamingResponse(stream_gen(), media_type="text/plain")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/agent/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """Send a message to the agent."""
    try:
        response = agent.chat(
            request.conversation_id,
            request.message,
            request.model
        )
        return {
            "message_id": response["id"],
            "content": response["content"],
            "model": response["metadata"].get("model", "unknown"),
            "metadata": response["metadata"]
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Config Routes ---

@router.get("/config")
def get_config():
    """Get current configuration."""
    return CONFIG

class UpdateConfigRequest(BaseModel):
    default_model: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    mcp_servers: Optional[list] = None

@router.patch("/config")
def update_config(request: UpdateConfigRequest):
    """Update configuration."""
    updates = request.model_dump(exclude_none=True)
    updated_config = update_config_file(updates)
    return updated_config

@router.post("/mcp/test/{server_index}")
async def test_mcp_server_endpoint(server_index: int):
    """Test connection to an MCP server."""
    servers = CONFIG.get("mcp_servers", [])

    if server_index < 0 or server_index >= len(servers):
        raise HTTPException(status_code=404, detail="Server not found")

    server = servers[server_index]
    result = await test_mcp_server(server)
    return result

@router.get("/mcp/discover")
def discover_servers():
    """Discover available MCP servers."""
    discovered = discover_mcp_servers()
    return {"servers": discovered}
