# Obsidian Local MCP Server Specification

## 1. Overview

Obsidian Local MCP Server is a local server that provides operations on Obsidian Vaults using the Model Context Protocol (MCP). It aims for a lightweight implementation using only Python 3.12 standard library without external dependencies.

## 2. Technical Requirements

### 2.1 Runtime Environment
- Python 3.12 or higher
- Standard library only (no external packages)
- Linux/macOS/Windows support

### 2.2 Protocol
- Model Context Protocol (MCP)
- JSON-RPC 2.0
- Communication method: stdio (standard input/output)

## 3. Functional Specifications

### 3.1 Target Files
- Only Markdown files (`.md`) are subject to operations
- UTF-8 encoding is assumed
- `.obsidian` folder is excluded from operations

### 3.2 Implemented Tools

#### 3.2.1 Note Operations
- **read_note**: Read the content of a note
- **write_note**: Create or update a note
- **list_notes**: Get a list of notes in the vault
- **search_notes**: Search note content

#### 3.2.2 Metadata Operations
- **get_frontmatter**: Get frontmatter from a note
- **update_frontmatter**: Update frontmatter in a note
- **manage_tags**: Add, remove, and list tags

### 3.3 Search Functionality
- Preferentially use ripgrep (`rg`)
- Fall back to `grep` if `rg` is not available
- Search engines are switchable through an abstraction layer

### 3.4 Path Management
- Vault root path is specified as a startup argument
- All operations are performed with relative paths from the vault root
- Subfolders are also recursively searched

## 4. Constraints

### 4.1 Features Not Implemented
- Note deletion functionality (`delete_note` is not implemented)
- Binary file operations
- Direct integration with Obsidian plugins
- File monitoring functionality

### 4.2 Security
- Access outside the vault path is prohibited
- Symbolic links are not followed
- File permissions follow existing filesystem permissions

## 5. Startup Method

```bash
obsidian-local-mcp-server /path/to/obsidian/vault
```

### 5.1 Startup Arguments
- 1st argument: Obsidian vault path (required)

### 5.2 Environment Variables
- `MCP_LOG_LEVEL`: Log level setting (DEBUG, INFO, WARNING, ERROR)
- Default: INFO

## 6. Error Handling

### 6.1 Error Codes
- `-32700`: Parse error
- `-32600`: Invalid request
- `-32601`: Method not found
- `-32602`: Invalid parameters
- `-32603`: Internal error
- `-32000`: File not found
- `-32001`: File access error
- `-32002`: Invalid path

### 6.2 Log Output
- All logs are output to standard error (stderr)
- Standard output (stdout) is dedicated to JSON-RPC communication

## 7. Performance Considerations

### 7.1 File Caching
- File lists are re-retrieved as needed
- Implementation considering performance for large vaults

### 7.2 Search Optimization
- High-speed search achieved by using ripgrep
- Search results return only necessary information

## 8. Extensibility

### 8.1 Search Engine
- Abstraction through SearchEngine interface
- Easy addition of new search engines

### 8.2 Tool Addition
- New tools can be added as independent methods
- Design that does not affect existing tools