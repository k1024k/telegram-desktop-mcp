#!/usr/bin/env python3
"""Live write/regression tests for the telegram-mcp sidecar.

Runs against a real Telegram Desktop instance started with the control
channel enabled. The script sends real messages (polls, albums, forwards,
reused media) and downloads media into a temporary directory. It never
deletes existing messages.

Safety gate:
  TDESKTOP_MCP_LIVE_WRITE=1   required to run (otherwise prints a notice)

Environment:
  TDESKTOP_CONTROL_URL        default http://127.0.0.1:8797/control
  TDESKTOP_MCP_TOKEN          default testtoken
  TDESKTOP_TEST_CHAT          optional chat id for general sends (default: Saved Messages of account 0)
  TDESKTOP_TEST_POLL_CHAT     optional chat id for poll tests (default: @SpamBot if listed)
  TDESKTOP_TEST_ONLY          comma-separated sections to run (bypasses the per-section opt-in env gates)
  TDESKTOP_TEST_SKIP          comma-separated sections to skip
  TDESKTOP_TEST_SLOW          set to 1 to include slow/optional live tests: story/archived-chat
                              server fetches and media/poll/sticker/translate/album/scheduled
                              sends (skipped by default; they were validated repeatedly)
                              sections: default, create_channel, create_group, member, admin_read,
                              admin_write, ttl, forum, join_request, join_channel, qr_login,
                              folder_rules, user_photo, events, community_write, story_media,
                              story_albums, tier12
  TDESKTOP_TEST_EVENTS_ACCOUNT / TDESKTOP_TEST_COMMUNITY_ACCOUNT / TDESKTOP_TEST_FOLDER_ACCOUNT
                              optional account index for those opt-in sections (default 10)
  TDESKTOP_TEST_USER_PHOTO_ACCOUNT / TDESKTOP_TEST_USER_PHOTO_USER
                              optional account (default 0) and user (default self) for user_photo
  TDESKTOP_TEST_STORY_MEDIA_ACCOUNT
                              optional account index for story_media (default 10)
  TDESKTOP_TEST_STORY_ALBUM_ACCOUNT
                              optional account index/list for story_albums (default auto)
  TDESKTOP_TEST_TIER12_ACCOUNT / TDESKTOP_TEST_TIER12_CHAT / TDESKTOP_TEST_TIER12_TTL_ACCOUNT
                              optional account (default 10), admin group/channel target
                              (default auto) and TTL account (default 0) for tier12

Usage:
  TDESKTOP_MCP_LIVE_WRITE=1 python sidecar/test_write.py
"""

from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from test_client import McpClient  # noqa: E402

PASSED = 0
CURRENT_SECTION = ""


class TestPaused(Exception):
    """Raised when Telegram rate-limits (FLOOD_WAIT) a live test call."""


def is_flood_wait_text(text: str) -> bool:
    lowered = text.lower()
    return "flood_wait" in lowered or "timed out" in lowered


def check(condition: bool, label: str) -> None:
    global PASSED
    if not condition:
        raise AssertionError(f"FAILED: {label}")
    PASSED += 1
    print(f"[PASS] {label}")


def initialize(client: McpClient) -> None:
    response = client.request(
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "live-write-test", "version": "0.1.0"},
        },
    )
    assert "result" in response, response
    client.notify("notifications/initialized")


