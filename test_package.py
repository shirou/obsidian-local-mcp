#!/usr/bin/env python3
"""
Test script for packaged Obsidian MCP Server

This script tests the packaged version of the MCP server.
"""

import json
import subprocess
import sys
import tempfile
import os
from pathlib import Path


def send_request(server_process, request):
    """Send a JSON-RPC request to the server"""
    request_str = json.dumps(request) + '\n'
    server_process.stdin.write(request_str.encode())
    server_process.stdin.flush()
    
    # Read response
    response_line = server_process.stdout.readline()
    if response_line:
        return json.loads(response_line.decode().strip())
    return None


def test_packaged_server():
    """Test the packaged MCP server with a temporary vault"""
    
    # Create temporary vault
    with tempfile.TemporaryDirectory() as temp_dir:
        vault_path = Path(temp_dir) / "test_vault"
        vault_path.mkdir()
        
        # Create a test note
        test_note = vault_path / "test.md"
        test_note.write_text("# Test Note\n\nThis is a test note.\n\n#testtag")
        
        print(f"Created test vault at: {vault_path}")
        
        # Try to use the installed command first
        try:
            server_cmd = ["obsidian-local-mcp-server", str(vault_path)]
            print("Testing installed command: obsidian-local-mcp-server")
        except FileNotFoundError:
            # Fall back to module execution
            server_cmd = [
                sys.executable, "-m", "obsidian_local_mcp.server", str(vault_path)
            ]
            print("Testing module execution: python -m obsidian_local_mcp.server")
        
        try:
            server = subprocess.Popen(
                server_cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            print("Server started, running tests...")
            
            # Test 1: Initialize
            init_request = {
                "jsonrpc": "2.0",
                "id": "1",
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "clientInfo": {"name": "test-client", "version": "1.0.0"},
                    "capabilities": {}
                }
            }
            
            response = send_request(server, init_request)
            print(f"✅ Initialize response: {response.get('result', {}).get('serverInfo', {}).get('name', 'Unknown')}")
            
            # Test 2: List tools
            list_tools_request = {
                "jsonrpc": "2.0",
                "id": "2",
                "method": "tools/list",
                "params": {}
            }
            
            response = send_request(server, list_tools_request)
            tools_count = len(response.get('result', {}).get('tools', []))
            print(f"✅ Available tools: {tools_count}")
            
            # Test 3: List notes
            list_notes_request = {
                "jsonrpc": "2.0",
                "id": "3",
                "method": "tools/call",
                "params": {
                    "name": "list_notes",
                    "arguments": {}
                }
            }
            
            response = send_request(server, list_notes_request)
            if response.get('result'):
                print(f"✅ List notes: Found notes in vault")
            else:
                print(f"❌ List notes failed: {response}")
                return False
            
            # Test 4: Read note
            read_note_request = {
                "jsonrpc": "2.0",
                "id": "4",
                "method": "tools/call",
                "params": {
                    "name": "read_note",
                    "arguments": {"path": "test.md"}
                }
            }
            
            response = send_request(server, read_note_request)
            if response.get('result'):
                print(f"✅ Read note: Successfully read test note")
            else:
                print(f"❌ Read note failed: {response}")
                return False
            
            # Test 5: Search notes
            search_request = {
                "jsonrpc": "2.0",
                "id": "5",
                "method": "tools/call",
                "params": {
                    "name": "search_notes",
                    "arguments": {"query": "test"}
                }
            }
            
            response = send_request(server, search_request)
            if response.get('result'):
                print(f"✅ Search notes: Found matches")
            else:
                print(f"❌ Search failed: {response}")
                return False
            
            print("All tests completed successfully!")
            
        except Exception as e:
            print(f"Test failed: {e}")
            return False
        finally:
            try:
                server.terminate()
                server.wait(timeout=5)
            except:
                server.kill()
                
    return True


if __name__ == "__main__":
    if test_packaged_server():
        print("🎉 All packaging tests passed!")
        sys.exit(0)
    else:
        print("💥 Packaging tests failed!")
        sys.exit(1)