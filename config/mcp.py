from mcp.server.mcpserver import MCPServer

mcp = MCPServer(
    "TransConnect",
    instructions="Serveur MCP de la plateforme TransConnect.",
)

import ExpeditionApp.mcp_tools  # noqa: E402,F401
