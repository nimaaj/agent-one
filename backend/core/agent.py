"""Agent orchestration - with optional tool support."""
from typing import Dict, List
import asyncio
import json

from backend.core.llm_client import LLMClient
from backend.core.mcp_client import get_mcp_client
from backend.storage import conversations
from backend.storage.config import CONFIG

class Agent:
    """Agent with optional tool calling support."""

    def __init__(self):
        """Initialize agent."""
        self.llm_client = LLMClient()
        self.max_iterations = 5  # Prevent infinite loops

    def chat(
        self,
        conv_id: str,
        user_message: str,
        model: str = None
    ) -> Dict:
        """
        Process a user message and get response.

        Uses asyncio to handle MCP tool calls if enabled.
        """
        return asyncio.run(self._chat_async(conv_id, user_message, model))

    async def _chat_async(
        self,
        conv_id: str,
        user_message: str,
        model: str = None
    ) -> Dict:
        """Async version of chat with tool support."""
        # Load conversation
        conversation = conversations.load_conversation(conv_id)
        if not conversation:
            raise ValueError(f"Conversation {conv_id} not found")

        model = model or conversation["model"]

        # Add user message
        conversations.add_message(conv_id, "user", user_message)

        # Get MCP client (may be None if not configured)
        mcp_client = await get_mcp_client()

        # Build message history
        messages = self._build_message_history(conversation["messages"])
        messages.append({"role": "user", "content": user_message})

        # Tool calling loop (only runs if MCP is enabled)
        for iteration in range(self.max_iterations):
            try:
                # Get available tools
                tools = []
                if mcp_client:
                    tools = await mcp_client.list_tools()

                # Call LLM
                response = self.llm_client.complete(
                    model=model,
                    messages=messages,
                    temperature=CONFIG["temperature"],
                    max_tokens=CONFIG["max_tokens"]
                )

                # Check for tool calls
                tool_calls = self._extract_tool_calls(response)

                if not tool_calls:
                    # No tool calls - we're done
                    assistant_msg = conversations.add_message(
                        conv_id,
                        "assistant",
                        response["content"],
                        response["metadata"]
                    )
                    return assistant_msg

                # Execute tool calls
                if not mcp_client:
                    # No MCP client but model wants to use tools
                    error_msg = "Tool use requested but no MCP server is configured"
                    return conversations.add_message(
                        conv_id,
                        "assistant",
                        error_msg,
                        {"error": True}
                    )

                # Add assistant message with tool calls
                messages.append({
                    "role": "assistant",
                    "content": response["content"]
                })

                # Execute each tool call
                for tool_call in tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["arguments"]

                    try:
                        result = await mcp_client.call_tool(tool_name, tool_args)
                        messages.append({
                            "role": "user",
                            "content": f"Tool result: {result}"
                        })
                    except Exception as e:
                        messages.append({
                            "role": "user",
                            "content": f"Tool error: {str(e)}"
                        })

                # Continue loop to get final response

            except Exception as e:
                error_msg = f"Error: {str(e)}"
                return conversations.add_message(
                    conv_id,
                    "assistant",
                    error_msg,
                    {"error": True}
                )

        # Hit max iterations
        error_msg = "Maximum tool call iterations reached"
        return conversations.add_message(
            conv_id,
            "assistant",
            error_msg,
            {"error": True}
        )

    def _build_message_history(self, messages: List[Dict]) -> List[Dict]:
        """Convert stored messages to LLM format."""
        return [
            {"role": msg["role"], "content": msg["content"]}
            for msg in messages
        ]

    def _extract_tool_calls(self, response: Dict) -> List[Dict]:
        """
        Extract tool calls from response.

        This is a simplified version - in reality, different models
        format tool calls differently. LiteLLM should normalize this.
        """
        # Check if response has tool_calls in metadata
        metadata = response.get("metadata", {})
        tool_calls = metadata.get("tool_calls", [])

        # Parse tool calls (format depends on model)
        parsed_calls = []
        for call in tool_calls:
            try:
                parsed_calls.append({
                    "name": call.get("function", {}).get("name", ""),
                    "arguments": json.loads(call.get("function", {}).get("arguments", "{}"))
                })
            except:
                pass

        return parsed_calls