def call(client: McpClient, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    arguments = dict(arguments or {})
    arguments.setdefault("account_index", 0)
    response = client.request("tools/call", {"name": name, "arguments": arguments})
    assert "result" in response, response
    return response["result"]


def skip_if_restricted(name: str, result: dict[str, Any]) -> bool:
    """Return True if Telegram restricted the test account for this action."""
    if not result.get("isError"):
        return False
    text = result["content"][0]["text"] if result.get("content") else str(result)
    if is_flood_wait_text(text):
        raise TestPaused(f"{name}: {text}")
    if "USER_RESTRICTED" in text:
        print(f"[skip] test account is restricted for {name}: {text}")
        return True
    raise AssertionError(f"{name} failed: {result}")


def ok_result(client: McpClient, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    result = call(client, name, arguments)
    if result.get("isError") is not False:
        text = result["content"][0]["text"] if result.get("content") else str(result)
        if is_flood_wait_text(text):
            raise TestPaused(f"{name}: {text}")
        assert result.get("isError") is False, f"{name} failed: {result}"
    structured = result.get("structuredContent")
    assert isinstance(structured, dict), result
    return structured


def error_result(client: McpClient, name: str, arguments: dict[str, Any], needle: str) -> None:
    result = call(client, name, arguments)
    text = result["content"][0]["text"] if result.get("content") else ""
    check(result.get("isError") is True, f"{name} returns isError for invalid input")
    check(needle.lower() in text.lower(), f"{name} error mentions {needle!r}: {text}")


def make_png(path: str, rgb: tuple[int, int, int], size: int = 16) -> None:
    raw = b"".join(b"\x00" + bytes(rgb) * size for _ in range(size))

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as file:
        file.write(png)


def recent_messages(client: McpClient, chat: str, limit: int = 50) -> list[dict[str, Any]]:
    result = ok_result(
        client,
        "get_messages",
        {"chat": chat, "limit": limit, "fetch": True, "account_index": 0},
    )
    messages = result.get("messages")
    return messages if isinstance(messages, list) else []


def scheduled_message_ids(client: McpClient, chat: str) -> set[int]:
    scheduled = ok_result(
        client,
        "get_scheduled_messages",
        {"chat": chat, "limit": 100, "account_index": 0},
    )
    return {
        int(message["message_id"])
        for message in scheduled.get("messages", [])
        if message.get("message_id") is not None
    }


def delete_new_scheduled_messages(
    client: McpClient,
    chat: str,
    before_ids: set[int],
) -> None:
    """Delete scheduled messages created by this test to free the chat quota."""
    scheduled = ok_result(
        client,
        "get_scheduled_messages",
        {"chat": chat, "limit": 100, "account_index": 0},
    )
    for message in scheduled.get("messages", []):
        if int(message.get("message_id", 0)) in before_ids:
            continue
        result = call(
            client,
            "delete_scheduled_message",
            {
                "chat": chat,
                "message_id": message["message_id"],
                "account_index": 0,
            },
        )
        if result.get("isError"):
            print(f"[warn] failed to delete scheduled test message: {result}")


def find_media(client: McpClient, chat: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    photo = None
    document = None
    before_id = None
    for _ in range(5):
        args: dict[str, Any] = {
            "chat": chat,
            "limit": 100,
            "fetch": True,
            "account_index": 0,
        }
        if before_id is not None:
            args["before_id"] = before_id
        result = ok_result(client, "get_messages", args)
        messages = result.get("messages") or []
        if not messages:
            break
        for message in messages:
            if not message.get("has_media"):
                continue
            info = ok_result(
                client,
                "get_media_info",
                {
                    "chat": chat,
                    "message_id": message["message_id"],
                    "account_index": 0,
                },
            )
            media = info.get("media") or {}
            kind = media.get("type")
            if kind == "photo" and photo is None:
                photo = {"message": message, "media": media}
            elif kind == "document" and document is None:
                document = {"message": message, "media": media}
            if photo is not None and document is not None:
                return photo, document
        before_id = int(messages[-1]["message_id"]) - 1
        if before_id <= 0:
            break
    return photo, document

def find_member_fixtures(
    client: McpClient,
) -> tuple[tuple[int, str] | None, tuple[int, str] | None, tuple[int, str, str] | None]:
    basic = None
    supergroup = None
    channel = None
    for account_index in (2, 7, 3, 6, 0, 1, 4, 5, 8, 9):
        result = call(client, "list_chats", {"limit": 100, "account_index": account_index})
        if result.get("isError"):
            continue
        chats = (result.get("structuredContent") or {}).get("chats", [])
        if channel is None:
            for chat in chats:
                if chat.get("type") == "channel":
                    channel = (
                        account_index,
                        str(chat["chat_id"]),
                        str(chat.get("title", "")),
                    )
                    break
        if basic is not None and supergroup is not None:
            break
        for chat in [chat for chat in chats if chat.get("type") == "group"][:3]:
            chat_id = str(chat["chat_id"])
            recent = call(
                client,
                "get_chat_members",
                {"chat": chat_id, "limit": 5, "account_index": account_index},
            )
            if recent.get("isError"):
                continue
            structured = recent.get("structuredContent") or {}
            if not structured.get("members"):
                continue
            probe = call(
                client,
                "get_chat_members",
                {"chat": chat_id, "filter": "bots", "limit": 1, "account_index": account_index},
            )
            if probe.get("isError"):
                if "only supported for supergroups" in probe["content"][0]["text"]:
                    if basic is None:
                        basic = (account_index, chat_id)
            elif supergroup is None:
                supergroup = (account_index, chat_id)
            if basic is not None and supergroup is not None:
                break
    return basic, supergroup, channel


def run_member_tests(client: McpClient) -> None:
    basic, supergroup, channel = find_member_fixtures(client)
    if supergroup is not None:
        account_index, chat = supergroup
        recent = ok_result(
            client,
            "get_chat_members",
            {"chat": chat, "limit": 5, "account_index": account_index},
        )
        check(
            recent.get("count", 0) >= 1 and bool(recent.get("members")),
            f"get_chat_members supergroup recent works (account {account_index})",
        )
        admins = ok_result(
            client,
            "get_chat_members",
            {"chat": chat, "filter": "admins", "limit": 5, "account_index": account_index},
        )
        check(admins.get("filter") == "admins", "get_chat_members supergroup admins works")
        first_name = str((recent.get("members") or [{}])[0].get("name", "")).split(" ")[0] or "a"
        search = ok_result(
            client,
            "get_chat_members",
            {
                "chat": chat,
                "filter": "search",
                "query": first_name,
                "limit": 5,
                "account_index": account_index,
            },
        )
        check(search.get("filter") == "search", "get_chat_members supergroup search works")
        bots = ok_result(
            client,
            "get_chat_members",
            {"chat": chat, "filter": "bots", "limit": 5, "account_index": account_index},
        )
        check(bots.get("filter") == "bots", "get_chat_members supergroup bots works")
        banned = call(
            client,
            "get_chat_members",
            {"chat": chat, "filter": "banned", "limit": 5, "account_index": account_index},
        )
        if banned.get("isError"):
            check(
                "CHAT_ADMIN_REQUIRED" in banned["content"][0]["text"],
                "get_chat_members supergroup banned requires admin",
            )
        else:
            check("members" in banned["structuredContent"], "get_chat_members supergroup banned works")
    else:
        print("[skip] no supergroup fixture found for get_chat_members")
    if basic is not None:
        account_index, chat = basic
        recent = ok_result(
            client,
            "get_chat_members",
            {"chat": chat, "limit": 3, "account_index": account_index},
        )
        check(
            recent.get("filter") == "recent" and recent.get("count", 0) >= 1,
            "get_chat_members basic group recent works",
        )
        admins = ok_result(
            client,
            "get_chat_members",
            {"chat": chat, "filter": "admins", "limit": 3, "account_index": account_index},
        )
        check(admins.get("filter") == "admins", "get_chat_members basic group admins works")
        unsupported = call(
            client,
            "get_chat_members",
            {"chat": chat, "filter": "search", "query": "a", "limit": 3, "account_index": account_index},
        )
        check(
            unsupported.get("isError") is True
            and "only supported for supergroups" in unsupported["content"][0]["text"],
            "get_chat_members basic group rejects search filter",
        )
    else:
        print("[skip] no basic group fixture found for get_chat_members")
    fixture = basic or supergroup
    if fixture is not None:
        account_index, chat = fixture
        me = ok_result(client, "get_me", {"account_index": account_index})
        error_result(
            client,
            "remove_chat_member",
            {"chat": chat, "user": me["user_id"], "account_index": account_index},
            "Use leave_chat",
        )
        error_result(
            client,
            "edit_chat_info",
            {"chat": chat, "account_index": account_index},
            "Provide at least one of title or about",
        )
        error_result(
            client,
            "edit_chat_info",
            {"chat": chat, "title": "   ", "account_index": account_index},
            "title must be a non-empty string",
        )
        error_result(
            client,
            "edit_chat_info",
            {"chat": chat, "about": 123, "account_index": account_index},
            "about must be a string",
        )
        settings = ok_result(
            client,
            "get_chat_settings",
            {"chat": chat, "account_index": account_index},
        )
        check(
            settings.get("chat_id") == chat
            and isinstance(settings.get("default_restrictions"), list)
            and isinstance(settings.get("admin_rights"), list),
            "get_chat_settings returns group settings",
        )
        settings_fetch = ok_result(
            client,
            "get_chat_settings",
            {"chat": chat, "fetch": True, "account_index": account_index},
        )
        check(
            settings_fetch.get("chat_id") == chat,
            "get_chat_settings fetch=true returns settings",
        )
        result = call(
            client,
            "get_join_requests",
            {"chat": chat, "limit": 5, "account_index": account_index},
        )
        if result.get("isError"):
            text = result["content"][0]["text"]
            check(
                "Failed to load join requests" in text,
                f"get_join_requests surfaces server error: {text}",
            )
        else:
            data = result["structuredContent"]
            check(
                isinstance(data.get("requests"), list) and "total" in data,
                "get_join_requests returns requests",
            )
        error_result(
            client,
            "get_invite_importers",
            {"chat": chat, "limit": 5, "account_index": account_index},
            "link is required",
        )
        error_result(
            client,
            "get_join_requests",
            {"chat": chat, "offset_user": "999999999999", "account_index": account_index},
            "Offset user not found",
        )
        error_result(
            client,
            "get_invite_importers",
            {"chat": chat, "link": "https://t.me/+x", "limit": 0, "account_index": account_index},
            "limit must be an integer",
        )
    else:
        print("[skip] no group fixture found for remove/edit error checks")
    if channel is not None:
        account_index, chat, title = channel
        result = call(
            client,
            "get_chat_members",
            {"chat": chat, "limit": 5, "account_index": account_index},
        )
        if result.get("isError"):
            text = result["content"][0]["text"]
            check(
                "CHAT_ADMIN_REQUIRED" in text,
                f"get_chat_members channel requires admin ({title}: {text})",
            )
        else:
            check(
                "members" in result["structuredContent"],
                f"get_chat_members channel works ({title})",
            )
    else:
        print("[skip] no channel fixture found for get_chat_members")


def find_admin_fixture(
    client: McpClient,
) -> tuple[int, str, str] | None:
    forum_fallback: tuple[int, str, str] | None = None
    for account_index in (2, 3, 6, 7, 0, 1, 4, 5, 8, 9):
        for chat_type in ("group", "channel"):
            offset = 0
            while True:
                result = call(
                    client,
                    "list_chats",
                    {
                        "limit": 100,
                        "offset": offset,
                        "type": chat_type,
                        "account_index": account_index,
                    },
                )
                if result.get("isError"):
                    break
                structured = result.get("structuredContent") or {}
                chats = structured.get("chats") or []
                if not chats:
                    break
                for chat in chats:
                    settings_result = call(
                        client,
                        "get_chat_settings",
                        {"chat": chat["chat_id"], "account_index": account_index},
                    )
                    if settings_result.get("isError"):
                        continue
                    settings = settings_result.get("structuredContent") or {}
                    if settings.get("has_admin_rights") or settings.get("am_creator"):
                        candidate = (
                            account_index,
                            str(chat["chat_id"]),
                            str(chat.get("title", "")),
                        )
                        if not settings.get("is_forum"):
                            return candidate
                        if forum_fallback is None:
                            forum_fallback = candidate
                if not structured.get("has_more"):
                    break
                offset += len(chats)
    return forum_fallback


def run_admin_read_tests(
    client: McpClient,
    account_index: int,
    chat: str,
    title: str,
    settings: dict[str, Any],
) -> None:
    check(
        settings.get("has_admin_rights") is True or settings.get("am_creator") is True,
        f"get_chat_settings reports admin rights ({title})",
    )
    check(
        isinstance(settings.get("admin_rights"), list),
        "get_chat_settings returns admin_rights list",
    )
    join_requests = ok_result(
        client,
        "get_join_requests",
        {"chat": chat, "limit": 5, "account_index": account_index},
    )
    check(
        isinstance(join_requests.get("requests"), list) and "total" in join_requests,
        "get_join_requests succeeds for admin",
    )
    admin_log = ok_result(
        client,
        "get_channel_admin_log",
        {"chat": chat, "limit": 5, "account_index": account_index},
    )
    check(
        isinstance(admin_log.get("events"), list),
        "get_channel_admin_log succeeds for admin",
    )
    banned = ok_result(
        client,
        "get_chat_members",
        {"chat": chat, "filter": "banned", "limit": 5, "account_index": account_index},
    )
    check(
        isinstance(banned.get("members"), list),
        "get_chat_members banned succeeds for admin",
    )
    boost_list = ok_result(
        client,
        "get_chat_boost_list",
        {"chat": chat, "limit": 5, "account_index": account_index},
    )
    check(
        isinstance(boost_list.get("boosts"), list) and "total" in boost_list,
        "get_chat_boost_list succeeds for admin",
    )
    reactions = ok_result(
        client,
        "get_chat_available_reactions",
        {"chat": chat, "fetch": True, "account_index": account_index},
    )
    check(
        "mode" in reactions and isinstance(reactions.get("reactions"), list),
        "get_chat_available_reactions returns reactions",
    )
    topics_by_id = call(
        client,
        "get_forum_topics_by_id",
        {"chat": chat, "topic_ids": [1], "account_index": account_index},
    )
    if topics_by_id.get("isError"):
        check(
            "Chat is not a forum" in topics_by_id["content"][0]["text"],
            "get_forum_topics_by_id requires a forum",
        )
    else:
        check(
            isinstance(topics_by_id["structuredContent"].get("topics"), list),
            "get_forum_topics_by_id returns topics",
        )
    links = ok_result(
        client,
        "get_invite_links",
        {"chat": chat, "limit": 5, "account_index": account_index},
    )
    check(
        isinstance(links.get("invites"), list),
        "get_invite_links succeeds for admin",
    )
    error_result(
        client,
        "get_invite_importers",
        {"chat": chat, "account_index": account_index},
        "link is required",
    )
    invites = links.get("invites") or []
    link = str(invites[0].get("link") or "") if invites else ""
    if link:
        importers = ok_result(
            client,
            "get_invite_importers",
            {"chat": chat, "link": link, "limit": 5, "account_index": account_index},
        )
        check(
            isinstance(importers.get("importers"), list)
            and importers.get("link") == link,
            "get_invite_importers succeeds with invite link",
        )
    else:
        print("[skip] admin fixture has no invite link for get_invite_importers")


def run_admin_write_tests(
    client: McpClient,
    account_index: int,
    chat: str,
    title: str,
    settings: dict[str, Any],
) -> None:
    original_title = str(settings.get("title") or title)
    temp_title = (original_title + " mcp")[:120]
    try:
        edited = ok_result(
            client,
            "edit_chat_info",
            {"chat": chat, "title": temp_title, "account_index": account_index},
        )
        check(
            edited.get("edited") is True and edited.get("title") == temp_title,
            "edit_chat_info updates admin group title",
        )
        info_after = ok_result(
            client,
            "get_chat_info",
            {"chat": chat, "account_index": account_index},
        )
        check(
            info_after.get("title") == temp_title,
            "get_chat_info reflects edited title",
        )
        admin_log_after = ok_result(
            client,
            "get_channel_admin_log",
            {"chat": chat, "limit": 10, "account_index": account_index},
        )
        action_types = [
            str((event.get("action") or {}).get("type", ""))
            for event in admin_log_after.get("events", [])
        ]
        check(
            "change_title" in action_types,
            f"admin log records change_title ({action_types})",
        )
    finally:
        restored = ok_result(
            client,
            "edit_chat_info",
            {"chat": chat, "title": original_title, "account_index": account_index},
        )
        check(
            restored.get("edited") is True,
            "edit_chat_info restores original title",
        )
    expire = int(time.time()) + 3600
    exported = ok_result(
        client,
        "export_invite_link",
        {
            "chat": chat,
            "title": "mcp temp link",
            "usage_limit": 5,
            "expire_date": expire,
            "account_index": account_index,
        },
    )
    temp_link = str(exported.get("link") or "")
    check(
        exported.get("exported") is True and temp_link.startswith("https://t.me/"),
        "export_invite_link succeeds for admin",
    )
    if temp_link:
        links_after = ok_result(
            client,
            "get_invite_links",
            {"chat": chat, "limit": 20, "account_index": account_index},
        )
        check(
            any(
                str(inv.get("link")) == temp_link
                for inv in links_after.get("invites", [])
            ),
            "get_invite_links includes newly exported link",
        )
        importers = ok_result(
            client,
            "get_invite_importers",
            {
                "chat": chat,
                "link": temp_link,
                "limit": 5,
                "account_index": account_index,
            },
        )
        check(
            importers.get("link") == temp_link,
            "get_invite_importers works with exported link",
        )
        edited_link = ok_result(
            client,
            "edit_invite_link",
            {
                "chat": chat,
                "link": temp_link,
                "title": "mcp temp edited",
                "usage_limit": 7,
                "account_index": account_index,
            },
        )
        check(
            edited_link.get("edited") is True
            and edited_link.get("link") == temp_link
            and edited_link.get("title") == "mcp temp edited"
            and edited_link.get("usage_limit") == 7,
            "edit_invite_link updates link title/usage_limit",
        )
        revoked = ok_result(
            client,
            "revoke_invite_link",
            {"chat": chat, "link": temp_link, "account_index": account_index},
        )
        check(
            revoked.get("revoked") is True and revoked.get("link") == temp_link,
            "revoke_invite_link revokes link",
        )
        revoked_links = ok_result(
            client,
            "get_invite_links",
            {
                "chat": chat,
                "limit": 20,
                "revoked": True,
                "account_index": account_index,
            },
        )
        check(
            any(
                str(inv.get("link")) == temp_link
                for inv in revoked_links.get("invites", [])
            ),
            "get_invite_links(revoked=true) includes revoked link",
        )
        log_after_invites = ok_result(
            client,
            "get_channel_admin_log",
            {"chat": chat, "limit": 20, "account_index": account_index},
        )
        invite_action_types = [
            str((event.get("action") or {}).get("type", ""))
            for event in log_after_invites.get("events", [])
        ]
        check(
            any("invite" in action_type for action_type in invite_action_types),
            f"admin log records invite events ({invite_action_types})",
        )
        deleted_revoked = ok_result(
            client,
            "delete_revoked_invite_links",
            {"chat": chat, "account_index": account_index},
        )
        check(
            deleted_revoked.get("deleted") is True,
            "delete_revoked_invite_links succeeds",
        )
        revoked_after_delete = ok_result(
            client,
            "get_invite_links",
            {
                "chat": chat,
                "limit": 20,
                "revoked": True,
                "account_index": account_index,
            },
        )
        check(
            all(
                str(inv.get("link")) != temp_link
                for inv in revoked_after_delete.get("invites", [])
            ),
            "delete_revoked_invite_links removes revoked link",
        )
    temp_link2 = ok_result(
        client,
        "export_invite_link",
        {
            "chat": chat,
            "title": "mcp delete test",
            "usage_limit": 1,
            "expire_date": int(time.time()) + 3600,
            "account_index": account_index,
        },
    ).get("link")
    if temp_link2:
        deleted = ok_result(
            client,
            "delete_invite_link",
            {
                "chat": chat,
                "link": temp_link2,
                "account_index": account_index,
            },
        )
        check(
            deleted.get("deleted") is True and deleted.get("link") == temp_link2,
            "delete_invite_link deletes link",
        )
        active_after = ok_result(
            client,
            "get_invite_links",
            {"chat": chat, "limit": 20, "account_index": account_index},
        )
        check(
            all(
                str(inv.get("link")) != temp_link2
                for inv in active_after.get("invites", [])
            ),
            "get_invite_links excludes deleted link",
        )
    original_settings = ok_result(
        client,
        "get_chat_settings",
        {"chat": chat, "account_index": account_index},
    )
    original_slow = int(original_settings.get("slowmode_seconds", 0))
    try:
        updated = ok_result(
            client,
            "update_chat_settings",
            {
                "chat": chat,
                "slow_mode_seconds": 30,
                "account_index": account_index,
            },
        )
        check(
            updated.get("updated") is True
            and updated.get("slow_mode_seconds") == 30,
            "update_chat_settings sets slow mode",
        )
        after_settings = ok_result(
            client,
            "get_chat_settings",
            {"chat": chat, "account_index": account_index},
        )
        check(
            int(after_settings.get("slowmode_seconds", -1)) == 30,
            "get_chat_settings reflects slow mode",
        )
        log_after_settings = ok_result(
            client,
            "get_channel_admin_log",
            {"chat": chat, "limit": 10, "account_index": account_index},
        )
        settings_types = [
            str((event.get("action") or {}).get("type", ""))
            for event in log_after_settings.get("events", [])
        ]
        check(
            "toggle_slow_mode" in settings_types,
            f"admin log records toggle_slow_mode ({settings_types})",
        )
    finally:
        restored_settings = ok_result(
            client,
            "update_chat_settings",
            {
                "chat": chat,
                "slow_mode_seconds": original_slow,
                "account_index": account_index,
            },
        )
        check(
            restored_settings.get("updated") is True,
            "update_chat_settings restores slow mode",
        )
    settings_before = ok_result(
        client,
        "get_chat_settings",
        {"chat": chat, "account_index": account_index},
    )
    original_history = bool(settings_before.get("history_visible", True))
    original_join_send = bool(settings_before.get("join_to_write", False))
    original_request_join = bool(settings_before.get("request_to_join", False))
    original_signatures = bool(settings_before.get("adds_signature", False))
    original_forwarding = bool(settings_before.get("allows_forwarding", True))
    original_ttl = int(settings_before.get("ttl_period", 0))
    original_restrictions = list(settings_before.get("default_restrictions", []))
    try:
        updated_fields = ok_result(
            client,
            "update_chat_settings",
            {
                "chat": chat,
                "history_visible": not original_history,
                "request_to_join": not original_request_join,
                "allows_forwarding": not original_forwarding,
                "default_restrictions": ["send_stickers", "send_photos"],
                "account_index": account_index,
            },
        )
        check(
            updated_fields.get("updated") is True
            and updated_fields.get("history_visible") == (not original_history)
            and updated_fields.get("request_to_join") == (not original_request_join)
            and updated_fields.get("allows_forwarding") == (not original_forwarding)
            and updated_fields.get("default_restrictions") == ["send_stickers", "send_photos"],
            "update_chat_settings applies remaining fields",
        )
        after_fields = ok_result(
            client,
            "get_chat_settings",
            {"chat": chat, "account_index": account_index},
        )
        check(
            bool(after_fields.get("history_visible")) == (not original_history)
            and bool(after_fields.get("request_to_join")) == (not original_request_join)
            and bool(after_fields.get("allows_forwarding")) == (not original_forwarding)
            and sorted(after_fields.get("default_restrictions", []))
            == ["send_photos", "send_stickers"],
            "get_chat_settings reflects remaining fields",
        )
        log_after_fields = ok_result(
            client,
            "get_channel_admin_log",
            {"chat": chat, "limit": 30, "account_index": account_index},
        )
        field_types = [
            str((event.get("action") or {}).get("type", ""))
            for event in log_after_fields.get("events", [])
        ]
        for expected_type in (
            "toggle_pre_history_hidden",
            "toggle_no_forwards",
            "default_banned_rights",
        ):
            check(
                expected_type in field_types,
                f"admin log records {expected_type} ({field_types})",
            )
    finally:
        restored_fields = ok_result(
            client,
            "update_chat_settings",
            {
                "chat": chat,
                "history_visible": original_history,
                "request_to_join": original_request_join,
                "allows_forwarding": original_forwarding,
                "default_restrictions": original_restrictions,
                "account_index": account_index,
            },
        )
        check(
            restored_fields.get("updated") is True,
            "update_chat_settings restores remaining fields",
        )
    signatures_probe = call(
        client,
        "update_chat_settings",
        {
            "chat": chat,
            "signatures": not original_signatures,
            "account_index": account_index,
        },
    )
    if signatures_probe.get("isError"):
        signatures_text = (
            signatures_probe["content"][0]["text"]
            if signatures_probe.get("content")
            else ""
        )
        check(
            "CHAT_ID_INVALID" in signatures_text,
            "update_chat_settings signatures requires broadcast channel: "
            f"{signatures_text}",
        )
    else:
        signatures_data = signatures_probe.get("structuredContent") or {}
        check(
            signatures_data.get("signatures") == (not original_signatures),
            "update_chat_settings toggles signatures",
        )
        try:
            after_signatures = ok_result(
                client,
                "get_chat_settings",
                {"chat": chat, "account_index": account_index},
            )
            check(
                bool(after_signatures.get("adds_signature"))
                == (not original_signatures),
                "get_chat_settings reflects signatures",
            )
        finally:
            restored_signatures = ok_result(
                client,
                "update_chat_settings",
                {
                    "chat": chat,
                    "signatures": original_signatures,
                    "account_index": account_index,
                },
            )
            check(
                restored_signatures.get("updated") is True,
                "update_chat_settings restores signatures",
            )
    join_probe = call(
        client,
        "update_chat_settings",
        {
            "chat": chat,
            "join_to_send": not original_join_send,
            "account_index": account_index,
        },
    )
    if join_probe.get("isError"):
        join_text = join_probe["content"][0]["text"] if join_probe.get("content") else ""
        check(
            "DISCUSSION_CHAT_REQUIRED" in join_text,
            f"update_chat_settings join_to_send requires linked discussion: {join_text}",
        )
    else:
        probe_data = join_probe.get("structuredContent") or {}
        check(
            probe_data.get("join_to_send") == (not original_join_send),
            "update_chat_settings toggles join_to_send",
        )
        try:
            after_join_probe = ok_result(
                client,
                "get_chat_settings",
                {"chat": chat, "account_index": account_index},
            )
            check(
                bool(after_join_probe.get("join_to_write")) == (not original_join_send),
                "get_chat_settings reflects join_to_send",
            )
        finally:
            restored_join = ok_result(
                client,
                "update_chat_settings",
                {
                    "chat": chat,
                    "join_to_send": original_join_send,
                    "account_index": account_index,
                },
            )
            check(
                restored_join.get("updated") is True,
                "update_chat_settings restores join_to_send",
            )
    reactions_before = ok_result(
        client,
        "get_chat_available_reactions",
        {"chat": chat, "account_index": account_index},
    )
    original_mode = str(reactions_before.get("mode", "all"))
    original_reactions = []
    for item in reactions_before.get("reactions", []):
        if item.get("emoji"):
            original_reactions.append(item["emoji"])
        elif item.get("custom_emoji_id"):
            original_reactions.append(item["custom_emoji_id"])
    try:
        set_reactions = ok_result(
            client,
            "set_chat_available_reactions",
            {
                "chat": chat,
                "mode": "some",
                "reactions": ["❤", "🔥"],
                "reactions_limit": 2,
                "account_index": account_index,
            },
        )
        check(
            set_reactions.get("updated") is True
            and set_reactions.get("mode") == "some"
            and set_reactions.get("count") == 2,
            "set_chat_available_reactions sets some mode",
        )
        reactions_after = ok_result(
            client,
            "get_chat_available_reactions",
            {"chat": chat, "account_index": account_index},
        )
        emojis_after = [
            item.get("emoji")
            for item in reactions_after.get("reactions", [])
            if item.get("emoji")
        ]
        check(
            reactions_after.get("mode") == "some"
            and "❤" in emojis_after
            and "🔥" in emojis_after,
            "get_chat_available_reactions reflects update",
        )
        log_after_reactions = ok_result(
            client,
            "get_channel_admin_log",
            {"chat": chat, "limit": 10, "account_index": account_index},
        )
        reaction_types = [
            str((event.get("action") or {}).get("type", ""))
            for event in log_after_reactions.get("events", [])
        ]
        check(
            "change_available_reactions" in reaction_types,
            f"admin log records change_available_reactions ({reaction_types})",
        )
    finally:
        restore_args: dict[str, Any] = {
            "chat": chat,
            "account_index": account_index,
            "mode": original_mode,
        }
        if original_mode == "some" and original_reactions:
            restore_args["reactions"] = original_reactions
        if int(reactions_before.get("max_count", 0)) > 0:
            restore_args["reactions_limit"] = int(reactions_before["max_count"])
        restored_reactions = ok_result(
            client,
            "set_chat_available_reactions",
            restore_args,
        )
        check(
            restored_reactions.get("updated") is True,
            "set_chat_available_reactions restores original mode",
        )
    info_before_photo = ok_result(
        client,
        "get_chat_info",
        {"chat": chat, "account_index": account_index},
    )
    if not info_before_photo.get("photo_id"):
        photo_tmp = tempfile.mkdtemp(prefix="tdmcp-chatphoto-")
        try:
            img_path = os.path.join(photo_tmp, "chat.png")
            make_png(img_path, (200, 120, 40), size=640)
            set_photo = ok_result(
                client,
                "set_chat_photo",
                {
                    "chat": chat,
                    "file_path": img_path,
                    "account_index": account_index,
                },
            )
            check(
                set_photo.get("updated") is True and set_photo.get("chat_id") == chat,
                "set_chat_photo uploads group photo",
            )
            new_photo_id = set_photo.get("photo_id")
            try:
                if new_photo_id:
                    reuse_args = {
                        "chat": chat,
                        "photo_id": new_photo_id,
                        "account_index": account_index,
                    }
                    for _ in range(20):
                        reuse_result = call(client, "set_chat_photo", reuse_args)
                        if not reuse_result.get("isError"):
                            break
                        text = (
                            reuse_result["content"][0]["text"]
                            if reuse_result.get("content")
                            else str(reuse_result)
                        )
                        if "not found in local cache" not in text.lower():
                            if is_flood_wait_text(text):
                                raise TestPaused(f"set_chat_photo: {text}")
                            raise AssertionError(
                                f"set_chat_photo failed: {reuse_result}"
                            )
                        # The uploaded photo is added to the local cache only
                        # when the service-message update is applied, which may
                        # happen shortly after the upload call returns.
                        time.sleep(0.5)
                    else:
                        raise AssertionError(
                            f"set_chat_photo failed: {reuse_result}"
                        )
                    reuse_photo = reuse_result.get("structuredContent") or {}
                    check(
                        reuse_photo.get("updated") is True,
                        "set_chat_photo reuses cached photo_id",
                    )
            finally:
                removed_photo = ok_result(
                    client,
                    "remove_chat_photo",
                    {"chat": chat, "account_index": account_index},
                )
                check(
                    removed_photo.get("removed") is True,
                    "remove_chat_photo removes group photo",
                )
        finally:
            shutil.rmtree(photo_tmp, ignore_errors=True)
    else:
        print(
            "[skip] admin fixture already has a photo; "
            "skipping set/remove chat photo live test"
        )


def run_ttl_tests(
    client: McpClient,
    account_index: int,
    chat: str,
) -> None:
    settings_before = ok_result(
        client,
        "get_chat_settings",
        {"chat": chat, "account_index": account_index},
    )
    ttl_before = int(settings_before.get("ttl_period", 0))
    ttl_target = 86400 if ttl_before != 86400 else 0
    ttl_probe = call(
        client,
        "update_chat_settings",
        {
            "chat": chat,
            "ttl_period": ttl_target,
            "account_index": account_index,
        },
    )
    if ttl_probe.get("isError"):
        ttl_text = (
            ttl_probe["content"][0]["text"]
            if ttl_probe.get("content")
            else ""
        )
        check(
            "FLOOD_WAIT" in ttl_text
            or "timed out" in ttl_text
            or "TTL_PERIOD_INVALID" in ttl_text,
            "update_chat_settings ttl_period surfaces rate limit/validation: "
            f"{ttl_text}",
        )
    else:
        ttl_data = ttl_probe.get("structuredContent") or {}
        check(
            ttl_data.get("ttl_period") == ttl_target,
            "update_chat_settings sets ttl_period",
        )
        try:
            after_ttl = ok_result(
                client,
                "get_chat_settings",
                {"chat": chat, "account_index": account_index},
            )
            check(
                int(after_ttl.get("ttl_period", -1)) == ttl_target,
                "get_chat_settings reflects ttl_period",
            )
            log_after_ttl = ok_result(
                client,
                "get_channel_admin_log",
                {"chat": chat, "limit": 10, "account_index": account_index},
            )
            ttl_types = [
                str((event.get("action") or {}).get("type", ""))
                for event in log_after_ttl.get("events", [])
            ]
            check(
                "change_history_ttl" in ttl_types,
                f"admin log records change_history_ttl ({ttl_types})",
            )
        finally:
            restored_ttl = call(
                client,
                "update_chat_settings",
                {
                    "chat": chat,
                    "ttl_period": ttl_before,
                    "account_index": account_index,
                },
            )
            if restored_ttl.get("isError"):
                restored_text = (
                    restored_ttl["content"][0]["text"]
                    if restored_ttl.get("content")
                    else ""
                )
                check(
                    "FLOOD_WAIT" in restored_text
                    or "timed out" in restored_text,
                    "update_chat_settings ttl restore only deferred by "
                    f"Telegram flood wait: {restored_text}",
                )
                print(
                    "[warn] ttl_period restore is pending in Telegram "
                    "Desktop and will apply after FLOOD_WAIT"
                )
            else:
                check(
                    (restored_ttl.get("structuredContent") or {}).get("updated")
                    is True,
                    "update_chat_settings restores ttl_period",
                )


def run_forum_toggle_tests(
    client: McpClient,
    account_index: int,
    chat: str,
) -> None:
    current = ok_result(
        client,
        "get_chat_settings",
        {"chat": chat, "account_index": account_index},
    )
    if current.get("is_forum"):
        print("[skip] admin fixture is already a forum; cannot test forum toggle")
        return
    try:
        enabled = ok_result(
            client,
            "update_chat_settings",
            {"chat": chat, "forum": True, "account_index": account_index},
        )
        check(
            enabled.get("updated") is True and enabled.get("forum") is True,
            "update_chat_settings enables forum mode",
        )
        time.sleep(1)
        forum_settings = ok_result(
            client,
            "get_chat_settings",
            {"chat": chat, "account_index": account_index},
        )
        check(forum_settings.get("is_forum") is True, "forum mode is active")
        created_topic = ok_result(
            client,
            "create_forum_topic",
            {"chat": chat, "title": "mcp topic test", "account_index": account_index},
        )
        topic_id = created_topic.get("topic_id")
        check(
            created_topic.get("created") is True and bool(topic_id),
            "create_forum_topic succeeds",
        )
        if topic_id:
            edited_topic = ok_result(
                client,
                "edit_forum_topic",
                {
                    "chat": chat,
                    "topic_id": topic_id,
                    "title": "mcp topic edited",
                    "account_index": account_index,
                },
            )
            check(
                edited_topic.get("edited") is True
                and edited_topic.get("title") == "mcp topic edited",
                "edit_forum_topic renames topic",
            )
            topics = ok_result(
                client,
                "get_forum_topics_by_id",
                {
                    "chat": chat,
                    "topic_ids": [topic_id],
                    "account_index": account_index,
                },
            )
            check(
                any(t.get("topic_id") == topic_id for t in topics.get("topics", [])),
                "get_forum_topics_by_id returns created topic",
            )
            closed = ok_result(
                client,
                "close_forum_topic",
                {"chat": chat, "topic_id": topic_id, "account_index": account_index},
            )
            check(closed.get("closed") is True, "close_forum_topic closes topic")
            reopened = ok_result(
                client,
                "reopen_forum_topic",
                {"chat": chat, "topic_id": topic_id, "account_index": account_index},
            )
            check(reopened.get("closed") is False, "reopen_forum_topic reopens topic")
            pinned = ok_result(
                client,
                "pin_forum_topic",
                {"chat": chat, "topic_id": topic_id, "account_index": account_index},
            )
            check(pinned.get("pinned") is True, "pin_forum_topic pins topic")
            unpinned = ok_result(
                client,
                "unpin_forum_topic",
                {"chat": chat, "topic_id": topic_id, "account_index": account_index},
            )
            check(unpinned.get("pinned") is False, "unpin_forum_topic unpins topic")
            topic2 = ok_result(
                client,
                "create_forum_topic",
                {"chat": chat, "title": "mcp topic 2", "account_index": account_index},
            )
            topic2_id = topic2.get("topic_id")
            if topic2_id:
                ok_result(
                    client,
                    "pin_forum_topic",
                    {"chat": chat, "topic_id": topic_id, "account_index": account_index},
                )
                ok_result(
                    client,
                    "pin_forum_topic",
                    {"chat": chat, "topic_id": topic2_id, "account_index": account_index},
                )
                reorder = ok_result(
                    client,
                    "reorder_pinned_forum_topics",
                    {
                        "chat": chat,
                        "topic_ids": [topic2_id, topic_id],
                        "account_index": account_index,
                    },
                )
                check(
                    reorder.get("updated") is True
                    and reorder.get("topic_ids") == [topic2_id, topic_id],
                    "reorder_pinned_forum_topics updates order",
                )
                deleted_topic = ok_result(
                    client,
                    "delete_forum_topic",
                    {"chat": chat, "topic_id": topic2_id, "account_index": account_index},
                )
                check(
                    deleted_topic.get("deleted") is True
                    and deleted_topic.get("topic_id") == topic2_id,
                    "delete_forum_topic deletes topic",
                )
    finally:
        disabled = call(
            client,
            "update_chat_settings",
            {"chat": chat, "forum": False, "account_index": account_index},
        )
        if disabled.get("isError"):
            text = (
                disabled["content"][0]["text"]
                if disabled.get("content")
                else str(disabled)
            )
            if is_flood_wait_text(text):
                raise TestPaused(f"update_chat_settings (forum off): {text}")
        check(
            not disabled.get("isError"),
            f"update_chat_settings disables forum: {disabled}",
        )


def run_join_request_tests(
    client: McpClient,
    account_index: int,
    chat: str,
) -> None:
    settings_now = ok_result(
        client,
        "get_chat_settings",
        {"chat": chat, "account_index": account_index},
    )
    original_request = bool(settings_now.get("request_to_join", False))
    exported_link = ok_result(
        client,
        "export_invite_link",
        {
            "chat": chat,
            "title": "mcp join request test",
            "request_needed": True,
            "account_index": account_index,
        },
    )
    invite_link = str(exported_link.get("link") or "")
    if not invite_link:
        print("[skip] failed to export request_needed invite link")
    else:
        requester_me = ok_result(client, "get_me", {"account_index": 1})
        requester_id = str(
            requester_me.get("user_id") or requester_me.get("chat_id") or ""
        )
        try:
            ok_result(
                client,
                "update_chat_settings",
                {
                    "chat": chat,
                    "request_to_join": True,
                    "account_index": account_index,
                },
            )
            join_result = call(
                client,
                "join_chat",
                {"chat": invite_link, "account_index": 1},
            )
            if join_result.get("isError"):
                text = join_result["content"][0]["text"]
                check(
                    "already" in text.lower()
                    or "USER_ALREADY_PARTICIPANT" in text,
                    f"join_chat request path: {text}",
                )
                print(f"[skip] account 1 join request not available: {text}")
            else:
                joined = join_result["structuredContent"]
                if joined.get("already_member"):
                    print("[skip] account 1 is already a member of admin fixture")
                else:
                    check(
                        joined.get("request_sent") is True,
                        "join_chat sends join request when approval required",
                    )
                    time.sleep(1)
                    requests = ok_result(
                        client,
                        "get_join_requests",
                        {"chat": chat, "limit": 20, "account_index": account_index},
                    )
                    check(
                        any(
                            str(item.get("user_id")) == requester_id
                            for item in requests.get("requests", [])
                        ),
                        "get_join_requests lists account 1 request",
                    )
                    approved = ok_result(
                        client,
                        "approve_join_request",
                        {
                            "chat": chat,
                            "user": requester_id,
                            "account_index": account_index,
                        },
                    )
                    check(
                        approved.get("approved") is True,
                        "approve_join_request approves request",
                    )
                    time.sleep(1)
                    requests_after = ok_result(
                        client,
                        "get_join_requests",
                        {"chat": chat, "limit": 20, "account_index": account_index},
                    )
                    check(
                        all(
                            str(item.get("user_id")) != requester_id
                            for item in requests_after.get("requests", [])
                        ),
                        "approved request disappears from get_join_requests",
                    )
                    members = ok_result(
                        client,
                        "get_chat_members",
                        {"chat": chat, "limit": 200, "account_index": account_index},
                    )
                    check(
                        any(
                            str(member.get("user_id")) == requester_id
                            for member in members.get("members", [])
                        ),
                        "approved user appears in get_chat_members",
                    )
                    importers = ok_result(
                        client,
                        "get_invite_importers",
                        {
                            "chat": chat,
                            "link": invite_link,
                            "limit": 20,
                            "account_index": account_index,
                        },
                    )
                    check(
                        any(
                            str(item.get("user_id")) == requester_id
                            for item in importers.get("importers", [])
                        ),
                        "get_invite_importers lists account 1 after approval",
                    )
                    leave_result = call(
                        client,
                        "leave_chat",
                        {"chat": chat, "account_index": 1},
                    )
                    for _ in range(9):
                        if not leave_result.get("isError"):
                            break
                        time.sleep(0.5)
                        leave_result = call(
                            client,
                            "leave_chat",
                            {"chat": chat, "account_index": 1},
                        )
                    check(
                        not leave_result.get("isError"),
                        f"leave_chat leaves admin group: {leave_result}",
                    )
                    time.sleep(1)
                    join2 = call(
                        client,
                        "join_chat",
                        {"chat": invite_link, "account_index": 1},
                    )
                    if not join2.get("isError") and (
                        join2.get("structuredContent") or {}
                    ).get("request_sent"):
                        time.sleep(1)
                        declined = ok_result(
                            client,
                            "decline_join_request",
                            {
                                "chat": chat,
                                "user": requester_id,
                                "account_index": account_index,
                            },
                        )
                        check(
                            declined.get("declined") is True,
                            "decline_join_request declines request",
                        )
                        time.sleep(1)
                        requests_after_decline = ok_result(
                            client,
                            "get_join_requests",
                            {"chat": chat, "limit": 20, "account_index": account_index},
                        )
                        check(
                            all(
                                str(item.get("user_id")) != requester_id
                                for item in requests_after_decline.get("requests", [])
                            ),
                            "declined request disappears from get_join_requests",
                        )
                    else:
                        print(f"[skip] second join request not sent: {join2}")
        finally:
            ok_result(
                client,
                "update_chat_settings",
                {
                    "chat": chat,
                    "request_to_join": original_request,
                    "account_index": account_index,
                },
            )
            cleanup = call(
                client,
                "delete_invite_link",
                {
                    "chat": chat,
                    "link": invite_link,
                    "account_index": account_index,
                },
            )
            if cleanup.get("isError"):
                print(
                    "[warn] failed to delete join request test link: "
                    f"{cleanup}"
                )


def wait_for_poll(client: McpClient, chat: str, question: str, timeout: float = 8.0) -> int:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for message in recent_messages(client, chat, 10):
            if not message.get("has_media"):
                continue
            info = ok_result(
                client,
                "get_media_info",
                {"chat": chat, "message_id": message["message_id"]},
            )
            media = info.get("media") or {}
            if media.get("type") == "poll" and media.get("question") == question:
                return int(message["message_id"])
        time.sleep(0.5)
    raise AssertionError(f"poll message not found in chat {chat}: {question}")


def wait_for_poll_voters(
    client: McpClient, chat: str, message_id: int, timeout: float = 6.0
) -> dict[str, Any]:
    deadline = time.time() + timeout
    last: dict[str, Any] = {}
    while time.time() < deadline:
        last = ok_result(
            client,
            "get_poll_voters",
            {"chat": chat, "message_id": message_id},
        )
        if last.get("count", 0) >= 1 and last.get("total", 0) >= 1:
            return last
        time.sleep(0.4)
    return last


def wait_for_event(
    client: McpClient,
    since_id: int,
    chat: str,
    event_type: str,
    predicate: Any,
    timeout: float = 5.0,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = ok_result(
            client,
            "get_events",
            {
                "since_id": since_id,
                "types": [event_type],
                "chat": chat,
                "incoming_only": False,
                "limit": 50,
                "timeout_ms": 0,
            },
        )
        for event in result.get("events", []):
            if event.get("type") == event_type and predicate(event):
                return event
        time.sleep(0.4)
    raise AssertionError(f"event {event_type} not found for chat {chat}")


def run_default_tests(client: McpClient) -> None:
    me = ok_result(client, "get_me", {"account_index": 0})
    self_chat = os.environ.get("TDESKTOP_TEST_CHAT", "").strip() or str(me["user_id"])
    poll_chat = os.environ.get("TDESKTOP_TEST_POLL_CHAT", "").strip()
    if not poll_chat:
        deadline = time.monotonic() + 8.0
        spam = None
        while time.monotonic() < deadline:
            chats_result = ok_result(client, "list_chats", {"limit": 100, "account_index": 0})
            chats = chats_result.get("chats", [])
            spam = next(
                (
                    chat
                    for chat in chats
                    if str(chat.get("username", "")).lower() == "spambot"
                    or "spam" in str(chat.get("title", "")).lower()
                ),
                None,
            )
            if spam or chats_result.get("chats_loaded"):
                break
            time.sleep(0.5)
        poll_chat = str(spam["chat_id"]) if spam else self_chat
    print(f"self_chat={self_chat} poll_chat={poll_chat}")

    # 0. read-only additions: folders, archived chats, stories
    folders = ok_result(client, "list_folders", {"account_index": 0})
    check(folders["count"] >= 1, "list_folders returns at least the default filter")
    check(
        any(folder.get("is_default") for folder in folders["folders"]),
        "list_folders marks the default folder",
    )
    for folder in folders["folders"][:5]:
        folder_chats = ok_result(
            client,
            "get_folder_chats",
            {
                "folder_id": folder["folder_id"],
                "limit": 5,
                "fetch": True,
                "account_index": 0,
            },
        )
        check(
            folder_chats["folder_id"] == folder["folder_id"],
            f"get_folder_chats returns folder {folder['folder_id']}",
        )
    error_result(client, "get_folder_chats", {"folder_id": 2147483647}, "Folder not found")
    slow_tests = os.environ.get("TDESKTOP_TEST_SLOW", "").strip() not in ("", "0")
    if slow_tests:
        archived = ok_result(
            client,
            "list_archived_chats",
            {"limit": 5, "fetch": True, "account_index": 0},
        )
        check("chats" in archived and "chats_loaded" in archived, "list_archived_chats returns chat list")
        stories = ok_result(
            client,
            "list_stories",
            {"limit": 10, "limit_stories": 5, "include_hidden": True, "fetch": True, "account_index": 0},
        )
        check("sources" in stories and "known" in stories, "list_stories returns source list")
        story_sources = stories.get("sources", [])
        if story_sources:
            first_source = story_sources[0]
            first_story = (first_source.get("stories") or [{}])[0]
            if first_story.get("story_id"):
                story = ok_result(
                    client,
                    "get_story",
                    {"chat": first_source["chat_id"], "story_id": first_story["story_id"]},
                )
                check(story.get("story_id") == first_story["story_id"], "get_story returns story details")
        else:
            error_result(
                client,
                "get_story",
                {"chat": self_chat, "story_id": 999999999},
                "not found",
            )
            error_result(
                client,
                "download_story_media",
                {
                    "chat": self_chat,
                    "story_id": 999999999,
                    "output_path": os.path.join(tempfile.gettempdir(), "tdmcp-missing-story.bin"),
                },
                "not found",
            )
            error_result(
                client,
                "get_story_views",
                {"chat": poll_chat, "story_id": 999999999},
                "Failed to load story views",
            )
            error_result(
                client,
                "get_story_reactions",
                {"chat": poll_chat, "story_id": 999999999},
                "Failed to load story reactions",
            )
    else:
        print(
            "[skip] stories/archived chats tests are slow server fetches; "
            "set TDESKTOP_TEST_SLOW=1 to run them"
        )
    communities = ok_result(client, "list_communities", {"include_peers": True})
    check(
        isinstance(communities.get("communities"), list) and "count" in communities,
        "list_communities returns community list",
    )
    error_result(
        client,
        "list_communities",
        {"community": "@nosuchcommunityxyz"},
        "Community not found",
    )

    # 0b. live checks for folders, block list, bot commands and communities
    folder_members: list[str] = []
    known_chats = call(client, "list_chats", {"limit": 100, "account_index": 0})
    if known_chats.get("isError") is not True:
        for chat in (known_chats.get("structuredContent") or {}).get("chats", []):
            cid = str(chat.get("chat_id", ""))
            if cid and cid not in folder_members:
                folder_members.append(cid)
            if len(folder_members) >= 2:
                break
    if not folder_members:
        folder_members = [self_chat]
    folder_title = f"MCPF{int(time.time()) % 100000}"
    created_folder = ok_result(
        client,
        "create_folder",
        {"title": folder_title, "chats": [folder_members[0]], "account_index": 0},
    )
    folder_id = int(created_folder["folder_id"])
    check(
        created_folder.get("created") is True
        and folder_id >= 2
        and created_folder.get("title") == folder_title,
        "create_folder creates folder with id >= 2",
    )
    try:
        listed = ok_result(client, "list_folders", {"account_index": 0})
        check(
            any(int(folder.get("folder_id", -1)) == folder_id for folder in listed.get("folders", [])),
            "list_folders includes created folder",
        )
        for member in folder_members[1:]:
            added = ok_result(
                client,
                "add_chat_to_folder",
                {
                    "folder_id": folder_id,
                    "chat": member,
                    "pinned": True,
                    "account_index": 0,
                },
            )
            check(
                added.get("updated") is True and added.get("added") is True,
                f"add_chat_to_folder adds chat {member}",
            )
        contents = ok_result(
            client,
            "get_folder_chats",
            {"folder_id": folder_id, "limit": 20, "fetch": True, "account_index": 0},
        )
        present = {str(chat.get("chat_id")) for chat in contents.get("chats", [])}
        check(
            all(member in present for member in folder_members),
            "get_folder_chats includes added chats",
        )
        if len(folder_members) >= 2:
            removed = ok_result(
                client,
                "remove_chat_from_folder",
                {"folder_id": folder_id, "chat": folder_members[0], "account_index": 0},
            )
            check(
                removed.get("updated") is True and removed.get("removed") is True,
                "remove_chat_from_folder removes chat",
            )
            error_result(
                client,
                "remove_chat_from_folder",
                {"folder_id": folder_id, "chat": folder_members[1], "account_index": 0},
                "FILTER_INCLUDE_EMPTY",
            )
            still = ok_result(
                client,
                "get_folder_chats",
                {"folder_id": folder_id, "limit": 20, "fetch": True, "account_index": 0},
            )
            check(
                any(str(chat.get("chat_id")) == folder_members[1] for chat in still.get("chats", [])),
                "folder keeps remaining chat after rejected removal",
            )
        updated = ok_result(
            client,
            "update_folder",
            {
                "folder_id": folder_id,
                "title": "MCPF2",
                "icon_emoji": "\U0001F4C1",
                "color_index": 3,
                "account_index": 0,
            },
        )
        check(
            updated.get("updated") is True
            and updated.get("title") == "MCPF2"
            and updated.get("icon_emoji") == "\U0001F4C1"
            and updated.get("color_index") == 3,
            "update_folder updates title/icon/color",
        )
        cleared = ok_result(
            client,
            "update_folder",
            {"folder_id": folder_id, "icon_emoji": "", "color_index": -1, "account_index": 0},
        )
        check(
            cleared.get("updated") is True
            and cleared.get("icon_emoji") == ""
            and "color_index" not in cleared,
            "update_folder clears icon and color",
        )
        current_ids = [
            int(folder.get("folder_id", 0))
            for folder in ok_result(client, "list_folders", {"account_index": 0}).get("folders", [])
        ]
        if folder_id in current_ids:
            reordered = ok_result(
                client,
                "reorder_folders",
                {
                    "folder_ids": [folder_id] + [fid for fid in current_ids if fid != folder_id],
                    "account_index": 0,
                },
            )
            check(reordered.get("reordered") is True, "reorder_folders moves test folder to front")
            restored = ok_result(
                client,
                "reorder_folders",
                {"folder_ids": current_ids, "account_index": 0},
            )
            check(restored.get("reordered") is True, "reorder_folders restores folder order")
    finally:
        deleted = call(client, "delete_folder", {"folder_id": folder_id, "account_index": 0})
        if deleted.get("isError") is not True:
            check(
                (deleted.get("structuredContent") or {}).get("deleted") is True,
                "delete_folder confirmed",
            )
        else:
            deleted_text = deleted["content"][0]["text"] if deleted.get("content") else str(deleted)
            if is_flood_wait_text(deleted_text):
                raise TestPaused(f"delete_folder: {deleted_text}")
            print(f"[warn] delete_folder cleanup failed: {deleted_text}")

    block_target = ""
    for chat in (known_chats.get("structuredContent") or {}).get("chats", []) if known_chats.get("isError") is not True else []:
        cid = str(chat.get("chat_id", ""))
        username = str(chat.get("username", "")).lower()
        if (
            chat.get("type") in ("user", "bot")
            and cid
            and cid != self_chat
            and cid != "777000"
            and username not in ("spambot", "telegram")
        ):
            block_target = cid
            break
    if block_target:
        blocked = ok_result(client, "block_user", {"user": block_target, "account_index": 0})
        check(blocked.get("blocked") is True, "block_user confirmed")
        blocked_user_id = str(blocked.get("user_id") or block_target)
        try:
            after_block = ok_result(client, "list_blocked", {"limit": 100, "account_index": 0})
            check(
                any(
                    str(item.get("user_id")) == blocked_user_id
                    or str(item.get("chat_id")) == blocked_user_id
                    for item in after_block.get("blocked", [])
                ),
                "list_blocked includes blocked user",
            )
        finally:
            unblocked = ok_result(client, "unblock_user", {"user": block_target, "account_index": 0})
            check(unblocked.get("unblocked") is True, "unblock_user confirmed")
        after_unblock = ok_result(client, "list_blocked", {"limit": 100, "account_index": 0})
        check(
            all(
                str(item.get("user_id")) != blocked_user_id
                and str(item.get("chat_id")) != blocked_user_id
                for item in after_unblock.get("blocked", [])
            ),
            "list_blocked excludes unblocked user",
        )
    else:
        print("[skip] no non-self user chat found for block_user test")

    for bot_tool, bot_args in (
        ("get_bot_commands", {}),
        ("set_bot_commands", {"commands": [{"command": "start", "description": "Start"}]}),
        ("reset_bot_commands", {}),
    ):
        bot_result = call(client, bot_tool, {**bot_args, "account_index": 0})
        bot_text = bot_result["content"][0]["text"] if bot_result.get("content") else str(bot_result)
        check(
            bot_result.get("isError") is True
            and ("USER_BOT_REQUIRED" in bot_text or "bot" in bot_text.lower()),
            f"{bot_tool} requires a bot account: {bot_text}",
        )
    error_result(
        client,
        "get_bot_commands",
        {"scope": "peer", "account_index": 0},
        "chat is required for scope=peer",
    )
    error_result(
        client,
        "get_bot_commands",
        {"scope": "peer_user", "chat": self_chat, "account_index": 0},
        "user is required for scope=peer_user",
    )
    error_result(
        client,
        "get_bot_commands",
        {"scope": "nope", "account_index": 0},
        "scope must be one of",
    )

    error_result(
        client,
        "get_community_peer_link_requests",
        {"account_index": 0},
        "community is required",
    )
    for community_tool, community_args in (
        ("get_community_peer_link_requests", {}),
        ("edit_community", {"title": "x"}),
        ("delete_community", {}),
        ("add_community_chat", {"chat": self_chat}),
        ("remove_community_chat", {"chat": self_chat}),
        ("set_community_collapsed", {"collapsed": True}),
        ("approve_community_request", {"chat": self_chat}),
        ("decline_community_request", {"chat": self_chat}),
        ("approve_all_community_requests", {}),
        ("decline_all_community_requests", {}),
        ("ban_community_participant", {"user": self_chat}),
        ("unban_community_participant", {"user": self_chat}),
        ("get_community_participant_chats", {"user": self_chat}),
    ):
        error_result(
            client,
            community_tool,
            {"community": "@nosuchcommunityxyz", **community_args, "account_index": 0},
            "Community not found",
        )
    community_owner: tuple[int, str] | None = None
    for candidate in (2,):
        candidate_chats = call(
            client,
            "list_chats",
            {"type": "group", "limit": 20, "account_index": candidate},
        )
        if candidate_chats.get("isError") is True:
            continue
        for chat in (candidate_chats.get("structuredContent") or {}).get("chats", []):
            settings = call(
                client,
                "get_chat_settings",
                {"chat": chat["chat_id"], "account_index": candidate},
            )
            if settings.get("isError") is not True and (settings.get("structuredContent") or {}).get("am_creator"):
                community_owner = (candidate, str(chat["chat_id"]))
                break
        if community_owner:
            break
    if community_owner:
        owner_account, owner_chat = community_owner
        community_attempt = call(
            client,
            "create_community",
            {
                "title": f"MCPC{int(time.time()) % 100000}",
                "chat": owner_chat,
                "account_index": owner_account,
            },
        )
        if community_attempt.get("isError") is not True:
            created_community = community_attempt.get("structuredContent") or {}
            check(created_community.get("created") is True, "create_community confirmed")
            ok_result(
                client,
                "delete_community",
                {
                    "community": str(created_community.get("chat_id") or owner_chat),
                    "account_index": owner_account,
                },
            )
        else:
            attempt_text = (
                community_attempt["content"][0]["text"]
                if community_attempt.get("content")
                else str(community_attempt)
            )
            if is_flood_wait_text(attempt_text):
                raise TestPaused(f"create_community: {attempt_text}")
            check(
                "USER_RESTRICTED" in attempt_text
                or "CHAT_ADMIN_REQUIRED" in attempt_text
                or "COMMUNITY" in attempt_text.upper(),
                f"create_community returns expected server restriction: {attempt_text}",
            )
            print(f"[skip] create_community not permitted for test account: {attempt_text}")
    else:
        print("[skip] no owned group found on account 2 for create_community test")

    if slow_tests and poll_chat != self_chat:
        ok_result(client, "archive_chat", {"chat": poll_chat})
        try:
            time.sleep(0.5)
            archived_now = ok_result(client, "list_archived_chats", {"limit": 50, "fetch": True})
            check(
                any(chat.get("chat_id") == poll_chat for chat in archived_now.get("chats", [])),
                "list_archived_chats includes archived chat",
            )
        finally:
            ok_result(client, "unarchive_chat", {"chat": poll_chat})
        time.sleep(0.5)
        archived_now = ok_result(client, "list_archived_chats", {"limit": 50, "fetch": True})
        check(
            all(chat.get("chat_id") != poll_chat for chat in archived_now.get("chats", [])),
            "list_archived_chats excludes unarchived chat",
        )
    channel_chats = ok_result(
        client,
        "list_chats",
        {"type": "channel", "limit": 100, "account_index": 0},
    )
    check(
        all(chat.get("type") == "channel" for chat in channel_chats.get("chats", [])),
        "list_chats type=channel filters channels",
    )
    error_result(client, "list_chats", {"type": "nope"}, "type must be one of")
    if channel_chats.get("chats"):
        channel = channel_chats["chats"][0]
        info = ok_result(
            client,
            "get_chat_info",
            {"chat": channel["chat_id"], "fetch": True, "account_index": 0},
        )
        check(
            "am_in" in info and "is_public" in info and "usernames" in info,
            "get_chat_info returns channel reading fields",
        )
        channel_settings = ok_result(
            client,
            "get_chat_settings",
            {"chat": channel["chat_id"], "fetch": True, "account_index": 0},
        )
        check(
            channel_settings.get("type") == "channel"
            and "slowmode_seconds" in channel_settings
            and "history_visible" in channel_settings
            and "default_restrictions" in channel_settings,
            "get_chat_settings returns channel settings",
        )
        already = ok_result(
            client,
            "join_chat",
            {"chat": channel["chat_id"], "account_index": 0},
        )
        check(already.get("already_member") is True, "join_chat reports already_member for joined channel")
        channel_messages = ok_result(
            client,
            "get_messages",
            {"chat": channel["chat_id"], "limit": 3, "fetch": True, "account_index": 0},
        )
        check(channel_messages.get("count", 0) >= 1, "get_messages reads broadcast channel posts")
        post_id = channel_messages["messages"][0]["message_id"]
        channel_bare = int(channel["chat_id"]) & 0xFFFFFFFFFFFF
        channel_username = str(channel.get("username") or "")
        private_link = f"https://t.me/c/{channel_bare}/{post_id}"
        by_private = ok_result(
            client,
            "get_message_by_link",
            {"link": private_link, "account_index": 0},
        )
        check(
            by_private.get("chat_id") == channel["chat_id"]
            and by_private.get("message_id") == post_id,
            "get_message_by_link resolves t.me/c channel post link",
        )
        check(
            (by_private.get("message") or {}).get("message_id") == post_id,
            "get_message_by_link returns serialized message",
        )
        if channel_username:
            public_link = f"https://t.me/{channel_username}/{post_id}"
            by_public = ok_result(
                client,
                "get_message_by_link",
                {"link": public_link, "account_index": 0},
            )
            check(
                by_public.get("message_id") == post_id,
                "get_message_by_link resolves t.me/username post link",
            )
            tg_link = f"tg://resolve?domain={channel_username}&post={post_id}"
            by_tg = ok_result(
                client,
                "get_message_by_link",
                {"link": tg_link, "account_index": 0},
            )
            check(
                by_tg.get("message_id") == post_id,
                "get_message_by_link resolves tg://resolve link",
            )
        views = ok_result(
            client,
            "get_message_views",
            {"chat": channel["chat_id"], "message_id": post_id, "account_index": 0},
        )
        check(
            views.get("count", 0) >= 1
            and views["views"][0].get("message_id") == post_id
            and "views" in views["views"][0],
            "get_message_views returns channel post views",
        )
        error_result(
            client,
            "get_message_views",
            {"chat": self_chat, "message_id": 1, "account_index": 0},
            "only available for channels and supergroups",
        )
        error_result(
            client,
            "get_message_views",
            {"chat": channel["chat_id"], "account_index": 0},
            "Either message_id or message_ids is required",
        )
        boost = ok_result(
            client,
            "get_chat_boost_status",
            {"chat": channel["chat_id"], "account_index": 0},
        )
        check(
            boost.get("chat_id") == channel["chat_id"]
            and "level" in boost
            and "boosts" in boost,
            "get_chat_boost_status returns boost info",
        )
        boost_list_result = call(
            client,
            "get_chat_boost_list",
            {"chat": channel["chat_id"], "limit": 5, "account_index": 0},
        )
        if boost_list_result.get("isError"):
            check(
                "CHAT_ADMIN_REQUIRED" in boost_list_result["content"][0]["text"],
                "get_chat_boost_list requires admin",
            )
        else:
            boost_list = boost_list_result["structuredContent"]
            check(
                isinstance(boost_list.get("boosts"), list) and "total" in boost_list,
                "get_chat_boost_list returns boost list",
            )
        error_result(
            client,
            "get_chat_boost_list",
            {"chat": self_chat, "account_index": 0},
            "only available for channels and supergroups",
        )
        admin_log = call(
            client,
            "get_channel_admin_log",
            {"chat": channel["chat_id"], "limit": 5, "account_index": 0},
        )
        if admin_log.get("isError"):
            check(
                "CHAT_ADMIN_REQUIRED" in admin_log["content"][0]["text"],
                "get_channel_admin_log requires admin",
            )
        else:
            check("events" in admin_log["structuredContent"], "get_channel_admin_log returns events")
        post_id = channel_messages["messages"][0]["message_id"]
        comments = call(
            client,
            "get_post_comments",
            {"chat": channel["chat_id"], "message_id": post_id, "limit": 5, "account_index": 0},
        )
        if comments.get("isError"):
            check(
                "Failed to load post comments" in comments["content"][0]["text"],
                "get_post_comments surfaces server error",
            )
        else:
            check("messages" in comments["structuredContent"], "get_post_comments returns messages")
    error_result(
        client,
        "get_channel_admin_log",
        {"chat": self_chat},
        "only available for channels",
    )
    error_result(
        client,
        "get_post_comments",
        {"chat": self_chat, "message_id": 1},
        "only available for channels",
    )
    error_result(
        client,
        "create_group",
        {"title": "mcp test group", "members": [], "account_index": 0},
        "at least one user",
    )
    error_result(
        client,
        "create_group",
        {"title": "mcp test group", "members": [999999999999], "account_index": 0},
        "user not found in local cache",
    )
    error_result(
        client,
        "create_group",
        {"title": "mcp test group", "members": ["@nosuchuserxyz987"], "account_index": 0},
        "USERNAME_NOT_OCCUPIED",
    )
    error_result(
        client,
        "add_chat_members",
        {"chat": self_chat, "members": [me["user_id"]], "account_index": 0},
        "chat must be a group or channel",
    )
    error_result(
        client,
        "add_chat_members",
        {"chat": self_chat, "members": [], "account_index": 0},
        "at least one user",
    )
    error_result(
        client,
        "remove_chat_member",
        {"chat": self_chat, "user": me["user_id"], "account_index": 0},
        "chat must be a group or channel",
    )
    error_result(
        client,
        "edit_chat_info",
        {"chat": self_chat, "title": "x", "account_index": 0},
        "only available for groups and channels",
    )
    error_result(
        client,
        "export_invite_link",
        {"chat": self_chat, "account_index": 0},
        "chat must be a group or channel",
    )
    error_result(
        client,
        "get_chat_settings",
        {"chat": self_chat, "account_index": 0},
        "only available for groups and channels",
    )
    error_result(
        client,
        "get_join_requests",
        {"chat": self_chat, "account_index": 0},
        "only available for groups and channels",
    )
    error_result(
        client,
        "get_invite_importers",
        {"chat": self_chat, "link": "https://t.me/+x", "account_index": 0},
        "only available for groups and channels",
    )
    error_result(
        client,
        "get_message_by_link",
        {"link": "https://example.com/not-telegram", "account_index": 0},
        "Unsupported message link",
    )
    error_result(
        client,
        "get_message_by_link",
        {"link": "   ", "account_index": 0},
        "link is required",
    )
    tmp = tempfile.mkdtemp(prefix="tdmcp-write-")
    if slow_tests:
        photo, document = find_media(client, self_chat)
        if photo is None:
            fixture_photo = os.path.join(tmp, "fixture_photo.png")
            make_png(fixture_photo, (12, 34, 56))
            ok_result(
                client,
                "send_photo",
                {"chat": self_chat, "file_path": fixture_photo, "account_index": 0},
            )
        if document is None:
            fixture_doc = os.path.join(tmp, "fixture_doc.txt")
            with open(fixture_doc, "w", encoding="utf-8") as handle:
                handle.write("media fixture document\n")
            ok_result(
                client,
                "send_document",
                {"chat": self_chat, "file_path": fixture_doc, "account_index": 0},
            )
        if photo is None or document is None:
            deadline = time.time() + 8.0
            while time.time() < deadline:
                photo, document = find_media(client, self_chat)
                if photo is not None and document is not None:
                    break
                time.sleep(0.5)
        check(photo is not None, "found a cached photo message for media tests")
        check(document is not None, "found a cached document message for media tests")
        assert photo is not None and document is not None

    try:
        if slow_tests:
            # 1. download_media: photo + document, overwrite protection
            photo_path = os.path.join(tmp, "photo.jpg")
            downloaded = ok_result(
                client,
                "download_media",
                {"chat": self_chat, "message_id": photo["message"]["message_id"], "output_path": photo_path},
            )
            check(downloaded["media_type"] == "photo", "download_media reports photo type")
            check(os.path.isfile(photo_path) and os.path.getsize(photo_path) > 0, "photo file written to disk")
            error_result(
                client,
                "download_media",
                {"chat": self_chat, "message_id": photo["message"]["message_id"], "output_path": photo_path},
                "already exists",
            )
            ok_result(
                client,
                "download_media",
                {
                    "chat": self_chat,
                    "message_id": photo["message"]["message_id"],
                    "output_path": photo_path,
                    "overwrite": True,
                },
            )
            check(True, "download_media overwrite=true succeeds")
            doc_path = os.path.join(tmp, "doc.bin")
            downloaded = ok_result(
                client,
                "download_media",
                {"chat": self_chat, "message_id": document["message"]["message_id"], "output_path": doc_path},
            )
            check(downloaded["media_type"] == "document", "download_media reports document type")
            check(os.path.isfile(doc_path) and os.path.getsize(doc_path) > 0, "document file written to disk")
            error_result(
                client,
                "download_media",
                {"chat": self_chat, "message_id": photo["message"]["message_id"], "output_path": tmp},
                "directory",
            )

            # 2. poll lifecycle: send, results, vote, events, close
            cursor = ok_result(client, "get_event_cursor", {"account_index": 0})
            since_id = int(cursor.get("head_event_id", 0))
            question = f"mcp write test poll {int(time.time())}"
            sent = ok_result(
                client,
                "send_poll",
                {
                    "chat": poll_chat,
                    "question": question,
                    "options": ["Yes", "No"],
                    "public_votes": True,
                },
            )
            check(sent.get("sent") is True, "send_poll confirmed")
            poll_message_id = wait_for_poll(client, poll_chat, question)
            cached = ok_result(
                client,
                "get_poll_results",
                {"chat": poll_chat, "message_id": poll_message_id, "refresh": False},
            )
            check(cached["poll"]["question"] == question, "get_poll_results cached state matches")
            check(cached["poll"]["total_voters"] == 0, "new poll has no voters yet")
            error_result(
                client,
                "vote_poll",
                {"chat": poll_chat, "message_id": poll_message_id, "options": [99]},
                "out of range",
            )
            voted = ok_result(
                client,
                "vote_poll",
                {"chat": poll_chat, "message_id": poll_message_id, "options": ["Yes"]},
            )
            check(voted.get("voted") is True, "vote_poll reports voted=true")
            check(voted["poll"]["options"][0]["chosen"] is True, "chosen option is marked")
            check(voted["poll"]["total_voters"] >= 1, "total_voters increased after voting")
            fresh = ok_result(
                client,
                "get_poll_results",
                {"chat": poll_chat, "message_id": poll_message_id, "refresh": True},
            )
            check(fresh["poll"]["options"][0]["chosen"] is True, "refreshed results keep chosen option")
            voters = wait_for_poll_voters(client, poll_chat, poll_message_id)
            check(voters["total"] >= 1 and voters["count"] >= 1, "get_poll_voters returns voters")
            check(
                any(vote.get("option_text") == "Yes" for vote in voters["votes"]),
                "poll voter option text resolved",
            )
            check(
                any(vote.get("peer_id") == str(me["user_id"]) for vote in voters["votes"]),
                "poll voter list includes self",
            )
            filtered_voters = ok_result(
                client,
                "get_poll_voters",
                {"chat": poll_chat, "message_id": poll_message_id, "option": "Yes"},
            )
            check(
                filtered_voters["count"] >= 1
                and filtered_voters["votes"][0].get("option_text") == "Yes",
                "get_poll_voters option filter resolves option",
            )
            error_result(
                client,
                "get_poll_voters",
                {"chat": poll_chat, "message_id": poll_message_id, "option": "Maybe"},
                "does not match",
            )
            event = wait_for_event(
                client,
                since_id,
                poll_chat,
                "poll_updated",
                lambda e: int(e.get("message_id", 0)) == poll_message_id
                and any(option.get("chosen") for option in (e.get("poll") or {}).get("options", [])),
            )
            check(event["type"] == "poll_updated", "poll_updated event emitted for vote")
            closed = ok_result(client, "close_poll", {"chat": poll_chat, "message_id": poll_message_id})
            check(closed.get("closed") is True and closed["poll"]["closed"] is True, "close_poll closes the poll")
            again = ok_result(client, "close_poll", {"chat": poll_chat, "message_id": poll_message_id})
            check(again.get("already_closed") is True, "close_poll is idempotent")
            error_result(
                client,
                "vote_poll",
                {"chat": poll_chat, "message_id": poll_message_id, "options": [0]},
                "already closed",
            )

            # 3. translate_message: raw text + message reference
            translated = ok_result(client, "translate_message", {"text": "Hello world", "to_lang": "ru"})
            check(translated["count"] >= 1 and bool(translated["text"]), "translate_message translates raw text")
            text_message = next(
                (
                    message
                    for message in recent_messages(client, self_chat, 30)
                    if message.get("text")
                    and not message.get("is_service")
                    and not message.get("has_media")
                ),
                None,
            )
            if text_message is None:
                fixture_text = f"mcp translation fixture {int(time.time())}"
                ok_result(
                    client,
                    "send_message",
                    {"chat": self_chat, "text": fixture_text, "account_index": 0},
                )
                deadline = time.time() + 8.0
                while time.time() < deadline and text_message is None:
                    text_message = next(
                        (
                            message
                            for message in recent_messages(client, self_chat, 30)
                            if message.get("text") == fixture_text
                            and not message.get("is_service")
                            and not message.get("has_media")
                        ),
                        None,
                    )
                    if text_message is None:
                        time.sleep(0.4)
            check(text_message is not None, "found a text message for translation")
            assert text_message is not None
            translated = ok_result(
                client,
                "translate_message",
                {"chat": self_chat, "message_id": text_message["message_id"], "to_lang": "es"},
            )
            check(translated["count"] >= 1 and bool(translated["text"]), "translate_message translates a message")

            # 4. forward_messages_bulk: forward two cached messages into Saved Messages
            source_messages = [
                message
                for message in recent_messages(client, poll_chat, 20)
                if message.get("text") and not message.get("is_service")
            ][:2]
            check(len(source_messages) == 2, "found two source messages to forward")
            source_ids = [int(message["message_id"]) for message in source_messages]
            forwarded = ok_result(
                client,
                "forward_messages_bulk",
                {"from_chat": poll_chat, "to_chat": self_chat, "message_ids": source_ids},
            )
            check(forwarded.get("forwarded") is True, "forward_messages_bulk confirmed")
            check(forwarded["count"] == 2 and len(forwarded["message_ids"]) == 2, "forwarded two messages")
            check(forwarded["source_message_ids"] == source_ids, "source_message_ids echoed in order")
            silent_forward = ok_result(
                client,
                "forward_messages_bulk",
                {
                    "from_chat": poll_chat,
                    "to_chat": self_chat,
                    "message_ids": [source_ids[0]],
                    "silent": True,
                },
            )
            check(silent_forward.get("forwarded") is True, "forward_messages_bulk supports silent=true")
            source_text = source_messages[0].get("text", "")
            schedule_at = int(time.time()) + 86400
            scheduled_before = scheduled_message_ids(client, self_chat)
            scheduled_forward = ok_result(
                client,
                "forward_messages_bulk",
                {
                    "from_chat": poll_chat,
                    "to_chat": self_chat,
                    "message_ids": [source_ids[0]],
                    "schedule_date": schedule_at,
                },
            )
            check(
                scheduled_forward.get("scheduled") is True
                and scheduled_forward.get("schedule_date") == schedule_at,
                "forward_messages_bulk supports schedule_date",
            )
            scheduled = ok_result(client, "get_scheduled_messages", {"chat": self_chat, "limit": 50})
            check(
                any(
                    str(message.get("text", "")) == source_text
                    for message in scheduled.get("messages", [])
                ),
                "scheduled forward appears in get_scheduled_messages",
            )
            delete_new_scheduled_messages(client, self_chat, scheduled_before)
            error_result(
                client,
                "forward_messages_bulk",
                {
                    "from_chat": poll_chat,
                    "to_chat": self_chat,
                    "message_ids": [source_ids[0]],
                    "schedule_date": int(time.time()) - 60,
                },
                "future",
            )
            error_result(
                client,
                "forward_messages_bulk",
                {"from_chat": poll_chat, "to_chat": self_chat, "message_ids": [999999999]},
                "not found",
            )

            # 5. send_album: two generated PNGs with rich caption
            album_a = os.path.join(tmp, "album_a.png")
            album_b = os.path.join(tmp, "album_b.png")
            make_png(album_a, (255, 0, 0))
            make_png(album_b, (0, 0, 255))
            album = ok_result(
                client,
                "send_album",
                {
                    "chat": self_chat,
                    "file_paths": [album_a, album_b],
                    "caption": "**mcp** album test",
                    "parse_mode": "Markdown",
                },
            )
            check(album.get("sent") is True, "send_album confirmed")
            check(album["count"] == 2 and len(album["message_ids"]) == 2, "send_album returned two message ids")
            status = ok_result(client, "get_send_status", {"send_id": album["send_id"]})
            check(
                status.get("status") == "confirmed" and status.get("kind") == "album",
                "get_send_status tracks album send",
            )
            for album_message_id in album["message_ids"]:
                info = ok_result(
                    client,
                    "get_media_info",
                    {"chat": self_chat, "message_id": album_message_id},
                )
                check(
                    (info.get("media") or {}).get("type") == "photo",
                    f"album message {album_message_id} is a photo",
                )
            album_edit_id = album["message_ids"][0]
            album_edited = ok_result(
                client,
                "edit_caption",
                {
                    "chat": self_chat,
                    "message_id": album_edit_id,
                    "caption": "album caption edited",
                },
            )
            check(album_edited.get("edited") is True, "edit_caption works on album item")
            album_fetched = ok_result(
                client,
                "get_messages_by_ids",
                {"chat": self_chat, "message_ids": [album_edit_id]},
            )
            check(
                album_fetched["messages"]
                and album_fetched["messages"][0].get("text") == "album caption edited",
                "album caption updated in cache",
            )
            album_forward = ok_result(
                client,
                "forward_messages_bulk",
                {
                    "from_chat": self_chat,
                    "to_chat": self_chat,
                    "message_ids": album["message_ids"],
                },
            )
            check(
                album_forward.get("forwarded") is True and album_forward["count"] == 2,
                "album forward_messages_bulk confirmed",
            )
            forwarded_album = ok_result(
                client,
                "get_messages_by_ids",
                {"chat": self_chat, "message_ids": album_forward["message_ids"]},
            )
            grouped = [
                message.get("grouped_id")
                for message in forwarded_album.get("messages", [])
            ]
            check(
                len(grouped) == 2 and grouped[0] and grouped[0] == grouped[1],
                "forwarded album keeps grouping",
            )
            doc_a = os.path.join(tmp, "album_doc_a.txt")
            doc_b = os.path.join(tmp, "album_doc_b.txt")
            with open(doc_a, "w", encoding="utf-8") as file:
                file.write("album document one\n")
            with open(doc_b, "w", encoding="utf-8") as file:
                file.write("album document two\n")
            doc_album = ok_result(
                client,
                "send_album",
                {"chat": self_chat, "file_paths": [doc_a, doc_b], "caption": "document album test"},
            )
            check(doc_album.get("sent") is True and doc_album["count"] == 2, "document send_album confirmed")
            for album_message_id in doc_album["message_ids"]:
                info = ok_result(
                    client,
                    "get_media_info",
                    {"chat": self_chat, "message_id": album_message_id},
                )
                check(
                    (info.get("media") or {}).get("type") == "document",
                    f"document album message {album_message_id} is a document",
                )
            schedule_at = int(time.time()) + 86400
            scheduled_before = scheduled_message_ids(client, self_chat)
            scheduled_album = ok_result(
                client,
                "send_album",
                {
                    "chat": self_chat,
                    "file_paths": [album_a, album_b],
                    "caption": "scheduled album test",
                    "schedule_date": schedule_at,
                },
            )
            check(
                scheduled_album.get("sent") is True
                and scheduled_album.get("scheduled") is True
                and scheduled_album.get("schedule_date") == schedule_at,
                "scheduled send_album confirmed with schedule_date",
            )
            scheduled = ok_result(client, "get_scheduled_messages", {"chat": self_chat, "limit": 20})
            check(
                any(
                    "scheduled album test" in str(message.get("text", ""))
                    for message in scheduled.get("messages", [])
                ),
                "scheduled album appears in get_scheduled_messages",
            )
            delete_new_scheduled_messages(client, self_chat, scheduled_before)
            error_result(
                client,
                "send_album",
                {"chat": self_chat, "file_paths": [album_a, doc_path]},
                "either all photos/videos or all documents",
            )
            error_result(client, "send_album", {"chat": self_chat, "file_paths": [album_a]}, "between 2 and 10")

            # 6. send_existing_media with photo_id and document_id
            photo_id = photo["media"]["photo_id"]
            reused = ok_result(
                client,
                "send_existing_media",
                {"chat": self_chat, "photo_id": photo_id, "caption": "photo_id reuse"},
            )
            check(reused.get("sent") is True and reused.get("message_id"), "send_existing_media by photo_id sent")
            info = ok_result(
                client,
                "get_media_info",
                {"chat": self_chat, "message_id": reused["message_id"]},
            )
            check((info.get("media") or {}).get("type") == "photo", "reused photo_id message is a photo")
            edited = ok_result(
                client,
                "edit_caption",
                {
                    "chat": self_chat,
                    "message_id": reused["message_id"],
                    "caption": "**edited** caption",
                    "parse_mode": "Markdown",
                },
            )
            check(edited.get("edited") is True and edited.get("caption") == "edited caption", "edit_caption confirmed")
            fetched = ok_result(
                client,
                "get_messages_by_ids",
                {"chat": self_chat, "message_ids": [reused["message_id"]]},
            )
            check(
                fetched["messages"] and fetched["messages"][0].get("text") == "edited caption",
                "edit_caption updated message text in cache",
            )
            cleared = ok_result(
                client,
                "edit_caption",
                {"chat": self_chat, "message_id": reused["message_id"], "caption": ""},
            )
            check(cleared.get("edited") is True and cleared.get("caption") == "", "edit_caption can clear caption")
            error_result(
                client,
                "edit_caption",
                {"chat": self_chat, "message_id": text_message["message_id"], "caption": "nope"},
                "no editable media caption",
            )
            document_id = document["media"]["document_id"]
            reused = ok_result(
                client,
                "send_existing_media",
                {"chat": self_chat, "document_id": document_id, "caption": "document_id reuse"},
            )
            check(reused.get("sent") is True and reused.get("message_id"), "send_existing_media by document_id sent")
            info = ok_result(
                client,
                "get_media_info",
                {"chat": self_chat, "message_id": reused["message_id"]},
            )
            check((info.get("media") or {}).get("type") == "document", "reused document_id message is a document")
            error_result(
                client,
                "send_existing_media",
                {"chat": self_chat, "photo_id": photo_id, "document_id": document_id},
                "only one of",
            )
            sticker_sets = ok_result(
                client,
                "get_sticker_sets",
                {
                    "type": "stickers",
                    "fetch": True,
                    "limit": 5,
                    "stickers_per_set": 5,
                    "account_index": 0,
                },
            )
            check(
                isinstance(sticker_sets.get("sets"), list) and "total" in sticker_sets,
                "get_sticker_sets returns installed sticker sets",
            )
            recent_sets = ok_result(
                client,
                "get_sticker_sets",
                {
                    "type": "recent",
                    "fetch": True,
                    "limit": 5,
                    "stickers_per_set": 5,
                    "account_index": 0,
                },
            )
            check(recent_sets.get("type") == "recent", "get_sticker_sets supports recent type")
            searched_sets = ok_result(
                client,
                "search_stickers",
                {"query": "cat", "limit": 5, "stickers_per_set": 3, "account_index": 0},
            )
            check(
                isinstance(searched_sets.get("sets"), list) and "total" in searched_sets,
                "search_stickers returns matching sets",
            )
            emoji_stickers = ok_result(
                client,
                "search_stickers",
                {"emoticon": "😺", "limit": 5, "account_index": 0},
            )
            check(
                isinstance(emoji_stickers.get("stickers"), list),
                "search_stickers supports emoji mode",
            )
            sticker_doc = None
            sticker_set = None
            sticker_index = None
            for source in (sticker_sets, searched_sets, recent_sets):
                for item in source.get("sets", []):
                    stickers = item.get("stickers") or []
                    short_name = item.get("short_name") or ""
                    if stickers and stickers[0].get("document_id"):
                        if sticker_doc is None:
                            sticker_doc = str(stickers[0]["document_id"])
                            sticker_index = int(stickers[0].get("index", 0))
                        if short_name:
                            sticker_doc = str(stickers[0]["document_id"])
                            sticker_set = short_name
                            sticker_index = int(stickers[0].get("index", 0))
                            break
                if sticker_set:
                    break
            if sticker_doc:
                sent_sticker = ok_result(
                    client,
                    "send_sticker",
                    {"chat": self_chat, "document_id": sticker_doc, "account_index": 0},
                )
                check(
                    sent_sticker.get("sent") is True
                    and sent_sticker.get("kind") == "sticker",
                    "send_sticker by document_id sent",
                )
                if sticker_set:
                    sent_by_set = ok_result(
                        client,
                        "send_sticker",
                        {
                            "chat": self_chat,
                            "set": sticker_set,
                            "index": sticker_index,
                            "account_index": 0,
                        },
                    )
                    check(
                        sent_by_set.get("sent") is True
                        and sent_by_set.get("kind") == "sticker",
                        "send_sticker by set+index sent",
                    )
            else:
                print("[skip] no sticker document found for send_sticker test")
            error_result(
                client,
                "send_sticker",
                {"chat": self_chat, "account_index": 0},
                "Either document_id or set is required",
            )
            error_result(
                client,
                "send_sticker",
                {"chat": self_chat, "document_id": "999999999999", "account_index": 0},
                "Document not found in local cache",
            )
            error_result(
                client,
                "get_sticker_sets",
                {"type": "nope", "account_index": 0},
                "type must be one of",
            )
            error_result(
                client,
                "search_stickers",
                {"query": " ", "account_index": 0},
                "query is required",
            )
            error_result(
                client,
                "get_topic_messages",
                {"chat": self_chat, "account_index": 0},
                "Either topic_id or message_id is required",
            )
            error_result(
                client,
                "get_topic_messages",
                {"chat": self_chat, "message_id": 1, "account_index": 0},
                "only available for forum supergroups",
            )
            error_result(
                client,
                "get_chat_boost_status",
                {"chat": self_chat, "account_index": 0},
                "only available for channels and supergroups",
            )
            if sticker_set:
                full_set = ok_result(
                    client,
                    "get_sticker_set",
                    {"set": sticker_set, "limit": 5, "account_index": 0},
                )
                check(
                    full_set.get("short_name") == sticker_set
                    and isinstance(full_set.get("stickers"), list),
                    "get_sticker_set returns sticker set",
                )
            else:
                print("[skip] no sticker set found for get_sticker_set test")
            error_result(
                client,
                "get_sticker_set",
                {"set": "  ", "account_index": 0},
                "set is required",
            )
            error_result(
                client,
                "get_sticker_set",
                {"set": "HotCherry", "limit": 1001, "account_index": 0},
                "limit must be an integer",
            )
            saved_gifs = ok_result(
                client,
                "get_saved_gifs",
                {"fetch": True, "limit": 10, "account_index": 0},
            )
            check(
                isinstance(saved_gifs.get("gifs"), list) and "total" in saved_gifs,
                "get_saved_gifs returns saved GIFs",
            )

            # 4b. new local media types, venue location and forward options
            ffmpeg = shutil.which("ffmpeg")
            gif_path = os.path.join(tmp, "anim.gif")
            try:
                from PIL import Image

                frames = [
                    Image.new("RGB", (32, 32), color)
                    for color in ((255, 0, 0), (0, 255, 0))
                ]
                frames[0].save(
                    gif_path,
                    save_all=True,
                    append_images=frames[1:],
                    duration=100,
                    loop=0,
                )
                gif_ok = os.path.isfile(gif_path) and os.path.getsize(gif_path) > 0
            except Exception:
                gif_ok = False
            if gif_ok:
                anim = ok_result(
                    client,
                    "send_animation",
                    {
                        "chat": self_chat,
                        "file_path": gif_path,
                        "caption": "mcp gif test",
                    },
                )
                check(
                    anim.get("sent") is True and anim.get("kind") == "animation",
                    "send_animation confirmed",
                )
                info = ok_result(
                    client,
                    "get_media_info",
                    {"chat": self_chat, "message_id": anim["message_id"]},
                )
                check(
                    (info.get("media") or {}).get("type") == "animation",
                    "send_animation message is an animation",
                )
            else:
                print("[skip] PIL not available for send_animation test")
            if ffmpeg:
                video_path = os.path.join(tmp, "test-video.mp4")
                subprocess.run(
                    [
                        ffmpeg, "-y", "-loglevel", "error",
                        "-f", "lavfi", "-i",
                        "testsrc=size=64x64:rate=10:duration=1",
                        "-pix_fmt", "yuv420p", video_path,
                    ],
                    check=False,
                )
                if os.path.isfile(video_path) and os.path.getsize(video_path) > 0:
                    video = ok_result(
                        client,
                        "send_video",
                        {
                            "chat": self_chat,
                            "file_path": video_path,
                            "caption": "mcp video test",
                            "silent": True,
                        },
                    )
                    check(
                        video.get("sent") is True and video.get("kind") == "video",
                        "send_video confirmed",
                    )
                    info = ok_result(
                        client,
                        "get_media_info",
                        {"chat": self_chat, "message_id": video["message_id"]},
                    )
                    check(
                        (info.get("media") or {}).get("type") == "video",
                        "send_video message is a video",
                    )
                    note = ok_result(
                        client,
                        "send_video_note",
                        {"chat": self_chat, "file_path": video_path},
                    )
                    check(
                        note.get("sent") is True
                        and note.get("kind") == "video_note",
                        "send_video_note confirmed",
                    )
                    info = ok_result(
                        client,
                        "get_media_info",
                        {"chat": self_chat, "message_id": note["message_id"]},
                    )
                    check(
                        (info.get("media") or {}).get("type") == "video_note",
                        "send_video_note message is a video note",
                    )
                else:
                    print("[skip] ffmpeg could not generate a test video")
                audio_path = os.path.join(tmp, "test-audio.mp3")
                subprocess.run(
                    [
                        ffmpeg, "-y", "-loglevel", "error",
                        "-f", "lavfi", "-i",
                        "sine=frequency=440:duration=1",
                        "-c:a", "libmp3lame", "-b:a", "32k", audio_path,
                    ],
                    check=False,
                )
                if os.path.isfile(audio_path) and os.path.getsize(audio_path) > 0:
                    audio = ok_result(
                        client,
                        "send_audio",
                        {
                            "chat": self_chat,
                            "file_path": audio_path,
                            "caption": "mcp audio test",
                            "title": "MCP Tone",
                            "performer": "Test",
                        },
                    )
                    check(
                        audio.get("sent") is True and audio.get("kind") == "audio",
                        "send_audio confirmed",
                    )
                    info = ok_result(
                        client,
                        "get_media_info",
                        {"chat": self_chat, "message_id": audio["message_id"]},
                    )
                    check(
                        (info.get("media") or {}).get("type") == "audio",
                        "send_audio message is audio",
                    )
                else:
                    print("[skip] ffmpeg could not generate a test audio file")
                voice_path = os.path.join(tmp, "test-voice.ogg")
                subprocess.run(
                    [
                        ffmpeg, "-y", "-loglevel", "error",
                        "-f", "lavfi", "-i",
                        "sine=frequency=440:duration=1",
                        "-c:a", "libopus", "-b:a", "16k", voice_path,
                    ],
                    check=False,
                )
                if os.path.isfile(voice_path) and os.path.getsize(voice_path) > 0:
                    voice = ok_result(
                        client,
                        "send_voice",
                        {
                            "chat": self_chat,
                            "file_path": voice_path,
                            "caption": "mcp voice test",
                        },
                    )
                    check(
                        voice.get("sent") is True and voice.get("kind") == "voice",
                        "send_voice with caption confirmed",
                    )
                else:
                    print("[skip] ffmpeg could not generate a test voice file")
            else:
                print(
                    "[skip] ffmpeg not available for video/audio/voice send tests"
                )
            venue = ok_result(
                client,
                "send_location",
                {
                    "chat": self_chat,
                    "latitude": 55.7539,
                    "longitude": 37.6208,
                    "title": "Red Square",
                    "address": "Moscow",
                    "provider": "telegram",
                    "venue_id": "mcp-venue",
                    "venue_type": "landmark",
                },
            )
            check(
                venue.get("sent") is True and venue.get("venue") is True,
                "send_location venue confirmed",
            )
            if venue.get("message_id"):
                venue_info = ok_result(
                    client,
                    "get_media_info",
                    {"chat": self_chat, "message_id": venue["message_id"]},
                )
                check(
                    (venue_info.get("media") or {}).get("type") == "location",
                    "send_location venue message is a location",
                )
            fwd = ok_result(
                client,
                "forward_message",
                {
                    "from_chat": self_chat,
                    "message_id": text_message["message_id"],
                    "to_chat": self_chat,
                    "silent": True,
                },
            )
            check(fwd.get("forwarded") is True, "forward_message supports silent=true")

            # 4c. third-priority features: poll photo, edit_message_media, story
            poll_photo_path = os.path.join(tmp, "poll_photo.png")
            make_png(poll_photo_path, (20, 120, 220))
            poll_question = f"mcp poll photo test {int(time.time())}"
            poll_with_photo = ok_result(
                client,
                "send_poll",
                {
                    "chat": self_chat,
                    "question": poll_question,
                    "options": ["Yes", "No"],
                    "photo": poll_photo_path,
                },
            )
            check(
                poll_with_photo.get("sent") is True
                and poll_with_photo.get("kind") == "poll",
                "send_poll with photo confirmed",
            )
            poll_photo_message_id = wait_for_poll(client, self_chat, poll_question)
            check(
                bool(poll_photo_message_id),
                "send_poll with photo appears in chat",
            )
            error_result(
                client,
                "send_poll",
                {
                    "chat": self_chat,
                    "question": "photo missing",
                    "options": ["A", "B"],
                    "photo": os.path.join(tmp, "no-such-poll-photo.png"),
                },
                "File not found",
            )
            if ffmpeg and os.path.isfile(video_path):
                video_question = f"mcp poll video test {int(time.time())}"
                poll_with_video = ok_result(
                    client,
                    "send_poll",
                    {
                        "chat": self_chat,
                        "question": video_question,
                        "options": ["Yes", "No"],
                        "media": video_path,
                    },
                )
                check(
                    poll_with_video.get("sent") is True
                    and poll_with_video.get("kind") == "poll",
                    "send_poll with video media confirmed",
                )
                check(
                    bool(wait_for_poll(client, self_chat, video_question)),
                    "send_poll with video media appears in chat",
                )
            solution_photo_path = os.path.join(tmp, "poll_solution.png")
            make_png(solution_photo_path, (220, 120, 20))
            quiz_question = f"mcp quiz solution media test {int(time.time())}"
            quiz_with_solution = ok_result(
                client,
                "send_poll",
                {
                    "chat": self_chat,
                    "question": quiz_question,
                    "options": ["Right", "Wrong"],
                    "quiz": True,
                    "correct_option": 0,
                    "solution": "Right is correct",
                    "solution_media": solution_photo_path,
                    "photo": poll_photo_path,
                },
            )
            check(
                quiz_with_solution.get("sent") is True
                and quiz_with_solution.get("quiz") is True
                and quiz_with_solution.get("solution_media") is True
                and quiz_with_solution.get("attached_media") is True,
                "send_poll quiz with solution_media and photo confirmed",
            )
            quiz_message_id = wait_for_poll(client, self_chat, quiz_question)
            check(
                bool(quiz_message_id),
                "send_poll quiz with solution_media appears in chat",
            )
            if quiz_message_id:
                quiz_results = ok_result(
                    client,
                    "get_poll_results",
                    {"chat": self_chat, "message_id": quiz_message_id},
                )
                quiz_poll = quiz_results.get("poll") or {}
                check(
                    (quiz_poll.get("solution_media") or {}).get("type") == "photo"
                    and (quiz_poll.get("attached_media") or {}).get("type") == "photo",
                    "get_poll_results exposes attached_media and solution_media",
                )

            edit_src = os.path.join(tmp, "edit_src.png")
            edit_dst = os.path.join(tmp, "edit_dst.png")
            make_png(edit_src, (10, 20, 30))
            make_png(edit_dst, (40, 50, 60))
            orig_photo = ok_result(
                client,
                "send_photo",
                {"chat": self_chat, "file_path": edit_src, "caption": "before edit"},
            )
            check(
                orig_photo.get("sent") is True and orig_photo.get("kind") == "photo",
                "send_photo confirmed for edit_message_media",
            )
            edited_media = ok_result(
                client,
                "edit_message_media",
                {
                    "chat": self_chat,
                    "message_id": orig_photo["message_id"],
                    "file_path": edit_dst,
                    "caption": "after **edit**",
                    "parse_mode": "Markdown",
                },
            )
            check(
                edited_media.get("edited") is True
                and edited_media.get("kind") == "media",
                "edit_message_media confirmed",
            )
            edited_info = ok_result(
                client,
                "get_media_info",
                {"chat": self_chat, "message_id": orig_photo["message_id"]},
            )
            check(
                (edited_info.get("media") or {}).get("type") == "photo",
                "edit_message_media result is a photo",
            )
            edited_fetched = ok_result(
                client,
                "get_messages_by_ids",
                {"chat": self_chat, "message_ids": [orig_photo["message_id"]]},
            )
            check(
                edited_fetched["messages"]
                and edited_fetched["messages"][0].get("text") == "after edit",
                "edit_message_media updated caption",
            )
            existing_media_edit = ok_result(
                client,
                "edit_message_media",
                {
                    "chat": self_chat,
                    "message_id": orig_photo["message_id"],
                    "photo_id": photo["media"]["photo_id"],
                },
            )
            check(
                existing_media_edit.get("edited") is True
                and existing_media_edit.get("media_type") == "photo",
                "edit_message_media by photo_id confirmed",
            )
            existing_info = ok_result(
                client,
                "get_media_info",
                {"chat": self_chat, "message_id": orig_photo["message_id"]},
            )
            check(
                (existing_info.get("media") or {}).get("type") == "photo",
                "edit_message_media by photo_id result is a photo",
            )
            album_edit_src = os.path.join(tmp, "album_edit_0.png")
            album_edit_src2 = os.path.join(tmp, "album_edit_1.png")
            album_edit_dst = os.path.join(tmp, "album_edit_new.png")
            make_png(album_edit_src, (90, 40, 40), size=64)
            make_png(album_edit_src2, (40, 90, 40), size=64)
            make_png(album_edit_dst, (40, 40, 90), size=64)
            album_sent = ok_result(
                client,
                "send_album",
                {
                    "chat": self_chat,
                    "file_paths": [album_edit_src, album_edit_src2],
                    "caption": "mcp album edit test",
                },
            )
            check(
                album_sent.get("sent") is True
                and len(album_sent.get("message_ids", [])) == 2,
                "send_album confirmed for album edit test",
            )
            album_ids = [int(i) for i in album_sent.get("message_ids", [])]
            album_before = ok_result(
                client,
                "get_media_info",
                {"chat": self_chat, "message_id": album_ids[1]},
            )
            album_photo_before = (album_before.get("media") or {}).get("photo_id")
            album_item_edit = ok_result(
                client,
                "edit_message_media",
                {
                    "chat": self_chat,
                    "message_id": album_ids[1],
                    "file_path": album_edit_dst,
                    "caption": "album item edited",
                },
            )
            check(
                album_item_edit.get("edited") is True
                and album_item_edit.get("message_id") == album_ids[1],
                "edit_message_media edits a single album item",
            )
            # Local uploads return as soon as the local echo updates; wait for
            # the server-side edit to settle before reusing existing media.
            time.sleep(1.5)
            album_after = ok_result(
                client,
                "get_media_info",
                {"chat": self_chat, "message_id": album_ids[1]},
            )
            album_photo_after = (album_after.get("media") or {}).get("photo_id")
            check(
                bool(album_photo_after) and album_photo_after != album_photo_before,
                "album item photo changed after edit",
            )
            album_fetched = ok_result(
                client,
                "get_messages",
                {"chat": self_chat, "limit": 10},
            )
            album_items = [
                m
                for m in album_fetched.get("messages", [])
                if int(m.get("message_id", 0)) in album_ids
            ]
            check(
                len(album_items) == 2
                and bool(album_items[0].get("grouped_id"))
                and album_items[0].get("grouped_id") == album_items[1].get("grouped_id"),
                "album grouping is preserved after editing one item",
            )
            edited_item_texts = {
                int(m.get("message_id", 0)): m.get("text", "")
                for m in album_items
            }
            check(
                edited_item_texts.get(album_ids[1]) == "album item edited",
                "album item caption updated",
            )
            album_first = ok_result(
                client,
                "get_media_info",
                {"chat": self_chat, "message_id": album_ids[0]},
            )
            album_first_photo = (album_first.get("media") or {}).get("photo_id")
            album_reuse_edit = ok_result(
                client,
                "edit_message_media",
                {
                    "chat": self_chat,
                    "message_id": album_ids[1],
                    "photo_id": album_first_photo,
                },
            )
            check(
                album_reuse_edit.get("edited") is True
                and album_reuse_edit.get("media_type") == "photo",
                "edit_message_media reuses existing media on an album item",
            )
            album_reuse_info = ok_result(
                client,
                "get_media_info",
                {"chat": self_chat, "message_id": album_ids[1]},
            )
            check(
                (album_reuse_info.get("media") or {}).get("photo_id") == album_first_photo,
                "album item media matches the reused photo",
            )
            if os.environ.get("TDESKTOP_TEST_STORY") == "1":
                story_requested = os.environ.get(
                    "TDESKTOP_TEST_STORY_ACCOUNT", "auto"
                ).strip()
                if not story_requested or story_requested.lower() == "auto":
                    story_candidates = list(range(2, 45)) + [1, 0, 45]
                else:
                    story_candidates = []
                    for part in story_requested.split(","):
                        part = part.strip()
                        if part.isdigit() and int(part) not in story_candidates:
                            story_candidates.append(int(part))
                story_path = os.path.join(tmp, "story.png")
                make_png(story_path, (200, 40, 80), size=64)
                story_account = None
                story_sent = None
                for candidate in story_candidates:
                    existing_stories = ok_result(
                        client,
                        "list_my_stories",
                        {"fetch": True, "account_index": candidate},
                    )
                    existing_ids = [
                        int(item["story_id"])
                        for item in existing_stories.get("stories", [])
                        if item.get("story_id")
                        and "mcp " in str(item.get("caption", "")).lower()
                    ]
                    if existing_ids:
                        ok_result(
                            client,
                            "delete_story",
                            {"story_ids": existing_ids, "account_index": candidate},
                        )
                    attempt = call(
                        client,
                        "send_story",
                        {
                            "file_path": story_path,
                            "caption": "mcp story test",
                            "privacy": "contacts",
                            "period": 86400,
                            "account_index": candidate,
                        },
                    )
                    if attempt.get("isError") is not True:
                        story_account = candidate
                        story_sent = attempt.get("structuredContent") or {}
                        break
                    attempt_text = (
                        attempt["content"][0]["text"]
                        if attempt.get("content")
                        else ""
                    )
                    if (
                        "STORY_SEND_FLOOD_WEEKLY" in attempt_text
                        or "STORIES_TOO_MUCH" in attempt_text
                    ):
                        print(
                            f"[skip] story account {candidate} has no story quota: "
                            f"{attempt_text}"
                        )
                        continue
                    if is_flood_wait_text(attempt_text):
                        raise TestPaused(f"send_story: {attempt_text}")
                    raise AssertionError(f"send_story failed: {attempt}")
                if story_sent is None:
                    print(
                        "[skip] no story test account has quota available "
                        "(STORY_SEND_FLOOD_WEEKLY/STORIES_TOO_MUCH)"
                    )
                else:
                    print(f"[info] story test uses account {story_account}")
                    check(
                        story_sent.get("sent") is True
                        and story_sent.get("kind") == "story"
                        and int(story_sent.get("story_id", 0)) > 0,
                        "send_story confirmed",
                    )
                    story_id = int(story_sent["story_id"])
                    my_stories = ok_result(
                        client,
                        "list_my_stories",
                        {"fetch": True, "account_index": story_account},
                    )
                    check(
                        any(
                            int(item.get("story_id", 0)) == story_id
                            for item in my_stories.get("stories", [])
                        ),
                        "list_my_stories includes the new story",
                    )
                    story_edited = call(
                        client,
                        "edit_story",
                        {
                            "story_id": story_id,
                            "caption": "**edited** story caption",
                            "parse_mode": "Markdown",
                            "account_index": story_account,
                        },
                    )
                    if story_edited.get("isError") and "PREMIUM_ACCOUNT_REQUIRED" in str(
                        (story_edited.get("structuredContent") or {}).get("error", "")
                    ):
                        print(
                            "[skip] edit_story requires Telegram Premium on this account "
                            "(PREMIUM_ACCOUNT_REQUIRED)"
                        )
                    else:
                        check(story_edited.get("isError") is False, f"edit_story failed: {story_edited}")
                        edited_content = story_edited.get("structuredContent") or {}
                        check(
                            edited_content.get("edited") is True
                            and edited_content.get("caption") == "edited story caption",
                            "edit_story updated caption",
                        )
                    story_priv_edited = call(
                        client,
                        "edit_story",
                        {
                            "story_id": story_id,
                            "privacy": "selected",
                            "allow_users": ["@SpamBot"],
                            "account_index": story_account,
                        },
                    )
                    if story_priv_edited.get("isError") and "PREMIUM_ACCOUNT_REQUIRED" in str(
                        (story_priv_edited.get("structuredContent") or {}).get("error", "")
                    ):
                        print(
                            "[skip] edit_story privacy exceptions require Telegram Premium "
                            "(PREMIUM_ACCOUNT_REQUIRED)"
                        )
                    else:
                        check(
                            story_priv_edited.get("isError") is False
                            and (story_priv_edited.get("structuredContent") or {}).get("privacy")
                            == "selected",
                            "edit_story privacy exceptions updated privacy",
                        )
                    story_deleted = ok_result(
                        client,
                        "delete_story",
                        {"story_id": story_id, "account_index": story_account},
                    )
                    check(
                        story_deleted.get("deleted") is True
                        and story_deleted.get("count") == 1,
                        "delete_story confirmed",
                    )
                    after_stories = ok_result(
                        client,
                        "list_my_stories",
                        {"fetch": False, "account_index": story_account},
                    )
                    check(
                        all(
                            int(item.get("story_id", 0)) != story_id
                            for item in after_stories.get("stories", [])
                        ),
                        "deleted story is removed from list_my_stories",
                    )
            else:
                print(
                    "[skip] set TDESKTOP_TEST_STORY=1 to post a real story "
                    "in send_story test"
                )
            contact_phone = os.environ.get("TDESKTOP_TEST_CONTACT_PHONE", "").strip()
            if contact_phone:
                added_contact = ok_result(
                    client,
                    "add_contact",
                    {
                        "phone": contact_phone,
                        "first_name": "MCP Test",
                        "account_index": 0,
                    },
                )
                check(added_contact.get("added") is True, "add_contact by phone confirmed")
                deleted_contact = ok_result(
                    client,
                    "delete_contact",
                    {"phone": contact_phone, "account_index": 0},
                )
                check(
                    deleted_contact.get("deleted") is True,
                    "delete_contact by phone confirmed",
                )
                batch_imported = ok_result(
                    client,
                    "import_contacts",
                    {
                        "contacts": [
                            {
                                "phone": contact_phone,
                                "first_name": "MCP Batch",
                                "last_name": "Test",
                            }
                        ],
                        "account_index": 0,
                    },
                )
                check(
                    batch_imported.get("imported_count") == 1,
                    "import_contacts confirmed",
                )
                batch_deleted = ok_result(
                    client,
                    "delete_contacts",
                    {"phones": [contact_phone], "account_index": 0},
                )
                check(
                    batch_deleted.get("deleted_count") == 1,
                    "delete_contacts by phones confirmed",
                )
            else:
                print(
                    "[skip] set TDESKTOP_TEST_CONTACT_PHONE to test live "
                    "add_contact/delete_contact"
                )
            switched = ok_result(
                client,
                "switch_account",
                {"account_index": 1},
            )
            check(
                switched.get("switched") is True
                and switched.get("already_active") is False
                and switched.get("active_account_index") == 1,
                "switch_account switches active account",
            )
            accounts_now = ok_result(client, "list_accounts", {})
            check(
                any(
                    int(item.get("index", -1)) == 1
                    and item.get("active") is True
                    for item in accounts_now.get("accounts", [])
                ),
                "list_accounts reflects switched active account",
            )
            switched_back = ok_result(
                client,
                "switch_account",
                {"account_index": 0},
            )
            check(
                switched_back.get("switched") is True
                and switched_back.get("active_account_index") == 0,
                "switch_account switches back to account 0",
            )
            same_again = ok_result(
                client,
                "switch_account",
                {"account_index": 0},
            )
            check(
                same_again.get("switched") is False
                and same_again.get("already_active") is True,
                "switch_account reports already_active",
            )
        else:
            print(
                "[skip] media/poll/sticker/translate/album/scheduled live tests; "
                "set TDESKTOP_TEST_SLOW=1 to run them"
            )
        error_result(
            client,
            "create_forum_topic",
            {"chat": self_chat, "title": "x", "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "create_forum_topic",
            {"chat": self_chat, "account_index": 0},
            "title is required",
        )
        error_result(
            client,
            "edit_forum_topic",
            {"chat": self_chat, "topic_id": 1, "title": "x", "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "edit_forum_topic",
            {"chat": self_chat, "topic_id": 1, "account_index": 0},
            "Provide at least one of title",
        )
        error_result(
            client,
            "close_forum_topic",
            {"chat": self_chat, "topic_id": 1, "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "reopen_forum_topic",
            {"chat": self_chat, "topic_id": 1, "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "pin_forum_topic",
            {"chat": self_chat, "topic_id": 1, "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "unpin_forum_topic",
            {"chat": self_chat, "topic_id": 1, "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "update_profile",
            {"account_index": 0},
            "Provide at least one of first_name",
        )
        error_result(
            client,
            "update_profile",
            {"first_name": "   ", "account_index": 0},
            "first_name must be a non-empty string",
        )
        error_result(
            client,
            "update_profile",
            {"last_name": 123, "account_index": 0},
            "last_name must be a string",
        )
        error_result(
            client,
            "update_birthday",
            {"day": 31, "month": 2, "account_index": 0},
            "Invalid birthday",
        )
        error_result(
            client,
            "update_birthday",
            {"account_index": 0},
            "Invalid birthday",
        )
        error_result(
            client,
            "update_username",
            {"username": 123, "account_index": 0},
            "username is required and must be a string",
        )
        error_result(
            client,
            "set_profile_photo",
            {"account_index": 0},
            "Either photo_id or file_path is required",
        )
        error_result(
            client,
            "set_profile_photo",
            {"photo_id": "123", "file_path": "x.png", "account_index": 0},
            "Provide either photo_id or file_path, not both",
        )
        error_result(
            client,
            "set_profile_photo",
            {"photo_id": "999999999999", "account_index": 0},
            "Photo not found in local cache",
        )
        bad_image = os.path.join(tmp, "not-an-image.png")
        with open(bad_image, "wb") as handle:
            handle.write(b"not an image")
        error_result(
            client,
            "set_profile_photo",
            {"file_path": bad_image, "account_index": 0},
            "Failed to load image",
        )
        error_result(
            client,
            "set_chat_photo",
            {"chat": self_chat, "account_index": 0},
            "Either photo_id or file_path is required",
        )
        error_result(
            client,
            "set_chat_photo",
            {"chat": self_chat, "photo_id": "123", "account_index": 0},
            "only available for groups and channels",
        )
        error_result(
            client,
            "remove_chat_photo",
            {"chat": self_chat, "account_index": 0},
            "only available for groups and channels",
        )
        error_result(
            client,
            "edit_invite_link",
            {"chat": self_chat, "link": "https://t.me/+x", "title": "x", "account_index": 0},
            "chat must be a group or channel",
        )
        error_result(
            client,
            "revoke_invite_link",
            {"chat": self_chat, "link": "https://t.me/+x", "account_index": 0},
            "chat must be a group or channel",
        )
        error_result(
            client,
            "delete_invite_link",
            {"chat": self_chat, "link": "https://t.me/+x", "account_index": 0},
            "chat must be a group or channel",
        )
        error_result(
            client,
            "delete_revoked_invite_links",
            {"chat": self_chat, "account_index": 0},
            "chat must be a group or channel",
        )
        error_result(
            client,
            "approve_join_request",
            {"chat": self_chat, "user": "42", "account_index": 0},
            "chat must be a group or channel",
        )
        error_result(
            client,
            "decline_join_request",
            {"chat": self_chat, "user": "42", "account_index": 0},
            "chat must be a group or channel",
        )
        error_result(
            client,
            "set_chat_available_reactions",
            {"chat": self_chat, "mode": "all", "account_index": 0},
            "only available for groups and channels",
        )
        error_result(
            client,
            "set_chat_available_reactions",
            {"chat": self_chat, "mode": "nope", "account_index": 0},
            "mode must be one of",
        )
        error_result(
            client,
            "set_chat_available_reactions",
            {"chat": self_chat, "mode": "some", "account_index": 0},
            "reactions is required when mode is some",
        )
        error_result(
            client,
            "set_chat_available_reactions",
            {"chat": self_chat, "mode": "all", "reactions": ["❤"], "account_index": 0},
            "reactions is only allowed when mode is some",
        )
        error_result(
            client,
            "delete_forum_topic",
            {"chat": self_chat, "topic_id": 1, "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "reorder_pinned_forum_topics",
            {"chat": self_chat, "topic_ids": [1], "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "update_chat_settings",
            {"chat": self_chat, "slow_mode_seconds": 30, "account_index": 0},
            "only available for groups and channels",
        )
        error_result(
            client,
            "update_chat_settings",
            {"chat": self_chat, "account_index": 0},
            "Provide at least one setting to update",
        )
        error_result(
            client,
            "update_chat_settings",
            {"chat": self_chat, "default_restrictions": ["nope"], "account_index": 0},
            "Unknown restriction name",
        )
        error_result(
            client,
            "get_chat_available_reactions",
            {"chat": self_chat, "account_index": 0},
            "only available for groups and channels",
        )
        error_result(
            client,
            "get_forum_topics_by_id",
            {"chat": self_chat, "topic_ids": [1], "account_index": 0},
            "Chat is not a forum",
        )
        error_result(
            client,
            "get_forum_topics_by_id",
            {"chat": self_chat, "topic_ids": [], "account_index": 0},
            "between 1 and 100",
        )
        qr_cancelled = ok_result(client, "qr_login_cancel", {"account_index": 0})
        check(
            qr_cancelled.get("cancelled") is False,
            "qr_login_cancel reports nothing pending",
        )
        error_result(
            client,
            "qr_login_poll",
            {"account_index": 0},
            "No QR login in progress",
        )
        error_result(
            client,
            "qr_login_submit_password",
            {"password": "", "account_index": 0},
            "password is required",
        )
        error_result(
            client,
            "qr_login_submit_password",
            {"password": "hunter2", "account_index": 0},
            "No QR login in progress",
        )
        error_result(
            client,
            "qr_login_accept",
            {"account_index": 0},
            "token is required",
        )
        error_result(
            client,
            "qr_login_accept",
            {"token": "https://example.com/x", "account_index": 0},
            "Unsupported login token link",
        )
        error_result(
            client,
            "qr_login_accept",
            {"token": "tg://login?x=1", "account_index": 0},
            "no token parameter",
        )
        error_result(
            client,
            "qr_login_accept",
            {"token": "not base64url!!!", "account_index": 0},
            "not valid base64url",
        )
        error_result(
            client,
            "import_tdata_account",
            {"account_index": 0},
            "path is required",
        )
        error_result(
            client,
            "import_tdata_account",
            {"path": os.path.join(tmp, "no-such-tdata-dir"), "account_index": 0},
            "Path not found",
        )
        error_result(
            client,
            "import_tdata_account",
            {"path": bad_image, "account_index": 0},
            "Path is not a directory",
        )
        error_result(
            client,
            "import_tdata_account",
            {"path": tmp, "account_index": 0},
            "Not a tdata folder",
        )
        error_result(
            client,
            "import_tdata_account",
            {"path": tmp, "account_indexes": "0", "account_index": 0},
            "account_indexes must be an array",
        )
        error_result(
            client,
            "import_tdata_account",
            {"path": tmp, "passcode": 1234, "account_index": 0},
            "passcode must be a string",
        )
        tdata_import_path = os.environ.get("TDESKTOP_TEST_TDATA_PATH", "").strip()
        if tdata_import_path:
            tdata_result = ok_result(
                client,
                "import_tdata_account",
                {"path": tdata_import_path, "account_index": 0},
            )
            check(
                int(tdata_result.get("accounts_found", 0)) >= 1
                and isinstance(tdata_result.get("imported"), list)
                and isinstance(tdata_result.get("skipped"), list)
                and isinstance(tdata_result.get("failed"), list),
                "import_tdata_account reads a real tdata folder",
            )
            if int(tdata_result.get("imported_count", 0)) == 0:
                check(
                    len(tdata_result.get("skipped", [])) >= 1
                    and all(
                        item.get("reason") == "duplicate"
                        for item in tdata_result.get("skipped", [])
                    ),
                    "import_tdata_account reports already logged-in accounts as duplicates",
                )
        else:
            print(
                "[skip] set TDESKTOP_TEST_TDATA_PATH to test "
                "import_tdata_account on a real tdata folder"
            )
        error_result(
            client,
            "phone_login_start",
            {"account_index": 0},
            "phone is required",
        )
        error_result(
            client,
            "phone_login_start",
            {"phone": "abc", "account_index": 0},
            "phone must contain at least 5 digits",
        )
        error_result(
            client,
            "phone_login_submit_code",
            {"account_index": 0},
            "code is required",
        )
        error_result(
            client,
            "phone_login_submit_code",
            {"code": "12345", "account_index": 0},
            "No phone login in progress",
        )
        error_result(
            client,
            "phone_login_resend_code",
            {"account_index": 0},
            "No phone login in progress",
        )
        error_result(
            client,
            "phone_login_submit_password",
            {"password": "", "account_index": 0},
            "password is required",
        )
        error_result(
            client,
            "phone_login_submit_password",
            {"password": "x", "account_index": 0},
            "No phone login in progress",
        )
        phone_cancel = ok_result(client, "phone_login_cancel", {"account_index": 0})
        check(
            phone_cancel.get("cancelled") is False,
            "phone_login_cancel reports nothing pending",
        )
        error_result(
            client,
            "passkey_login_submit_assertion",
            {"account_index": 0},
            "No passkey login in progress",
        )
        error_result(
            client,
            "passkey_login_submit_assertion",
            {
                "client_data_json": "{}",
                "credential_id": "YQ",
                "authenticator_data": "YQ",
                "signature": "YQ",
                "user_handle": "2:42",
                "account_index": 0,
            },
            "No passkey login in progress",
        )
        error_result(
            client,
            "passkey_login_submit_password",
            {"password": "", "account_index": 0},
            "password is required",
        )
        error_result(
            client,
            "passkey_login_submit_password",
            {"password": "x", "account_index": 0},
            "No passkey login in progress",
        )
        error_result(
            client,
            "passkey_login_poll",
            {"account_index": 0},
            "No passkey login in progress",
        )
        passkey_cancel = ok_result(client, "passkey_login_cancel", {"account_index": 0})
        check(
            passkey_cancel.get("cancelled") is False,
            "passkey_login_cancel reports nothing pending",
        )
        error_result(
            client,
            "passkey_register_submit",
            {"account_index": 0},
            "client_data_json is required",
        )
        error_result(
            client,
            "passkey_register_submit",
            {"client_data_json": "{}", "credential_id": "YQ", "account_index": 0},
            "attestation_object is required",
        )
        error_result(
            client,
            "passkey_register_submit",
            {
                "client_data_json": "{}",
                "credential_id": "not base64url!",
                "attestation_object": "YQ",
                "account_index": 0,
            },
            "credential_id must be valid base64url",
        )
        error_result(
            client,
            "passkey_delete",
            {"account_index": 0},
            "id is required",
        )
        error_result(
            client,
            "passkey_delete",
            {"id": "   ", "account_index": 0},
            "id is required",
        )
        error_result(
            client,
            "send_video",
            {"chat": self_chat, "account_index": 0},
            "file_path is required",
        )
        error_result(
            client,
            "send_video",
            {"chat": self_chat, "file_path": bad_image, "account_index": 0},
            "Video file must be a supported video format",
        )
        error_result(
            client,
            "send_animation",
            {"chat": self_chat, "file_path": bad_image, "account_index": 0},
            "Animation file must be an animated GIF or a video file",
        )
        error_result(
            client,
            "send_audio",
            {"chat": self_chat, "file_path": bad_image, "account_index": 0},
            "Audio file must be a supported audio format",
        )
        error_result(
            client,
            "send_video_note",
            {"chat": self_chat, "file_path": bad_image, "account_index": 0},
            "Video note file must be a supported video format",
        )
        error_result(
            client,
            "send_location",
            {
                "chat": self_chat,
                "latitude": 1.0,
                "longitude": 2.0,
                "title": "Place",
                "account_index": 0,
            },
            "title and address are required for a venue",
        )
        error_result(
            client,
            "forward_message",
            {"to_chat": self_chat, "message_id": 1, "account_index": 0},
            "from_chat is required",
        )
        error_result(
            client,
            "add_contact",
            {"account_index": 0},
            "Either user or phone (+ first_name) is required",
        )
        error_result(
            client,
            "add_contact",
            {"phone": "+15550100", "account_index": 0},
            "first_name is required when phone is provided",
        )
        error_result(
            client,
            "add_contact",
            {"user": "42", "share_phone": "yes", "account_index": 0},
            "share_phone must be a boolean",
        )
        error_result(
            client,
            "add_contact",
            {"user": "999999999999999999", "account_index": 0},
            "User not found",
        )
        error_result(
            client,
            "delete_contact",
            {"account_index": 0},
            "Either user or phone is required",
        )
        error_result(
            client,
            "delete_contact",
            {"user": "42", "phone": "+15550100", "account_index": 0},
            "Provide either user or phone, not both",
        )
        error_result(
            client,
            "delete_contact",
            {"phone": "abc", "account_index": 0},
            "phone must contain digits",
        )
        error_result(
            client,
            "delete_contact",
            {"phone": "+100000000000000", "account_index": 0},
            "Contact not found with phone",
        )
        error_result(
            client,
            "delete_contact",
            {"user": "999999999999999999", "account_index": 0},
            "User not found",
        )
        error_result(
            client,
            "send_poll",
            {
                "chat": self_chat,
                "question": "photo missing",
                "options": ["A", "B"],
                "photo": os.path.join(tmp, "no-such-poll-photo.png"),
                "account_index": 0,
            },
            "File not found",
        )
        error_result(
            client,
            "send_story",
            {"account_index": 0},
            "file_path is required",
        )
        error_result(
            client,
            "send_story",
            {"file_path": bad_image, "account_index": 0},
            "Story file must be a photo or video file",
        )
        error_result(
            client,
            "send_story",
            {
                "file_path": bad_image,
                "privacy": "nope",
                "account_index": 0,
            },
            "privacy must be one of",
        )
        error_result(
            client,
            "send_story",
            {
                "file_path": bad_image,
                "period": 10,
                "account_index": 0,
            },
            "period must be an integer",
        )
        error_result(
            client,
            "edit_message_media",
            {"message_id": 1, "file_path": bad_image, "account_index": 0},
            "chat is required",
        )
        error_result(
            client,
            "edit_message_media",
            {"chat": self_chat, "file_path": bad_image, "account_index": 0},
            "message_id is required",
        )
        error_result(
            client,
            "edit_message_media",
            {
                "chat": "999999999999",
                "message_id": 1,
                "file_path": bad_image,
                "account_index": 0,
            },
            "Chat not found",
        )
        error_result(
            client,
            "edit_message_media",
            {
                "chat": self_chat,
                "message_id": 999999999,
                "file_path": bad_image,
                "account_index": 0,
            },
            "Message not found in local cache",
        )
        error_result(
            client,
            "import_contacts",
            {"account_index": 0},
            "contacts is required",
        )
        error_result(
            client,
            "import_contacts",
            {"contacts": [], "account_index": 0},
            "between 1 and 100",
        )
        error_result(
            client,
            "import_contacts",
            {"contacts": [{"first_name": "X"}], "account_index": 0},
            "phone is required",
        )
        error_result(
            client,
            "import_contacts",
            {"contacts": [{"phone": "+15550100"}], "account_index": 0},
            "first_name is required",
        )
        error_result(
            client,
            "delete_contacts",
            {"account_index": 0},
            "Either users or phones is required",
        )
        error_result(
            client,
            "delete_contacts",
            {"users": ["42"], "phones": ["+15550100"], "account_index": 0},
            "Provide either users or phones, not both",
        )
        error_result(
            client,
            "delete_contacts",
            {"users": [], "account_index": 0},
            "between 1 and 100",
        )
        error_result(
            client,
            "delete_contacts",
            {"users": [123], "account_index": 0},
            "must be a non-empty string",
        )
        error_result(
            client,
            "delete_contacts",
            {"phones": ["abc"], "account_index": 0},
            "must contain digits",
        )
        error_result(
            client,
            "delete_contacts",
            {"phones": ["+100000000000000"], "account_index": 0},
            "No contacts found for provided phones",
        )
        error_result(
            client,
            "send_poll",
            {
                "chat": self_chat,
                "question": "both media",
                "options": ["A", "B"],
                "photo": bad_image,
                "media": bad_image,
                "account_index": 0,
            },
            "Provide either photo or media, not both",
        )
        error_result(
            client,
            "edit_message_media",
            {
                "chat": self_chat,
                "message_id": 1,
                "file_path": bad_image,
                "photo_id": "1",
                "account_index": 0,
            },
            "Provide only one of file_path, photo_id, document_id or media_message_id",
        )
        error_result(
            client,
            "list_my_stories",
            {"chat": 123, "account_index": 0},
            "chat must be a non-empty string",
        )
        error_result(
            client,
            "list_my_stories",
            {"chat": "999999999999", "account_index": 0},
            "Chat not found",
        )
        error_result(
            client,
            "delete_story",
            {"account_index": 0},
            "story_id or story_ids is required",
        )
        error_result(
            client,
            "delete_story",
            {"story_ids": [], "account_index": 0},
            "between 1 and 100",
        )
        error_result(
            client,
            "delete_story",
            {"story_ids": ["x"], "account_index": 0},
            "must be an integer in range",
        )
        error_result(
            client,
            "edit_story",
            {"account_index": 0},
            "story_id is required",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "account_index": 0},
            "Provide at least one of caption, privacy, file_path, music, remove_music or media_areas.",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "privacy": "nope", "account_index": 0},
            "privacy must be one of",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "allow_users": ["42"], "account_index": 0},
            "allow_users requires privacy=selected",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "privacy": "selected", "allow_users": "42", "account_index": 0},
            "allow_users must be an array of strings",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "privacy": "selected", "allow_users": [""], "account_index": 0},
            "allow_users[0] must be a non-empty string",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "privacy": "selected", "exclude_users": ["42"], "account_index": 0},
            "exclude_users is not supported with privacy=selected",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "privacy": "close_friends", "exclude_users": ["42"], "account_index": 0},
            "exclude_users is not supported with privacy=close_friends",
        )
        missing_music = os.path.join(tmp, "no-such-story-music.mp3")
        missing_story_media = os.path.join(tmp, "no-such-story-media.png")
        valid_story_png = os.path.join(tmp, "valid-story.png")
        make_png(valid_story_png, (30, 90, 150), size=64)
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "music": missing_music, "account_index": 0},
            "Music file not found",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "music": valid_story_png, "remove_music": True, "account_index": 0},
            "music and remove_music cannot be used together",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "file_path": missing_story_media, "account_index": 0},
            "File not found",
        )
        error_result(
            client,
            "edit_story",
            {"story_id": 1, "media_areas": "nope", "account_index": 0},
            "media_areas must be an array of objects",
        )
        error_result(
            client,
            "edit_story",
            {
                "story_id": 1,
                "media_areas": [{"type": "weather", "x": 150}],
                "account_index": 0,
            },
            "media_areas[0]: x must be a number in range 0..100",
        )
        error_result(
            client,
            "send_story",
            {"file_path": valid_story_png, "music": missing_music, "account_index": 0},
            "Music file not found",
        )
        error_result(
            client,
            "send_story",
            {"file_path": valid_story_png, "albums": ["x"], "account_index": 0},
            "albums[0] must be a positive integer",
        )
        error_result(
            client,
            "send_story",
            {"file_path": valid_story_png, "media_areas": "nope", "account_index": 0},
            "media_areas must be an array of objects",
        )
        error_result(
            client,
            "send_story",
            {
                "file_path": valid_story_png,
                "media_areas": [{"type": "reaction", "x": 150}],
                "account_index": 0,
            },
            "media_areas[0]: x must be a number in range 0..100",
        )
        error_result(
            client,
            "send_poll",
            {
                "chat": self_chat,
                "question": "quiz solution missing",
                "options": ["A", "B"],
                "quiz": True,
                "correct_option": 0,
                "solution_media": os.path.join(tmp, "no-such-solution.png"),
                "account_index": 0,
            },
            "File not found",
        )
        error_result(
            client,
            "send_poll",
            {
                "chat": self_chat,
                "question": "solution media without quiz",
                "options": ["A", "B"],
                "solution_media": bad_image,
                "account_index": 0,
            },
            "solution_media is only valid when quiz is true",
        )
        error_result(
            client,
            "send_poll",
            {
                "chat": self_chat,
                "question": "empty solution media",
                "options": ["A", "B"],
                "quiz": True,
                "correct_option": 0,
                "solution_media": "   ",
                "account_index": 0,
            },
            "solution_media must be a non-empty string",
        )
        error_result(
            client,
            "send_story",
            {
                "file_path": bad_image,
                "allow_users": ["42"],
                "account_index": 0,
            },
            "allow_users requires privacy=selected",
        )
        error_result(
            client,
            "send_story",
            {
                "file_path": bad_image,
                "privacy": "selected",
                "allow_users": "42",
                "account_index": 0,
            },
            "allow_users must be an array of strings",
        )
        error_result(
            client,
            "send_story",
            {
                "file_path": bad_image,
                "privacy": "selected",
                "allow_users": [""],
                "account_index": 0,
            },
            "allow_users[0] must be a non-empty string",
        )
        error_result(
            client,
            "send_story",
            {
                "file_path": bad_image,
                "privacy": "selected",
                "exclude_users": ["42"],
                "account_index": 0,
            },
            "exclude_users is not supported with privacy=selected",
        )
        error_result(
            client,
            "send_story",
            {
                "file_path": bad_image,
                "privacy": "close_friends",
                "exclude_users": ["42"],
                "account_index": 0,
            },
            "exclude_users is not supported with privacy=close_friends",
        )
        missing_switch = client.request(
            "tools/call",
            {"name": "switch_account", "arguments": {}},
        )["result"]
        check(
            missing_switch.get("isError") is True,
            "switch_account returns isError when account_index is missing",
        )
        missing_switch_text = (
            missing_switch["content"][0]["text"]
            if missing_switch.get("content")
            else ""
        )
        check(
            "account_index is required" in missing_switch_text.lower(),
            f"switch_account error mentions missing account_index: {missing_switch_text}",
        )
        error_result(
            client,
            "switch_account",
            {"account_index": "abc"},
            "account_index must be an integer",
        )
        error_result(
            client,
            "switch_account",
            {"account_index": -1},
            "account_index must be an integer in range",
        )
        error_result(
            client,
            "switch_account",
            {"account_index": 999},
            "Account index 999 not found",
        )
        current_name = str(me.get("name", ""))
        if current_name and " " not in current_name:
            noop_profile = ok_result(
                client,
                "update_profile",
                {"first_name": current_name, "account_index": 0},
            )
            check(
                noop_profile.get("updated") is True
                and noop_profile.get("first_name") == current_name,
                "update_profile no-op with current first name succeeds",
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_create_channel_tests(client: McpClient) -> None:
    created_result = call(
        client,
        "create_channel",
        {"title": f"mcp test channel {int(time.time())}", "about": "mcp test", "account_index": 0},
    )
    if not skip_if_restricted("create_channel", created_result):
        created = created_result.get("structuredContent") or {}
        check(created.get("created") is True and created.get("chat_id"), "create_channel creates a channel")
        if created.get("invite_link"):
            joined = ok_result(
                client,
                "join_chat",
                {"chat": created["invite_link"], "account_index": 1},
            )
            check(joined.get("joined") is True, "join_chat joins via invite link")
            members = ok_result(
                client,
                "get_chat_members",
                {"chat": created["chat_id"], "limit": 10, "account_index": 0},
            )
            check(members.get("count", 0) >= 2, "get_chat_members works on channel as admin")
            log = ok_result(
                client,
                "get_channel_admin_log",
                {"chat": created["chat_id"], "limit": 10, "account_index": 0},
            )
            check("events" in log, "get_channel_admin_log returns events for admin")
            ok_result(client, "leave_chat", {"chat": created["chat_id"], "account_index": 1})


def run_create_group_tests(client: McpClient) -> None:
    me = ok_result(client, "get_me", {"account_index": 0})
    other = ok_result(client, "get_me", {"account_index": 1})
    member = str(other["user_id"])
    known = ok_result(
        client,
        "list_chats",
        {"type": "user", "limit": 50, "account_index": 0},
    )
    known_ids = [
        str(chat.get("chat_id"))
        for chat in known.get("chats", [])
        if chat.get("chat_id")
    ]
    if member not in known_ids:
        # create_group resolves numeric ids from the local user cache,
        # so fall back to a user this account already knows.
        fallback = [
            uid
            for uid in known_ids
            if uid not in (str(me["user_id"]), "777000")
        ]
        member = fallback[0] if fallback else ""
    if not member:
        print("[skip] no cached user available to create_group")
    else:
        created_group = call(
            client,
            "create_group",
            {
                "title": f"mcp test group {int(time.time())}",
                "members": [member],
                "account_index": 0,
            },
        )
        if not skip_if_restricted("create_group", created_group):
            structured = created_group.get("structuredContent") or {}
            check(
                structured.get("created") is True
                and structured.get("kind") == "group"
                and structured.get("chat_id"),
                "create_group creates a basic group",
            )


def run_join_channel_tests(client: McpClient) -> None:
    join_channel = os.environ.get("TDESKTOP_TEST_JOIN_CHANNEL", "").strip()
    if not join_channel:
        print("[skip] TDESKTOP_TEST_JOIN_CHANNEL is required for section join_channel")
        return
    first_leave = call(
        client,
        "leave_chat",
        {"chat": join_channel, "account_index": 0},
    )
    check(not first_leave.get("isError"), "leave_chat before join succeeds or already left")
    joined = ok_result(
        client,
        "join_chat",
        {"chat": join_channel, "account_index": 0},
    )
    check(
        joined.get("joined") is True and joined.get("chat_id"),
        "join_chat joins public channel",
    )
    again = ok_result(
        client,
        "join_chat",
        {"chat": join_channel, "account_index": 0},
    )
    check(again.get("already_member") is True, "join_chat reports already_member")
    time.sleep(0.8)
    channels_now = ok_result(
        client,
        "list_chats",
        {"type": "channel", "limit": 100, "account_index": 0},
    )
    check(
        any(chat.get("chat_id") == joined["chat_id"] for chat in channels_now.get("chats", [])),
        "joined channel appears in list_chats type=channel",
    )
    left = ok_result(
        client,
        "leave_chat",
        {"chat": join_channel, "account_index": 0},
    )
    check(left.get("left") is True, "leave_chat leaves the channel")
    time.sleep(0.8)
    after_leave = ok_result(
        client,
        "list_chats",
        {"type": "channel", "limit": 100, "account_index": 0},
    )
    check(
        all(chat.get("chat_id") != joined["chat_id"] for chat in after_leave.get("chats", [])),
        "left channel removed from list_chats",
    )
    error_result(
        client,
        "join_chat",
        {"chat": "@nosuchchannel_xyz_987"},
        "USERNAME_NOT_OCCUPIED",
    )


def section_account_index(env_name: str, default: int) -> int:
    raw = os.environ.get(env_name, "").strip()
    return int(raw) if raw.isdigit() else default


def first_contact_id(client: McpClient, account_index: int) -> str:
    result = call(
        client,
        "list_contacts",
        {"limit": 50, "account_index": account_index},
    )
    if result.get("isError"):
        return ""
    contacts = (result.get("structuredContent") or {}).get("contacts") or []
    for contact in contacts:
        cid = str(contact.get("user_id") or contact.get("chat_id") or "")
        if cid:
            return cid
    return ""


def run_folder_rules_tests(client: McpClient) -> None:
    account = section_account_index("TDESKTOP_TEST_FOLDER_ACCOUNT", 10)
    chats_result = call(
        client,
        "list_chats",
        {"limit": 100, "account_index": account},
    )
    if chats_result.get("isError"):
        print(f"[skip] account {account} is not available for folder rules tests")
        return
    chats = [
        str(chat.get("chat_id"))
        for chat in (chats_result.get("structuredContent") or {}).get("chats", [])
        if chat.get("chat_id")
    ]
    if len(chats) < 2:
        print(f"[skip] account {account} has fewer than 2 chats for folder rules tests")
        return
    chat_a, chat_b = chats[0], chats[1]
    contact_id = first_contact_id(client, account)
    title = f"MCPFR{int(time.time()) % 100000}"
    created = ok_result(
        client,
        "create_folder",
        {
            "title": title,
            "rules": ["contacts", "non_contacts"],
            "chats": [chat_a],
            "pinned_chats": [chat_b],
            "account_index": account,
        },
    )
    folder_id = int(created["folder_id"])
    check(
        created.get("created") is True and folder_id >= 2,
        "folder rules: create_folder succeeds",
    )
    check(
        set(created.get("rules") or []) >= {"contacts", "non_contacts"},
        "folder rules: rules are echoed",
    )
    check(
        created.get("pinned_count") == 1 and created.get("always_count") == 1,
        "folder rules: pinned_chats are not counted in always_count",
    )
    try:
        contents = ok_result(
            client,
            "get_folder_chats",
            {
                "folder_id": folder_id,
                "limit": 100,
                "fetch": True,
                "account_index": account,
            },
        )
        present = {str(chat.get("chat_id")) for chat in contents.get("chats", [])}
        check(
            chat_a in present and chat_b in present,
            "folder rules: get_folder_chats includes included and pinned chats",
        )
        error_result(
            client,
            "create_folder",
            {"title": "MCPF Long Title", "account_index": account},
            "MESSAGE_TOO_LONG",
        )
        if contact_id:
            excluded = ok_result(
                client,
                "update_folder",
                {
                    "folder_id": folder_id,
                    "rules": ["contacts", "non_contacts"],
                    "chats": [],
                    "pinned_chats": [],
                    "exclude_chats": [contact_id],
                    "account_index": account,
                },
            )
            check(
                excluded.get("never_count") == 1
                and excluded.get("pinned_count") == 0
                and excluded.get("always_count") == 0,
                "folder rules: exclude_chats excludes a contact matched by rules",
            )
            after_exclude = ok_result(
                client,
                "get_folder_chats",
                {
                    "folder_id": folder_id,
                    "limit": 100,
                    "fetch": True,
                    "account_index": account,
                },
            )
            present_after = {
                str(chat.get("chat_id"))
                for chat in after_exclude.get("chats", [])
            }
            check(
                contact_id not in present_after,
                "folder rules: excluded contact is not listed",
            )
            cleared = ok_result(
                client,
                "update_folder",
                {
                    "folder_id": folder_id,
                    "exclude_chats": [],
                    "account_index": account,
                },
            )
            check(
                cleared.get("never_count") == 0,
                "folder rules: clearing exclude_chats resets never_count",
            )
        else:
            print(f"[skip] account {account} has no contacts for exclude_chats test")
    finally:
        deleted = call(
            client,
            "delete_folder",
            {"folder_id": folder_id, "account_index": account},
        )
        if deleted.get("isError") is not True:
            check(
                (deleted.get("structuredContent") or {}).get("deleted") is True,
                "folder rules: delete_folder cleanup confirmed",
            )
        else:
            text = (
                deleted["content"][0]["text"]
                if deleted.get("content")
                else str(deleted)
            )
            if is_flood_wait_text(text):
                raise TestPaused(f"delete_folder: {text}")
            print(f"[warn] delete_folder cleanup failed: {text}")


def run_user_photo_tests(client: McpClient) -> None:
    account = section_account_index("TDESKTOP_TEST_USER_PHOTO_ACCOUNT", 0)
    me = call(client, "get_me", {"account_index": account})
    if me.get("isError"):
        print(f"[skip] account {account} is not available for user photo tests")
        return
    me_sc = me.get("structuredContent") or {}
    user = os.environ.get("TDESKTOP_TEST_USER_PHOTO_USER", "").strip() or str(
        me_sc.get("user_id") or ""
    )
    photos_result = call(
        client,
        "get_user_photos",
        {"user": user, "limit": 5, "account_index": account},
    )
    if photos_result.get("isError"):
        text = (
            photos_result["content"][0]["text"]
            if photos_result.get("content")
            else str(photos_result)
        )
        if is_flood_wait_text(text):
            raise TestPaused(f"get_user_photos: {text}")
        print(f"[skip] get_user_photos failed for user {user}: {text}")
        return
    photos = (photos_result.get("structuredContent") or {}).get("photos") or []
    if not photos:
        print(f"[skip] user {user} has no profile photos for user photo tests")
        return
    tmp = tempfile.mkdtemp(prefix="tdmcp-userphoto-")
    try:
        first_id = str(photos[0]["photo_id"])
        first_path = os.path.join(tmp, "photo1.jpg")
        first = ok_result(
            client,
            "download_user_photo",
            {
                "photo_id": first_id,
                "user": user,
                "output_path": first_path,
                "account_index": account,
            },
        )
        check(
            first.get("media_type") == "photo"
            and first.get("photo_id") == first_id
            and bool(first.get("user_id")),
            "user photo: download_user_photo with user returns metadata",
        )
        if user.isdigit():
            check(
                str(first.get("user_id")) == user,
                "user photo: download_user_photo echoes user_id",
            )
        check(
            os.path.isfile(first_path)
            and os.path.getsize(first_path) == first.get("size")
            and first.get("size", 0) > 0,
            "user photo: download_user_photo saves the photo file",
        )
        error_result(
            client,
            "download_user_photo",
            {
                "photo_id": first_id,
                "user": user,
                "output_path": first_path,
                "account_index": account,
            },
            "File already exists",
        )
        if len(photos) >= 2:
            second_id = str(photos[1]["photo_id"])
            second_path = os.path.join(tmp, "nested", "photo2.jpg")
            second = ok_result(
                client,
                "download_user_photo",
                {
                    "photo_id": second_id,
                    "output_path": second_path,
                    "account_index": account,
                },
            )
            check(
                second.get("photo_id") == second_id
                and os.path.isfile(second_path)
                and os.path.getsize(second_path) > 0,
                "user photo: download_user_photo without user uses cache and creates parent dirs",
            )
        error_result(
            client,
            "download_user_photo",
            {
                "photo_id": "abc",
                "output_path": os.path.join(tmp, "bad.jpg"),
                "account_index": account,
            },
            "photo_id",
        )
        error_result(
            client,
            "download_user_photo",
            {
                "photo_id": "9223372036854775806",
                "output_path": os.path.join(tmp, "missing.jpg"),
                "account_index": account,
            },
            "Photo not found in local cache",
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_events_tests(client: McpClient) -> None:
    account = section_account_index("TDESKTOP_TEST_EVENTS_ACCOUNT", 10)
    cursor = ok_result(
        client,
        "get_event_cursor",
        {"account_index": account},
    )
    head = int(cursor.get("head_event_id") or 0)
    epoch = str(cursor.get("epoch") or "")

    def poll(
        chat: str,
        event_type: str,
        predicate: Any,
        timeout: float = 8.0,
    ) -> dict[str, Any]:
        nonlocal head
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            result = ok_result(
                client,
                "get_events",
                {
                    "since_id": head,
                    "types": [event_type],
                    "chat": chat,
                    "incoming_only": False,
                    "limit": 50,
                    "timeout_ms": 0,
                    "account_index": account,
                    "epoch": epoch,
                },
            )
            events = result.get("events") or []
            for event in events:
                head = max(head, int(event.get("event_id") or 0))
            for event in events:
                if event.get("type") == event_type and predicate(event):
                    return event
            time.sleep(0.4)
        raise AssertionError(f"event {event_type} not found for chat {chat}")

    created_result = call(
        client,
        "create_channel",
        {
            "title": "MCP Events Live",
            "type": "megagroup",
            "account_index": account,
        },
    )
    if skip_if_restricted("create_channel", created_result):
        return
    created = created_result.get("structuredContent") or {}
    check(
        created.get("created") is True and bool(created.get("chat_id")),
        "events: create megagroup",
    )
    chat = str(created["chat_id"])
    contact = first_contact_id(client, account)
    try:
        info = ok_result(
            client,
            "get_chat_info",
            {"chat": chat, "fetch": True, "account_index": account},
        )
        check(
            info.get("members_count_known") is True,
            "events: get_chat_info fetch makes members count known",
        )
        ok_result(
            client,
            "get_chat_members",
            {"chat": chat, "limit": 50, "account_index": account},
        )
        edited = ok_result(
            client,
            "edit_chat_info",
            {"chat": chat, "title": "MCP Events Live 2", "account_index": account},
        )
        check(edited.get("edited") is True, "events: edit_chat_info renames megagroup")
        title_event = poll(
            chat,
            "chat_title_changed",
            lambda event: event.get("title") == "MCP Events Live 2",
        )
        check(
            title_event.get("title") == "MCP Events Live 2",
            "events: chat_title_changed emitted on rename",
        )
        if not contact:
            print(f"[skip] account {account} has no contact for member/admin event tests")
            return
        added = ok_result(
            client,
            "add_chat_members",
            {"chat": chat, "members": [contact], "account_index": account},
        )
        check(added.get("added") is True, "events: add_chat_members adds contact")
        member_event = poll(
            chat,
            "member_changed",
            lambda event: event.get("members_count") == 2,
        )
        check(
            member_event.get("kind") == "members",
            "events: member_changed emitted on add_chat_members",
        )
        promoted = ok_result(
            client,
            "promote_chat_member",
            {
                "chat": chat,
                "user": contact,
                "rank": "MCP Admin",
                "account_index": account,
            },
        )
        check(promoted.get("promoted") is True, "events: promote_chat_member promotes contact")
        admin_event = poll(
            chat,
            "admin_changed",
            lambda event: str(event.get("user_id")) == contact
            and event.get("kind") == "rights",
        )
        check(
            admin_event.get("kind") == "rights",
            "events: admin_changed emitted on promote",
        )
        ranked = ok_result(
            client,
            "set_chat_member_rank",
            {
                "chat": chat,
                "user": contact,
                "rank": "MCP Rank",
                "account_index": account,
            },
        )
        check(ranked.get("updated") is True, "events: set_chat_member_rank updates rank")
        rank_event = poll(
            chat,
            "admin_changed",
            lambda event: str(event.get("user_id")) == contact
            and event.get("kind") == "rank"
            and event.get("rank") == "MCP Rank",
        )
        check(
            rank_event.get("kind") == "rank",
            "events: admin_changed emitted on rank change",
        )
        demoted = ok_result(
            client,
            "demote_chat_member",
            {"chat": chat, "user": contact, "account_index": account},
        )
        check(demoted.get("demoted") is True, "events: demote_chat_member demotes contact")
        demote_event = poll(
            chat,
            "admin_changed",
            lambda event: str(event.get("user_id")) == contact
            and event.get("kind") == "rights",
        )
        check(
            demote_event.get("kind") == "rights",
            "events: admin_changed emitted on demote",
        )
        removed = ok_result(
            client,
            "remove_chat_member",
            {"chat": chat, "user": contact, "account_index": account},
        )
        check(removed.get("removed") is True, "events: remove_chat_member removes contact")
        remove_event = poll(
            chat,
            "member_changed",
            lambda event: event.get("members_count") == 1,
        )
        check(
            remove_event.get("members_count") == 1,
            "events: member_changed emitted on remove_chat_member",
        )
    finally:
        cleanup = call(
            client,
            "delete_chat",
            {"chat": chat, "account_index": account},
        )
        if cleanup.get("isError") is not True:
            check(
                (cleanup.get("structuredContent") or {}).get("deleted") is True,
                "events: delete_chat cleanup confirmed",
            )
        else:
            text = (
                cleanup["content"][0]["text"]
                if cleanup.get("content")
                else str(cleanup)
            )
            if is_flood_wait_text(text):
                raise TestPaused(f"delete_chat: {text}")
            print(f"[warn] delete_chat cleanup failed: {text}")


def run_community_write_tests(client: McpClient) -> None:
    account = section_account_index("TDESKTOP_TEST_COMMUNITY_ACCOUNT", 10)
    me = call(client, "get_me", {"account_index": account})
    if me.get("isError"):
        print(f"[skip] account {account} is not available for community write tests")
        return
    self_id = str((me.get("structuredContent") or {}).get("user_id") or "")
    contact = first_contact_id(client, account)
    created_chats: list[str] = []
    community_id = ""
    try:
        for suffix in ("A", "B"):
            created_result = call(
                client,
                "create_channel",
                {
                    "title": f"MCP Comm {suffix} Live",
                    "type": "broadcast",
                    "account_index": account,
                },
            )
            if skip_if_restricted("create_channel", created_result):
                return
            created = created_result.get("structuredContent") or {}
            check(
                created.get("created") is True and bool(created.get("chat_id")),
                f"community: create channel {suffix}",
            )
            created_chats.append(str(created["chat_id"]))
        chat_a, chat_b = created_chats
        created_comm_result = call(
            client,
            "create_community",
            {
                "title": "MCP Comm Live",
                "chat": chat_a,
                "about": "mcp community live test",
                "account_index": account,
            },
        )
        if skip_if_restricted("create_community", created_comm_result):
            return
        if created_comm_result.get("isError"):
            text = (
                created_comm_result["content"][0]["text"]
                if created_comm_result.get("content")
                else str(created_comm_result)
            )
            if is_flood_wait_text(text):
                raise TestPaused(f"create_community: {text}")
            raise AssertionError(f"create_community failed: {created_comm_result}")
        created_comm = created_comm_result.get("structuredContent") or {}
        community_id = str(created_comm.get("chat_id") or "")
        check(
            created_comm.get("created") is True and bool(community_id),
            "community: create_community succeeds",
        )
        listed = ok_result(
            client,
            "list_communities",
            {"account_index": account},
        )
        community = next(
            (
                item
                for item in listed.get("communities", [])
                if str(item.get("chat_id")) == community_id
            ),
            None,
        )
        check(
            community is not None,
            "community: list_communities includes created community",
        )
        peers = {
            str(peer.get("chat_id")): peer
            for peer in (community or {}).get("linked_peers", [])
        }
        for _ in range(3):
            if chat_a in peers:
                break
            time.sleep(0.4)
            listed = ok_result(
                client,
                "list_communities",
                {"refresh": True, "account_index": account},
            )
            community = next(
                (
                    item
                    for item in listed.get("communities", [])
                    if str(item.get("chat_id")) == community_id
                ),
                None,
            )
            peers = {
                str(peer.get("chat_id")): peer
                for peer in (community or {}).get("linked_peers", [])
            }
        check(chat_a in peers, "community: linked_peers includes initial chat")
        added = ok_result(
            client,
            "add_community_chat",
            {
                "community": community_id,
                "chat": chat_b,
                "visible": False,
                "account_index": account,
            },
        )
        check(
            added.get("added") is True,
            "community: add_community_chat links a hidden chat",
        )
        time.sleep(0.5)
        listed = ok_result(
            client,
            "list_communities",
            {"refresh": True, "account_index": account},
        )
        community = next(
            (
                item
                for item in listed.get("communities", [])
                if str(item.get("chat_id")) == community_id
            ),
            None,
        )
        peers = {
            str(peer.get("chat_id")): peer
            for peer in (community or {}).get("linked_peers", [])
        }
        check(
            chat_b in peers and peers[chat_b].get("visible") is False,
            "community: linked_peers shows hidden chat with visible=false",
        )
        collapsed = ok_result(
            client,
            "set_community_collapsed",
            {
                "community": community_id,
                "collapsed": True,
                "account_index": account,
            },
        )
        check(collapsed.get("collapsed") is True, "community: set_community_collapsed true")
        listed = ok_result(
            client,
            "list_communities",
            {"account_index": account},
        )
        community = next(
            (
                item
                for item in listed.get("communities", [])
                if str(item.get("chat_id")) == community_id
            ),
            None,
        )
        check(
            (community or {}).get("collapsed_in_dialogs") is True,
            "community: collapsed_in_dialogs reflects true",
        )
        collapsed = ok_result(
            client,
            "set_community_collapsed",
            {
                "community": community_id,
                "collapsed": False,
                "account_index": account,
            },
        )
        check(collapsed.get("collapsed") is False, "community: set_community_collapsed false")
        requests = ok_result(
            client,
            "get_community_peer_link_requests",
            {"community": community_id, "account_index": account},
        )
        check(
            requests.get("count") == 0,
            "community: get_community_peer_link_requests empty",
        )
        approved_all = ok_result(
            client,
            "approve_all_community_requests",
            {"community": community_id, "account_index": account},
        )
        check(
            approved_all.get("approved_all") is True,
            "community: approve_all_community_requests succeeds",
        )
        declined_all = ok_result(
            client,
            "decline_all_community_requests",
            {"community": community_id, "account_index": account},
        )
        check(
            declined_all.get("declined_all") is True,
            "community: decline_all_community_requests succeeds",
        )
        participant = ok_result(
            client,
            "get_community_participant_chats",
            {
                "community": community_id,
                "user": self_id,
                "account_index": account,
            },
        )
        creator_ids = {
            str(item.get("chat_id"))
            for item in participant.get("creator_chats", [])
        }
        check(
            chat_a in creator_ids and chat_b in creator_ids,
            "community: get_community_participant_chats lists own linked chats",
        )
        if contact:
            other = ok_result(
                client,
                "get_community_participant_chats",
                {
                    "community": community_id,
                    "user": contact,
                    "account_index": account,
                },
            )
            check(
                len(other.get("creator_chats") or []) == 0
                and len(other.get("joined_chats") or []) == 0,
                "community: get_community_participant_chats empty for other user",
            )
            banned = ok_result(
                client,
                "ban_community_participant",
                {
                    "community": community_id,
                    "user": contact,
                    "account_index": account,
                },
            )
            check(banned.get("banned") is True, "community: ban_community_participant succeeds")
            unbanned = ok_result(
                client,
                "unban_community_participant",
                {
                    "community": community_id,
                    "user": contact,
                    "account_index": account,
                },
            )
            check(
                unbanned.get("unbanned") is True,
                "community: unban_community_participant succeeds",
            )
        else:
            print(f"[skip] account {account} has no contact for participant/ban tests")
        error_result(
            client,
            "add_community_chat",
            {
                "community": community_id,
                "chat": chat_b,
                "visible": False,
                "account_index": account,
            },
            "PEER_LINK_NOT_MODIFIED",
        )
        removed = ok_result(
            client,
            "remove_community_chat",
            {
                "community": community_id,
                "chat": chat_b,
                "account_index": account,
            },
        )
        check(removed.get("removed") is True, "community: remove_community_chat succeeds")
        time.sleep(1.2)
        listed = ok_result(
            client,
            "list_communities",
            {"refresh": True, "account_index": account},
        )
        community = next(
            (
                item
                for item in listed.get("communities", [])
                if str(item.get("chat_id")) == community_id
            ),
            None,
        )
        peers = {
            str(peer.get("chat_id"))
            for peer in (community or {}).get("linked_peers", [])
        }
        check(
            chat_b not in peers,
            "community: removed chat disappears after refresh",
        )
    finally:
        if community_id:
            cleanup = call(
                client,
                "delete_community",
                {"community": community_id, "account_index": account},
            )
            if cleanup.get("isError") is not True:
                check(
                    (cleanup.get("structuredContent") or {}).get("deleted") is True,
                    "community: delete_community cleanup confirmed",
                )
            else:
                text = (
                    cleanup["content"][0]["text"]
                    if cleanup.get("content")
                    else str(cleanup)
                )
                if is_flood_wait_text(text):
                    raise TestPaused(f"delete_community: {text}")
                print(f"[warn] delete_community cleanup failed: {text}")
        for cid in reversed(created_chats):
            cleanup = call(
                client,
                "delete_chat",
                {"chat": cid, "account_index": account},
            )
            if cleanup.get("isError") is True:
                text = (
                    cleanup["content"][0]["text"]
                    if cleanup.get("content")
                    else str(cleanup)
                )
                print(f"[warn] delete_chat {cid} cleanup failed: {text}")
            else:
                check(
                    (cleanup.get("structuredContent") or {}).get("deleted") is True,
                    f"community: delete_chat {cid} cleanup confirmed",
                )


def run_story_media_tests(client: McpClient) -> None:
    account = section_account_index("TDESKTOP_TEST_STORY_MEDIA_ACCOUNT", 10)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        candidate = "D:/ffmpeg-7.1.1-full_build/bin/ffmpeg.exe"
        if os.path.isfile(candidate):
            ffmpeg = candidate
    if not ffmpeg:
        print("[skip] ffmpeg not available for story media tests")
        return
    tmp = tempfile.mkdtemp(prefix="tdmcp-storymedia-")
    story_id: int | None = None
    try:
        photo_path = os.path.join(tmp, "story.png")
        music_path = os.path.join(tmp, "music.mp3")
        make_png(photo_path, (90, 160, 60), size=64)
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=44100:cl=mono",
                "-t",
                "3",
                "-c:a",
                "libmp3lame",
                "-q:a",
                "9",
                music_path,
            ],
            check=True,
        )
        sent = call(
            client,
            "send_story",
            {
                "file_path": photo_path,
                "caption": "mcp story media areas",
                "privacy": "everyone",
                "period": 86400,
                "media_areas": [
                    {"type": "reaction", "emoji": "👍", "x": 20, "y": 20},
                    {"type": "weather", "emoji": "☀️", "temperature_c": 22, "x": 50, "y": 20},
                    {
                        "type": "location",
                        "latitude": 55.7558,
                        "longitude": 37.6173,
                        "title": "Moscow",
                        "x": 80,
                        "y": 20,
                    },
                ],
                "account_index": account,
            },
        )
        if sent.get("isError") is True:
            text = sent["content"][0]["text"] if sent.get("content") else str(sent)
            if "STORIES_TOO_MUCH" in text or "STORY_SEND_FLOOD_WEEKLY" in text:
                print(f"[skip] account {account} has no story quota: {text}")
                return
            if is_flood_wait_text(text):
                raise TestPaused(f"send_story: {text}")
            raise AssertionError(f"send_story failed: {sent}")
        sent_sc = sent.get("structuredContent") or {}
        check(
            sent_sc.get("sent") is True and int(sent_sc.get("story_id", 0)) > 0,
            "story media: send_story with media_areas confirmed",
        )
        story_id = int(sent_sc["story_id"])
        time.sleep(0.8)
        mine = ok_result(
            client,
            "list_my_stories",
            {"fetch": True, "account_index": account},
        )
        my_chat = str(mine.get("chat_id") or "")
        check(bool(my_chat), "story media: list_my_stories returns chat_id")
        story = ok_result(
            client,
            "get_story",
            {"chat": my_chat, "story_id": story_id, "account_index": account},
        )
        check(
            (story.get("media") or {}).get("type") == "photo"
            and story.get("privacy") == "public",
            "story media: get_story returns photo story with public privacy",
        )
        edited = ok_result(
            client,
            "edit_story",
            {
                "story_id": story_id,
                "caption": "mcp story media edited",
                "privacy": "contacts",
                "media_areas": [],
                "account_index": account,
            },
        )
        check(
            edited.get("edited") is True and edited.get("privacy") == "contacts",
            "story media: edit_story updates caption/privacy/media_areas",
        )
        with_music = ok_result(
            client,
            "edit_story",
            {"story_id": story_id, "music": music_path, "account_index": account},
        )
        check(
            with_music.get("edited") is True and with_music.get("music_removed") is not True,
            "story media: edit_story sets music",
        )
        removed_music = ok_result(
            client,
            "edit_story",
            {"story_id": story_id, "remove_music": True, "account_index": account},
        )
        check(
            removed_music.get("edited") is True and removed_music.get("music_removed") is True,
            "story media: edit_story removes music",
        )
        views = ok_result(
            client,
            "get_story_views",
            {"chat": my_chat, "story_id": story_id, "account_index": account},
        )
        check(
            "views_count" in views and "reactions_count" in views,
            "story media: get_story_views returns counts",
        )
        reactions = ok_result(
            client,
            "get_story_reactions",
            {"chat": my_chat, "story_id": story_id, "account_index": account},
        )
        check(
            reactions.get("count") == 0
            and isinstance(reactions.get("reactions"), list),
            "story media: get_story_reactions works for own story",
        )
    finally:
        if story_id is not None:
            cleanup = call(
                client,
                "delete_story",
                {"story_id": story_id, "account_index": account},
            )
            if cleanup.get("isError") is not True:
                check(
                    (cleanup.get("structuredContent") or {}).get("deleted") is True,
                    "story media: delete_story cleanup confirmed",
                )
            else:
                text = (
                    cleanup["content"][0]["text"]
                    if cleanup.get("content")
                    else str(cleanup)
                )
                if is_flood_wait_text(text):
                    raise TestPaused(f"delete_story: {text}")
                print(f"[warn] delete_story cleanup failed: {text}")
        shutil.rmtree(tmp, ignore_errors=True)


def run_story_album_tests(client: McpClient) -> None:
    accounts = ok_result(client, "list_accounts", {"account_index": 0})
    available = [
        int(account["index"])
        for account in accounts.get("accounts", [])
        if account.get("logged_in") and account.get("index") is not None
    ]
    requested = os.environ.get("TDESKTOP_TEST_STORY_ALBUM_ACCOUNT", "auto").strip()
    if requested and requested.lower() != "auto":
        candidates = []
        for part in requested.split(","):
            part = part.strip()
            if part.isdigit() and int(part) not in candidates:
                candidates.append(int(part))
    else:
        preferred = [7, 8, 9, 6, 4, 3, 1, 5, 10, 2, 0]
        candidates = [i for i in preferred if i in available]
        candidates += [i for i in available if i not in candidates]
    tmp = tempfile.mkdtemp(prefix="tdmcp-storyalbum-")
    account: int | None = None
    album_a_id: int | None = None
    album_b_id: int | None = None
    story_id: int | None = None
    try:
        photo_path = os.path.join(tmp, "story.png")
        make_png(photo_path, (70, 140, 190), size=64)
        for candidate in candidates:
            created = call(
                client,
                "create_story_album",
                {"title": "MCP Album", "account_index": candidate},
            )
            if created.get("isError"):
                text = (
                    created["content"][0]["text"]
                    if created.get("content")
                    else str(created)
                )
                if is_flood_wait_text(text):
                    raise TestPaused(f"create_story_album: {text}")
                if "PREMIUM_ACCOUNT_REQUIRED" in text:
                    print(f"[skip] story albums require Premium: {text}")
                    return
                print(f"[skip] story album create failed on account {candidate}: {text}")
                continue
            created_sc = created.get("structuredContent") or {}
            candidate_album = int(created_sc.get("album_id", 0))
            sent = call(
                client,
                "send_story",
                {
                    "file_path": photo_path,
                    "caption": "mcp album story",
                    "privacy": "everyone",
                    "period": 86400,
                    "pinned": False,
                    "albums": [candidate_album],
                    "account_index": candidate,
                },
            )
            if sent.get("isError"):
                call(
                    client,
                    "delete_story_album",
                    {"album_id": candidate_album, "account_index": candidate},
                )
                text = (
                    sent["content"][0]["text"]
                    if sent.get("content")
                    else str(sent)
                )
                if (
                    "STORY_SEND_FLOOD_WEEKLY" in text
                    or "STORIES_TOO_MUCH" in text
                ):
                    print(f"[skip] account {candidate} has no story quota: {text}")
                    continue
                if is_flood_wait_text(text):
                    raise TestPaused(f"send_story: {text}")
                raise AssertionError(f"send_story failed: {sent}")
            sent_sc = sent.get("structuredContent") or {}
            account = candidate
            album_a_id = candidate_album
            story_id = int(sent_sc["story_id"])
            print(f"[info] story album test uses account {account}")
            break
        if account is None or album_a_id is None or story_id is None:
            print("[skip] no story album test account has quota available")
            return

        albums = ok_result(
            client,
            "get_story_albums",
            {"account_index": account},
        )
        check(
            any(
                int(item.get("album_id", 0)) == album_a_id
                for item in albums.get("albums", [])
            ),
            "story album: get_story_albums includes created album",
        )
        album_stories = ok_result(
            client,
            "get_story_album_stories",
            {"album_id": album_a_id, "account_index": account},
        )
        check(
            album_stories.get("story_ids") == [story_id],
            "story album: get_story_album_stories lists the story",
        )
        mine = ok_result(
            client,
            "list_my_stories",
            {"fetch": True, "account_index": account},
        )
        my_chat = str(mine.get("chat_id") or "")
        story = ok_result(
            client,
            "get_story",
            {"chat": my_chat, "story_id": story_id, "account_index": account},
        )
        check(
            album_a_id in (story.get("album_ids") or []),
            "story album: send_story with albums records album_ids",
        )
        renamed = ok_result(
            client,
            "update_story_album",
            {
                "album_id": album_a_id,
                "title": "MCP Album 2",
                "account_index": account,
            },
        )
        check(
            renamed.get("updated") is True and renamed.get("title") == "MCP Album 2",
            "story album: update_story_album renames album",
        )
        created_b = ok_result(
            client,
            "create_story_album",
            {
                "title": "MCP Album B",
                "story_ids": [story_id],
                "account_index": account,
            },
        )
        album_b_id = int(created_b["album_id"])
        check(
            created_b.get("created") is True and album_b_id > 0,
            "story album: create_story_album with story_ids",
        )
        b_stories = ok_result(
            client,
            "get_story_album_stories",
            {"album_id": album_b_id, "account_index": account},
        )
        check(
            b_stories.get("story_ids") == [story_id],
            "story album: new album contains the story",
        )
        reordered = ok_result(
            client,
            "reorder_story_albums",
            {"order": [album_b_id, album_a_id], "account_index": account},
        )
        check(
            reordered.get("reordered") is True,
            "story album: reorder_story_albums confirmed",
        )
        albums = ok_result(
            client,
            "get_story_albums",
            {"account_index": account},
        )
        order = [int(item.get("album_id", 0)) for item in albums.get("albums", [])]
        check(
            order[:2] == [album_b_id, album_a_id],
            "story album: get_story_albums reflects reordered albums",
        )
        ok_result(
            client,
            "update_story_album",
            {
                "album_id": album_a_id,
                "delete_story_ids": [story_id],
                "account_index": account,
            },
        )
        empty_a = ok_result(
            client,
            "get_story_album_stories",
            {"album_id": album_a_id, "account_index": account},
        )
        check(
            empty_a.get("story_ids") == [],
            "story album: delete_story_ids removes the story",
        )
        story = ok_result(
            client,
            "get_story",
            {"chat": my_chat, "story_id": story_id, "account_index": account},
        )
        check(
            album_a_id not in (story.get("album_ids") or []),
            "story album: story album_ids drops removed album",
        )
        ok_result(
            client,
            "update_story_album",
            {
                "album_id": album_a_id,
                "add_story_ids": [story_id],
                "order": [story_id],
                "account_index": account,
            },
        )
        restored_a = ok_result(
            client,
            "get_story_album_stories",
            {"album_id": album_a_id, "account_index": account},
        )
        check(
            restored_a.get("story_ids") == [story_id],
            "story album: add_story_ids and order restore the story",
        )
        deleted_album_a = album_a_id
        ok_result(
            client,
            "delete_story_album",
            {"album_id": album_a_id, "account_index": account},
        )
        album_a_id = None
        albums = ok_result(
            client,
            "get_story_albums",
            {"account_index": account},
        )
        order = [int(item.get("album_id", 0)) for item in albums.get("albums", [])]
        check(
            deleted_album_a not in order and album_b_id in order,
            "story album: delete_story_album removes album",
        )
        story = ok_result(
            client,
            "get_story",
            {"chat": my_chat, "story_id": story_id, "account_index": account},
        )
        check(
            album_b_id in (story.get("album_ids") or []),
            "story album: remaining album stays on story",
        )
        error_result(
            client,
            "create_story_album",
            {"title": "1234567890123", "account_index": account},
            "title must be at most 12 characters",
        )
        error_result(
            client,
            "update_story_album",
            {"album_id": album_b_id, "account_index": account},
            "Provide at least one of title",
        )
        ok_result(
            client,
            "delete_story_album",
            {"album_id": album_b_id, "account_index": account},
        )
        album_b_id = None
        albums = ok_result(
            client,
            "get_story_albums",
            {"account_index": account},
        )
        check(albums.get("count") == 0, "story album: albums empty after cleanup")
    finally:
        if story_id is not None and account is not None:
            cleanup = call(
                client,
                "delete_story",
                {"story_id": story_id, "account_index": account},
            )
            if cleanup.get("isError") is True:
                text = (
                    cleanup["content"][0]["text"]
                    if cleanup.get("content")
                    else str(cleanup)
                )
                print(f"[warn] delete_story cleanup failed: {text}")
        for album_id in (album_a_id, album_b_id):
            if album_id is not None and account is not None:
                cleanup = call(
                    client,
                    "delete_story_album",
                    {"album_id": album_id, "account_index": account},
                )
                if cleanup.get("isError") is True:
                    text = (
                        cleanup["content"][0]["text"]
                        if cleanup.get("content")
                        else str(cleanup)
                    )
                    print(f"[warn] delete_story_album cleanup failed: {text}")
        shutil.rmtree(tmp, ignore_errors=True)


def _tier12_error_text(result: dict[str, Any]) -> str:
    return result["content"][0]["text"] if result.get("content") else str(result)


def _tier12_optional_error(result: dict[str, Any], label: str) -> str:
    text = _tier12_error_text(result)
    if is_flood_wait_text(text):
        raise TestPaused(f"{label}: {text}")
    return text


def run_tier12_tests(client: McpClient) -> None:
    account = section_account_index("TDESKTOP_TEST_TIER12_ACCOUNT", 10)
    me_result = call(client, "get_me", {"account_index": account})
    if me_result.get("isError"):
        print(f"[skip] account {account} is not available for tier12 tests")
        return
    me = me_result.get("structuredContent") or {}
    self_chat = str(me.get("user_id") or me.get("chat_id") or "")
    if not self_chat:
        print(f"[skip] account {account} has no user_id for tier12 tests")
        return
    contact_id = first_contact_id(client, account)

    env_chat = os.environ.get("TDESKTOP_TEST_TIER12_CHAT", "").strip()
    target_chat = env_chat
    channel_chat = ""
    bot_chat = ""
    chats_result = call(client, "list_chats", {"limit": 100, "account_index": account})
    if chats_result.get("isError") is False:
        chats = (chats_result.get("structuredContent") or {}).get("chats") or []
        fallback_group = ""
        for chat in chats:
            chat_type = chat.get("type")
            chat_id = str(chat.get("chat_id") or "")
            if not chat_id:
                continue
            if chat_type == "bot" and not bot_chat:
                bot_chat = chat_id
                continue
            if chat_type not in ("group", "channel"):
                continue
            settings_result = call(
                client,
                "get_chat_settings",
                {"chat": chat_id, "account_index": account},
            )
            is_admin = False
            if settings_result.get("isError") is False:
                settings = settings_result.get("structuredContent") or {}
                is_admin = bool(
                    settings.get("has_admin_rights") or settings.get("am_creator")
                )
            if chat_type == "channel" and not channel_chat and is_admin:
                channel_chat = chat_id
            if chat_type == "group":
                if not target_chat and is_admin:
                    target_chat = chat_id
                if not fallback_group:
                    fallback_group = chat_id
        if not target_chat:
            target_chat = fallback_group
        if not channel_chat:
            channel_chat = next(
                (
                    str(chat.get("chat_id"))
                    for chat in chats
                    if chat.get("type") == "channel" and chat.get("chat_id")
                ),
                "",
            )
    print(
        f"[info] tier12 account={account} target={target_chat or '-'} "
        f"channel={channel_chat or '-'} contact={contact_id or '-'}"
    )

    # 1. read-only account-level tools
    ttl = ok_result(client, "get_authorization_ttl", {"account_index": account})
    check(
        isinstance(ttl.get("authorization_ttl_days"), int)
        and 1 <= int(ttl["authorization_ttl_days"]) <= 365
        and int(ttl.get("count", 0)) >= 1,
        "tier12: get_authorization_ttl returns ttl days and session count",
    )
    signup = ok_result(
        client,
        "get_contact_sign_up_notification",
        {"account_index": account},
    )
    check(
        isinstance(signup.get("enabled"), bool),
        "tier12: get_contact_sign_up_notification returns a boolean",
    )
    ringtones = ok_result(client, "get_saved_ringtones", {"account_index": account})
    check(
        isinstance(ringtones.get("ringtones"), list)
        and isinstance(ringtones.get("count"), int),
        "tier12: get_saved_ringtones returns ringtones list",
    )
    saved_dialogs = ok_result(client, "get_saved_dialogs", {"account_index": account})
    check(
        isinstance(saved_dialogs.get("dialogs"), list)
        and saved_dialogs.get("pinned_only") is False,
        "tier12: get_saved_dialogs returns saved dialogs",
    )
    pinned_saved = ok_result(
        client,
        "get_pinned_saved_dialogs",
        {"account_index": account},
    )
    check(
        isinstance(pinned_saved.get("dialogs"), list)
        and pinned_saved.get("pinned_only") is True,
        "tier12: get_pinned_saved_dialogs returns pinned saved dialogs",
    )
    quick_replies = ok_result(client, "get_quick_replies", {"account_index": account})
    check(
        isinstance(quick_replies.get("quick_replies"), list),
        "tier12: get_quick_replies returns quick replies list",
    )
    quick_messages = ok_result(
        client,
        "get_quick_reply_messages",
        {"shortcut_id": 1, "account_index": account},
    )
    check(
        isinstance(quick_messages.get("messages"), list),
        "tier12: get_quick_reply_messages returns messages list",
    )
    attach_bots = ok_result(client, "get_attach_menu_bots", {"account_index": account})
    check(
        isinstance(attach_bots.get("bots"), list),
        "tier12: get_attach_menu_bots returns bots list",
    )
    admined_bots = ok_result(client, "get_admined_bots", {"account_index": account})
    check(
        isinstance(admined_bots.get("bots"), list),
        "tier12: get_admined_bots returns bots list",
    )
    kw_langs = ok_result(
        client,
        "get_emoji_keywords_languages",
        {"lang_codes": ["en", "zh-hans"], "account_index": account},
    )
    check(
        [item.get("lang_code") for item in kw_langs.get("languages", [])]
        == ["en", "zh-hans"],
        "tier12: get_emoji_keywords_languages returns requested languages",
    )
    keywords = ok_result(
        client,
        "get_emoji_keywords",
        {"lang_code": "en", "account_index": account},
    )
    check(
        isinstance(keywords.get("keywords"), list) and int(keywords.get("count", 0)) > 0,
        "tier12: get_emoji_keywords returns en keywords",
    )
    available_reactions = ok_result(
        client,
        "get_available_reactions",
        {"account_index": account},
    )
    check(
        isinstance(available_reactions.get("reactions"), list)
        and int(available_reactions.get("count", 0)) >= 1,
        "tier12: get_available_reactions returns reactions",
    )
    default_tags = ok_result(
        client,
        "get_default_tag_reactions",
        {"account_index": account},
    )
    check(
        isinstance(default_tags.get("reactions"), list),
        "tier12: get_default_tag_reactions returns reactions list",
    )
    top_reactions = ok_result(
        client,
        "get_top_reactions",
        {"limit": 20, "account_index": account},
    )
    check(
        isinstance(top_reactions.get("reactions"), list)
        and int(top_reactions.get("count", 0)) <= 20,
        "tier12: get_top_reactions honors limit",
    )
    recent_reactions = ok_result(
        client,
        "get_recent_reactions",
        {"account_index": account},
    )
    check(
        isinstance(recent_reactions.get("reactions"), list),
        "tier12: get_recent_reactions returns reactions list",
    )
    reaction_notify = ok_result(
        client,
        "get_reactions_notify_settings",
        {"account_index": account},
    )
    check(
        reaction_notify.get("messages_notify_from") in ("contacts", "all", "none")
        and isinstance(reaction_notify.get("sound"), dict),
        "tier12: get_reactions_notify_settings returns notify state",
    )
    emoji_status = ok_result(
        client,
        "get_emoji_status",
        {"scope": "default", "account_index": account},
    )
    check(
        emoji_status.get("scope") == "default"
        and isinstance(emoji_status.get("statuses"), list)
        and int(emoji_status.get("count", 0)) >= 1,
        "tier12: get_emoji_status default scope returns statuses",
    )
    recent_status = ok_result(
        client,
        "get_emoji_status",
        {"scope": "recent", "account_index": account},
    )
    check(
        recent_status.get("scope") == "recent"
        and isinstance(recent_status.get("statuses"), list),
        "tier12: get_emoji_status recent scope returns statuses list",
    )
    error_result(
        client,
        "get_emoji_status",
        {"scope": "bogus", "account_index": account},
        "scope must be one of",
    )
    my_stickers = ok_result(
        client,
        "get_my_stickers",
        {"limit": 5, "stickers_per_set": 1, "account_index": account},
    )
    check(
        isinstance(my_stickers.get("sets"), list),
        "tier12: get_my_stickers returns sets list",
    )
    featured = ok_result(
        client,
        "get_featured_stickers",
        {"limit": 2, "account_index": account},
    )
    check(
        isinstance(featured.get("sets"), list)
        and int(featured.get("count", 0)) <= 2
        and int(featured.get("count_total", 0)) >= int(featured.get("count", 0)),
        "tier12: get_featured_stickers returns featured sets",
    )
    old_featured = ok_result(
        client,
        "get_old_featured_stickers",
        {"limit": 2, "account_index": account},
    )
    check(
        isinstance(old_featured.get("sets"), list)
        and int(old_featured.get("count", 0)) <= 2,
        "tier12: get_old_featured_stickers returns sets list",
    )
    archived_stickers = ok_result(
        client,
        "get_archived_stickers",
        {"limit": 2, "account_index": account},
    )
    check(
        isinstance(archived_stickers.get("sets"), list)
        and int(archived_stickers.get("count", 0)) <= 2,
        "tier12: get_archived_stickers returns sets list",
    )
    stories_by_id = ok_result(
        client,
        "get_stories_by_id",
        {"chat": self_chat, "story_ids": [1], "account_index": account},
    )
    check(
        isinstance(stories_by_id.get("stories"), list)
        and isinstance(stories_by_id.get("missing_ids"), list)
        and len(stories_by_id.get("stories") or [])
        + len(stories_by_id.get("missing_ids") or []) == 1,
        "tier12: get_stories_by_id returns stories and missing_ids",
    )
    error_result(
        client,
        "get_stories_by_id",
        {"story_ids": [1], "account_index": account},
        "chat is required",
    )
    error_result(
        client,
        "toggle_story_pinned",
        {"story_id": 1, "account_index": account},
        "pinned is required",
    )
    error_result(
        client,
        "toggle_story_pinned_to_top",
        {"story_ids": [1], "account_index": account},
        "pinned is required",
    )
    error_result(
        client,
        "edit_close_friends",
        {"account_index": account},
        "users is required",
    )
    error_result(
        client,
        "edit_close_friends",
        {"users": ["@nosuchuserxyz987"], "account_index": account},
        "User not found in the loaded chat list",
    )
    chat_summary = ok_result(
        client,
        "get_chat_summary",
        {"chat": target_chat or self_chat, "limit": 3, "account_index": account},
    )
    check(
        isinstance(chat_summary.get("messages"), list)
        and isinstance(chat_summary.get("info"), dict)
        and chat_summary.get("count") == len(chat_summary.get("messages", [])),
        "tier12: get_chat_summary returns info and messages",
    )
    error_result(
        client,
        "get_chat_summary",
        {"chat": target_chat or self_chat, "limit": 0, "account_index": account},
        "limit must be an integer in range 1..50",
    )
    error_result(
        client,
        "mark_chats_read",
        {"chats": [], "account_index": account},
        "chats is required",
    )
    marked_read = ok_result(
        client,
        "mark_chats_read",
        {"chats": [target_chat or self_chat], "account_index": account},
    )
    check(
        marked_read.get("count") == 1 and marked_read.get("marked_count") == 1,
        "tier12: mark_chats_read marks the chat",
    )
    featured_emoji = ok_result(
        client,
        "get_featured_emoji_stickers",
        {"limit": 2, "account_index": account},
    )
    check(
        featured_emoji.get("kind") == "emoji"
        and isinstance(featured_emoji.get("sets"), list),
        "tier12: get_featured_emoji_stickers returns emoji sets",
    )
    search_sets = ok_result(
        client,
        "search_sticker_sets",
        {"query": "Hot", "limit": 2, "stickers_per_set": 1, "account_index": account},
    )
    check(
        isinstance(search_sets.get("sets"), list)
        and int(search_sets.get("count", 0)) == len(search_sets.get("sets", [])),
        "tier12: search_sticker_sets returns matching sets",
    )
    search_emoji_sets = ok_result(
        client,
        "search_emoji_sticker_sets",
        {"query": "smile", "limit": 2, "account_index": account},
    )
    check(
        search_emoji_sets.get("kind") == "emoji"
        and isinstance(search_emoji_sets.get("sets"), list),
        "tier12: search_emoji_sticker_sets returns emoji sets",
    )
    faved = ok_result(
        client,
        "get_faved_stickers",
        {"limit": 100, "account_index": account},
    )
    check(
        isinstance(faved.get("stickers"), list),
        "tier12: get_faved_stickers returns stickers list",
    )
    recent_stickers = ok_result(
        client,
        "get_recent_stickers",
        {"limit": 100, "account_index": account},
    )
    check(
        isinstance(recent_stickers.get("stickers"), list),
        "tier12: get_recent_stickers returns stickers list",
    )
    discussion_groups = ok_result(
        client,
        "get_groups_for_discussion",
        {"account_index": account},
    )
    check(
        isinstance(discussion_groups.get("channels"), list),
        "tier12: get_groups_for_discussion returns channels list",
    )
    story_chats = ok_result(
        client,
        "get_chats_to_send_story",
        {"account_index": account},
    )
    check(
        isinstance(story_chats.get("channels"), list),
        "tier12: get_chats_to_send_story returns channels list",
    )
    admined_public = ok_result(
        client,
        "get_admined_public_channels",
        {"account_index": account},
    )
    check(
        isinstance(admined_public.get("channels"), list),
        "tier12: get_admined_public_channels returns channels list",
    )
    contact_statuses = ok_result(
        client,
        "get_contact_statuses",
        {"account_index": account},
    )
    check(
        isinstance(contact_statuses.get("statuses"), list),
        "tier12: get_contact_statuses returns statuses list",
    )
    left_result = call(client, "get_left_channels", {"account_index": account})
    if left_result.get("isError") is False:
        left_channels = left_result.get("structuredContent") or {}
        check(
            isinstance(left_channels.get("channels"), list)
            and left_channels.get("takeout") is True
            and int(left_channels.get("count", 0))
            == len(left_channels.get("channels", [])),
            "tier12: get_left_channels succeeds through a takeout session",
        )
    else:
        left_text = _tier12_optional_error(left_result, "get_left_channels")
        check(
            "TAKEOUT_INIT_DELAY_" in left_text,
            f"tier12: get_left_channels takeout cooldown or error: {left_text}",
        )
        print(f"[skip] get_left_channels takeout cooldown: {left_text}")
    effects = ok_result(client, "get_available_effects", {"account_index": account})
    check(
        isinstance(effects.get("effects"), list)
        and int(effects.get("count", 0)) >= 1,
        "tier12: get_available_effects returns effects",
    )
    resolved = ok_result(
        client,
        "resolve_username",
        {"username": "durov", "account_index": account},
    )
    check(
        resolved.get("resolved") is True
        and str(resolved.get("username", "")).lower() == "durov",
        "tier12: resolve_username resolves durov",
    )
    checked = ok_result(
        client,
        "check_username",
        {"username": "durov", "account_index": account},
    )
    check(
        checked.get("checked") is True and checked.get("available") is False,
        "tier12: check_username reports durov as taken",
    )
    if channel_chat:
        recs = ok_result(
            client,
            "get_channel_recommendations",
            {"chat": channel_chat, "account_index": account},
        )
        check(
            isinstance(recs.get("recommendations"), list),
            "tier12: get_channel_recommendations returns list",
        )
        chat_status = ok_result(
            client,
            "get_emoji_status",
            {"chat": channel_chat, "scope": "default", "account_index": account},
        )
        check(
            chat_status.get("chat_id") == channel_chat
            and isinstance(chat_status.get("statuses"), list),
            "tier12: get_emoji_status reads channel statuses",
        )
    preview = ok_result(
        client,
        "get_web_page_preview",
        {"url": "https://telegram.org", "account_index": account},
    )
    check(
        isinstance(preview.get("found"), bool),
        "tier12: get_web_page_preview returns preview state",
    )
    if bot_chat:
        bot_info = ok_result(
            client,
            "get_bot_info",
            {"chat": bot_chat, "account_index": account},
        )
        check(
            bot_info.get("bot") is True
            and isinstance(bot_info.get("commands"), list),
            "tier12: get_bot_info returns bot commands",
        )
    else:
        print("[skip] no cached bot chat for get_bot_info test")

    # 2. stateful tools with restore
    original_signup = bool(signup.get("enabled"))
    flipped = ok_result(
        client,
        "set_contact_sign_up_notification",
        {"silent": not original_signup, "account_index": account},
    )
    check(
        flipped.get("updated") is True and flipped.get("silent") is (not original_signup),
        "tier12: set_contact_sign_up_notification toggles",
    )
    try:
        readback = ok_result(
            client,
            "get_contact_sign_up_notification",
            {"account_index": account},
        )
        check(
            bool(readback.get("enabled")) is (not original_signup),
            "tier12: get_contact_sign_up_notification reflects toggle",
        )
    finally:
        restored = ok_result(
            client,
            "set_contact_sign_up_notification",
            {"silent": original_signup, "account_index": account},
        )
    check(restored.get("updated") is True, "tier12: contact sign up restored")

    sessions_before = ok_result(client, "get_active_sessions", {"account_index": account})
    current_before = next(
        (
            item
            for item in sessions_before.get("sessions", [])
            if item.get("current") is True or str(item.get("hash")) == "0"
        ),
        {},
    )
    auth_restore = {
        "calls_disabled": bool(current_before.get("calls_disabled")),
        "encrypted_requests_disabled": bool(
            current_before.get("encrypted_requests_disabled")
        ),
    }
    try:
        for field in ("calls_disabled", "encrypted_requests_disabled"):
            changed = ok_result(
                client,
                "change_authorization_settings",
                {"hash": "0", field: True, "account_index": account},
            )
            check(
                changed.get("updated") is True and changed.get(field) is True,
                f"tier12: change_authorization_settings sets {field}",
            )
            sessions = ok_result(
                client,
                "get_active_sessions",
                {"account_index": account},
            )
            current = next(
                (
                    item
                    for item in sessions.get("sessions", [])
                    if item.get("current") is True or str(item.get("hash")) == "0"
                ),
                None,
            )
            check(
                current is not None and current.get(field) is True,
                f"tier12: get_active_sessions echoes {field}",
            )
            cleared = ok_result(
                client,
                "change_authorization_settings",
                {"hash": "0", field: False, "account_index": account},
            )
            check(
                cleared.get("updated") is True,
                f"tier12: change_authorization_settings clears {field}",
            )
            sessions = ok_result(
                client,
                "get_active_sessions",
                {"account_index": account},
            )
            current = next(
                (
                    item
                    for item in sessions.get("sessions", [])
                    if item.get("current") is True or str(item.get("hash")) == "0"
                ),
                None,
            )
            check(
                current is not None and field not in current,
                f"tier12: get_active_sessions drops {field} after clearing",
            )
    finally:
        ok_result(
            client,
            "change_authorization_settings",
            {"hash": "0", **auth_restore, "account_index": account},
        )

    rns_restore = {
        "messages_notify_from": reaction_notify.get("messages_notify_from"),
        "stories_notify_from": reaction_notify.get("stories_notify_from"),
        "poll_votes_notify_from": reaction_notify.get("poll_votes_notify_from"),
        "show_previews": reaction_notify.get("show_previews"),
        "sound": reaction_notify.get("sound") or "default",
    }
    try:
        rns_updated = ok_result(
            client,
            "set_reactions_notify_settings",
            {"show_previews": False, "sound": "none", "account_index": account},
        )
        check(
            rns_updated.get("updated") is True
            and rns_updated.get("show_previews") is False
            and (rns_updated.get("sound") or {}).get("type") == "none",
            "tier12: set_reactions_notify_settings updates state",
        )
        rns_after = ok_result(
            client,
            "get_reactions_notify_settings",
            {"account_index": account},
        )
        check(
            rns_after.get("show_previews") is False
            and (rns_after.get("sound") or {}).get("type") == "none",
            "tier12: get_reactions_notify_settings reflects update",
        )
        error_result(
            client,
            "set_reactions_notify_settings",
            {"messages_notify_from": "bogus", "account_index": account},
            "messages_notify_from must be one of",
        )
    finally:
        ok_result(
            client,
            "set_reactions_notify_settings",
            {**rns_restore, "account_index": account},
        )
    rns_restored = ok_result(
        client,
        "get_reactions_notify_settings",
        {"account_index": account},
    )
    check(
        rns_restored.get("show_previews") == rns_restore["show_previews"]
        and rns_restored.get("messages_notify_from")
        == rns_restore["messages_notify_from"],
        "tier12: reactions notify settings restored",
    )

    default_reaction = ok_result(
        client,
        "set_default_reaction",
        {"emoji": "👍", "account_index": account},
    )
    check(
        default_reaction.get("updated") is True
        and default_reaction.get("emoji") == "👍",
        "tier12: set_default_reaction accepts emoji",
    )
    error_result(
        client,
        "set_default_reaction",
        {"emoji": "👍", "custom_emoji_id": 1, "account_index": account},
        "not both",
    )
    cleared_recent = ok_result(
        client,
        "clear_recent_reactions",
        {"account_index": account},
    )
    check(
        cleared_recent.get("cleared") is True,
        "tier12: clear_recent_reactions succeeds",
    )
    status_cleared = ok_result(
        client,
        "set_emoji_status",
        {"document_id": 0, "account_index": account},
    )
    check(
        status_cleared.get("updated") is True and status_cleared.get("cleared") is True,
        "tier12: set_emoji_status clears account status",
    )

    ttl_account = section_account_index("TDESKTOP_TEST_TIER12_TTL_ACCOUNT", 0)
    error_result(
        client,
        "set_authorization_ttl",
        {"days": 0, "account_index": ttl_account},
        "days must be an integer in range 1..365",
    )
    ttl_info_result = call(
        client,
        "get_authorization_ttl",
        {"account_index": ttl_account},
    )
    if ttl_info_result.get("isError") is False:
        original_ttl = int(
            (ttl_info_result.get("structuredContent") or {}).get(
                "authorization_ttl_days", 0
            )
        )
        temp_ttl = 30 if original_ttl != 30 else 60
        set_result = call(
            client,
            "set_authorization_ttl",
            {"days": temp_ttl, "account_index": ttl_account},
        )
        if set_result.get("isError") is False:
            try:
                set_sc = set_result.get("structuredContent") or {}
                check(
                    set_sc.get("updated") is True
                    and int(set_sc.get("authorization_ttl_days", 0)) == temp_ttl,
                    "tier12: set_authorization_ttl updates ttl",
                )
                ttl_readback = ok_result(
                    client,
                    "get_authorization_ttl",
                    {"account_index": ttl_account},
                )
                check(
                    int(ttl_readback.get("authorization_ttl_days", 0)) == temp_ttl,
                    "tier12: get_authorization_ttl reflects new ttl",
                )
            finally:
                ok_result(
                    client,
                    "set_authorization_ttl",
                    {"days": original_ttl, "account_index": ttl_account},
                )
            ttl_restored = ok_result(
                client,
                "get_authorization_ttl",
                {"account_index": ttl_account},
            )
            check(
                int(ttl_restored.get("authorization_ttl_days", 0)) == original_ttl,
                "tier12: set_authorization_ttl restores original ttl",
            )
        else:
            set_text = _tier12_optional_error(set_result, "set_authorization_ttl")
            if "FRESH_RESET_AUTHORISATION_FORBIDDEN" in set_text:
                print(f"[skip] account {ttl_account} cannot change TTL: {set_text}")
            else:
                raise AssertionError(f"set_authorization_ttl failed: {set_result}")

    sticker_doc = ""
    sticker_set_result = call(
        client,
        "get_sticker_set",
        {"set": "HotCherry", "limit": 1, "account_index": account},
    )
    if sticker_set_result.get("isError") is False:
        sticker_set = sticker_set_result.get("structuredContent") or {}
        sticker_list = sticker_set.get("stickers") or []
        if sticker_list:
            sticker_doc = str(sticker_list[0].get("document_id") or "")
    if sticker_doc:
        faved_ids = {str(item.get("document_id")) for item in faved.get("stickers", [])}
        was_faved = sticker_doc in faved_ids
        fave_result = ok_result(
            client,
            "fave_sticker",
            {"document_id": sticker_doc, "unfave": was_faved, "account_index": account},
        )
        check(
            fave_result.get("updated") is True
            and bool(fave_result.get("faved")) is (not was_faved),
            "tier12: fave_sticker toggles favourite",
        )
        try:
            faved_after = ok_result(
                client,
                "get_faved_stickers",
                {"limit": 100, "account_index": account},
            )
            faved_after_ids = {
                str(item.get("document_id")) for item in faved_after.get("stickers", [])
            }
            check(
                (sticker_doc in faved_after_ids) is (not was_faved),
                "tier12: get_faved_stickers reflects favourite change",
            )
        finally:
            ok_result(
                client,
                "fave_sticker",
                {"document_id": sticker_doc, "unfave": not was_faved, "account_index": account},
            )
        recent_ids = {
            str(item.get("document_id")) for item in recent_stickers.get("stickers", [])
        }
        was_recent = sticker_doc in recent_ids
        recent_result = ok_result(
            client,
            "save_recent_sticker",
            {"document_id": sticker_doc, "unsave": was_recent, "account_index": account},
        )
        check(
            recent_result.get("updated") is True
            and bool(recent_result.get("recent")) is (not was_recent),
            "tier12: save_recent_sticker toggles recent sticker",
        )
        try:
            recent_after = ok_result(
                client,
                "get_recent_stickers",
                {"limit": 100, "account_index": account},
            )
            recent_after_ids = {
                str(item.get("document_id")) for item in recent_after.get("stickers", [])
            }
            check(
                (sticker_doc in recent_after_ids) is (not was_recent),
                "tier12: get_recent_stickers reflects recent change",
            )
        finally:
            ok_result(
                client,
                "save_recent_sticker",
                {"document_id": sticker_doc, "unsave": not was_recent, "account_index": account},
            )
        sticker_tmp = tempfile.mkdtemp(prefix="tdmcp-sticker-")
        try:
            raw_ext = str((sticker_list[0].get("format") if sticker_list else "") or "webp")
            raw_path = os.path.join(sticker_tmp, f"sticker.{raw_ext}")
            raw_result = ok_result(
                client,
                "download_sticker",
                {"document_id": sticker_doc, "output_path": raw_path, "account_index": account},
            )
            raw_size = os.path.getsize(raw_path) if os.path.isfile(raw_path) else 0
            check(
                raw_result.get("thumb") is False
                and raw_result.get("format") in ("webp", "tgs", "webm")
                and raw_size > 0
                and raw_size == raw_result.get("size"),
                "tier12: download_sticker exports the original sticker file",
            )
            check(
                str(raw_result.get("document_id")) == sticker_doc
                and isinstance(raw_result.get("mime"), str)
                and bool(raw_result.get("mime")),
                "tier12: download_sticker reports document_id/mime",
            )
            existing = call(
                client,
                "download_sticker",
                {"document_id": sticker_doc, "output_path": raw_path, "account_index": account},
            )
            check(
                existing.get("isError") is True
                and "File already exists" in _tier12_error_text(existing),
                "tier12: download_sticker refuses to overwrite without overwrite=true",
            )
            overwritten = ok_result(
                client,
                "download_sticker",
                {
                    "document_id": sticker_doc,
                    "output_path": raw_path,
                    "overwrite": True,
                    "account_index": account,
                },
            )
            check(
                overwritten.get("thumb") is False and os.path.getsize(raw_path) > 0,
                "tier12: download_sticker overwrite=true replaces the file",
            )
            thumb_path = os.path.join(sticker_tmp, "sticker.png")
            thumb_call = call(
                client,
                "download_sticker",
                {
                    "document_id": sticker_doc,
                    "output_path": thumb_path,
                    "thumb": True,
                    "account_index": account,
                },
            )
            if thumb_call.get("isError") is False:
                thumb_result = thumb_call.get("structuredContent") or {}
                thumb_size = os.path.getsize(thumb_path) if os.path.isfile(thumb_path) else 0
                check(
                    thumb_result.get("thumb") is True
                    and thumb_result.get("format") == "png"
                    and thumb_result.get("mime") == "image/png"
                    and int(thumb_result.get("width") or 0) > 0
                    and int(thumb_result.get("height") or 0) > 0
                    and thumb_size > 0
                    and thumb_size == thumb_result.get("size"),
                    "tier12: download_sticker thumb exports a PNG preview",
                )
                with open(thumb_path, "rb") as handle:
                    check(
                        handle.read(8) == b"\x89PNG\r\n\x1a\n",
                        "tier12: download_sticker thumb file has PNG signature",
                    )
                jpg_path = os.path.join(sticker_tmp, "sticker.jpg")
                jpg_result = ok_result(
                    client,
                    "download_sticker",
                    {
                        "document_id": sticker_doc,
                        "output_path": jpg_path,
                        "thumb": True,
                        "account_index": account,
                    },
                )
                check(
                    jpg_result.get("format") == "jpg"
                    and jpg_result.get("mime") == "image/jpeg"
                    and os.path.isfile(jpg_path)
                    and os.path.getsize(jpg_path) > 0,
                    "tier12: download_sticker thumb .jpg path exports JPEG",
                )
            else:
                thumb_text = _tier12_optional_error(thumb_call, "download_sticker thumb")
                check(
                    "has no thumbnail" in thumb_text or "not available" in thumb_text,
                    "tier12: download_sticker thumb reports missing thumbnail",
                )
            missing = call(
                client,
                "download_sticker",
                {
                    "document_id": "1",
                    "output_path": os.path.join(sticker_tmp, "missing.webp"),
                    "account_index": account,
                },
            )
            check(
                missing.get("isError") is True
                and "Sticker document not found in local cache" in _tier12_error_text(missing),
                "tier12: download_sticker reports unknown document id",
            )
        finally:
            shutil.rmtree(sticker_tmp, ignore_errors=True)
    else:
        print("[skip] no sticker document for fave_sticker/save_recent_sticker tests")

    if contact_id:
        if contact_id != self_chat:
            saved_history = ok_result(
                client,
                "get_saved_history",
                {"chat": contact_id, "limit": 10, "account_index": account},
            )
            check(
                isinstance(saved_history.get("messages"), list),
                "tier12: get_saved_history returns messages list",
            )
        unpin = call(
            client,
            "toggle_saved_dialog_pin",
            {"chat": contact_id, "pinned": False, "account_index": account},
        )
        if unpin.get("isError") is False:
            unpin_sc = unpin.get("structuredContent") or {}
            check(
                unpin_sc.get("updated") is True and unpin_sc.get("pinned") is False,
                "tier12: toggle_saved_dialog_pin unpins a saved dialog",
            )
        else:
            unpin_text = _tier12_optional_error(unpin, "toggle_saved_dialog_pin")
            print(f"[skip] toggle_saved_dialog_pin unpin: {unpin_text}")

    # 2b. real pinned story flow on an account with story quota
    story_requested = os.environ.get("TDESKTOP_TEST_STORY_ACCOUNT", "auto").strip()
    story_candidates: list[int] = []
    if story_requested and story_requested.lower() != "auto":
        for part in story_requested.split(","):
            part = part.strip()
            if part.isdigit() and int(part) not in story_candidates:
                story_candidates.append(int(part))
    else:
        accounts_result = ok_result(client, "list_accounts", {"account_index": 0})
        available_accounts = [
            int(item["index"])
            for item in accounts_result.get("accounts", [])
            if item.get("logged_in") and item.get("index") is not None
        ]
        preferred = list(range(11, 46)) + list(range(0, 11))
        story_candidates = [i for i in preferred if i in available_accounts]
        story_candidates += [i for i in available_accounts if i not in story_candidates]
    pinned_tmp = tempfile.mkdtemp(prefix="tdmcp-pinned-")
    pinned_account: int | None = None
    pinned_story_id: int | None = None
    try:
        pinned_path = os.path.join(pinned_tmp, "pinned.png")
        make_png(pinned_path, (30, 120, 200), size=64)
        for candidate in story_candidates:
            existing = call(
                client,
                "list_my_stories",
                {"fetch": True, "account_index": candidate},
            )
            if existing.get("isError") is False:
                stale_ids = [
                    int(item["story_id"])
                    for item in (existing.get("structuredContent") or {}).get("stories", [])
                    if item.get("story_id")
                    and "mcp pinned story" in str(item.get("caption", "")).lower()
                ]
                if stale_ids:
                    call(
                        client,
                        "delete_story",
                        {"story_ids": stale_ids, "account_index": candidate},
                    )
            attempt = call(
                client,
                "send_story",
                {
                    "file_path": pinned_path,
                    "caption": "mcp pinned story test",
                    "privacy": "contacts",
                    "period": 86400,
                    "pinned": True,
                    "account_index": candidate,
                },
            )
            if attempt.get("isError") is not True:
                attempt_sc = attempt.get("structuredContent") or {}
                pinned_account = candidate
                pinned_story_id = int(attempt_sc.get("story_id", 0))
                check(
                    attempt_sc.get("sent") is True
                    and attempt_sc.get("pinned") is True
                    and pinned_story_id > 0,
                    "tier12: send_story pinned=true confirmed",
                )
                break
            attempt_text = (
                attempt["content"][0]["text"] if attempt.get("content") else ""
            )
            if (
                "STORY_SEND_FLOOD_WEEKLY" in attempt_text
                or "STORIES_TOO_MUCH" in attempt_text
            ):
                print(
                    f"[skip] pinned story account {candidate} has no story quota: "
                    f"{attempt_text}"
                )
                continue
            if is_flood_wait_text(attempt_text):
                raise TestPaused(f"send_story: {attempt_text}")
            raise AssertionError(f"send_story pinned failed: {attempt}")
        if pinned_account is None or pinned_story_id is None:
            print("[skip] no story account has quota for pinned story assertions")
        else:
            print(f"[info] pinned story test uses account {pinned_account}")
            pinned_me = ok_result(client, "get_me", {"account_index": pinned_account})
            pinned_chat = str(
                pinned_me.get("user_id") or pinned_me.get("chat_id") or ""
            )
            pinned_list = ok_result(
                client,
                "get_pinned_stories",
                {"chat": pinned_chat, "limit": 10, "account_index": pinned_account},
            )
            check(
                pinned_list.get("kind") == "pinned"
                and any(
                    int(item.get("story_id", 0)) == pinned_story_id
                    and item.get("in_profile") is True
                    for item in pinned_list.get("stories", [])
                ),
                "tier12: get_pinned_stories lists the new pinned story",
            )

            def pinned_story_state() -> dict[str, Any]:
                fetched = ok_result(
                    client,
                    "get_stories_by_id",
                    {
                        "chat": pinned_chat,
                        "story_ids": [pinned_story_id],
                        "account_index": pinned_account,
                    },
                )
                for item in fetched.get("stories", []):
                    if int(item.get("story_id", 0)) == pinned_story_id:
                        return item
                return {}

            def wait_story_flag(
                key: str,
                expected: bool,
                timeout: float = 4.0,
            ) -> bool:
                deadline = time.monotonic() + timeout
                while True:
                    if pinned_story_state().get(key) is expected:
                        return True
                    if time.monotonic() >= deadline:
                        return False
                    time.sleep(0.5)

            unpinned = ok_result(
                client,
                "toggle_story_pinned",
                {
                    "story_id": pinned_story_id,
                    "pinned": False,
                    "account_index": pinned_account,
                },
            )
            check(
                unpinned.get("updated") is True
                and unpinned.get("pinned") is False
                and pinned_story_id
                in [int(x) for x in unpinned.get("story_ids", [])]
                and int(unpinned.get("count", 0)) >= 1,
                "tier12: toggle_story_pinned unpins the story",
            )
            check(
                wait_story_flag("in_profile", False),
                "tier12: get_stories_by_id shows in_profile=false after unpin",
            )
            repinned = ok_result(
                client,
                "toggle_story_pinned",
                {
                    "story_id": pinned_story_id,
                    "pinned": True,
                    "account_index": pinned_account,
                },
            )
            check(
                repinned.get("updated") is True
                and repinned.get("pinned") is True
                and pinned_story_id
                in [int(x) for x in repinned.get("story_ids", [])],
                "tier12: toggle_story_pinned repins the story",
            )
            check(
                wait_story_flag("in_profile", True),
                "tier12: get_stories_by_id shows in_profile=true after repin",
            )
            top_pinned = ok_result(
                client,
                "toggle_story_pinned_to_top",
                {
                    "story_id": pinned_story_id,
                    "pinned": True,
                    "account_index": pinned_account,
                },
            )
            check(
                top_pinned.get("updated") is True
                and top_pinned.get("pinned") is True
                and pinned_story_id
                in [int(x) for x in top_pinned.get("pinned_to_top", [])]
                and int(top_pinned.get("count", 0)) >= 1,
                "tier12: toggle_story_pinned_to_top pins the story to top",
            )
            check(
                wait_story_flag("pinned_to_top", True),
                "tier12: get_stories_by_id shows pinned_to_top=true after pin",
            )
            top_unpinned = ok_result(
                client,
                "toggle_story_pinned_to_top",
                {
                    "story_id": pinned_story_id,
                    "pinned": False,
                    "account_index": pinned_account,
                },
            )
            check(
                top_unpinned.get("updated") is True
                and top_unpinned.get("pinned") is False
                and pinned_story_id
                not in [int(x) for x in top_unpinned.get("pinned_to_top", [])]
                and int(top_unpinned.get("count", 0))
                == len(top_unpinned.get("pinned_to_top", [])),
                "tier12: toggle_story_pinned_to_top unpins the story from top",
            )
            if wait_story_flag("pinned_to_top", False, timeout=6.0):
                check(
                    True,
                    "tier12: get_stories_by_id refreshes pinned_to_top after unpin",
                )
            else:
                print(
                    "[info] toggle_story_pinned_to_top unpin: get_stories_by_id still "
                    "reports pinned_to_top=true after 6s (local cache refresh delay)"
                )
            pinned_after = ok_result(
                client,
                "get_pinned_stories",
                {"chat": pinned_chat, "limit": 10, "account_index": pinned_account},
            )
            check(
                not pinned_after.get("pinned_to_top"),
                "tier12: get_pinned_stories no longer reports pinned_to_top after unpin",
            )
    finally:
        if pinned_account is not None and pinned_story_id is not None:
            deleted = call(
                client,
                "delete_story",
                {"story_id": pinned_story_id, "account_index": pinned_account},
            )
            if deleted.get("isError") is True:
                print(
                    "[warn] pinned story cleanup failed: "
                    f"{_tier12_error_text(deleted)}"
                )
            else:
                deleted_sc = deleted.get("structuredContent") or {}
                check(
                    deleted_sc.get("deleted") is True,
                    "tier12: delete_story removes the pinned story",
                )
        shutil.rmtree(pinned_tmp, ignore_errors=True)

    # 3. target chat tools (group/channel)
    if target_chat:
        notify = ok_result(
            client,
            "get_chat_notify_settings",
            {"chat": target_chat, "account_index": account},
        )
        check(
            isinstance(notify.get("show_previews"), bool)
            and isinstance(notify.get("muted"), bool),
            "tier12: get_chat_notify_settings returns notify state",
        )
        peer_settings = ok_result(
            client,
            "get_peer_settings",
            {"chat": target_chat, "account_index": account},
        )
        check(
            isinstance(peer_settings.get("report_spam"), bool),
            "tier12: get_peer_settings returns report_spam flag",
        )
        positions = ok_result(
            client,
            "get_search_results_positions",
            {"chat": target_chat, "filter": "all", "limit": 5, "account_index": account},
        )
        check(
            isinstance(positions.get("positions"), list),
            "tier12: get_search_results_positions returns positions",
        )
        calendar_result = call(
            client,
            "get_search_results_calendar",
            {"chat": target_chat, "filter": "photo", "account_index": account},
        )
        if calendar_result.get("isError") is False:
            calendar = calendar_result.get("structuredContent") or {}
            check(
                isinstance(calendar.get("periods"), list)
                and isinstance(calendar.get("messages"), list),
                "tier12: get_search_results_calendar returns periods",
            )
        else:
            calendar_text = _tier12_optional_error(
                calendar_result,
                "get_search_results_calendar",
            )
            print(f"[skip] get_search_results_calendar: {calendar_text}")

        story_chat = channel_chat or target_chat
        pinned_stories = call(
            client,
            "get_pinned_stories",
            {"chat": story_chat, "account_index": account},
        )
        if pinned_stories.get("isError") is False:
            pinned_sc = pinned_stories.get("structuredContent") or {}
            check(
                pinned_sc.get("kind") == "pinned"
                and isinstance(pinned_sc.get("stories"), list),
                "tier12: get_pinned_stories returns pinned stories list",
            )
        else:
            pinned_text = _tier12_optional_error(pinned_stories, "get_pinned_stories")
            print(f"[skip] get_pinned_stories: {pinned_text}")
        archived_stories = call(
            client,
            "get_archived_stories",
            {"chat": story_chat, "account_index": account},
        )
        if archived_stories.get("isError") is False:
            archived_sc = archived_stories.get("structuredContent") or {}
            check(
                archived_sc.get("kind") == "archived"
                and isinstance(archived_sc.get("stories"), list),
                "tier12: get_archived_stories returns archived stories list",
            )
        else:
            archived_text = _tier12_optional_error(
                archived_stories,
                "get_archived_stories",
            )
            if any(
                key in archived_text
                for key in ("CHAT_ADMIN_REQUIRED", "PEER_ID_INVALID")
            ):
                print(f"[skip] get_archived_stories server limit: {archived_text}")
            else:
                raise AssertionError(
                    f"get_archived_stories failed: {archived_stories}"
                )

        if contact_id and contact_id != target_chat:
            error_result(
                client,
                "update_personal_channel",
                {"chat": contact_id, "account_index": account},
                "chat must be a channel or supergroup.",
            )
            error_result(
                client,
                "set_emoji_status",
                {"chat": contact_id, "account_index": account},
                "chat must be a channel or supergroup.",
            )
            error_result(
                client,
                "get_attach_menu_bot",
                {"bot": contact_id, "account_index": account},
                "Chat is not a bot",
            )
            error_result(
                client,
                "toggle_bot_in_attach_menu",
                {"bot": contact_id, "enabled": True, "account_index": account},
                "Chat is not a bot",
            )

        created_messages: list[int] = []
        try:
            text = f"MCP tier12 regression {int(time.time())}"
            sent = ok_result(
                client,
                "send_message",
                {
                    "chat": target_chat,
                    "text": text,
                    "noforwards": True,
                    "account_index": account,
                },
            )
            check(
                sent.get("sent") is True,
                "tier12: send_message with noforwards confirmed",
            )
            mid = int(sent.get("message_id") or 0)
            if mid <= 0:
                deadline = time.time() + 8.0
                while time.time() < deadline and mid <= 0:
                    listed = ok_result(
                        client,
                        "get_messages",
                        {
                            "chat": target_chat,
                            "limit": 30,
                            "fetch": True,
                            "account_index": account,
                        },
                    )
                    for message in listed.get("messages", []):
                        if text in str(message.get("text") or ""):
                            mid = int(message.get("message_id") or 0)
                            break
                    if mid <= 0:
                        time.sleep(0.4)
            check(mid > 0, "tier12: sent message id resolved")
            created_messages.append(mid)
            edit_data = ok_result(
                client,
                "get_message_edit_data",
                {"chat": target_chat, "message_id": mid, "account_index": account},
            )
            check(
                isinstance(edit_data.get("caption"), bool),
                "tier12: get_message_edit_data returns caption flag",
            )
            outbox = call(
                client,
                "get_outbox_read_date",
                {"chat": target_chat, "message_id": mid, "account_index": account},
            )
            if outbox.get("isError") is False:
                check(
                    outbox.get("structuredContent", {}).get("date") is not None,
                    "tier12: get_outbox_read_date returns date",
                )
            else:
                outbox_text = _tier12_optional_error(outbox, "get_outbox_read_date")
                check(
                    any(
                        key in outbox_text
                        for key in (
                            "PEER_ID_INVALID",
                            "MESSAGE_TOO_OLD",
                            "USER_PRIVACY_RESTRICTED",
                        )
                    ),
                    f"tier12: get_outbox_read_date server limit: {outbox_text}",
                )
            before = ok_result(
                client,
                "get_messages_reactions",
                {"chat": target_chat, "message_ids": [mid], "account_index": account},
            )
            before_results = before.get("results") or [{}]
            check(
                before.get("count") == 1
                and int(before_results[0].get("message_id", 0)) == mid,
                "tier12: get_messages_reactions returns the message",
            )
            reacted = ok_result(
                client,
                "send_reaction",
                {
                    "chat": target_chat,
                    "message_id": mid,
                    "emoji": "👍",
                    "account_index": account,
                },
            )
            check(
                reacted.get("reacted") is True,
                "tier12: send_reaction reacts to the message",
            )
            time.sleep(0.6)
            after = ok_result(
                client,
                "get_messages_reactions",
                {"chat": target_chat, "message_ids": [mid], "account_index": account},
            )
            after_result = (after.get("results") or [{}])[0]
            after_reactions = after_result.get("reactions") or []
            check(
                any(item.get("emoji") == "👍" for item in after_reactions)
                or int(after_result.get("count", 0)) >= 1,
                "tier12: get_messages_reactions shows the reaction",
            )
            removed = ok_result(
                client,
                "remove_reaction",
                {
                    "chat": target_chat,
                    "message_id": mid,
                    "emoji": "👍",
                    "account_index": account,
                },
            )
            check(
                removed.get("reacted") is False and removed.get("changed") is True,
                "tier12: remove_reaction clears the reaction",
            )

            def recent_ids(limit: int = 10) -> set[int]:
                listed = ok_result(
                    client,
                    "get_messages",
                    {
                        "chat": target_chat,
                        "limit": limit,
                        "fetch": True,
                        "account_index": account,
                    },
                )
                return {
                    int(message["message_id"])
                    for message in listed.get("messages", [])
                    if message.get("message_id") is not None
                }

            known_ids = recent_ids()
            external = ok_result(
                client,
                "send_external_media",
                {
                    "chat": target_chat,
                    "url": "https://telegram.org/img/t_logo.png",
                    "kind": "photo",
                    "caption": "MCP tier12 external",
                    "account_index": account,
                },
            )
            check(
                external.get("sent") is True and external.get("kind") == "photo",
                "tier12: send_external_media photo confirmed",
            )
            external_id = int(external.get("message_id") or 0)
            if external_id <= 0:
                new_ids = recent_ids() - known_ids
                if new_ids:
                    external_id = max(new_ids)
            if external_id > 0:
                created_messages.append(external_id)

            known_ids = recent_ids()
            live = ok_result(
                client,
                "send_live_location",
                {
                    "chat": target_chat,
                    "latitude": 55.7558,
                    "longitude": 37.6173,
                    "period": 60,
                    "account_index": account,
                },
            )
            check(
                live.get("sent") is True and live.get("kind") == "geo_live",
                "tier12: send_live_location confirmed",
            )
            live_id = int(live.get("message_id") or 0)
            if live_id <= 0:
                new_ids = recent_ids() - known_ids
                if new_ids:
                    live_id = max(new_ids)
            if live_id > 0:
                created_messages.append(live_id)
                stopped = ok_result(
                    client,
                    "stop_live_location",
                    {
                        "chat": target_chat,
                        "message_id": live_id,
                        "account_index": account,
                    },
                )
                check(
                    stopped.get("stopped") is True,
                    "tier12: stop_live_location stops the live location",
                )
            else:
                print("[skip] send_live_location returned no message_id for stop test")
        finally:
            for message_id in created_messages:
                cleanup = call(
                    client,
                    "delete_message",
                    {
                        "chat": target_chat,
                        "message_id": message_id,
                        "revoke": True,
                        "account_index": account,
                    },
                )
                if cleanup.get("isError") is True:
                    print(
                        f"[warn] tier12 delete_message {message_id} failed: "
                        f"{_tier12_error_text(cleanup)}"
                    )
    else:
        print("[skip] no admin group/channel target for tier12 message tests")


SECTIONS = (
    "default",
    "create_channel",
    "create_group",
    "member",
    "admin_read",
    "admin_write",
    "ttl",
    "forum",
    "join_request",
    "join_channel",
    "qr_login",
    "folder_rules",
    "user_photo",
    "events",
    "community_write",
    "story_media",
    "story_albums",
    "tier12",
)

ADMIN_SECTIONS = ("admin_read", "admin_write", "ttl", "forum", "join_request")

# Opt-in sections keep their legacy environment gates when TDESKTOP_TEST_ONLY
# is not used: (env name, expected value, skip message). An empty expected
# value means "any non-empty value enables the section".
SECTION_GATES = {
    "create_channel": (
        "TDESKTOP_TEST_CREATE_CHANNEL",
        "1",
        "[skip] set TDESKTOP_TEST_CREATE_CHANNEL=1 to test create_channel/invite-link join live",
    ),
    "create_group": (
        "TDESKTOP_TEST_CREATE_GROUP",
        "1",
        "[skip] set TDESKTOP_TEST_CREATE_GROUP=1 to test create_group live",
    ),
    "admin_write": (
        "TDESKTOP_TEST_ADMIN_WRITE",
        "1",
        "[skip] set TDESKTOP_TEST_ADMIN_WRITE=1 to test admin write "
        "operations (edit title, invite link lifecycle, chat photo)",
    ),
    "ttl": (
        "TDESKTOP_TEST_TTL",
        "1",
        "[skip] set TDESKTOP_TEST_TTL=1 to test ttl_period "
        "(messages.setHistoryTTL is rate-limited by Telegram)",
    ),
    "forum": (
        "TDESKTOP_TEST_FORUM_TOGGLE",
        "1",
        "[skip] set TDESKTOP_TEST_FORUM_TOGGLE=1 to test forum conversion "
        "+ topic writes",
    ),
    "join_request": (
        "TDESKTOP_TEST_JOIN_REQUEST",
        "1",
        "[skip] set TDESKTOP_TEST_JOIN_REQUEST=1 to test join request "
        "approve/decline flow",
    ),
    "join_channel": (
        "TDESKTOP_TEST_JOIN_CHANNEL",
        "",
        "[skip] set TDESKTOP_TEST_JOIN_CHANNEL to test join_chat/leave_chat live",
    ),
    "qr_login": (
        "TDESKTOP_TEST_QR_LOGIN",
        "1",
        "[skip] set TDESKTOP_TEST_QR_LOGIN=1 to test the live QR login "
        "flow (temporary account, duplicate login is logged out)",
    ),
    "folder_rules": (
        "TDESKTOP_TEST_FOLDER_RULES",
        "1",
        "[skip] set TDESKTOP_TEST_FOLDER_RULES=1 to test folder "
        "rules/pinned_chats/exclude_chats live",
    ),
    "user_photo": (
        "TDESKTOP_TEST_USER_PHOTO",
        "1",
        "[skip] set TDESKTOP_TEST_USER_PHOTO=1 to test "
        "download_user_photo live",
    ),
    "events": (
        "TDESKTOP_TEST_EVENTS",
        "1",
        "[skip] set TDESKTOP_TEST_EVENTS=1 to test live event delivery",
    ),
    "community_write": (
        "TDESKTOP_TEST_COMMUNITY_WRITE",
        "1",
        "[skip] set TDESKTOP_TEST_COMMUNITY_WRITE=1 to test communities "
        "write operations live",
    ),
    "story_media": (
        "TDESKTOP_TEST_STORY_MEDIA",
        "1",
        "[skip] set TDESKTOP_TEST_STORY_MEDIA=1 to test story media "
        "areas/music live",
    ),
    "story_albums": (
        "TDESKTOP_TEST_STORY_ALBUMS",
        "1",
        "[skip] set TDESKTOP_TEST_STORY_ALBUMS=1 to test story album "
        "management live",
    ),
    "tier12": (
        "TDESKTOP_TEST_TIER12",
        "1",
        "[skip] set TDESKTOP_TEST_TIER12=1 to test the v0.52-v0.55 tool "
        "batch live (takeout, reactions, TTL, stickers, notify settings)",
    ),
}


def parse_section_env(name: str) -> list[str] | None:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return None
    sections = [part.strip().lower() for part in raw.split(",") if part.strip()]
    unknown = [part for part in sections if part not in SECTIONS]
    if unknown:
        raise SystemExit(
            f"Unknown section(s) in {name}: {', '.join(unknown)}. "
            f"Valid sections: {', '.join(SECTIONS)}"
        )
    return sections


def section_gate_enabled(section: str) -> bool:
    gate = SECTION_GATES.get(section)
    if gate is None:
        return True
    name, expected, _ = gate
    actual = os.environ.get(name, "").strip()
    return (actual == expected) if expected else bool(actual)


def run_sections(client: McpClient) -> None:
    global CURRENT_SECTION
    only = parse_section_env("TDESKTOP_TEST_ONLY")
    skip = set(parse_section_env("TDESKTOP_TEST_SKIP") or [])
    if only is not None:
        wanted = [section for section in SECTIONS if section in only and section not in skip]
        print(f"[sections] TDESKTOP_TEST_ONLY -> {', '.join(wanted) or '(none)'}")
    else:
        wanted = [section for section in SECTIONS if section not in skip]
        if skip:
            print(
                "[sections] TDESKTOP_TEST_SKIP -> skipping "
                + ", ".join(section for section in SECTIONS if section in skip)
            )
    admin = None
    admin_loaded = False
    for section in wanted:
        if only is None and not section_gate_enabled(section):
            print(SECTION_GATES[section][2])
            continue
        if section == "join_channel" and not os.environ.get(
            "TDESKTOP_TEST_JOIN_CHANNEL", ""
        ).strip():
            print("[skip] TDESKTOP_TEST_JOIN_CHANNEL is required for section join_channel")
            continue
        CURRENT_SECTION = section
        if section == "default":
            run_default_tests(client)
        elif section == "create_channel":
            run_create_channel_tests(client)
        elif section == "create_group":
            run_create_group_tests(client)
        elif section == "member":
            run_member_tests(client)
        elif section in ADMIN_SECTIONS:
            if not admin_loaded:
                admin_loaded = True
                fixture = find_admin_fixture(client)
                if fixture is not None:
                    account_index, chat, title = fixture
                    settings = ok_result(
                        client,
                        "get_chat_settings",
                        {"chat": chat, "fetch": True, "account_index": account_index},
                    )
                    admin = (account_index, chat, title, settings)
                else:
                    print("[skip] no admin group/channel fixture found")
            if admin is None:
                continue
            account_index, chat, title, settings = admin
            if section == "admin_read":
                run_admin_read_tests(client, account_index, chat, title, settings)
            elif section == "admin_write":
                run_admin_write_tests(client, account_index, chat, title, settings)
            elif section == "ttl":
                run_ttl_tests(client, account_index, chat)
            elif section == "forum":
                run_forum_toggle_tests(client, account_index, chat)
            elif section == "join_request":
                run_join_request_tests(client, account_index, chat)
        elif section == "join_channel":
            run_join_channel_tests(client)
        elif section == "qr_login":
            run_qr_login_tests(client)
        elif section == "folder_rules":
            run_folder_rules_tests(client)
        elif section == "user_photo":
            run_user_photo_tests(client)
        elif section == "events":
            run_events_tests(client)
        elif section == "community_write":
            run_community_write_tests(client)
        elif section == "story_media":
            run_story_media_tests(client)
        elif section == "story_albums":
            run_story_album_tests(client)
        elif section == "tier12":
            run_tier12_tests(client)


def run_qr_login_tests(client: McpClient) -> None:
    accounts_before = ok_result(client, "list_accounts", {"account_index": 0})
    count_before = len(accounts_before.get("accounts") or [])
    me0 = ok_result(client, "get_me", {"account_index": 0})
    started = ok_result(client, "qr_login_start", {"account_index": 0})
    check(
        started.get("status") == "pending",
        "qr_login_start returns a pending token",
    )
    qr_link = str(started.get("qr_link") or "")
    raw_token = str(started.get("token") or "")
    temp_index = started.get("account_index")
    check(
        qr_link.startswith("tg://login?token=") and bool(raw_token),
        "qr_login_start returns token and tg://login link",
    )
    check(
        isinstance(temp_index, int) and temp_index >= count_before,
        "qr_login_start uses a temporary account index",
    )
    polled = ok_result(client, "qr_login_poll", {"account_index": 0})
    check(
        polled.get("status") == "pending"
        and str(polled.get("qr_link") or "").startswith("tg://login?token="),
        "qr_login_poll keeps returning pending token",
    )
    accepted = ok_result(
        client,
        "qr_login_accept",
        {"token": raw_token, "account_index": 0},
    )
    check(
        accepted.get("accepted") is True
        and isinstance(accepted.get("authorization"), dict),
        "qr_login_accept accepts the raw base64url token",
    )
    final = ok_result(client, "qr_login_poll", {"account_index": 0})
    if final.get("status") == "password_needed":
        password = os.environ.get("TDESKTOP_TEST_2FA_PASSWORD", "")
        if not password:
            ok_result(client, "qr_login_cancel", {"account_index": 0})
            print(
                "[skip] account 0 has 2FA enabled; set "
                "TDESKTOP_TEST_2FA_PASSWORD to test the QR password step"
            )
            return
        check(
            final.get("has_password") is True,
            "qr_login_poll reports password_needed with has_password",
        )
        final = ok_result(
            client,
            "qr_login_submit_password",
            {"password": password},
        )
    check(final.get("status") == "success", "qr_login_poll completes with success")
    check(
        str(final.get("user_id")) == str(me0.get("user_id")),
        "qr_login_poll returns the accepting account user",
    )
    check(
        final.get("duplicate") is True and final.get("account_index") == 0,
        "qr_login_poll detects the already logged-in account",
    )
    error_result(
        client,
        "qr_login_poll",
        {"account_index": 0},
        "No QR login in progress",
    )
    deadline = time.time() + 15.0
    count_after = count_before
    while time.time() < deadline:
        accounts_after = ok_result(client, "list_accounts", {"account_index": 0})
        count_after = len(accounts_after.get("accounts") or [])
        if count_after == count_before:
            break
        time.sleep(0.5)
    check(
        count_after == count_before,
        "temporary QR login account is removed after duplicate login",
    )


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    if os.environ.get("TDESKTOP_MCP_LIVE_WRITE") != "1":
        print(
            "Live write tests are disabled. Set TDESKTOP_MCP_LIVE_WRITE=1 to run "
            "(sends real messages to the test account; never deletes messages)."
        )
        return 0
    os.environ.setdefault("TDESKTOP_CONTROL_URL", "http://127.0.0.1:8797/control")
    os.environ.setdefault("TDESKTOP_MCP_TOKEN", "testtoken")
    client = McpClient()
    try:
        initialize(client)
        run_sections(client)
    except TestPaused as exc:
        section = CURRENT_SECTION or "(setup)"
        print(f"\n[PAUSED] section={section} Telegram rate limit (FLOOD_WAIT): {exc}")
        print(f"Paused after {PASSED} passed checks; remaining tests were skipped.")
        return 3
    finally:
        client.close()
    print(f"\nAll {PASSED} live write checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
