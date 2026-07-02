import os
import json
import asyncio
import subprocess
import sys
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

claude = Anthropic()


# --- MCP Client ---
# This connects to the MCP server and exposes its tools to Claude
class MCPClient:
    def __init__(self, server_script):
        self.server_script = server_script
        self.process = None
        self.request_id = 0

    async def start(self):
        self.process = await asyncio.create_subprocess_exec(
            sys.executable,
            self.server_script,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        # Initialize connection
        await self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "savesmart-client", "version": "1.0.0"}
        })

    async def _send_request(self, method, params=None):
        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {}
        }

        message = json.dumps(request) + "\n"
        self.process.stdin.write(message.encode())
        await self.process.stdin.drain()

        response_line = await self.process.stdout.readline()
        if response_line:
            return json.loads(response_line.decode())
        return None

    async def list_tools(self):
        response = await self._send_request("tools/list")
        if response and "result" in response:
            return response["result"].get("tools", [])
        return []

    async def call_tool(self, name, arguments):
        response = await self._send_request("tools/call", {
            "name": name,
            "arguments": arguments
        })
        if response and "result" in response:
            content = response["result"].get("content", [])
            if content:
                return content[0].get("text", "")
        return "No result"

    async def stop(self):
        if self.process:
            self.process.terminate()
            await self.process.wait()


# --- Convert MCP tools to Anthropic format ---
def mcp_tools_to_anthropic(mcp_tools):
    anthropic_tools = []
    for tool in mcp_tools:
        anthropic_tools.append({
            "name": tool["name"],
            "description": tool["description"],
            "input_schema": tool.get("inputSchema", {
                "type": "object",
                "properties": {}
            })
        })
    return anthropic_tools


# --- Run the MCP agent ---
async def run_mcp_agent(user_message):
    print(f"\n🤖 MCP Agent")
    print(f"💬 Request: {user_message}")
    print("=" * 60)

    # Start MCP server
    client = MCPClient("server.py")
    await client.start()

    try:
        # Get available tools from MCP server
        mcp_tools = await client.list_tools()
        anthropic_tools = mcp_tools_to_anthropic(mcp_tools)
        print(f"  🔧 Loaded {len(anthropic_tools)} tools from MCP server")

        messages = [{"role": "user", "content": user_message}]

        system = """You are SaveSmart, a proactive personal savings assistant.
You have access to tools that let you look up user profiles, spending patterns,
and savings opportunities. Use them to give personalized, specific advice.
Always look up the user's profile and patterns before making recommendations."""

        # Agentic loop with MCP tools
        while True:
            response = claude.messages.create(
                model="claude-opus-4-7",
                max_tokens=2048,
                system=system,
                tools=anthropic_tools,
                messages=messages
            )

            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                for block in response.content:
                    if hasattr(block, "text"):
                        return block.text

            elif response.stop_reason == "tool_use":
                tool_results = []

                for block in response.content:
                    if block.type == "tool_use":
                        print(f"  🔧 Calling MCP tool: {block.name}")
                        result = await client.call_tool(block.name, block.input)
                        print(f"  ✅ Tool returned: {result[:100]}...")

                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result
                        })

                messages.append({"role": "user", "content": tool_results})

            else:
                return f"Unexpected stop reason: {response.stop_reason}"

    finally:
        await client.stop()


def run_agent(user_message):
    return asyncio.run(run_mcp_agent(user_message))