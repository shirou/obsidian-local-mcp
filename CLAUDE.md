# Claude Context

## Project Overview
This is an Obsidian Local MCP Server - a lightweight Model Context Protocol (MCP) server for managing Obsidian vault notes. Built with Python 3.12 standard library only, no external dependencies required.

The server works by specifying your Obsidian vault file path and searching files directly from the filesystem. No Obsidian plugins are required on the Obsidian side.

## Key Features
- Read and write Obsidian notes (.md files)
- Search notes using ripgrep (with grep fallback)
- List and navigate vault structure
- Manage tags and frontmatter
- Secure - no access to .obsidian folder or files outside vault
- Fast and lightweight - uses only Python standard library

## Architecture
The server consists of three main components:
1. **MCP Server** (`obsidian_mcp_server.py`) - Handles JSON-RPC communication
2. **Vault Manager** (`vault_manager.py`) - Manages all vault operations
3. **Search Engine** (`search_engine.py`) - Abstracts search functionality

## Security Considerations
- Only `.md` files can be accessed
- No access to `.obsidian` folder
- All paths are validated to prevent access outside the vault
- No file deletion functionality (by design)