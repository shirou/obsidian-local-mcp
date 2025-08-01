# Obsidian Local MCP Server

A lightweight Model Context Protocol (MCP) server for managing Obsidian vault notes. Built with Python 3.12 standard library only - no external dependencies required.

This server works by specifying your Obsidian vault file path and searching files directly from the filesystem. No Obsidian plugins are required on the Obsidian side.

## Features

- 📝 Read and write Obsidian notes (.md files)
- 🔍 Search notes using ripgrep (with grep fallback)
- 📁 List and navigate vault structure
- 🏷️ Manage tags and frontmatter
- 🔒 Secure - no access to .obsidian folder or files outside vault
- 🚀 Fast and lightweight - uses only Python standard library

## Requirements

- Python 3.12 or higher
- ripgrep (`rg`) - recommended for fast searching
- grep - fallback if ripgrep is not available

## Installation

### Option 1: Install from PyPI (Recommended)

```bash
pip install obsidian-local-mcp
```

### Option 2: Install from Source

1. Clone this repository:
```bash
git clone https://github.com/shirou/obsidian-local-mcp.git
cd obsidian-local-mcp
```

2. Install the package:
```bash
pip install -e .
```

### Option 3: Development Installation

1. Clone and install with development dependencies:
```bash
git clone https://github.com/shirou/obsidian-local-mcp.git
cd obsidian-local-mcp
pip install -e ".[dev]"
```

### (Optional) Install ripgrep for better search performance:
```bash
# macOS
brew install ripgrep

# Ubuntu/Debian
sudo apt-get install ripgrep

# Other systems
# See: https://github.com/BurntSushi/ripgrep#installation
```

## Usage

### Basic Usage

Run the server with your Obsidian vault path:

```bash
obsidian-local-mcp-server /path/to/your/obsidian/vault
```

Or using the Python module:

```bash
python -m obsidian_local_mcp.server /path/to/your/obsidian/vault
```

### With Claude Desktop

Add to your Claude Desktop configuration (`claude_desktop_config.json`):

#### Option 1: Using installed package
```json
{
  "mcpServers": {
    "obsidian-local-mcp": {
      "command": "obsidian-local-mcp-server",
      "args": ["/path/to/your/obsidian/vault"]
    }
  }
}
```

#### Option 2: Using uv (recommended for development)
```json
{
  "mcpServers": {
    "obsidian-local-mcp": {
      "type": "stdio",
      "command": "uv",
      "args": [
        "run",
        "-m",
        "obsidian_local_mcp.server",
        "/path/to/your/obsidian/vault"
      ],
      "env": {}
    }
  }
}
```

#### Option 3: Using Python module directly
```json
{
  "mcpServers": {
    "obsidian-local-mcp": {
      "command": "python",
      "args": [
        "-m",
        "obsidian_local_mcp.server",
        "/path/to/your/obsidian/vault"
      ]
    }
  }
}
```

### Environment Variables

- `MCP_LOG_LEVEL`: Set logging level (DEBUG, INFO, WARNING, ERROR). Default: INFO

Example:
```bash
MCP_LOG_LEVEL=DEBUG obsidian-local-mcp-server /path/to/vault
```

## Available Tools

### read_note
Read the content of a note.

```json
{
  "name": "read_note",
  "arguments": {
    "path": "notes/example.md"
  }
}
```

### write_note
Create or update a note.

```json
{
  "name": "write_note",
  "arguments": {
    "path": "notes/new-note.md",
    "content": "# My New Note\n\nContent here",
    "mode": "overwrite"  // or "append", "prepend"
  }
}
```

### list_notes
List notes in the vault.

```json
{
  "name": "list_notes",
  "arguments": {
    "path": "",  // root or subdirectory
    "recursive": true
  }
}
```

### search_notes
Search for content in notes.

```json
{
  "name": "search_notes",
  "arguments": {
    "query": "TODO",
    "path": "",  // search in root
    "case_sensitive": false
  }
}
```

### get_frontmatter
Get frontmatter from a note.

```json
{
  "name": "get_frontmatter",
  "arguments": {
    "path": "notes/example.md"
  }
}
```

### update_frontmatter
Update frontmatter in a note.

```json
{
  "name": "update_frontmatter",
  "arguments": {
    "path": "notes/example.md",
    "frontmatter": {
      "title": "Updated Title",
      "tags": ["tag1", "tag2"]
    },
    "merge": true
  }
}
```

### manage_tags
Manage tags in notes.

```json
{
  "name": "manage_tags",
  "arguments": {
    "path": "notes/example.md",  // optional for "list" action
    "action": "add",  // or "remove", "list"
    "tags": ["#newtag", "#another"]
  }
}
```

## Examples

### Reading a Note

```bash
echo '{"jsonrpc":"2.0","id":"1","method":"tools/call","params":{"name":"read_note","arguments":{"path":"daily/2024-01-01.md"}}}' | \
obsidian-local-mcp-server /path/to/vault
```

### Creating a New Note

```bash
echo '{"jsonrpc":"2.0","id":"2","method":"tools/call","params":{"name":"write_note","arguments":{"path":"ideas/new-idea.md","content":"# New Idea\n\nThis is my new idea."}}}' | \
obsidian-local-mcp-server /path/to/vault
```

### Searching Notes

```bash
echo '{"jsonrpc":"2.0","id":"3","method":"tools/call","params":{"name":"search_notes","arguments":{"query":"TODO"}}}' | \
obsidian-local-mcp-server /path/to/vault
```

## Security

- Only `.md` files can be accessed
- No access to `.obsidian` folder
- All paths are validated to prevent access outside the vault
- No file deletion functionality (by design)

## Troubleshooting

### Server not starting
- Check Python version: `python --version` (must be 3.12+)
- Verify vault path exists and is a directory
- Check permissions on the vault directory

### Search not working
- Install ripgrep for better performance
- Ensure grep is available as fallback: `which grep`
- Check file permissions in vault

### Logging
Enable debug logging to see detailed information:
```bash
MCP_LOG_LEVEL=DEBUG obsidian-local-mcp-server /path/to/vault 2>debug.log
```

## Architecture

The server consists of three main components:

1. **MCP Server** (`obsidian_mcp_server.py`) - Handles JSON-RPC communication
2. **Vault Manager** (`vault_manager.py`) - Manages all vault operations
3. **Search Engine** (`search_engine.py`) - Abstracts search functionality

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed architecture information.

## Contributing

Contributions are welcome! Please ensure:
- Code uses only Python 3.12 standard library
- All paths are properly validated
- Error handling follows existing patterns
- Tests are included for new functionality

## License

MIT License - see LICENSE file for details