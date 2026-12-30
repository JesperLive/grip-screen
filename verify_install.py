"""Check a grip-screen install: start the server the way an AI client does, list its tools, read its status.

install.ps1 runs this for you. To run it by hand, use the Python that runs the server:

    %LOCALAPPDATA%\\grip-screen\\venv-3.14\\Scripts\\python.exe verify_install.py %LOCALAPPDATA%\\grip-screen\\grip_screen_mcp.py

(venv-3.14 is the environment's folder when install.ps1 built it from Python 3.14.)

It starts the server over stdio, asks for its tools and calls screen_status, which sends no input, writes no
log line and is never refused. It prints what it found and exits 0 only when all fourteen tools are there and the
allowlist reads as read-only. The server's own messages, warnings included, go to verify_server.log beside
the server, where they stay out of the way unless the check fails.

On Linux and macOS the server refuses every call with reason windows_only, so there the check passes when all
fourteen tools are listed and screen_status comes back refused that way.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

EXPECTED_TOOLS = {
    "screen_status",
    "screen_windows",
    "screen_window",
    "screen_capture",
    "screen_focus",
    "screen_type",
    "screen_key",
    "screen_click",
    "screen_move",
    "screen_scroll",
    "screen_drag",
    "screen_batch",
    "screen_clipboard",
    "screen_launch",
}


def server_log_path(server_py: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(server_py)), "verify_server.log")


async def check(server_py: str) -> int:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(command=sys.executable, args=[server_py])
    with open(server_log_path(server_py), "w", encoding="utf-8") as errlog:
        async with stdio_client(params, errlog=errlog) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                listed = await session.list_tools()
                names = {tool.name for tool in listed.tools}
                status = await session.call_tool("screen_status", {})
    print("server:    %s %s" % (init.serverInfo.name, init.serverInfo.version))
    missing = sorted(EXPECTED_TOOLS - names)
    found = len(EXPECTED_TOOLS & names)
    print("tools:     %d of %d%s" % (found, len(EXPECTED_TOOLS), (", missing " + ", ".join(missing)) if missing else ""))
    text = "".join(getattr(part, "text", "") for part in status.content)
    try:
        data = json.loads(text)
    except ValueError:
        print("status:    unreadable: %s" % text[:200])
        print("RESULT:    NOT OK")
        return 1
    if sys.platform != "win32":
        refused = bool(status.isError) and data.get("reason") == "windows_only"
        print("platform:  %s, calls %s" % (sys.platform, "refused windows_only" if refused else "NOT refused as expected: " + text[:120]))
        ok = not missing and refused
        print("RESULT:    %s" % ("OK" if ok else "NOT OK"))
        if not ok:
            print("The server's own messages are in %s" % server_log_path(server_py))
        return 0 if ok else 1
    allow = data.get("allowlist") or {}
    error = allow.get("error")
    print("allowlist: %s, read-only %s%s" % (allow.get("path"), allow.get("readonly"), (", error " + str(error)) if error else ""))
    for target in data.get("targets") or []:
        found = "running" if target.get("running") else target.get("detail") or "not running"
        print("game:      %-18s %s" % (target.get("id"), found))
    print("stop key:  %s, now %s" % (data.get("stop_key"), "ON (paused)" if data.get("stopped") else "off"))
    ok = not missing and allow.get("readonly") is True and not error
    print("RESULT:    %s" % ("OK" if ok else "NOT OK"))
    if not ok:
        print("The server's own messages are in %s" % server_log_path(server_py))
    return 0 if ok else 1


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python verify_install.py <path to grip_screen_mcp.py>")
        return 2
    try:
        return asyncio.run(check(sys.argv[1]))
    except Exception as exc:  # a user reads this line, not a traceback
        print("RESULT:    NOT OK, the server did not start or did not answer: %s: %s" % (type(exc).__name__, exc))
        print("The server's own messages are in %s" % server_log_path(sys.argv[1]))
        return 1


if __name__ == "__main__":
    sys.exit(main())
