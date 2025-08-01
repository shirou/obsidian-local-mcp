FROM python:3.12-slim

# Install ripgrep for better search performance
RUN apt-get update && \
    apt-get install -y ripgrep && \
    rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy source code
COPY src/ ./src/
COPY pyproject.toml ./

# Install the package
RUN pip install -e .

# Create a volume mount point for the Obsidian vault
VOLUME ["/vault"]

# Set default command
ENTRYPOINT ["obsidian-local-mcp-server"]
CMD ["/vault"]

# Expose no ports as this is a stdin/stdout MCP server
# Health check is not applicable for MCP servers