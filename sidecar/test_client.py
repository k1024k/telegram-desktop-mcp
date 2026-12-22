#!/usr/bin/env python3
"""Test client for the telegram-mcp stdio sidecar.

It starts sidecar/telegram_mcp_server.py as a child process (the same way an
MCP client such as CodeBuddy does), performs the MCP initialize handshake and
calls read-only Telegram tools through the sidecar -> tdesktop control channel.

Usage:
  python sidecar/test_client.py                      # run default read-only smoke tests
  python sidecar/test_client.py tools                # list available tools
  python sidecar/test_client.py get_status
  python sidecar/test_client.py list_chats '{"limit": 5, "account_index": 9}'
  python sidecar/test_client.py search_messages '{"chat": "777000", "query": "passkey"}'
  python sidecar/test_client.py get_chat_info '{"chat": "777000"}'
  python sidecar/test_client.py get_messages '{"chat": "777000", "limit": 3, "fetch": false}'

Environment:
  TDESKTOP_CONTROL_URL  default http://127.0.0.1:8797/control
  TDESKTOP_MCP_TOKEN    default testtoken
  ALLOW_SEND_MESSAGE=1  allow calling the destructive send_message tool
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "sidecar", "telegram_mcp_server.py")
PYTHON = sys.executable


class McpClient:
    def __init__(self) -> None:
        env = os.environ.copy()
        env.setdefault("TDESKTOP_CONTROL_URL", "http://127.0.0.1:8797/control")
        env.setdefault("TDESKTOP_MCP_TOKEN", "testtoken")
        self.proc = subprocess.Popen(
            [PYTHON, "-u", SERVER],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        self.next_id = 0

    def _send(self, message: dict[str, Any]) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        self._send(message)

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.next_id += 1
        message: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self.next_id,
            "method": method,
        }
        if params is not None:
            message["params"] = params
        self._send(message)
        assert self.proc.stdout is not None
        line = self.proc.stdout.readline()
        if not line:
            stderr = ""
            if self.proc.stderr is not None:
                stderr = self.proc.stderr.read()
            raise RuntimeError(
                "MCP sidecar exited unexpectedly. stderr:\n" + stderr
            )
        return json.loads(line)

    def close(self) -> None:
        if self.proc.stdin:
            try:
                self.proc.stdin.close()
            except OSError:
                pass
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def print_json(label: str, data: Any) -> None:
    print(f"\n=== {label} ===")
    print(json.dumps(data, ensure_ascii=False, indent=2))


def call_tool(client: McpClient, name: str, arguments: dict[str, Any]) -> None:
    if name in (
        "send_message",
        "reply_to_message",
        "send_contact",
        "send_location",
        "send_dice",
        "send_poll",
        "send_todo_list",
        "delete_scheduled_message",
        "send_scheduled_now",
        "edit_scheduled_message",
        "send_existing_media",
        "send_photo",
        "send_document",
        "send_voice",
        "send_album",
        "forward_messages_bulk",
        "vote_poll",
        "close_poll",
        "edit_caption",
    ) and os.environ.get("ALLOW_SEND_MESSAGE") != "1":
        print(
            f"\n[skipped] {name} is a real write action. "
            "Set ALLOW_SEND_MESSAGE=1 to allow it."
        )
        return
    response = client.request(
        "tools/call",
        {"name": name, "arguments": arguments},
    )
    print_json(f"tools/call {name} {json.dumps(arguments, ensure_ascii=False)}", response)
    result = response.get("result") or {}
    if result.get("isError"):
        content = result.get("content") or []
        if content:
            print(f"[{name}] isError=true: {content[0].get('text', '')}")


def initialize(client: McpClient) -> None:
    init = client.request(
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "python-test-client", "version": "0.1.0"},
        },
    )
    print_json("initialize", init)
    client.notify("notifications/initialized")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    args = sys.argv[1:]
    client = McpClient()
    try:
        initialize(client)

        if not args:
            tools = client.request("tools/list", {})
            print_json(
                "tools/list",
                [tool["name"] for tool in tools.get("result", {}).get("tools", [])],
            )
            call_tool(client, "get_status", {})
            call_tool(client, "list_accounts", {})
            call_tool(client, "list_chats", {"limit": 3})
            call_tool(
                client,
                "get_messages",
                {"chat": "777000", "limit": 3, "fetch": False},
            )
            call_tool(client, "get_chat_info", {"chat": "777000"})
            call_tool(
                client,
                "search_messages",
                {"chat": "777000", "query": "passkey", "limit": 2},
            )
            call_tool(
                client,
                "get_pinned_messages",
                {"chat": "777000", "limit": 3},
            )
            call_tool(client, "list_unread_chats", {"limit": 5})
            return 0

        if args[0] == "tools":
            tokens = client.request("tools/list", {})
            names = [
                {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                }
                for tool in tokens.get("result", {}).get("tools", [])
            ]
            print_json("tools/list", names)
            return 0

        name = args[0]
        raw_args = args[1] if len(args) > 1 else "{}"
        try:
            arguments = json.loads(raw_args)
        except json.JSONDecodeError as error:
            print(f"Invalid JSON arguments: {error}", file=sys.stderr)
            return 2
        if not isinstance(arguments, dict):
            print("Tool arguments must be a JSON object.", file=sys.stderr)
            return 2
        call_tool(client, name, arguments)
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
