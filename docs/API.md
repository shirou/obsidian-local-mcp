# Obsidian Local MCP Server API Specification

## 1. Protocol Overview

### 1.1 JSON-RPC 2.0
All communication complies with the JSON-RPC 2.0 specification.

**Request Format:**
```json
{
    "jsonrpc": "2.0",
    "id": "unique-request-id",
    "method": "method_name",
    "params": {
        "param1": "value1",
        "param2": "value2"
    }
}
```

**Response Format (Success):**
```json
{
    "jsonrpc": "2.0",
    "id": "unique-request-id",
    "result": {
        "data": "response_data"
    }
}
```

**Response Format (Error):**
```json
{
    "jsonrpc": "2.0",
    "id": "unique-request-id",
    "error": {
        "code": -32000,
        "message": "Error message",
        "data": {
            "additional": "error details"
        }
    }
}
```

## 2. MCP Methods

### 2.1 initialize

Performs server initialization and client information exchange.

**Request:**
```json
{
    "jsonrpc": "2.0",
    "id": "1",
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "clientInfo": {
            "name": "claude",
            "version": "1.0.0"
        },
        "capabilities": {}
    }
}
```

**Response:**
```json
{
    "jsonrpc": "2.0",
    "id": "1",
    "result": {
        "protocolVersion": "2024-11-05",
        "serverInfo": {
            "name": "obsidian-local-mcp",
            "version": "1.0.0"
        },
        "capabilities": {
            "tools": true
        }
    }
}
```

### 2.2 tools/list

Returns a list of available tools.

**Request:**
```json
{
    "jsonrpc": "2.0",
    "id": "2",
    "method": "tools/list",
    "params": {}
}
```

**Response:**
```json
{
    "jsonrpc": "2.0",
    "id": "2",
    "result": {
        "tools": [
            {
                "name": "read_note",
                "description": "Read the content of a note",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Path to the note relative to vault root"
                        }
                    },
                    "required": ["path"]
                }
            },
            ...
        ]
    }
}
```

### 2.3 tools/call

Executes a tool.

**Request:**
```json
{
    "jsonrpc": "2.0",
    "id": "3",
    "method": "tools/call",
    "params": {
        "name": "read_note",
        "arguments": {
            "path": "notes/example.md"
        }
    }
}
```

**Response:**
```json
{
    "jsonrpc": "2.0",
    "id": "3",
    "result": {
        "content": [
            {
                "type": "text",
                "text": "# Example Note\n\nThis is the content of the note."
            }
        ]
    }
}
```

## 3. Tool Specifications

### 3.1 read_note

Reads the content of a note.

**Input Schema:**
```json
{
    "type": "object",
    "properties": {
        "path": {
            "type": "string",
            "description": "Path to the note relative to vault root"
        }
    },
    "required": ["path"]
}
```

**Output:**
```json
{
    "content": [
        {
            "type": "text",
            "text": "ノートの内容"
        }
    ]
}
```

### 3.2 write_note

Creates or updates a note.

**Input Schema:**
```json
{
    "type": "object",
    "properties": {
        "path": {
            "type": "string",
            "description": "Path to the note relative to vault root"
        },
        "content": {
            "type": "string",
            "description": "Content to write"
        },
        "mode": {
            "type": "string",
            "enum": ["overwrite", "append", "prepend"],
            "description": "Write mode (default: overwrite)"
        }
    },
    "required": ["path", "content"]
}
```

**Output:**
```json
{
    "content": [
        {
            "type": "text",
            "text": "Note written successfully to: notes/example.md"
        }
    ]
}
```

### 3.3 list_notes

Gets a list of notes in the vault.

**Input Schema:**
```json
{
    "type": "object",
    "properties": {
        "path": {
            "type": "string",
            "description": "Directory path to list (default: root)"
        },
        "recursive": {
            "type": "boolean",
            "description": "List recursively (default: true)"
        }
    }
}
```

