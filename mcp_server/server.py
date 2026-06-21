from __future__ import annotations

try:
    from fastmcp import FastMCP
except ImportError:  # Compatibility with older MCP package layout.
    from mcp.server.fastmcp import FastMCP

from mcp_server.tools.comparison import compare_drivers
from mcp_server.tools.race_results import get_race_results
from mcp_server.tools.strategy import analyze_strategy, simulate_strategy
from mcp_server.tools.telemetry import get_driver_stints

mcp = FastMCP("f1-race-strategy-analyst")

mcp.tool()(get_race_results)
mcp.tool()(get_driver_stints)
mcp.tool()(compare_drivers)
mcp.tool()(analyze_strategy)
mcp.tool()(simulate_strategy)


if __name__ == "__main__":
    mcp.run()
