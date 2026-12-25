import os
import json

from contextlib import asynccontextmanager

from mcp import ClientSession
from mcp.client.streamable_http import (
    streamablehttp_client
)


MCP_URL = os.getenv(
    "MCP_URL",
    "http://127.0.0.1:8000/mcp/"
)


# Establish an authenticated MCP connection
@asynccontextmanager
async def connect_mcp(token: str):

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers
    ) as (read, write, _):

        async with ClientSession(read, write) as session:

            await session.initialize()

            yield session


# Discover available MCP tools
async def discover_tools(session):

    result = await session.list_tools()

    return [
        {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": tool.inputSchema
        }
        for tool in result.tools
    ]


# Execute an MCP tool
async def execute_tool(
    session,
    tool_name: str,
    arguments: dict | None = None
):

    result = await session.call_tool(
        tool_name,
        arguments=arguments or {}
    )

    if result.isError:
        return {
            "error": "MCP tool execution failed"
        }

    if result.structuredContent is not None:
        return result.structuredContent

    for content in result.content:

        if content.type == "text":

            try:
                return json.loads(content.text)

            except json.JSONDecodeError:
                return {"result": content.text}

    return {"error": "Empty MCP response"}