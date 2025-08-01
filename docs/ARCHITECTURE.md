# Obsidian Local MCP Server Architecture Design

## 1. System Overview

```
┌─────────────────┐         JSON-RPC 2.0          ┌─────────────────┐
│   MCP Client    │ ◄──────────────────────────► │  MCP Server     │
│  (Claude etc.)  │         stdio                 │                 │
└─────────────────┘                               └────────┬────────┘
                                                           │
                                                           ▼
                                                  ┌─────────────────┐
                                                  │  VaultManager   │
                                                  │                 │
                                                  └────────┬────────┘
                                                           │
                                                           ▼
                                                  ┌─────────────────┐
                                                  │ SearchEngine    │
                                                  │  (Interface)    │
                                                  └────────┬────────┘
                                                           │
                                          ┌────────────────┴────────────────┐
                                          ▼                                ▼
                                 ┌─────────────────┐              ┌─────────────────┐
                                 │ RipgrepEngine   │              │  GrepEngine     │
                                 │                 │              │                 │
                                 └─────────────────┘              └─────────────────┘
```

## 2. Component Design

### 2.1 MCPServer (server.py)

**Responsibilities:**
- JSON-RPC 2.0 protocol processing
- stdio communication management
- MCP method dispatching
- Error handling

**Main Methods:**
```python
class MCPServer:
    def __init__(self, vault_path: str)
    def run(self) -> None
    def handle_request(self, request: dict) -> dict
    def initialize(self, params: dict) -> dict
    def list_tools(self, params: dict) -> dict
    def call_tool(self, params: dict) -> dict
```

### 2.2 VaultManager (vault_manager.py)

**Responsibilities:**
- File operations within the vault
- Path validation and security
- Frontmatter processing
- Tag management

**Main Methods:**
```python
class VaultManager:
    def __init__(self, vault_path: str, search_engine: SearchEngine)
    def read_note(self, path: str) -> str
    def write_note(self, path: str, content: str) -> None
    def list_notes(self, path: str = "") -> List[str]
    def search_notes(self, query: str) -> List[SearchResult]
    def get_frontmatter(self, path: str) -> dict
    def update_frontmatter(self, path: str, frontmatter: dict) -> None
    def manage_tags(self, path: str, action: str, tags: List[str]) -> List[str]
```

### 2.3 SearchEngine (search_engine.py)

**Interface Design:**
```python
from abc import ABC, abstractmethod

class SearchEngine(ABC):
    @abstractmethod
    def search(self, query: str, path: str) -> List[SearchResult]
    
    @abstractmethod
    def is_available(self) -> bool

class SearchResult:
    file_path: str
    line_number: int
    line_content: str
    match_context: str
```

**Implementation Classes:**
- `RipgrepEngine`: High-speed search using ripgrep
- `GrepEngine`: Fallback implementation using standard grep

## 3. Data Flow

### 3.1 Request Processing Flow

1. **stdin** → Receive JSON message
2. **MCPServer** → Parse JSON-RPC request
3. **MCPServer** → Method dispatch
4. **VaultManager** → Execute actual operations
5. **SearchEngine** → Execute search if needed
6. **MCPServer** → Generate response
7. **stdout** → Send JSON response

### 3.2 Error Processing Flow

1. Error occurs
2. Generate appropriate error code and message
3. Create JSON-RPC error response
4. Output log to stderr
5. Send error response to stdout

## 4. Security Design

### 4.1 Path Validation
```python
def validate_path(self, path: str) -> bool:
    # Convert to absolute path
    abs_path = os.path.abspath(os.path.join(self.vault_path, path))
    # Prevent access outside vault
    return abs_path.startswith(os.path.abspath(self.vault_path))
```

### 4.2 File Access Restrictions
- Prohibit access to `.obsidian` folder
- Do not follow symbolic links
- Only operate on `.md` files

## 5. Error Handling Strategy

### 5.1 Error Classification

1. **Protocol Errors**: JSON-RPC specification violations
2. **Application Errors**: File access errors, etc.
3. **System Errors**: Unexpected exceptions

### 5.2 Error Response Format
```json
{
    "jsonrpc": "2.0",
    "id": "request-id",
    "error": {
        "code": -32000,
        "message": "File not found",
        "data": {
            "path": "notes/example.md"
        }
    }
}
```

## 6. Logging Design

### 6.1 Log Levels
- **DEBUG**: Detailed debug information
- **INFO**: Normal operation logs
- **WARNING**: Warnings (fallback operations, etc.)
- **ERROR**: Error information

### 6.2 Log Output
```python
import sys
import logging

# Configure stderr output
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

## 7. Extension Points

### 7.1 Adding New Tools
1. Add new method to VaultManager
2. Register in MCPServer tool list
3. Add to tool call dispatch

### 7.2 Adding New Search Engines
1. Implement SearchEngine interface
2. Register in factory method
3. Integrate into auto-detection logic

## 8. Performance Optimization

### 8.1 File List Caching
- Speed up `list_notes` for large vaults
- Manage cache invalidation timing

### 8.2 Search Optimization
- Utilize ripgrep's parallel processing capabilities
- Appropriately limit search scope

## 9. Testing Strategy

### 9.1 Unit Testing
- Independent testing of each component
- Isolate dependencies using mocks

### 9.2 Integration Testing
- Validate JSON-RPC communication
- End-to-end scenario testing