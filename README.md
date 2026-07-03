# MCP Protocol Agent

A client-server implementation of the Model Context Protocol (MCP), connecting Claude to a custom tool server over JSON-RPC.

## What it does
Implements an MCP client that spawns a subprocess server, performs the MCP handshake, lists available tools, and lets Claude call them directly. The server exposes custom savings-tracking tools that Claude can invoke mid-conversation.

## Stack
Python, Claude, MCP (JSON-RPC over stdio)

## Why it matters
MCP is becoming the standard way to give models access to external tools and data. This demonstrates understanding of the protocol at the wire level — not just using a pre-built MCP integration, but building both sides of the connection.
