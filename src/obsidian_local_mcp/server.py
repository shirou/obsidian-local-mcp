#!/usr/bin/env python3
"""
Obsidian Local MCP Server

A Model Context Protocol server for managing Obsidian vault notes.
Uses only Python 3.12 standard library.
"""

import json
import sys
import os
import logging
import argparse
from typing import Dict, Any, Optional

# Set up logging to stderr
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('obsidian-local-mcp')


class MCPError(Exception):
    """Base exception for MCP errors"""
    def __init__(self, code: int, message: str, data: Optional[Dict[str, Any]] = None):
        self.code = code
        self.message = message
        self.data = data
        super().__init__(message)


class MCPServer:
    """Main MCP Server implementation"""
    
    # JSON-RPC error codes
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
    
    # Custom error codes
    FILE_NOT_FOUND = -32000
    ACCESS_DENIED = -32001
    INVALID_PATH = -32002
    SEARCH_ERROR = -32003
    
    def __init__(self, vault_path: str):
        """Initialize the MCP server with vault path"""
        self.vault_path = os.path.abspath(vault_path)
        if not os.path.exists(self.vault_path):
            raise ValueError(f"Vault path does not exist: {vault_path}")
        if not os.path.isdir(self.vault_path):
            raise ValueError(f"Vault path is not a directory: {vault_path}")
            
        logger.info(f"Initialized MCP server with vault: {self.vault_path}")
        
        # Will be initialized after imports
        self.vault_manager = None
        self.initialized = False
        
    def run(self) -> None:
        """Main server loop - read from stdin and write to stdout"""
        logger.info("Starting MCP server loop")
        
        try:
            while True:
                # Read line from stdin
                line = sys.stdin.readline()
                if not line:
                    break
                    
                line = line.strip()
                if not line:
                    continue
                    
                try:
                    # Parse JSON-RPC request
                    request = json.loads(line)
                    response = self.handle_request(request)
                    
                    # Send response to stdout
                    print(json.dumps(response), flush=True)
                    
                except json.JSONDecodeError as e:
                    # Parse error
                    error_response = self._create_error_response(
                        None,
                        self.PARSE_ERROR,
                        "Parse error",
                        {"error": str(e)}
                    )
                    print(json.dumps(error_response), flush=True)
                    
                except Exception as e:
                    # Internal error
                    logger.error(f"Internal error: {e}", exc_info=True)
                    error_response = self._create_error_response(
                        None,
                        self.INTERNAL_ERROR,
                        "Internal error",
                        {"error": str(e)}
                    )
                    print(json.dumps(error_response), flush=True)
                    
        except KeyboardInterrupt:
            logger.info("Server interrupted by user")
        except Exception as e:
            logger.error(f"Fatal error in server loop: {e}", exc_info=True)
            
    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle a JSON-RPC request and return response"""
        # Validate request format
        if not isinstance(request, dict):
            return self._create_error_response(
                None,
                self.INVALID_REQUEST,
                "Request must be an object"
            )
            
        # Check required fields
        if request.get("jsonrpc") != "2.0":
            return self._create_error_response(
                request.get("id"),
                self.INVALID_REQUEST,
                "Invalid JSON-RPC version"
            )
            
        request_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})
        
        if not method:
            return self._create_error_response(
                request_id,
                self.INVALID_REQUEST,
                "Missing method"
            )
            
        logger.debug(f"Handling request: {method}")
        
        try:
            # Route to appropriate handler
            if method == "initialize":
                result = self._handle_initialize(params)
            elif method == "tools/list":
                result = self._handle_tools_list(params)
            elif method == "tools/call":
                result = self._handle_tools_call(params)
            else:
                return self._create_error_response(
                    request_id,
                    self.METHOD_NOT_FOUND,
                    f"Method not found: {method}"
                )
                
            return self._create_success_response(request_id, result)
            
        except MCPError as e:
            return self._create_error_response(
                request_id,
                e.code,
                e.message,
                e.data
            )
        except Exception as e:
            logger.error(f"Error handling {method}: {e}", exc_info=True)
            return self._create_error_response(
                request_id,
                self.INTERNAL_ERROR,
                "Internal error",
                {"error": str(e)}
            )
            
    def _handle_initialize(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle initialize request"""
        # Import here to avoid circular imports
        from .search_engine import create_search_engine
        from .vault_manager import VaultManager
        
        # Create search engine
        search_engine = create_search_engine()
        logger.info(f"Using search engine: {search_engine.__class__.__name__}")
        
        # Create vault manager
        self.vault_manager = VaultManager(self.vault_path, search_engine)
        self.initialized = True
        
        # Return server info and capabilities
        return {
            "protocolVersion": "2024-11-05",
            "serverInfo": {
                "name": "obsidian-local-mcp",
                "version": "1.0.0"
            },
            "capabilities": {
                "tools": {}
            }
        }
        
    def _handle_tools_list(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/list request"""
        if not self.initialized:
            raise MCPError(
                self.INTERNAL_ERROR,
                "Server not initialized"
            )
            
        tools = [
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
            {
                "name": "write_note",
                "description": "Create or update a note",
                "inputSchema": {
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
            },
            {
                "name": "list_notes",
                "description": "List notes in the vault",
                "inputSchema": {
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
            },
            {
                "name": "search_notes",
                "description": "Search for content in notes",
                "inputSchema": {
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
            },
            {
                "name": "get_frontmatter",
                "description": "Get frontmatter from a note",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Path to the note"
                        }
                    },
                    "required": ["path"]
                }
            },
            {
                "name": "update_frontmatter",
                "description": "Update frontmatter in a note",
                "inputSchema": {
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
            },
            {
                "name": "manage_tags",
                "description": "Manage tags in notes",
                "inputSchema": {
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
            }
        ]
        
        return {"tools": tools}
        
    def _handle_tools_call(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/call request"""
        if not self.initialized:
            raise MCPError(
                self.INTERNAL_ERROR,
                "Server not initialized"
            )
            
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        if not tool_name:
            raise MCPError(
                self.INVALID_PARAMS,
                "Missing tool name"
            )
            
        logger.debug(f"Calling tool: {tool_name}")
        
        # Route to appropriate tool
        if tool_name == "read_note":
            result = self.vault_manager.read_note(arguments.get("path"))
        elif tool_name == "write_note":
            result = self.vault_manager.write_note(
                arguments.get("path"),
                arguments.get("content"),
                arguments.get("mode", "overwrite")
            )
        elif tool_name == "list_notes":
            result = self.vault_manager.list_notes(
                arguments.get("path", ""),
                arguments.get("recursive", True)
            )
        elif tool_name == "search_notes":
            result = self.vault_manager.search_notes(
                arguments.get("query"),
                arguments.get("path", ""),
                arguments.get("case_sensitive", False)
            )
        elif tool_name == "get_frontmatter":
            result = self.vault_manager.get_frontmatter(arguments.get("path"))
        elif tool_name == "update_frontmatter":
            result = self.vault_manager.update_frontmatter(
                arguments.get("path"),
                arguments.get("frontmatter"),
                arguments.get("merge", True)
            )
        elif tool_name == "manage_tags":
            result = self.vault_manager.manage_tags(
                arguments.get("path"),
                arguments.get("action"),
                arguments.get("tags", [])
            )
        else:
            raise MCPError(
                self.METHOD_NOT_FOUND,
                f"Unknown tool: {tool_name}"
            )
            
        # Format result for MCP
        return {
            "content": [
                {
                    "type": "text",
                    "text": result
                }
            ]
        }
        
    def _create_success_response(self, request_id: Any, result: Any) -> Dict[str, Any]:
        """Create a success response"""
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": result
        }
        
    def _create_error_response(
        self,
        request_id: Any,
        code: int,
        message: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create an error response"""
        error = {
            "code": code,
            "message": message
        }
        if data:
            error["data"] = data
            
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": error
        }


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Obsidian Local MCP Server"
    )
    parser.add_argument(
        "vault_path",
        help="Path to Obsidian vault"
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default=os.environ.get("MCP_LOG_LEVEL", "INFO"),
        help="Logging level"
    )
    
    args = parser.parse_args()
    
    # Update log level
    logger.setLevel(getattr(logging, args.log_level))
    
    try:
        # Create and run server
        server = MCPServer(args.vault_path)
        server.run()
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()