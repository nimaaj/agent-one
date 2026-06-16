"""Chat panel for displaying conversation messages."""
from typing import Optional

import httpx
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.reactive import reactive
from textual.widgets import Label, Markdown, Static

from ..config import API_BASE
from ..widgets.message import Message


class ChatPanel(VerticalScroll):
    """Main chat area."""

    current_conversation_id: reactive[Optional[str]] = reactive(None)
    current_conversation_title: reactive[str] = reactive("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.messages = []

    async def load_conversation(self, conv_id: str):
        """Load a conversation."""
        self.current_conversation_id = conv_id
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{API_BASE}/conversations/{conv_id}")
                data = response.json()
                self.current_conversation_title = data.get("title", "Conversation")
                self.messages = data.get("messages", [])
                await self.refresh_messages()
            except Exception as e:
                self.app.notify(f"Error loading conversation: {e}", severity="error")

    async def refresh_messages(self):
        """Refresh message display."""
        await self.remove_children()

        # Conversation header bar
        if self.current_conversation_id:
            header = Horizontal(classes="chat-header")
            await self.mount(header)
            await header.mount(
                Label(
                    f"[bold]{self.current_conversation_title}[/]",
                    classes="chat-title",
                )
            )

        # Message widgets
        for msg in self.messages:
            message_widget = Message(
                message_id=msg.get("id", ""),
                conversation_id=self.current_conversation_id or "",
                role=msg["role"],
                content=msg["content"],
                model=msg.get("metadata", {}).get("model", ""),
                timestamp=msg.get("timestamp", ""),
            )
            await self.mount(message_widget)
        self.scroll_end(animate=False)

    async def send_message(self, content: str, model: str = ""):
        """Send a message and stream the response."""
        if not self.current_conversation_id:
            self.app.notify("No conversation selected", severity="warning")
            return

        # Add user message immediately
        user_msg = Message(
            message_id="pending-user",
            conversation_id=self.current_conversation_id,
            role="user",
            content=content,
        )
        await self.mount(user_msg)
        self.scroll_end(animate=False)

        # Add assistant message placeholder
        assistant_msg = Message(
            message_id="pending-assistant",
            conversation_id=self.current_conversation_id,
            role="assistant",
            content="",
        )
        await self.mount(assistant_msg)
        self.scroll_end(animate=False)

        # Stream response from backend
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                url = f"{API_BASE}/agent/chat/stream"
                req = client.build_request(
                    "POST",
                    url,
                    json={
                        "conversation_id": self.current_conversation_id,
                        "message": content,
                        "model": model or None,
                    },
                )
                resp = await client.send(req, stream=True)
                text = ""
                async for chunk in resp.aiter_text():
                    text += chunk
                    assistant_msg.query_one("#message-text", Markdown).update(text)
                    self.scroll_end(animate=False)
                await resp.aclose()
            # Persist the assistant message after streaming
            async with httpx.AsyncClient() as client:
                await client.post(
                    f"{API_BASE}/conversations/{self.current_conversation_id}/messages",
                    json={
                        "role": "assistant",
                        "content": text,
                        "metadata": {"model": model} if model else {},
                    },
                )
            # Reload conversation so the message is visible and stored
            #await self.load_conversation(self.current_conversation_id)
            
            # Refresh conversation list to update message count
            from ..widgets import ConversationList
            conv_list = self.app.query_one(ConversationList)
            await conv_list.load_conversations()
        except Exception as e:
            self.app.notify(f"Error streaming message: {e}", severity="error")