**Output:**
```json
{
    "content": [
        {
            "type": "text",
            "text": "Found 10 notes:\n- notes/example.md\n- notes/todo.md\n..."
        }
    ]
}
```

### 3.4 search_notes

Searches note content.

**Input Schema:**
```json
{
    "type": "object",
    "properties": {
        "query": {
            "type": "string",
            "description": "Search query"
        },
        "path": {
            "type": "string",
            "description": "Directory to search in (default: root)"
        },
        "case_sensitive": {
            "type": "boolean",
            "description": "Case sensitive search (default: false)"
        }
    },
    "required": ["query"]
}
```

**Output:**
```json
{
    "content": [
        {
            "type": "text",
            "text": "Found 3 matches:\n\nnotes/example.md:10: This line contains the search term\nnotes/todo.md:5: Another match here\n..."
        }
    ]
}
```

### 3.5 get_frontmatter

Gets frontmatter from a note.

**Input Schema:**
```json
{
    "type": "object",
    "properties": {
        "path": {
            "type": "string",
            "description": "Path to the note"
        }
    },
    "required": ["path"]
}
```

**Output:**
```json
{
    "content": [
        {
            "type": "text",
            "text": "{\n  \"title\": \"Example Note\",\n  \"tags\": [\"example\", \"demo\"],\n  \"date\": \"2024-01-01\"\n}"
        }
    ]
}
```

### 3.6 update_frontmatter

Updates frontmatter in a note.

**Input Schema:**
```json
{
    "type": "object",
    "properties": {
        "path": {
            "type": "string",
            "description": "Path to the note"
        },
        "frontmatter": {
            "type": "object",
            "description": "Frontmatter data to update"
        },
        "merge": {
            "type": "boolean",
            "description": "Merge with existing frontmatter (default: true)"
        }
    },
    "required": ["path", "frontmatter"]
}
```

**Output:**
```json
{
    "content": [
        {
            "type": "text",
            "text": "Frontmatter updated successfully"
        }
    ]
}
```

### 3.7 manage_tags

Manages tags in notes.

**Input Schema:**
```json
{
    "type": "object",
    "properties": {
        "path": {
            "type": "string",
            "description": "Path to the note (optional for list action)"
        },
        "action": {
            "type": "string",
            "enum": ["add", "remove", "list"],
            "description": "Action to perform"
        },
        "tags": {
            "type": "array",
            "items": {
                "type": "string"
            },
            "description": "Tags to add or remove (not needed for list)"
        }
    },
    "required": ["action"]
}
```

**Output:**
```json
{
    "content": [
        {
            "type": "text",
            "text": "Tags updated: [\"tag1\", \"tag2\", \"tag3\"]"
        }
    ]
}
```

## 4. Error Codes

| Code | Meaning | Description |
|--------|------|------|
| -32700 | Parse error | Invalid JSON |
| -32600 | Invalid request | Invalid request format |
| -32601 | Method not found | Non-existent method |
| -32602 | Invalid params | Invalid parameters |
| -32603 | Internal error | Internal error |
| -32000 | File not found | File not found |
| -32001 | Access denied | File access error |
| -32002 | Invalid path | Invalid path (outside vault, etc.) |
| -32003 | Search error | Search error |

## 5. Usage Examples

### 5.1 Reading and Updating Notes

```bash
# Read a note
echo '{"jsonrpc":"2.0","id":"1","method":"tools/call","params":{"name":"read_note","arguments":{"path":"notes/example.md"}}}' | obsidian-local-mcp-server /path/to/vault

# Update a note
echo '{"jsonrpc":"2.0","id":"2","method":"tools/call","params":{"name":"write_note","arguments":{"path":"notes/example.md","content":"# Updated Content\n\nNew content here","mode":"overwrite"}}}' | obsidian-local-mcp-server /path/to/vault
```

### 5.2 Executing Search

```bash
echo '{"jsonrpc":"2.0","id":"3","method":"tools/call","params":{"name":"search_notes","arguments":{"query":"TODO","case_sensitive":false}}}' | obsidian-local-mcp-server /path/to/vault
```