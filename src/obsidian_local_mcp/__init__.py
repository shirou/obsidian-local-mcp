"""
Obsidian Local MCP Server

A lightweight Model Context Protocol server for managing Obsidian vault notes.
Uses only Python 3.12 standard library.
"""

__version__ = "1.0.0"
__author__ = "Shirou Wakayama"
__email__ = "shirou.faw@gmail.com"

from .server import MCPServer, MCPError, main
from .vault_manager import VaultManager
from .search_engine import SearchEngine, SearchResult, create_search_engine

__all__ = [
    "MCPServer",
    "MCPError", 
    "VaultManager",
    "SearchEngine",
    "SearchResult",
    "create_search_engine",
    "main",
]