"""MCP server discovery - find running or configured MCP servers."""
import subprocess
import json
from pathlib import Path
from typing import List, Dict
import os

def discover_mcp_servers() -> List[Dict]:
    """
    Discover MCP servers from common locations and configurations.

    Returns:
        List of discovered server configurations
    """
    discovered = []

    # Check for common MCP server packages in npm global
    npm_servers = _check_npm_mcp_servers()
    discovered.extend(npm_servers)

    # Check for MCP config files in common locations
    config_servers = _check_mcp_config_files()
    discovered.extend(config_servers)

    return discovered

def _check_npm_mcp_servers() -> List[Dict]:
    """Check for globally installed MCP servers via npm."""
    servers = []

    # Common MCP server packages
    common_servers = [
        {
            "package": "@modelcontextprotocol/server-filesystem",
            "name": "filesystem",
            "command": "npx",
            "args_template": ["-y", "@modelcontextprotocol/server-filesystem", "{path}"],
        },
        {
            "package": "@modelcontextprotocol/server-github",
            "name": "github",
            "command": "npx",
            "args_template": ["-y", "@modelcontextprotocol/server-github"],
        },
        {
            "package": "@modelcontextprotocol/server-brave-search",
            "name": "brave-search",
            "command": "npx",
            "args_template": ["-y", "@modelcontextprotocol/server-brave-search"],
        },
        {
            "package": "@modelcontextprotocol/server-everything",
            "name": "everything",
            "command": "npx",
            "args_template": ["-y", "@modelcontextprotocol/server-everything"],
        },
    ]

    for server_info in common_servers:
        # Check if npx can find the package
        try:
            result = subprocess.run(
                ["npx", "--yes", server_info["package"], "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0 or "version" in result.stdout.lower():
                # Package is available
                args = server_info["args_template"]
                # For filesystem, use /tmp as default
                if "{path}" in str(args):
                    args = [arg.replace("{path}", "/tmp") for arg in args]

                servers.append({
                    "name": server_info["name"],
                    "command": server_info["command"],
                    "args": args,
                    "enabled": False,
                    "source": "npm_discovery"
                })
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            # Package not available or error occurred
            pass

    return servers

def _check_mcp_config_files() -> List[Dict]:
    """Check for MCP configuration files in common locations."""
    servers = []

    # Common config file locations
    config_paths = [
        Path.home() / ".mcp" / "config.json",
        Path.home() / ".config" / "mcp" / "servers.json",
        Path.home() / ".claude" / "mcp_servers.json",
    ]

    for config_path in config_paths:
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    config = json.load(f)

                # Try to extract server configs from various formats
                if isinstance(config, dict):
                    if "servers" in config:
                        for name, server_config in config["servers"].items():
                            servers.append({
                                "name": name,
                                "command": server_config.get("command", ""),
                                "args": server_config.get("args", []),
                                "enabled": False,
                                "source": f"config_file:{config_path}"
                            })
                    elif "mcp_servers" in config:
                        servers.extend(config["mcp_servers"])

            except (json.JSONDecodeError, Exception):
                pass

    return servers
