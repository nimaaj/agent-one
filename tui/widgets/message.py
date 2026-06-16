"""Message widget for displaying chat messages."""
from datetime import datetime
from typing import TYPE_CHECKING

import httpx
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Button, Input, Markdown, Static

from ..config import API_BASE

if TYPE_CHECKING:
    from ..panels.chat import ChatPanel


class Message(Container):
    """A chat message widget with edit and delete functionality."""

    def __init__(
        self,
        message_id: str,
        conversation_id: str,
        role: str,
        content: str,
        model: str = "",
        timestamp: str = "",
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.message_id = message_id
        self.conversation_id = conversation_id
        self.role = role
        self.content = content
        self.model = model
        self.timestamp = timestamp
        self.is_editing = False

        # Set border subtitle with model and timestamp
        if self.model and self.timestamp:
            ts = datetime.fromisoformat(self.timestamp).strftime("%Y-%m-%d %H:%M")
            self.border_title = f"{self.model} • {ts}"
        elif self.timestamp:
            ts = datetime.fromisoformat(self.timestamp).strftime("%Y-%m-%d %H:%M")
            self.border_title = f"user • {ts}"
        else:
            self.border_title = ""

    def compose(self) -> ComposeResult:
        """Compose the message widget layout."""
        with Vertical():
            # Message content area
            with Vertical(classes="message-content"):
                if self.role == "user":
                    yield Static(
                        f"{self.content}", classes="user-message", id="message-text"
                    )
                else:
                    yield Markdown(
                        self.content,
                        classes="assistant-message",
                        id="message-text",
                    )

            # Action buttons (Edit / Delete)
            with Horizontal(
                classes="message-actions", id=f"actions-{self.message_id}"
            ):
                yield Static("", classes="message-actions-spacer")
                yield Button(
                    "Edit",
                    variant="primary",
                    id=f"edit-msg-{self.message_id}",
                    classes="small-button",
                    compact=True,
                )
                yield Button(
                    "Delete",
                    variant="error",
                    id=f"delete-msg-{self.message_id}",
                    classes="small-button",
                    compact=True,
                )

    async def start_editing(self):
        """Switch message to edit mode."""
        if self.is_editing:
            return

        self.is_editing = True
        # Query for either Static (user) or Markdown (assistant) widget
        try:
            if self.role == "user":
                message_text = self.query_one("#message-text", Static)
            else:
                message_text = self.query_one("#message-text", Markdown)
        except Exception:
            # Fallback to generic query if type-specific query fails
            message_text = self.query_one("#message-text")
        
        original_content = self.content
        content_area = self.query_one(".message-content", Vertical)

        # Remove the message text
        await message_text.remove()

        # Create edit input and buttons
        edit_input = Input(
            value=original_content, id=f"edit-input-{self.message_id}"
        )
        save_btn = Button(
            "Save",
            variant="success",
            id=f"save-msg-{self.message_id}",
            classes="small-button",
            compact=True,
        )
        cancel_btn = Button(
            "Cancel",
            variant="default",
            id=f"cancel-msg-{self.message_id}",
            classes="small-button",
            compact=True,
        )

        # Create and mount the edit container with all widgets at once
        edit_container = Horizontal()
        await content_area.mount(edit_container)

        # Now mount widgets into the mounted container
        await edit_container.mount(edit_input)
        await edit_container.mount(save_btn)
        await edit_container.mount(cancel_btn)

        # Focus the input
        edit_input.focus()

    async def on_input_submitted(self, event: Input.Submitted):
        """Handle Enter key in edit input."""
        if event.input.id == f"edit-input-{self.message_id}":
            await self.save_message()

    async def on_button_pressed(self, event: Button.Pressed):
        """Handle button presses."""
        btn_id = event.button.id
        if btn_id == f"save-msg-{self.message_id}":
            await self.save_message()
        elif btn_id == f"cancel-msg-{self.message_id}":
            await self.cancel_editing()
        elif btn_id == f"edit-msg-{self.message_id}":
            await self.start_editing()
        elif btn_id == f"delete-msg-{self.message_id}":
            try:
                await self.delete_message()
            except Exception as e:
                if hasattr(self.app, "log"):
                    self.app.log(f"Delete message error: {e}")
                self.app.notify(f"Error deleting message: {e}", severity="error")

    async def save_message(self):
        """Save edited message."""
        try:
            edit_input = self.query_one(f"#edit-input-{self.message_id}", Input)
        except Exception:
            return

        new_content = edit_input.value.strip()

        if not new_content:
            self.app.notify("Message cannot be empty", severity="warning")
            return

        async with httpx.AsyncClient() as client:
            try:
                response = await client.patch(
                    f"{API_BASE}/conversations/{self.conversation_id}/messages/{self.message_id}",
                    json={"content": new_content},
                )
                if response.status_code == 200:
                    self.content = new_content
                    # Import here to avoid circular dependency
                    from ..panels.chat import ChatPanel

                    chat_panel = self.app.query_one("#chat-panel", ChatPanel)
                    await chat_panel.load_conversation(self.conversation_id)
                    self.app.notify("Message updated", severity="information")
                else:
                    self.app.notify(
                        f"Error updating message: {response.text}", severity="error"
                    )
            except Exception as e:
                self.app.notify(f"Error updating message: {e}", severity="error")

    async def cancel_editing(self):
        """Cancel edit mode and restore original content."""
        from ..panels.chat import ChatPanel

        chat_panel = self.app.query_one("#chat-panel", ChatPanel)
        await chat_panel.load_conversation(self.conversation_id)

    async def delete_message(self):
        """Delete this message."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.delete(
                    f"{API_BASE}/conversations/{self.conversation_id}/messages/{self.message_id}"
                )
                if response.status_code == 200:
                    from ..panels.chat import ChatPanel

                    chat_panel = self.app.query_one("#chat-panel", ChatPanel)
                    await chat_panel.load_conversation(self.conversation_id)
                    self.app.notify("Message deleted", severity="information")
                else:
                    self.app.notify(
                        f"Error deleting message: {response.text}", severity="error"
                    )
            except Exception as e:
                self.app.notify(f"Error deleting message: {e}", severity="error")
