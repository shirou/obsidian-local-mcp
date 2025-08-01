#!/usr/bin/env python3
"""
Vault Manager for Obsidian MCP Server

Manages all operations on the Obsidian vault including reading, writing,
searching, and managing metadata.
"""

import os
import re
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

from .search_engine import SearchEngine

logger = logging.getLogger('obsidian-local-mcp.vault')


class VaultManager:
    """Manages operations on Obsidian vault"""
    
    def __init__(self, vault_path: str, search_engine: SearchEngine):
        """
        Initialize vault manager
        
        Args:
            vault_path: Absolute path to the vault
            search_engine: Search engine instance to use
        """
        self.vault_path = Path(vault_path).resolve()
        self.search_engine = search_engine
        
    def _validate_path(self, path: str) -> Path:
        """
        Validate and resolve a path relative to vault root
        
        Args:
            path: Path relative to vault root
            
        Returns:
            Resolved absolute path
            
        Raises:
            ValueError: If path is invalid or outside vault
        """
        if not path:
            return self.vault_path
            
        # Remove leading slashes
        path = path.lstrip('/')
        
        # Resolve path
        abs_path = (self.vault_path / path).resolve()
        
        # Check if path is within vault
        try:
            abs_path.relative_to(self.vault_path)
        except ValueError:
            raise ValueError(f"Path is outside vault: {path}")
            
        # Check for .obsidian folder
        if '.obsidian' in abs_path.parts:
            raise ValueError("Access to .obsidian folder is not allowed")
            
        return abs_path
        
    def _ensure_md_extension(self, path: str) -> str:
        """Ensure path has .md extension"""
        if not path.endswith('.md'):
            path += '.md'
        return path
        
    def read_note(self, path: str) -> str:
        """
        Read the content of a note
        
        Args:
            path: Path to the note relative to vault root
            
        Returns:
            Content of the note
            
        Raises:
            MCPError: If file not found or access error
        """
        from .server import MCPError, MCPServer
        
        path = self._ensure_md_extension(path)
        abs_path = self._validate_path(path)
        
        if not abs_path.exists():
            raise MCPError(
                MCPServer.FILE_NOT_FOUND,
                f"Note not found: {path}"
            )
            
        if not abs_path.is_file():
            raise MCPError(
                MCPServer.INVALID_PATH,
                f"Path is not a file: {path}"
            )
            
        try:
            with open(abs_path, 'r', encoding='utf-8') as f:
                content = f.read()
            logger.info(f"Read note: {path}")
            return content
        except PermissionError:
            raise MCPError(
                MCPServer.ACCESS_DENIED,
                f"Permission denied: {path}"
            )
        except Exception as e:
            logger.error(f"Error reading {path}: {e}")
            raise MCPError(
                MCPServer.INTERNAL_ERROR,
                f"Error reading note: {str(e)}"
            )
            
    def write_note(self, path: str, content: str, mode: str = "overwrite") -> str:
        """
        Write content to a note
        
        Args:
            path: Path to the note relative to vault root
            content: Content to write
            mode: Write mode - "overwrite", "append", or "prepend"
            
        Returns:
            Success message
            
        Raises:
            MCPError: If write fails
        """
        from .server import MCPError, MCPServer
        
        path = self._ensure_md_extension(path)
        abs_path = self._validate_path(path)
        
        # Create parent directory if needed
        abs_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            if mode == "append" and abs_path.exists():
                with open(abs_path, 'r', encoding='utf-8') as f:
                    existing = f.read()
                content = existing + '\n' + content
            elif mode == "prepend" and abs_path.exists():
                with open(abs_path, 'r', encoding='utf-8') as f:
                    existing = f.read()
                content = content + '\n' + existing
                
            with open(abs_path, 'w', encoding='utf-8') as f:
                f.write(content)
                
            logger.info(f"Wrote note ({mode}): {path}")
            return f"Note written successfully to: {path}"
            
        except PermissionError:
            raise MCPError(
                MCPServer.ACCESS_DENIED,
                f"Permission denied: {path}"
            )
        except Exception as e:
            logger.error(f"Error writing {path}: {e}")
            raise MCPError(
                MCPServer.INTERNAL_ERROR,
                f"Error writing note: {str(e)}"
            )
            
    def list_notes(self, path: str = "", recursive: bool = True) -> str:
        """
        List notes in a directory
        
        Args:
            path: Directory path relative to vault root
            recursive: Whether to list recursively
            
        Returns:
            Formatted list of notes
            
        Raises:
            MCPError: If path is invalid
        """
        from .server import MCPError, MCPServer
        
        abs_path = self._validate_path(path)
        
        if not abs_path.exists():
            raise MCPError(
                MCPServer.FILE_NOT_FOUND,
                f"Path not found: {path}"
            )
            
        if not abs_path.is_dir():
            raise MCPError(
                MCPServer.INVALID_PATH,
                f"Path is not a directory: {path}"
            )
            
        notes = []
        
        try:
            if recursive:
                # Walk directory tree
                for root, dirs, files in os.walk(abs_path):
                    # Skip .obsidian directories
                    dirs[:] = [d for d in dirs if d != '.obsidian']
                    
                    root_path = Path(root)
                    for file in files:
                        if file.endswith('.md'):
                            file_path = root_path / file
                            rel_path = file_path.relative_to(self.vault_path)
                            notes.append(str(rel_path))
            else:
                # List only immediate directory
                for item in abs_path.iterdir():
                    if item.is_file() and item.suffix == '.md':
                        rel_path = item.relative_to(self.vault_path)
                        notes.append(str(rel_path))
                        
            notes.sort()
            
            if notes:
                result = f"Found {len(notes)} notes:\n"
                for note in notes:
                    result += f"- {note}\n"
                return result.rstrip()
            else:
                return "No notes found"
                
        except Exception as e:
            logger.error(f"Error listing notes: {e}")
            raise MCPError(
                MCPServer.INTERNAL_ERROR,
                f"Error listing notes: {str(e)}"
            )
            
    def search_notes(self, query: str, path: str = "", case_sensitive: bool = False) -> str:
        """
        Search for content in notes
        
        Args:
            query: Search query
            path: Directory to search in
            case_sensitive: Whether search is case sensitive
            
        Returns:
            Formatted search results
            
        Raises:
            MCPError: If search fails
        """
        from .server import MCPError, MCPServer
        
        if not query:
            raise MCPError(
                MCPServer.INVALID_PARAMS,
                "Search query cannot be empty"
            )
            
        abs_path = self._validate_path(path)
        
        if not abs_path.exists():
            raise MCPError(
                MCPServer.FILE_NOT_FOUND,
                f"Path not found: {path}"
            )
            
        try:
            results = self.search_engine.search(
                query,
                str(abs_path),
                case_sensitive
            )
            
            if results:
                output = f"Found {len(results)} matches:\n\n"
                for result in results:
                    output += f"{result.file_path}:{result.line_number}: {result.line_content}\n"
                return output.rstrip()
            else:
                return f"No matches found for: {query}"
                
        except Exception as e:
            logger.error(f"Search error: {e}")
            raise MCPError(
                MCPServer.SEARCH_ERROR,
                f"Search failed: {str(e)}"
            )
            
    def get_frontmatter(self, path: str) -> str:
        """
        Get frontmatter from a note
        
        Args:
            path: Path to the note
            
        Returns:
            JSON formatted frontmatter
            
        Raises:
            MCPError: If note not found or parsing fails
        """
        content = self.read_note(path)
        frontmatter = self._parse_frontmatter(content)
        
        if frontmatter:
            return json.dumps(frontmatter, indent=2)
        else:
            return "{}"
            
    def update_frontmatter(self, path: str, frontmatter: Dict[str, Any], merge: bool = True) -> str:
        """
        Update frontmatter in a note
        
        Args:
            path: Path to the note
            frontmatter: Frontmatter data to update
            merge: Whether to merge with existing frontmatter
            
        Returns:
            Success message
            
        Raises:
            MCPError: If update fails
        """
        from .server import MCPError, MCPServer
        
        if not isinstance(frontmatter, dict):
            raise MCPError(
                MCPServer.INVALID_PARAMS,
                "Frontmatter must be an object"
            )
            
        content = self.read_note(path)
        existing_fm, content_body = self._split_frontmatter(content)
        
        if merge and existing_fm:
            # Merge with existing
            existing_fm.update(frontmatter)
            frontmatter = existing_fm
            
        # Format new content
        new_content = self._format_frontmatter(frontmatter) + content_body
        
        # Write back
        self.write_note(path, new_content, mode="overwrite")
        return "Frontmatter updated successfully"
        
    def manage_tags(self, path: Optional[str], action: str, tags: List[str] = None) -> str:
        """
        Manage tags in notes
        
        Args:
            path: Path to the note (optional for list action)
            action: Action to perform - "add", "remove", or "list"
            tags: Tags to add or remove
            
        Returns:
            Result message or tag list
            
        Raises:
            MCPError: If operation fails
        """
        from .server import MCPError, MCPServer
        
        if action not in ["add", "remove", "list"]:
            raise MCPError(
                MCPServer.INVALID_PARAMS,
                f"Invalid action: {action}"
            )
            
        if action == "list":
            if path:
                # List tags in specific note
                content = self.read_note(path)
                tags = self._extract_tags(content)
                return f"Tags in {path}: {json.dumps(sorted(tags))}"
            else:
                # List all tags in vault
                all_tags = set()
                for note_path in self._get_all_notes():
                    try:
                        content = self.read_note(note_path)
                        all_tags.update(self._extract_tags(content))
                    except:
                        continue
                return f"All tags in vault: {json.dumps(sorted(all_tags))}"
                
        else:
            # Add or remove tags
            if not path:
                raise MCPError(
                    MCPServer.INVALID_PARAMS,
                    "Path required for add/remove actions"
                )
                
            if not tags:
                raise MCPError(
                    MCPServer.INVALID_PARAMS,
                    "Tags required for add/remove actions"
                )
                
            content = self.read_note(path)
            
            if action == "add":
                # Add tags to content
                for tag in tags:
                    if not tag.startswith('#'):
                        tag = '#' + tag
                    if tag not in content:
                        # Add to end of file
                        if not content.endswith('\n'):
                            content += '\n'
                        content += f"{tag} "
                        
            else:  # remove
                # Remove tags from content
                for tag in tags:
                    if not tag.startswith('#'):
                        tag = '#' + tag
                    # Remove tag with word boundaries
                    content = re.sub(r'\b' + re.escape(tag) + r'\b\s*', '', content)
                    
            self.write_note(path, content.rstrip(), mode="overwrite")
            
            # Get updated tags
            updated_tags = self._extract_tags(content)
            return f"Tags updated: {json.dumps(sorted(updated_tags))}"
            
    def _parse_frontmatter(self, content: str) -> Optional[Dict[str, Any]]:
        """Parse YAML frontmatter from content"""
        if not content.startswith('---\n'):
            return None
            
        try:
            end_index = content.find('\n---\n', 4)
            if end_index == -1:
                return None
                
            yaml_content = content[4:end_index]
            
            # Simple YAML parser (handles basic key: value pairs)
            frontmatter = {}
            for line in yaml_content.split('\n'):
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                    
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # Try to parse value
                    if value.lower() in ['true', 'false']:
                        value = value.lower() == 'true'
                    elif value.startswith('[') and value.endswith(']'):
                        # Simple list parsing
                        value = [v.strip().strip('"\'') for v in value[1:-1].split(',') if v.strip()]
                    elif value.isdigit():
                        value = int(value)
                    elif value.replace('.', '').isdigit():
                        value = float(value)
                    elif value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]
                        
                    frontmatter[key] = value
                    
            return frontmatter
            
        except Exception as e:
            logger.warning(f"Error parsing frontmatter: {e}")
            return None
            
    def _split_frontmatter(self, content: str) -> Tuple[Optional[Dict[str, Any]], str]:
        """Split content into frontmatter and body"""
        if not content.startswith('---\n'):
            return None, content
            
        end_index = content.find('\n---\n', 4)
        if end_index == -1:
            return None, content
            
        frontmatter = self._parse_frontmatter(content)
        body = content[end_index + 5:]  # Skip past \n---\n
        
        return frontmatter, body
        
    def _format_frontmatter(self, frontmatter: Dict[str, Any]) -> str:
        """Format frontmatter dict as YAML"""
        if not frontmatter:
            return ""
            
        lines = ["---"]
        for key, value in frontmatter.items():
            if isinstance(value, bool):
                lines.append(f"{key}: {str(value).lower()}")
            elif isinstance(value, list):
                formatted_list = ', '.join(f'"{v}"' if isinstance(v, str) else str(v) for v in value)
                lines.append(f"{key}: [{formatted_list}]")
            elif isinstance(value, str):
                # Quote if contains special characters
                if any(c in value for c in ':[]{}|>'):
                    lines.append(f'{key}: "{value}"')
                else:
                    lines.append(f"{key}: {value}")
            else:
                lines.append(f"{key}: {value}")
                
        lines.append("---")
        lines.append("")  # Empty line after frontmatter
        
        return '\n'.join(lines)
        
    def _extract_tags(self, content: str) -> List[str]:
        """Extract all tags from content"""
        # Find all #tag patterns
        tags = re.findall(r'#[\w-]+', content)
        return list(set(tags))
        
    def _get_all_notes(self) -> List[str]:
        """Get all note paths in vault"""
        notes = []
        for root, dirs, files in os.walk(self.vault_path):
            # Skip .obsidian directories
            dirs[:] = [d for d in dirs if d != '.obsidian']
            
            root_path = Path(root)
            for file in files:
                if file.endswith('.md'):
                    file_path = root_path / file
                    rel_path = file_path.relative_to(self.vault_path)
                    notes.append(str(rel_path))
                    
        return notes