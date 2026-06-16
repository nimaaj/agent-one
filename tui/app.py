"""Main TUI application class."""
from pathlib import Path

import httpx
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Button, Footer, Header, Input, Label, ListView, TabbedContent, TabPane

from .config import API_BASE
from .panels import ChatPanel, MCPPanel, SettingsPanel
from .widgets import ConversationList


class AgentOneTUI(App):
    """Agent One Terminal User Interface."""

    # CSS styling loaded from external file
    CSS_PATH = Path(__file__).parent.parent / "tui.tcss"

    # Keyboard bindings for global actions
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("n", "new_conversation", "New"),
    ]

    def compose(self) -> ComposeResult:
        """Compose the main application layout."""
        yield Header()

        with TabbedContent():
            # Chat Tab
            with TabPane("Chat"):
                with Horizontal():
                    # Sidebar
                    with Vertical(id="sidebar"):
                        yield Label("Conversations", classes="panel-title")
                        yield ConversationList()
                        yield Button("New Chat", variant="success", id="new-chat-btn")

                    # Main chat area
                    with Vertical():
                        yield ChatPanel(id="chat-panel")
                        with Container(id="chat-input-container"):
                            with Horizontal():
                                yield Input(
                                    placeholder="Type a message...", id="chat-input"
                                )
                                yield Button("Send", variant="primary", id="send-btn")

            # Settings Tab
            with TabPane("Settings"):
                yield SettingsPanel()

            # MCP Servers Tab
            with TabPane("MCP Servers"):
                yield MCPPanel()

        yield Footer()

    async def on_mount(self):
        """Initialize the app."""
        conv_list = self.query_one(ConversationList)
        await conv_list.load_conversations()

    async def on_button_pressed(self, event: Button.Pressed):
        """Handle button presses."""
        if event.button.id == "send-btn":
            await self.send_message()
        elif event.button.id == "new-chat-btn":
            await self.create_conversation()
        elif event.button.id and event.button.id.startswith("delete-"):
            conv_id = event.button.id.replace("delete-", "")
            await self.delete_conversation(conv_id)

    async def on_input_submitted(self, event: Input.Submitted):
        """Handle Enter key in input."""
        if event.input.id == "chat-input":
            await self.send_message()

    async def on_list_view_selected(self, event: ListView.Selected):
        """Handle conversation selection."""
        if hasattr(event.item, "conv_id"):
            chat_panel = self.query_one("#chat-panel", ChatPanel)
            await chat_panel.load_conversation(event.item.conv_id)

    async def send_message(self):
        """Send a chat message."""
        input_field = self.query_one("#chat-input", Input)
        message = input_field.value.strip()

        if not message:
            return

        chat_panel = self.query_one("#chat-panel", ChatPanel)
        await chat_panel.send_message(message)
        input_field.value = ""

    async def create_conversation(self):
        """Create a new conversation."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{API_BASE}/conversations",
                    json={"title": "New Conversation"},
                )
                data = response.json()

                conv_list = self.query_one(ConversationList)
                await conv_list.load_conversations()

                chat_panel = self.query_one("#chat-panel", ChatPanel)
                await chat_panel.load_conversation(data["id"])

                self.notify("New conversation created!", severity="information")
            except Exception as e:
                self.notify(f"Error creating conversation: {e}", severity="error")

    def action_new_conversation(self):
        """Action to create new conversation."""
        self.run_worker(self.create_conversation())

    async def delete_conversation(self, conv_id: str):
        """Delete a conversation."""
        conv_list = self.query_one(ConversationList)
        await conv_list.delete_conversation(conv_id)

        chat_panel = self.query_one("#chat-panel", ChatPanel)
        if chat_panel.current_conversation_id == conv_id:
            chat_panel.current_conversation_id = None
            await chat_panel.remove_children()
