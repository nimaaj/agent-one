"""Conversation storage using JSON files - synchronous and simple."""
from pathlib import Path
from typing import List, Optional
import json
import uuid
from datetime import datetime, timezone

from backend.storage.config import DATA_DIR

CONV_DIR = DATA_DIR / "conversations"
INDEX_FILE = DATA_DIR / "index.json"

def _now() -> str:
    """Get current UTC timestamp as ISO string."""
    return datetime.now(timezone.utc).isoformat()

def _read_json(path: Path) -> dict:
    """Read JSON file."""
    with open(path, 'r') as f:
        return json.load(f)

def _write_json(path: Path, data: dict) -> None:
    """Write JSON file atomically."""
    # Write to temp file first, then rename (atomic on POSIX)
    temp_path = path.with_suffix('.tmp')
    with open(temp_path, 'w') as f:
        json.dump(data, f, indent=2)
    temp_path.rename(path)

def create_conversation(title: str = "New Conversation", model: str = None) -> dict:
    """Create a new conversation."""
    from backend.storage.config import CONFIG

    conv_id = str(uuid.uuid4())
    conversation = {
        "id": conv_id,
        "title": title,
        "created_at": _now(),
        "updated_at": _now(),
        "model": model or CONFIG["default_model"],
        "messages": []
    }

    save_conversation(conversation)
    return conversation

def save_conversation(conversation: dict) -> None:
    """Save conversation to file and update index."""
    conversation["updated_at"] = _now()
    conv_path = CONV_DIR / f"{conversation['id']}.json"
    _write_json(conv_path, conversation)
    _update_index()

def load_conversation(conv_id: str) -> Optional[dict]:
    """Load conversation by ID."""
    conv_path = CONV_DIR / f"{conv_id}.json"
    if not conv_path.exists():
        return None
    return _read_json(conv_path)

def list_conversations() -> List[dict]:
    """List all conversations (from index)."""
    if not INDEX_FILE.exists():
        return []
    return _read_json(INDEX_FILE).get("conversations", [])

def delete_conversation(conv_id: str) -> bool:
    """Delete a conversation."""
    conv_path = CONV_DIR / f"{conv_id}.json"
    if conv_path.exists():
        conv_path.unlink()
        _update_index()
        return True
    return False

def update_conversation(conv_id: str, title: str = None, model: str = None) -> Optional[dict]:
    """Update conversation metadata."""
    conversation = load_conversation(conv_id)
    if not conversation:
        return None

    if title is not None:
        conversation["title"] = title
    if model is not None:
        conversation["model"] = model

    save_conversation(conversation)
    return conversation

def add_message(conv_id: str, role: str, content: str, metadata: dict = None) -> dict:
    """Add a message to conversation."""
    conversation = load_conversation(conv_id)
    if not conversation:
        raise ValueError(f"Conversation {conv_id} not found")

    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "timestamp": _now(),
        "metadata": metadata or {}
    }

    conversation["messages"].append(message)
    save_conversation(conversation)
    return message

def update_message(conv_id: str, message_id: str, content: str) -> bool:
    """Update message content."""
    conversation = load_conversation(conv_id)
    if not conversation:
        raise ValueError(f"Conversation {conv_id} not found")

    for msg in conversation["messages"]:
        if msg["id"] == message_id:
            msg["content"] = content
            msg["metadata"]["edited"] = True
            msg["metadata"]["edited_at"] = _now()
            save_conversation(conversation)
            return True

    return False

def delete_message(conv_id: str, message_id: str) -> bool:
    """Delete a message from conversation."""
    conversation = load_conversation(conv_id)
    if not conversation:
        raise ValueError(f"Conversation {conv_id} not found")

    original_length = len(conversation["messages"])
    conversation["messages"] = [
        msg for msg in conversation["messages"] if msg["id"] != message_id
    ]

    if len(conversation["messages"]) < original_length:
        save_conversation(conversation)
        return True

    return False

def _update_index() -> None:
    """Update the conversation index."""
    conversations = []

    for conv_path in CONV_DIR.glob("*.json"):
        try:
            conv = _read_json(conv_path)
            conversations.append({
                "id": conv["id"],
                "title": conv["title"],
                "updated_at": conv["updated_at"],
                "message_count": len(conv["messages"])
            })
        except Exception as e:
            print(f"Warning: Could not read {conv_path}: {e}")

    # Sort by updated_at descending
    conversations.sort(key=lambda x: x["updated_at"], reverse=True)

    _write_json(INDEX_FILE, {"conversations": conversations})
