"""MCP client for tool integration - simple version."""
from typing import List, Dict, Optional
import asyncio
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class MCPClient:
    """Simple MCP client."""

    def __init__(self, server_config: dict):
        """
        Initialize MCP client.

        Args:
            server_config: Dict with 'command', 'args', 'name'
        """
        self.server_config = server_config
        self.session: Optional[ClientSession] = None
        self._context = None

    async def connect(self):
        """Connect to MCP server."""
        server_params = StdioServerParameters(
            command=self.server_config["command"],
            args=self.server_config["args"],
            env=None
        )

        # Store the context manager
        self._context = stdio_client(server_params)
        read, write = await self._context.__aenter__()

        # Create session
        session_context = ClientSession(read, write)
        self.session = await session_context.__aenter__()

        # Initialize
        await self.session.initialize()

    async def list_tools(self) -> List[Dict]:
        """List available tools."""
        if not self.session:
            return []

        result = await self.session.list_tools()

        # Convert to OpenAI tool format
        tools = []
        for tool in result.tools:
            tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema or {"type": "object", "properties": {}}
                }
            })

        return tools

    async def call_tool(self, name: str, arguments: dict) -> str:
        """Call a tool."""
        if not self.session:
            raise RuntimeError("MCP client not connected")

        result = await self.session.call_tool(name, arguments)

        # Extract text content
        if result.content:
            for item in result.content:
                if item.type == "text":
                    return item.text

        return "Tool executed successfully"

    async def disconnect(self):
        """Disconnect from MCP server."""
        if self._context:
            await self._context.__aexit__(None, None, None)

async def test_mcp_server(server_config: dict) -> dict:
    """
    Test if an MCP server can be connected to.

    Returns:
        Dict with 'status', 'message', and optionally 'tools'
    """
    try:
        client = MCPClient(server_config)
        await client.connect()

        # Try to list tools to verify connection
        tools = await client.list_tools()

        await client.disconnect()

        return {
            "status": "connected",
            "message": f"Successfully connected to {server_config['name']}",
            "tool_count": len(tools)
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

# Global MCP client instance
_mcp_client: Optional[MCPClient] = None

async def get_mcp_client() -> Optional[MCPClient]:
    """Get or create MCP client."""
    global _mcp_client

    from backend.storage.config import CONFIG

    # Check if MCP is configured
    servers = CONFIG.get("mcp_servers", [])
    enabled_servers = [s for s in servers if s.get("enabled")]

    if not enabled_servers:
        return None

    if _mcp_client is None:
        # Use first enabled server
        _mcp_client = MCPClient(enabled_servers[0])
        try:
            await _mcp_client.connect()
            print(f"Connected to MCP server: {enabled_servers[0]['name']}")
        except Exception as e:
            print(f"Failed to connect to MCP server: {e}")
            _mcp_client = None

    return _mcp_client
