#!/usr/bin/env python3
"""
Search engine abstraction for Obsidian MCP Server

Provides an interface for search engines and implementations for ripgrep and grep.
"""

import subprocess
import os
import logging
from abc import ABC, abstractmethod
from typing import List
from dataclasses import dataclass

logger = logging.getLogger('obsidian-local-mcp.search')


@dataclass
class SearchResult:
    """Search result data class"""
    file_path: str
    line_number: int
    line_content: str
    match_context: str = ""


class SearchEngine(ABC):
    """Abstract base class for search engines"""
    
    @abstractmethod
    def search(self, query: str, path: str, case_sensitive: bool = False) -> List[SearchResult]:
        """
        Search for query in files under path
        
        Args:
            query: Search query string
            path: Directory path to search in
            case_sensitive: Whether search should be case sensitive
            
        Returns:
            List of search results
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if this search engine is available on the system"""
        pass


class RipgrepEngine(SearchEngine):
    """Search engine implementation using ripgrep"""
    
    def is_available(self) -> bool:
        """Check if ripgrep is available"""
        try:
            subprocess.run(
                ["rg", "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def search(self, query: str, path: str, case_sensitive: bool = False) -> List[SearchResult]:
        """Search using ripgrep"""
        args = [
            "rg",
            "--line-number",
            "--no-heading",
            "--color=never",
            "--type", "md",  # Only search markdown files
        ]
        
        if not case_sensitive:
            args.append("--ignore-case")
        
        args.extend([query, path])
        
        try:
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                check=False  # Don't raise on non-zero exit (no matches)
            )
            
            if result.returncode == 0:
                # Parse results
                results = []
                for line in result.stdout.strip().split('\n'):
                    if not line:
                        continue
                    
                    # Format: filename:line_number:content
                    parts = line.split(':', 2)
                    if len(parts) >= 3:
                        file_path = parts[0]
                        try:
                            line_number = int(parts[1])
                            line_content = parts[2]
                            
                            # Make path relative to search path
                            if file_path.startswith(path + os.sep):
                                file_path = os.path.relpath(file_path, path)
                            
                            results.append(SearchResult(
                                file_path=file_path,
                                line_number=line_number,
                                line_content=line_content.strip(),
                                match_context=""
                            ))
                        except ValueError:
                            # Skip malformed lines
                            logger.warning(f"Malformed ripgrep output: {line}")
                            continue
                
                return results
            
            elif result.returncode == 1:
                # No matches found
                return []
            else:
                # Error occurred
                logger.error(f"Ripgrep error: {result.stderr}")
                raise RuntimeError(f"Ripgrep search failed: {result.stderr}")
                
        except FileNotFoundError:
            raise RuntimeError("Ripgrep not found")
        except Exception as e:
            logger.error(f"Search error: {e}")
            raise


class GrepEngine(SearchEngine):
    """Search engine implementation using standard grep"""
    
    def is_available(self) -> bool:
        """Check if grep is available"""
        try:
            subprocess.run(
                ["grep", "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def search(self, query: str, path: str, case_sensitive: bool = False) -> List[SearchResult]:
        """Search using grep"""
        # Use find to get all .md files, then grep them
        try:
            # First, find all .md files
            find_result = subprocess.run(
                ["find", path, "-name", "*.md", "-type", "f"],
                capture_output=True,
                text=True,
                check=True
            )
            
            if not find_result.stdout.strip():
                return []
            
            md_files = find_result.stdout.strip().split('\n')
            
            # Build grep command
            args = ["grep", "-n", "-H"]  # line numbers and filenames
            
            if not case_sensitive:
                args.append("-i")
            
            args.append(query)
            args.extend(md_files)
            
            # Run grep
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                check=False  # Don't raise on non-zero exit (no matches)
            )
            
            if result.returncode == 0:
                # Parse results
                results = []
                for line in result.stdout.strip().split('\n'):
                    if not line:
                        continue
                    
                    # Format: filename:line_number:content
                    parts = line.split(':', 2)
                    if len(parts) >= 3:
                        file_path = parts[0]
                        try:
                            line_number = int(parts[1])
                            line_content = parts[2]
                            
                            # Make path relative to search path
                            if file_path.startswith(path + os.sep):
                                file_path = os.path.relpath(file_path, path)
                            
                            results.append(SearchResult(
                                file_path=file_path,
                                line_number=line_number,
                                line_content=line_content.strip(),
                                match_context=""
                            ))
                        except ValueError:
                            # Skip malformed lines
                            logger.warning(f"Malformed grep output: {line}")
                            continue
                
                return results
            
            elif result.returncode == 1:
                # No matches found
                return []
            else:
                # Error occurred
                logger.error(f"Grep error: {result.stderr}")
                raise RuntimeError(f"Grep search failed: {result.stderr}")
                
        except FileNotFoundError as e:
            raise RuntimeError(f"Required command not found: {e}")
        except Exception as e:
            logger.error(f"Search error: {e}")
            raise


def create_search_engine() -> SearchEngine:
    """
    Factory function to create appropriate search engine.
    Tries ripgrep first, falls back to grep.
    """
    # Try ripgrep first
    rg_engine = RipgrepEngine()
    if rg_engine.is_available():
        logger.info("Using ripgrep for search")
        return rg_engine
    
    # Fall back to grep
    grep_engine = GrepEngine()
    if grep_engine.is_available():
        logger.info("Using grep for search (ripgrep not available)")
        return grep_engine
    
    # Neither available
    raise RuntimeError("No suitable search engine found (tried ripgrep and grep)")


# For testing
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python search_engine.py <query> <path>", file=sys.stderr)
        sys.exit(1)
    
    query = sys.argv[1]
    search_path = sys.argv[2]
    
    # Set up basic logging
    logging.basicConfig(
        stream=sys.stderr,
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        engine = create_search_engine()
        results = engine.search(query, search_path)
        
        print(f"Found {len(results)} matches:")
        for result in results:
            print(f"{result.file_path}:{result.line_number}: {result.line_content}")
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)