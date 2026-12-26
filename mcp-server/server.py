from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
import platform
import socket

mcp = FastMCP("KaliPentestLab")


@mcp.tool()
def kali_info() -> str:
    """Get basic Kali Linux information."""
    return (
        f"OS: {platform.system()}\n"
        f"Release: {platform.release()}\n"
        f"Architecture: {platform.machine()}\n"
        f"Hostname: {socket.gethostname()}"
    )


@mcp.tool()
def lab_target(target: str) -> str:
    """Record an authorized lab target."""
    return f"Authorized lab target: {target}"


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=5000,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=False
        ),
    )
