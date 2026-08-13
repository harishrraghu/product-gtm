"""MCP tool registry. MCP servers are consumed natively by the engine
(claude -p) — this registry only DISCOVERS what's connected so the CLI can
show it and stages can be told which tools exist. Execution stays inside
Claude Code; we deliberately do not reimplement an MCP client."""

import subprocess
import sys


class ToolRegistry:
    def discover(self) -> list[dict]:
        try:
            result = subprocess.run(["claude", "mcp", "list"], capture_output=True, text=True,
                                    encoding="utf-8", timeout=30, shell=(sys.platform == "win32"))
        except (OSError, subprocess.TimeoutExpired):
            return []
        servers = []
        for line in (result.stdout or "").splitlines():
            line = line.strip()
            if ":" in line and not line.startswith(("Checking", "No MCP")):
                name, _, rest = line.partition(":")
                servers.append({"name": name.strip(), "detail": rest.strip(),
                                "connected": "✓" in rest or "Connected" in rest})
        return servers
