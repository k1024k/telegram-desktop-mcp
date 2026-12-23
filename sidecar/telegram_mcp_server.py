#!/usr/bin/env python3
"""MCP stdio sidecar for the locally running Telegram Desktop control channel.

This process implements the MCP protocol (tools/list, tools/call, ...) over
stdio and forwards the actual work to Telegram Desktop's loopback-only HTTP
control endpoint (POST /control) embedded in the client.

Only the Python standard library is required, so tool schemas, descriptions,
MCP protocol tweaks and composite tools take effect immediately without
rebuilding tdesktop.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any

SERVER_NAME = "telegram-mcp"
SERVER_VERSION = "0.60.0"
SUPPORTED_PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
DEFAULT_PROTOCOL_VERSION = "2025-03-26"
DEFAULT_CONTROL_URL = "http://127.0.0.1:8797/control"
DEFAULT_TIMEOUT_SECONDS = 25.0

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_ALIAS_FILE = os.path.join(ROOT_DIR, "sidecar", "contact_aliases.json")
_ALIAS_LOCK = threading.Lock()
_STDOUT_LOCK = threading.Lock()
_STOP_EVENT = threading.Event()
_PROGRESS_LOCAL = threading.local()
_RESOURCE_LOCK = threading.Lock()
_RESOURCE_SUBSCRIPTIONS: set[str] = set()
_RESOURCE_WATCHER_STARTED = False
_RATE_LOCK = threading.Lock()
_RATE_CALLS: dict[str, list[float]] = {"all": [], "write": []}


def log(message: str) -> None:
    # MCP stdio: stdout is reserved for protocol messages, stderr is for logs.
    if os.environ.get("TDESKTOP_MCP_DEBUG"):
        print(f"[telegram-mcp] {message}", file=sys.stderr, flush=True)


def send_progress(
    progress: float,
    total: float | None = None,
    message: str | None = None,
) -> None:
    """Send an MCP notifications/progress for the current tools/call, if any."""
    token = getattr(_PROGRESS_LOCAL, "token", None)
    if token is None:
        return
    params: dict[str, Any] = {
        "progressToken": token,
        "progress": progress,
    }
    if total is not None:
        params["total"] = total
    if message:
        params["message"] = message
    write_message(
        {
            "jsonrpc": "2.0",
            "method": "notifications/progress",
            "params": params,
        }
    )


def tool_schema(
    name: str,
    description: str,
    properties: dict[str, Any] | None = None,
    required: list[str] | None = None,
    annotations: dict[str, Any] | None = None,
) -> dict[str, Any]:
    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties or {},
        "additionalProperties": False,
    }
    if required:
        schema["required"] = required
    tool: dict[str, Any] = {
        "name": name,
        "description": description,
        "inputSchema": schema,
        "outputSchema": {
            "type": "object",
            "description": (
                "JSON object returned in structuredContent; the exact shape "
                "depends on the tool and is described in the tool description."
            ),
            "additionalProperties": True,
        },
    }
    if annotations is not None:
        tool["annotations"] = annotations
    return tool


def account_index_schema() -> dict[str, Any]:
    return {
        "type": "integer",
        "minimum": 0,
        "description": (
            "Zero-based account index from list_accounts. "
            "Defaults to the active account."
        ),
    }


def chat_schema() -> dict[str, Any]:
    return {
        "type": "string",
        "description": "Chat id returned by list_chats (numeric string) or @username.",
    }


def message_id_schema() -> dict[str, Any]:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 0x7FFFFFFF,
        "description": "Server message id from get_messages/search_messages.",
    }


def scheduled_message_id_schema() -> dict[str, Any]:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 0x7FFFFFFF,
        "description": "Scheduled message id from get_scheduled_messages.",
    }


def limit_schema(default: int, minimum: int = 1, maximum: int = 100) -> dict[str, Any]:
    return {
        "type": "integer",
        "minimum": minimum,
        "maximum": maximum,
        "default": default,
    }


def bool_schema(default: bool, description: str) -> dict[str, Any]:
    return {
        "type": "boolean",
        "default": default,
        "description": description,
    }


def parse_mode_schema() -> dict[str, Any]:
    return {
        "type": "string",
        "enum": ["Markdown", "MarkdownV2", "HTML"],
        "description": (
            "Optional rich-text format of text, converted by the sidecar to "
            "plain text + entities. Markdown/MarkdownV2 supports *bold* or "
            "**bold**, _italic_, __underline__ or ^^underline^^, ~strike~ or "
            "~~strike~~, ||spoiler||, `code`, ```pre```, [text](url) and "
            "> quote lines. HTML supports <b>/<strong>, <i>/<em>, "
            "<u>/<ins>, <s>/<strike>/<del>, <code>, <pre>, <a href>, "
            "<blockquote>, <tg-spoiler> and <span class=\"tg-spoiler\">."
        ),
    }


def entities_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "description": (
            "Optional explicit entities instead of parse_mode. Each item is "
            "{type, offset, length} with UTF-16 offsets (same as Telegram); "
            "types: bold, italic, underline, strike, spoiler, code, pre "
            "(optional language), blockquote, text_link (required url), url, "
            "custom_emoji (required custom_emoji_id). "
            "Cannot be combined with parse_mode."
        ),
        "items": {
            "type": "object",
            "properties": {
                "type": {"type": "string"},
                "offset": {"type": "integer", "minimum": 0},
                "length": {"type": "integer", "minimum": 1},
                "url": {"type": "string"},
                "language": {"type": "string"},
                "collapsed": {"type": "boolean"},
                "custom_emoji_id": {
                    "type": ["string", "integer"],
                    "description": (
                        "Telegram custom emoji document id for type "
                        "custom_emoji (numeric string recommended)."
                    ),
                },
            },
            "required": ["type", "offset", "length"],
            "additionalProperties": True,
        },
    }


def silent_schema() -> dict[str, Any]:
    return {
        "type": "boolean",
        "description": (
            "Optional. true sends the message silently without notification "
            "sound; false explicitly disables silent mode; omit to use the "
            "client default."
        ),
    }


def schedule_date_schema() -> dict[str, Any]:
    return {
        "type": "integer",
        "minimum": 0,
        "maximum": 0x7FFFFFFF,
        "description": (
            "Optional Unix timestamp in seconds (must be in the future) to "
            "schedule the message instead of sending it immediately. "
            "0 or omitted sends immediately."
        ),
    }


def spoiler_schema() -> dict[str, Any]:
    return {
        "type": "boolean",
        "description": (
            "Optional. true marks the media as a spoiler (blurred until "
            "tapped)."
        ),
    }


def search_filter_schema() -> dict[str, Any]:
    return {
        "type": "string",
        "enum": [
            "all",
            "photo",
            "video",
            "photo_video",
            "document",
            "url",
            "gif",
            "voice",
            "music",
            "chat_photos",
            "phone_calls",
            "round_voice",
            "round_video",
            "mentions",
            "geo",
            "contacts",
            "pinned",
            "poll",
        ],
        "description": (
            "Optional content filter: all (default), photo, video, "
            "photo_video (photos+videos), document (files), url (links), "
            "gif, voice, music (audio), chat_photos, phone_calls, "
            "round_voice, round_video (video notes), mentions, geo "
            "(locations), contacts, pinned or poll. With a filter other "
            "than all, query may be omitted/empty."
        ),
    }


def unix_date_schema(description: str) -> dict[str, Any]:
    return {
        "type": "integer",
        "minimum": 0,
        "maximum": 0x7FFFFFFF,
        "description": description,
    }


def story_media_areas_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "maxItems": 30,
        "description": (
            "Optional story overlay areas (media_areas). Coordinates are "
            "percentages of the story canvas: x/y is the center (default "
            "50,50), w/h the size (default 20,20), rotation in degrees and "
            "radius the corner radius. Each item needs type: url (url), "
            "location (latitude, longitude, optional title/address/provider/"
            "venue_id/venue_type/country_iso2/city), weather (emoji, "
            "temperature_c, color), reaction (emoji or custom_emoji_id, "
            "optional flipped/dark) or channel_post (chat, message_id)."
        ),
        "items": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["url", "location", "weather", "reaction", "channel_post"],
                },
                "x": {"type": "number", "minimum": 0, "maximum": 100},
                "y": {"type": "number", "minimum": 0, "maximum": 100},
                "w": {"type": "number", "minimum": 0.1, "maximum": 100},
                "h": {"type": "number", "minimum": 0.1, "maximum": 100},
                "rotation": {"type": "number", "minimum": -360, "maximum": 360},
                "radius": {"type": "number", "minimum": 0, "maximum": 100},
                "url": {"type": "string"},
                "latitude": {"type": "number", "minimum": -90, "maximum": 90},
                "longitude": {"type": "number", "minimum": -180, "maximum": 180},
                "title": {"type": "string"},
                "address": {"type": "string"},
                "provider": {"type": "string"},
                "venue_id": {"type": "string"},
                "venue_type": {"type": "string"},
                "country_iso2": {"type": "string"},
                "city": {"type": "string"},
                "emoji": {"type": "string"},
                "temperature_c": {"type": "number", "minimum": -100, "maximum": 100},
                "color": {"type": "integer", "minimum": 0, "maximum": 0x7FFFFFFF},
                "custom_emoji_id": {"type": ["string", "integer"]},
                "flipped": {"type": "boolean"},
                "dark": {"type": "boolean"},
                "chat": {"type": "string"},
                "message_id": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 0x7FFFFFFF,
                },
            },
            "required": ["type"],
        },
    }


def bot_command_scope_properties() -> dict[str, Any]:
    return {
        "scope": {
            "type": "string",
            "enum": [
                "default",
                "users",
                "chats",
                "chat_admins",
                "peer",
                "peer_admins",
                "peer_user",
            ],
            "description": (
                "Bot command scope (default). peer/peer_admins require chat; "
                "peer_user requires chat and user."
            ),
        },
        "lang_code": {
            "type": "string",
            "description": "Optional language code; empty string for the default language.",
        },
        "chat": {
            "type": "string",
            "description": "Chat id or @username for peer/peer_admins/peer_user scopes.",
        },
        "user": {
            "type": "string",
            "description": "User id or @username for the peer_user scope.",
        },
    }


TOOLS: list[dict[str, Any]] = [
    tool_schema(
        "get_status",
        "Get Telegram Desktop status: app version, whether the app is locked "
        "or started, number of accounts and the active account.",
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "list_accounts",
        "List Telegram Desktop accounts with their index, login state, user id, "
        "name and username. Use account_index from this list in other tools.",
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "list_chats",
        "List chats from the main chat list, most recent first. Returns chat_id, "
        "type, title, username, unread count and a preview of the last message. "
        "Use type to filter channels, groups, users or bots.",
        properties={
            "account_index": account_index_schema(),
            "limit": limit_schema(20),
            "offset": limit_schema(0, 0, 1000000),
            "type": {
                "type": "string",
                "enum": ["all", "user", "bot", "group", "channel"],
                "default": "all",
                "description": (
                    "Optional chat type filter: channel (broadcast channels), "
                    "group (groups and supergroups), user or bot."
                ),
            },
            "query": {
                "type": "string",
                "description": (
                    "Optional case-insensitive substring filter by chat title "
                    "or username."
                ),
            },
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_messages",
        "Get recent messages of a chat, newest first. Uses locally cached "
        "messages and, when fetch is true, requests the latest slice from "
        "the server.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
            "limit": limit_schema(20),
            "before_id": limit_schema(0, 0, 0x7FFFFFFF),
            "fetch": bool_schema(
                True,
                "Request older messages from the server when they are not cached locally.",
            ),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "send_message",
        "Send a text message as the currently logged in Telegram user to a "
        "chat. Supports plain text or rich text via parse_mode (Markdown / "
        "MarkdownV2 / HTML) or explicit entities. Optional silent and "
        "schedule_date (Unix timestamp) send it silently or schedule it. "
        "This sends a real message from the user's account; confirm with "
        "the user before calling it.",
        properties={
            "chat": chat_schema(),
            "text": {"type": "string", "description": "Message text to send."},
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "account_index": account_index_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "disable_web_page_preview": bool_schema(
                False,
                "Disable link preview generation for URLs in the message.",
            ),
            "web_page_preview": bool_schema(
                True,
                "Set to false to disable link preview (same as disable_web_page_preview).",
            ),
            "force_large_media": bool_schema(
                False,
                "Force a large link preview via inputMediaWebPage (cannot be combined with force_small_media).",
            ),
            "force_small_media": bool_schema(
                False,
                "Force a small link preview via inputMediaWebPage (cannot be combined with force_large_media).",
            ),
            "webpage_url": {
                "type": "string",
                "description": (
                    "Optional URL to preview with inputMediaWebPage; when "
                    "force_large_media/force_small_media is set and this is "
                    "omitted, the first http(s) link in text is used."
                ),
            },
            "webpage_optional": bool_schema(
                True,
                "TL optional flag of inputMediaWebPage (default true).",
            ),
        },
        required=["chat", "text"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "reply_to_message",
        "Reply to a specific message in a chat with a text message. Sidecar "
        "wrapper around send_message with reply_to_id; supports parse_mode, "
        "entities, silent, schedule_date and link preview controls like "
        "send_message; sends a real message.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "text": {"type": "string", "description": "Reply text."},
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "account_index": account_index_schema(),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "disable_web_page_preview": bool_schema(
                False,
                "Disable link preview generation for URLs in the message.",
            ),
            "web_page_preview": bool_schema(
                True,
                "Set to false to disable link preview (same as disable_web_page_preview).",
            ),
            "force_large_media": bool_schema(
                False,
                "Force a large link preview via inputMediaWebPage (cannot be combined with force_small_media).",
            ),
            "force_small_media": bool_schema(
                False,
                "Force a small link preview via inputMediaWebPage (cannot be combined with force_large_media).",
            ),
            "webpage_url": {
                "type": "string",
                "description": (
                    "Optional URL to preview with inputMediaWebPage; when "
                    "force_large_media/force_small_media is set and this is "
                    "omitted, the first http(s) link in text is used."
                ),
            },
            "webpage_optional": bool_schema(
                True,
                "TL optional flag of inputMediaWebPage (default true).",
            ),
        },
        required=["chat", "message_id", "text"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_contact",
        "Send a contact card (shared contact) to a chat as the currently "
        "logged in Telegram user. Provide either user (an existing user "
        "with a phone number saved in your contacts) or phone with "
        "first_name (and optional last_name). This sends a real message; "
        "confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": (
                    "Chat id or @username of a user contact to share; the "
                    "contact must have a phone number saved in your contacts."
                ),
            },
            "phone": {
                "type": "string",
                "description": (
                    "Phone number for an arbitrary contact card (use with "
                    "first_name and optional last_name)."
                ),
            },
            "first_name": {
                "type": "string",
                "description": "First name for the contact card; required with phone.",
            },
            "last_name": {
                "type": "string",
                "description": "Optional last name for the contact card.",
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_location",
        "Send a geographic location (latitude/longitude) to a chat as the "
        "currently logged in user. Provide title and address (plus optional "
        "provider/venue_id/venue_type) to send a venue instead of a plain "
        "geo point. Optional reply_to_id, silent and schedule_date are "
        "supported. This sends a real message; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "latitude": {
                "type": "number",
                "minimum": -90,
                "maximum": 90,
                "description": "Latitude in degrees (-90..90).",
            },
            "longitude": {
                "type": "number",
                "minimum": -180,
                "maximum": 180,
                "description": "Longitude in degrees (-180..180).",
            },
            "title": {
                "type": "string",
                "description": "Optional venue name; requires address.",
            },
            "address": {
                "type": "string",
                "description": "Optional venue address; requires title.",
            },
            "provider": {
                "type": "string",
                "description": "Optional venue provider (defaults to telegram).",
            },
            "venue_id": {
                "type": "string",
                "description": "Optional venue id.",
            },
            "venue_type": {
                "type": "string",
                "description": "Optional venue type (defaults to other).",
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "latitude", "longitude"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_dice",
        "Send an animated dice/random emoji message (🎲 dice, 🎯 dart, 🎰 slot "
        "machine, ⚽ football, 🏀 basketball) to a chat. Optional reply_to_id, "
        "silent and schedule_date are supported. This sends a real message; "
        "confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "emoji": {
                "type": "string",
                "default": "🎲",
                "description": (
                    "Dice emoji: 🎲, 🎯, 🎰, ⚽ or 🏀. Defaults to 🎲."
                ),
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_poll",
        "Send a native poll or quiz to a chat. Provide question and 2-32 "
        "options; set quiz=true with correct_option (0-based index) for a "
        "quiz. Supports anonymous/public votes, multiple choice, shuffle, "
        "revoting_disabled, open_answers, close_period (seconds), "
        "description, solution (quiz only), solution_media (quiz only, local "
        "photo/video/document path shown with the solution), optional photo "
        "or media (local file attached to the poll), reply_to_id, silent and "
        "schedule_date. This sends a real message; confirm with the user "
        "before calling it.",
        properties={
            "chat": chat_schema(),
            "question": {
                "type": "string",
                "description": "Poll question (non-empty).",
            },
            "options": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 2,
                "maxItems": 32,
                "description": "2-32 non-empty answer options (each up to 100 characters).",
            },
            "quiz": bool_schema(False, "Send as a quiz with one correct answer."),
            "correct_option": {
                "type": "integer",
                "minimum": 0,
                "maximum": 31,
                "description": (
                    "0-based index of the correct option; required when "
                    "quiz is true."
                ),
            },
            "multiple_choice": bool_schema(False, "Allow multiple answers (not for quizzes)."),
            "public_votes": bool_schema(False, "Show who voted for each option."),
            "shuffle_answers": bool_schema(False, "Shuffle answer order."),
            "revoting_disabled": bool_schema(False, "Disable changing the vote."),
            "open_answers": bool_schema(False, "Allow others to add answers."),
            "hide_results_until_close": bool_schema(
                False,
                "Hide results until the poll closes (requires close_period > 0).",
            ),
            "close_period": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "default": 0,
                "description": "Auto-close after this many seconds; 0 means never.",
            },
            "description": {
                "type": "string",
                "description": "Optional description/caption text shown with the poll.",
            },
            "solution": {
                "type": "string",
                "description": "Optional explanation shown after answering a quiz (quiz only).",
            },
            "photo": {
                "type": "string",
                "description": (
                    "Optional local image path to attach as poll photo "
                    "(uploaded before the poll is sent)."
                ),
            },
            "media": {
                "type": "string",
                "description": (
                    "Optional local media path to attach to the poll "
                    "(image/video/document auto-detected; cannot be combined "
                    "with photo)."
                ),
            },
            "solution_media": {
                "type": "string",
                "description": (
                    "Optional local media path (image/video/document "
                    "auto-detected) attached to the quiz solution; requires "
                    "quiz=true. Can be combined with photo/media."
                ),
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "question", "options"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_todo_list",
        "Send a native todo list message to a chat. Provide title and 1-32 "
        "items; others_can_append / others_can_complete control whether "
        "other members may add or mark tasks. Optional reply_to_id, silent "
        "and schedule_date are supported. Todo lists may require Telegram "
        "Premium; this sends a real message, confirm with the user first.",
        properties={
            "chat": chat_schema(),
            "title": {
                "type": "string",
                "description": "Todo list title (non-empty).",
            },
            "items": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 32,
                "description": "1-32 non-empty todo items.",
            },
            "others_can_append": bool_schema(False, "Allow others to add tasks."),
            "others_can_complete": bool_schema(False, "Allow others to mark tasks."),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "title", "items"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_scheduled_messages",
        "List scheduled messages of a chat (messages scheduled with "
        "schedule_date). message_id values returned here are the ids to pass "
        "to delete_scheduled_message; pending messages may have "
        "message_id 0 and pending=true.",
        properties={
            "chat": chat_schema(),
            "limit": limit_schema(20, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "delete_scheduled_message",
        "Delete one scheduled message of a chat. Use message_id from "
        "get_scheduled_messages. This changes real account state; confirm "
        "with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_chat_info",
        "Get detailed information about a chat: type, title, username, "
        "about/description, verification flags, member counts for channels, "
        "unread counters, mute state and last message preview. Set fetch=true "
        "to request fresh FullPeer info from Telegram first (about, member "
        "counts, etc.) instead of only using cached fields.",
        properties={
            "chat": chat_schema(),
            "fetch": bool_schema(
                False,
                "Request FullPeer info from Telegram before returning (waits up to 8 seconds).",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_chat_settings",
        "Read group or channel settings: default permissions "
        "(default_restrictions), your admin rights (admin_rights), slow "
        "mode, auto-delete ttl_period, history visibility, join mode "
        "(join_to_write / request_to_join), pending_requests_count, "
        "linked discussion chat, invite_link, anti_spam, signatures, "
        "forum/broadcast flags and capability flags. Set fetch=true to "
        "refresh FullPeer info first (waits up to 8 seconds).",
        properties={
            "chat": chat_schema(),
            "fetch": bool_schema(
                False,
                "Request FullPeer info from Telegram before returning (waits up to 8 seconds).",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_join_requests",
        "List pending join requests of a group or channel "
        "(messages.getChatInviteImporters with requested=true). Requires "
        "admin rights. Supports query search, optional link filter and "
        "offset_date/offset_user paging; returns requests with user info, "
        "date, about and approved_by when present.",
        properties={
            "chat": chat_schema(),
            "limit": limit_schema(20, 1, 100),
            "query": {
                "type": "string",
                "description": "Optional search query.",
            },
            "offset_date": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_user": {
                "type": "string",
                "description": (
                    "Pagination user id or @username from "
                    "next_offset_user."
                ),
            },
            "link": {
                "type": "string",
                "description": (
                    "Optional invite link to filter join requests by, "
                    "e.g. https://t.me/+hash."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_invite_importers",
        "List users who joined a group or channel via a specific invite "
        "link (messages.getChatInviteImporters). Requires admin rights and "
        "a link (get it from get_invite_links or export_invite_link; "
        "Telegram returns INVITE_HASH_EXPIRED without one). Optional query "
        "filter; supports offset_date/offset_user paging. Returns importers "
        "with user info, date, requested, via_filter_link, about and "
        "approved_by when present.",
        properties={
            "chat": chat_schema(),
            "link": {
                "type": "string",
                "description": (
                    "Invite link to filter by, e.g. https://t.me/+hash "
                    "(required)."
                ),
            },
            "query": {
                "type": "string",
                "description": "Optional search query.",
            },
            "limit": limit_schema(20, 1, 100),
            "offset_date": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_user": {
                "type": "string",
                "description": (
                    "Pagination user id or @username from "
                    "next_offset_user."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "link"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_message_by_link",
        "Read a message by its Telegram link: t.me/<username>/<post_id>, "
        "t.me/c/<channel_id>/<post_id>, tg://resolve?domain=...&post=..., "
        "tg://privatepost?channel=...&post=... (also works for topic links "
        "t.me/<username>/<topic>/<post>). Resolves the chat when needed and "
        "fetches the message from Telegram if not cached. Returns link, "
        "chat_id, title, type, username, message_id and the serialized "
        "message.",
        properties={
            "link": {
                "type": "string",
                "description": "Telegram message link (t.me/... or tg://...).",
            },
            "account_index": account_index_schema(),
        },
        required=["link"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_sticker_sets",
        "List installed sticker sets, masks, custom emoji sets, recent "
        "stickers or faved stickers. type=stickers (default), masks, emoji, "
        "recent, faved or all. With fetch=true (default) the list is "
        "refreshed from Telegram and per-set stickers are loaded for up to "
        "8 seconds (timed_out=true if not finished). Returns sets with "
        "set_id, access_hash, title, short_name, count, flags, "
        "install_date and stickers (document_id, index, emoji, format, "
        "width, height) up to stickers_per_set.",
        properties={
            "type": {
                "type": "string",
                "enum": ["stickers", "masks", "emoji", "recent", "faved", "all"],
                "default": "stickers",
                "description": "Which sticker sets to list.",
            },
            "fetch": bool_schema(
                True,
                "Refresh the list from Telegram first (waits up to 8 seconds).",
            ),
            "limit": limit_schema(20, 1, 100),
            "offset": limit_schema(0, 0, 1000000),
            "stickers_per_set": limit_schema(20, 0, 200),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "search_stickers",
        "Search sticker sets by keyword (messages.searchStickerSets) or "
        "search individual stickers by emoji (messages.searchStickers) "
        "when emoticon or emojis=true is given. Set mode returns matching "
        "sets with set_id, short_name, title, count, flags and preview "
        "stickers (up to stickers_per_set); emoji mode returns stickers "
        "with document_id, index, emoji, format and dimensions.",
        properties={
            "query": {
                "type": "string",
                "description": "Search keyword (required in set mode).",
            },
            "emoticon": {
                "type": "string",
                "description": "Emoji to search stickers for (enables emoji mode).",
            },
            "emojis": bool_schema(
                False,
                "Search custom emoji stickers (enables emoji mode).",
            ),
            "limit": limit_schema(20, 1, 100),
            "offset": limit_schema(0, 0, 1000000),
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "send_sticker",
        "Send a sticker by cached document_id or by sticker set short_name/"
        "set_id plus 0-based index. The set is fetched from Telegram when "
        "needed. Supports reply_to_id, silent and schedule_date. Sends a "
        "real message; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "document_id": {
                "type": ["string", "integer"],
                "description": "Cached sticker document id (from get_sticker_sets/search_stickers).",
            },
            "set": {
                "type": "string",
                "description": "Sticker set short_name or numeric set_id (use with index).",
            },
            "index": limit_schema(0, 0, 100000),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_message_views",
        "Read views/forwards/replies counters for channel or supergroup "
        "messages (messages.getMessagesViews). Pass message_id or "
        "message_ids (up to 100). increment=false (default) only reads "
        "counters; increment=true marks messages as viewed.",
        properties={
            "chat": chat_schema(),
            "message_id": limit_schema(0, 0, 0x7FFFFFFF),
            "message_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 0x7FFFFFFF,
                },
                "description": "Message ids to inspect.",
            },
            "increment": bool_schema(
                False,
                "Mark messages as viewed (increments view counters).",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_chat_boost_status",
        "Read boost status of a channel or supergroup "
        "(premium.getBoostsStatus): level, current_level_boosts, boosts, "
        "gift_boosts, next_level_boosts, boost_url, my_boost, "
        "my_boost_slots, premium_audience and prepaid_giveaways_count.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_sticker_set",
        "Fetch a sticker set by short_name or numeric set_id "
        "(messages.getStickerSet). Returns set metadata and stickers "
        "(document_id, index, emoji, format, width, height) up to limit "
        "(0 = all stickers, default 100).",
        properties={
            "set": {
                "type": "string",
                "description": "Sticker set short_name or numeric set_id.",
            },
            "limit": limit_schema(100, 0, 1000),
            "account_index": account_index_schema(),
        },
        required=["set"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_saved_gifs",
        "List saved GIFs (messages.getSavedGifs). With fetch=true (default) "
        "the list is refreshed from Telegram first. Returns gifs with "
        "document_id, mime_type, width, height, size and duration_ms.",
        properties={
            "fetch": bool_schema(True, "Refresh saved GIFs from Telegram first."),
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_chat_boost_list",
        "List boosts of a channel or supergroup (premium.getBoostsList). "
        "Set gifts=true to list gift boosts. Use next_offset as offset for "
        "the next page. Returns boosts with id, user info, date, expires, "
        "multiplier?, stars?, gift, giveaway, unclaimed and total count.",
        properties={
            "chat": chat_schema(),
            "gifts": bool_schema(
                False,
                "List gift boosts instead of regular boosts.",
            ),
            "limit": limit_schema(20, 1, 100),
            "offset": {
                "type": "string",
                "description": "Pagination token from next_offset.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "create_forum_topic",
        "Create a forum topic in a forum supergroup "
        "(messages.createForumTopic). Returns created=true, chat_id, "
        "topic_id, title, icon_color and icon_emoji_id when set. This "
        "creates real chat data; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "title": {
                "type": "string",
                "description": "Topic title (non-empty).",
            },
            "icon_color": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": (
                    "Optional topic icon color id (defaults to the first "
                    "available color)."
                ),
            },
            "icon_emoji_id": {
                "type": ["string", "integer"],
                "description": "Optional custom emoji id for the topic icon.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "title"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "edit_forum_topic",
        "Edit a forum topic (messages.editForumTopic): title, "
        "icon_emoji_id, closed and/or hidden. Provide at least one. Returns "
        "edited=true, chat_id, topic_id and changed fields. This changes "
        "real chat data; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "topic_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Topic root message id.",
            },
            "title": {
                "type": "string",
                "description": "New title (non-empty).",
            },
            "icon_emoji_id": {
                "type": ["string", "integer"],
                "description": "Custom emoji id for the topic icon (0 clears it).",
            },
            "closed": bool_schema(False, "Close or reopen the topic."),
            "hidden": bool_schema(False, "Hide or unhide the topic."),
            "account_index": account_index_schema(),
        },
        required=["chat", "topic_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "close_forum_topic",
        "Close a forum topic (messages.editForumTopic with closed=true). "
        "Returns updated=true, chat_id, topic_id, closed=true. This changes "
        "real chat data; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "topic_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Topic root message id.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "topic_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "reopen_forum_topic",
        "Reopen a closed forum topic (messages.editForumTopic with "
        "closed=false). Returns updated=true, chat_id, topic_id, "
        "closed=false. This changes real chat data; confirm with the user "
        "before calling it.",
        properties={
            "chat": chat_schema(),
            "topic_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Topic root message id.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "topic_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "pin_forum_topic",
        "Pin a forum topic (messages.updatePinnedForumTopic). Returns "
        "updated=true, chat_id, topic_id, pinned=true. This changes real "
        "chat data; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "topic_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Topic root message id.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "topic_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "unpin_forum_topic",
        "Unpin a forum topic (messages.updatePinnedForumTopic). Returns "
        "updated=true, chat_id, topic_id, pinned=false. This changes real "
        "chat data; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "topic_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Topic root message id.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "topic_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "update_profile",
        "Update the current account's profile (account.updateProfile): "
        "first_name, last_name (empty string clears it) and/or about/bio "
        "(empty string clears it). Provide at least one. Returns updated=true "
        "and the current profile (user_id, first_name, last_name, name, "
        "username, about, birthday?). This changes the real account profile; "
        "confirm with the user before calling it.",
        properties={
            "first_name": {
                "type": "string",
                "description": "New first name (non-empty).",
            },
            "last_name": {
                "type": "string",
                "description": "New last name (empty string clears it).",
            },
            "about": {
                "type": "string",
                "description": "New bio/about text (empty string clears it).",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "update_username",
        "Change the current account's username (account.updateUsername). "
        "Pass an empty string to remove the username. Returns updated=true "
        "and the current profile. This changes the real account username; "
        "confirm with the user before calling it.",
        properties={
            "username": {
                "type": "string",
                "description": "New username (without @); empty string removes it.",
            },
            "account_index": account_index_schema(),
        },
        required=["username"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "update_birthday",
        "Set or clear the current account's birthday "
        "(account.updateBirthday). Provide day (1-31) and month (1-12) with "
        "optional year, or clear=true to remove it. Returns updated=true and "
        "the current profile. This changes the real account profile; confirm "
        "with the user before calling it.",
        properties={
            "day": limit_schema(0, 0, 31),
            "month": limit_schema(0, 0, 12),
            "year": limit_schema(0, 0, 2100),
            "clear": bool_schema(False, "Remove the birthday."),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "set_profile_photo",
        "Set the current account's profile photo: either reuse an existing "
        "cached photo via photo_id (photos.updateProfilePhoto) or upload a "
        "local image via file_path (photos.uploadProfilePhoto, PNG/JPG/"
        "WebP). Provide exactly one of photo_id or file_path. Returns "
        "updated=true, photo_id? and user_id. This changes the real account "
        "avatar; confirm with the user before calling it.",
        properties={
            "photo_id": {
                "type": ["string", "integer"],
                "description": "Cached Telegram photo id to use as profile photo.",
            },
            "file_path": {
                "type": "string",
                "description": "Local image file path to upload as profile photo.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "remove_profile_photo",
        "Remove the current account's profile photo "
        "(photos.updateProfilePhoto with inputPhotoEmpty). Returns "
        "removed=true and user_id. This changes the real account avatar; "
        "confirm with the user before calling it.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "search_messages",
        "Search messages inside one chat on the server. Supports a text "
        "query, content filters (photo/video/document/url/gif/voice/music/"
        "pinned/poll/...), date range (min_date/max_date Unix seconds) and "
        "sender filter (from). Returns matching messages newest first.",
        properties={
            "chat": chat_schema(),
            "query": {
                "type": "string",
                "description": (
                    "Text query. Required unless filter is set to something "
                    "other than all."
                ),
            },
            "filter": search_filter_schema(),
            "min_date": unix_date_schema(
                "Optional minimum message date (Unix seconds, 0 = no limit)."
            ),
            "max_date": unix_date_schema(
                "Optional maximum message date (Unix seconds, 0 = no limit)."
            ),
            "from": {
                "type": "string",
                "description": (
                    "Optional sender user id or @username to filter by. "
                    "Supported in groups, channels and Saved Messages."
                ),
            },
            "account_index": account_index_schema(),
            "limit": limit_schema(20, 1, 50),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_pinned_messages",
        "Get pinned messages of a chat, newest first.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
            "limit": limit_schema(20, 1, 50),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "list_unread_chats",
        "List chats with unread messages from the 100 most recent chats in "
        "the main chat list. Sidecar-composed from list_chats.",
        properties={
            "account_index": account_index_schema(),
            "limit": limit_schema(20, 1, 100),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_chat_summary",
        "Sidecar composite: get a chat summary in one call. Returns chat "
        "info (via get_chat_info) together with the latest messages (via "
        "get_messages, newest first). Read-only.",
        properties={
            "chat": chat_schema(),
            "limit": limit_schema(10, 1, 50),
            "fetch": bool_schema(
                True,
                "Request fresh chat info and messages from the server.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "mark_chats_read",
        "Sidecar composite: mark several chats as read in one call (loops "
        "mark_chat_read over chats). Returns per-chat results plus "
        "marked_count and failed_count. This changes read state on the "
        "user's account; confirm with the user before calling it.",
        properties={
            "chats": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "string"},
                "description": (
                    "Chat ids, @usernames or t.me links to mark as read."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chats"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "mark_chat_read",
        "Mark all messages in a chat as read on the user's account.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "mute_chat",
        "Mute or unmute a chat for the user's account. When muted is true, "
        "seconds=0 mutes forever, seconds>0 mutes for that duration.",
        properties={
            "chat": chat_schema(),
            "muted": {
                "type": "boolean",
                "description": "True to mute, false to unmute.",
            },
            "seconds": {
                "type": "integer",
                "minimum": 0,
                "default": 0,
                "description": "Mute duration in seconds; 0 means forever. "
                "Ignored when muted is false.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "muted"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "unmute_chat",
        "Unmute a chat. Sidecar wrapper around mute_chat with muted=false.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "edit_message",
        "Edit the text of a message sent by the currently logged in user. "
        "Supports plain text or rich text via parse_mode (Markdown / "
        "MarkdownV2 / HTML) or explicit entities. Messages missing from the "
        "local cache are fetched automatically from Telegram once before the "
        "command runs.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "text": {
                "type": "string",
                "description": "New non-empty message text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "text"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "delete_message",
        "Delete one message from a chat. revoke=true deletes it for everyone "
        "when Telegram allows it; revoke=false deletes only locally.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "revoke": bool_schema(
                True,
                "Delete for everyone (true) or only locally (false).",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "delete_messages_bulk",
        "Delete several messages from a chat, one by one, in up to 100 ids. "
        "Sidecar wrapper around delete_message; returns deleted and failed lists.",
        properties={
            "chat": chat_schema(),
            "message_ids": {
                "type": "array",
                "items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 0x7FFFFFFF,
                },
                "minItems": 1,
                "maxItems": 100,
                "description": "Server message ids from get_messages/search_messages.",
            },
            "revoke": bool_schema(
                True,
                "Delete for everyone (true) or only locally (false).",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_ids"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "forward_message",
        "Forward one message from a chat to another chat, keeping the "
        "original sender info. Optional silent and schedule_date. This sends "
        "a real message.",
        properties={
            "from_chat": {
                "type": "string",
                "description": "Source chat id or @username.",
            },
            "message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Server message id in from_chat.",
            },
            "to_chat": {
                "type": "string",
                "description": "Target chat id or @username.",
            },
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["from_chat", "message_id", "to_chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "export_chat_history",
        "Export recent messages of one chat to a local JSON file (oldest first) "
        "by paging through get_messages.",
        properties={
            "chat": chat_schema(),
            "output_path": {
                "type": "string",
                "description": "Destination JSON file path.",
            },
            "limit": limit_schema(100, 1, 1000),
            "fetch": bool_schema(
                True,
                "Request older messages from the server when not cached locally.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "output_path"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "export_unread_messages",
        "Export recent messages of unread chats to a local JSON file, using "
        "list_chats + get_messages.",
        properties={
            "output_path": {
                "type": "string",
                "description": "Destination JSON file path.",
            },
            "limit_per_chat": limit_schema(20, 1, 100),
            "max_chats": limit_schema(20, 1, 100),
            "fetch": bool_schema(
                True,
                "Request messages from the server when not cached locally.",
            ),
            "account_index": account_index_schema(),
        },
        required=["output_path"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "wait_for_new_message",
        "Poll a chat for messages newer than a baseline message id and return "
        "as soon as new messages appear or after timeout_seconds. Simple "
        "polling implementation; blocks other sidecar calls while waiting.",
        properties={
            "chat": chat_schema(),
            "timeout_seconds": limit_schema(30, 1, 120),
            "since_message_id": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Baseline message id; defaults to the current "
                "latest message id in the chat.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_contact_alias",
        "Remember a local alias for a chat, so any tool accepting a chat id, "
        "username or alias understands it. Stored in a local sidecar JSON file.",
        properties={
            "alias": {
                "type": "string",
                "description": "Alias name, case-insensitive.",
            },
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["alias", "chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "list_contact_aliases",
        "List remembered contact aliases and their resolved chat ids.",
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "delete_contact_alias",
        "Forget a remembered contact alias (exact case-insensitive match).",
        properties={
            "alias": {"type": "string", "description": "Alias name to remove."},
        },
        required=["alias"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_message_link",
        "Build a t.me message link for a chat and message id (public username "
        "link or t.me/c/<channel>/<id> for private channels/supergroups).",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_messages_by_ids",
        "Fetch specific messages by their server message ids from the local "
        "cache, in the requested order.",
        properties={
            "chat": chat_schema(),
            "message_ids": {
                "type": "array",
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "minItems": 1,
                "maxItems": 100,
                "description": "Server message ids.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_ids"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_message_context",
        "Get a target message with surrounding messages before and after it. "
        "Uses local cache and optionally requests history around the target.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "before": limit_schema(5, 0, 20),
            "after": limit_schema(5, 0, 20),
            "fetch": bool_schema(
                True,
                "Request history around the target from the server when needed.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_history",
        "Get chat history (oldest first) by paging through get_messages. "
        "Sidecar-composed, up to 500 messages.",
        properties={
            "chat": chat_schema(),
            "limit": limit_schema(100, 1, 500),
            "fetch": bool_schema(
                True,
                "Request older messages from the server when not cached locally.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "send_typing",
        "Show the 'typing...' status in a chat; Telegram Desktop clears it "
        "automatically after a few seconds.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "pin_message",
        "Pin one message in a chat.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "unpin_message",
        "Unpin one message in a chat.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "unpin_all_messages",
        "Unpin all pinned messages in a chat.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "send_reaction",
        "Set one or more emoji reactions on a message (no-op for reactions "
        "already set by this account). Provide emoji or emojis (array, "
        "1-100 entries, duplicates removed). Returns chat_id, message_id, "
        "emoji (first), emojis, chosen (final chosen reactions), reacted, "
        "changed, added/removed and skipped. Note: non-Premium accounts can "
        "keep only one reaction, so multiple emojis end with the last one.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "emoji": {
                "type": "string",
                "description": "Emoji reaction, e.g. 👍.",
            },
            "emojis": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "string"},
                "description": (
                    "Multiple emoji reactions to set at once (e.g. "
                    "[\"👍\", \"🔥\"])."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "remove_reaction",
        "Remove this account's emoji reaction from a message.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "emoji": {"type": "string", "description": "Emoji reaction to remove."},
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "emoji"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_message_reactions",
        "Get the reaction list of a message, including counts and whether the "
        "current account reacted.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_reaction_users",
        "List users who reacted to a message (messages.getMessageReactionsList), "
        "optionally filtered to one emoji or custom emoji, with date, my flag "
        "and pagination via offset/next_offset.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "emoji": {
                "type": "string",
                "description": (
                    "Optional emoji reaction to filter by (e.g. 👍). Omit "
                    "to list users across all reactions."
                ),
            },
            "custom_emoji_id": {
                "type": ["string", "integer"],
                "description": (
                    "Optional custom emoji document id to filter by "
                    "(instead of emoji)."
                ),
            },
            "limit": limit_schema(50, 1, 100),
            "offset": {
                "type": "string",
                "description": "Pagination offset from a previous next_offset.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "archive_chat",
        "Archive a chat.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "unarchive_chat",
        "Unarchive a chat.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_me",
        "Get the currently logged in user's profile information.",
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_full_user",
        "Get profile info of a user by id or @username. By default uses cached "
        "fields; set fetch=true to request fresh FullPeer info from Telegram "
        "first (about, phone, online status, etc.).",
        properties={
            "user": {
                "type": "string",
                "description": "User id or @username.",
            },
            "fetch": bool_schema(
                False,
                "Request FullPeer info from Telegram before returning (waits up to 8 seconds).",
            ),
            "account_index": account_index_schema(),
        },
        required=["user"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_user_status",
        "Get the online/last-seen status of a user by id or @username.",
        properties={
            "user": {
                "type": "string",
                "description": "User id or @username.",
            },
            "account_index": account_index_schema(),
        },
        required=["user"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "list_contacts",
        "List contacts with cached profile fields, sorted by name.",
        properties={
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 100000),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "search_contacts",
        "Search contacts by name, username or phone number substring.",
        properties={
            "query": {
                "type": "string",
                "description": "Case-insensitive substring query.",
            },
            "limit": limit_schema(20, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["query"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "add_contact",
        "Add a Telegram user to contacts. Provide either user (user id or "
        "@username; optional phone, defaults to cached/contact phone) or "
        "phone + first_name (+ optional last_name). share_phone=true also "
        "grants phone privacy exception. Sends a real contacts.addContact / "
        "contacts.importContacts request; confirm with the user first.",
        properties={
            "user": {
                "type": "string",
                "description": "Existing Telegram user id or @username (contacts.addContact mode).",
            },
            "phone": {
                "type": "string",
                "description": "Phone number (required with first_name in import mode; optional override with user).",
            },
            "first_name": {
                "type": "string",
                "description": "First name; required with phone, optional with user (defaults to user's name).",
            },
            "last_name": {
                "type": "string",
                "description": "Optional last name.",
            },
            "share_phone": bool_schema(
                False,
                "When true, add a phone privacy exception so the contact can see your phone number.",
            ),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "delete_contact",
        "Remove a user from contacts (contacts.deleteContacts). Provide user "
        "(user id or @username) or phone (must match an existing contact). "
        "Returns deleted=true and was_contact; confirm with the user first.",
        properties={
            "user": {
                "type": "string",
                "description": "Contact user id or @username.",
            },
            "phone": {
                "type": "string",
                "description": "Contact phone number (digits matched against local contacts).",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "import_contacts",
        "Import 1-100 phone contacts in one contacts.importContacts request. "
        "Each entry needs phone and first_name (last_name optional). Returns "
        "imported entries with resolved user_id/user_name, retry_contacts and "
        "not_imported entries. Sends a real request; confirm with the user "
        "first.",
        properties={
            "contacts": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {
                    "type": "object",
                    "properties": {
                        "phone": {"type": "string"},
                        "first_name": {"type": "string"},
                        "last_name": {"type": "string"},
                    },
                    "required": ["phone", "first_name"],
                },
                "description": "Contacts to import: [{phone, first_name, last_name?}].",
            },
            "account_index": account_index_schema(),
        },
        required=["contacts"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "delete_contacts",
        "Remove 1-100 contacts in one contacts.deleteContacts request. "
        "Provide users (user ids or @usernames) or phones (digits matched "
        "against local contacts), not both. Returns deleted_count, deleted "
        "entries and optional not_found phones. Confirm with the user first.",
        properties={
            "users": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "string"},
                "description": "User ids or @usernames to remove from contacts.",
            },
            "phones": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "string"},
                "description": "Phone numbers matched against local contacts.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_story",
        "Post a photo or video story (stories.sendStory). file_path is a local "
        "photo (max 10 MB) or video (max 30 MB, max 60 seconds). Optional "
        "caption with parse_mode/entities, privacy (everyone/contacts/"
        "close_friends/selected), allow_users (required with privacy=selected), "
        "exclude_users (for everyone/contacts), period in seconds (60-604800, "
        "default 86400), pinned, no_forwards, optional music (local audio file "
        "path to attach to the story), albums (array of album ids to add the "
        "story to), media_areas (overlay areas), and chat (channel; omit to post "
        "to your own story). Returns sent, story_id, expires_at and media kind. "
        "Sends a real story; confirm with the user before calling it.",
        properties={
            "file_path": {
                "type": "string",
                "description": "Local photo or video file path.",
            },
            "caption": {
                "type": "string",
                "description": "Optional story caption.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "privacy": {
                "type": "string",
                "enum": ["everyone", "contacts", "close_friends", "selected"],
                "description": (
                    "Who can see the story (default everyone). selected = "
                    "only allow_users can view it."
                ),
            },
            "allow_users": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "User ids or @usernames allowed to view the story; "
                    "requires privacy=selected."
                ),
            },
            "exclude_users": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "User ids or @usernames excluded from viewing the story "
                    "(privacy everyone/contacts)."
                ),
            },
            "period": {
                "type": "integer",
                "minimum": 60,
                "maximum": 604800,
                "default": 86400,
                "description": (
                    "Story lifetime in seconds (default 86400 = 24h). "
                    "Telegram accepts 21600, 43200, 86400, 172800; other "
                    "values return STORY_PERIOD_INVALID."
                ),
            },
            "pinned": bool_schema(True, "Pin the story to the profile."),
            "no_forwards": bool_schema(False, "Disable forwarding the story."),
            "music": {
                "type": "string",
                "description": "Optional local audio file path to attach as story music.",
            },
            "albums": {
                "type": "array",
                "maxItems": 20,
                "items": {"type": "integer", "minimum": 1},
                "description": "Optional story album ids to include the story in.",
            },
            "media_areas": story_media_areas_schema(),
            "chat": {
                "type": "string",
                "description": "Optional channel id/@username; omit to post to your own story.",
            },
            "account_index": account_index_schema(),
        },
        required=["file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "edit_message_media",
        "Replace the media of an existing message with a local photo, video, "
        "audio or document file (messages.editMessage via tdesktop upload). "
        "Works for single media messages and for one item of an album "
        "(grouped) message; editing an album item keeps the album grouping "
        "and only changes that item's media/caption. "
        "caption/parse_mode/entities optionally update the caption; omit "
        "caption to keep the current caption. Optional spoiler. Only works "
        "for messages in the local cache and media types Telegram allows to "
        "edit. Sends a real edit; confirm with the user first.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "file_path": {
                "type": "string",
                "description": "Local replacement media file path (one of file_path/photo_id/document_id/media_message_id).",
            },
            "photo_id": {
                "type": ["string", "integer"],
                "description": "Cached Telegram photo id to use as replacement media (no upload).",
            },
            "document_id": {
                "type": ["string", "integer"],
                "description": "Cached Telegram document id to use as replacement media (no upload).",
            },
            "media_message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Source message id whose photo/document media is reused as replacement.",
            },
            "media_chat": {
                "type": "string",
                "description": "Chat of media_message_id (defaults to chat).",
            },
            "caption": {
                "type": "string",
                "description": "Optional new caption; omit to keep the existing caption.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "spoiler": spoiler_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "list_my_stories",
        "List active stories of the current account (or a channel with chat) "
        "from the local cache; fetch=true loads story sources if needed. "
        "Returns chat_id, title, stories (serialized story objects or basic "
        "id/date/expires entries), count and sources_known.",
        properties={
            "chat": {
                "type": "string",
                "description": "Optional channel id/@username; omit for own stories.",
            },
            "fetch": bool_schema(True, "Load story sources from the server if not known yet."),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "delete_story",
        "Delete one or more stories (stories.deleteStories). Provide story_id "
        "or story_ids (1-100); optional chat defaults to own account (or a "
        "channel you can manage). Returns deleted story ids and count.",
        properties={
            "chat": {
                "type": "string",
                "description": "Optional channel id/@username; omit for own stories.",
            },
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Single story id to delete.",
            },
            "story_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Multiple story ids to delete.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "edit_story",
        "Edit an existing story (stories.editStory). Provide at least one of "
        "caption (with optional parse_mode/entities), privacy, allow_users or "
        "exclude_users, file_path (replace the story photo/video with a local "
        "photo max 10 MB or video max 30 MB/60 s), music (local audio file to "
        "set as story music), remove_music=true (remove story music) or "
        "media_areas (replace overlay areas; empty array clears them). Privacy "
        "supports everyone/contacts/close_friends/selected; allow_users "
        "requires privacy=selected and exclude_users works with "
        "everyone/contacts. Optional chat defaults to own account (or a "
        "channel you can edit). Returns edited, chat_id, story_id and updated "
        "fields (media, music, music_removed, media_areas_count).",
        properties={
            "chat": {
                "type": "string",
                "description": "Optional channel id/@username; omit for own stories.",
            },
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story id to edit.",
            },
            "caption": {
                "type": "string",
                "description": "Optional new caption.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "privacy": {
                "type": "string",
                "enum": ["everyone", "contacts", "close_friends", "selected"],
                "description": (
                    "Optional new privacy setting; selected = only "
                    "allow_users can view the story."
                ),
            },
            "allow_users": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "User ids or @usernames allowed to view the story; "
                    "requires privacy=selected."
                ),
            },
            "exclude_users": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "User ids or @usernames excluded from viewing the story "
                    "(privacy everyone/contacts)."
                ),
            },
            "file_path": {
                "type": "string",
                "description": "Optional local replacement photo or video file path.",
            },
            "music": {
                "type": "string",
                "description": "Optional local audio file path to set as story music.",
            },
            "remove_music": bool_schema(False, "Remove story music (cannot be combined with music)."),
            "media_areas": story_media_areas_schema(),
            "account_index": account_index_schema(),
        },
        required=["story_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_story_albums",
        "List story albums of the current account's own stories "
        "(stories.getAlbums). Returns albums with album_id, title and "
        "optional icon_photo_id/icon_video_id, plus count.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_story_album_stories",
        "List story ids in one of the current account's story albums in album "
        "order (stories.getAlbumStories). Supports offset/limit paging. "
        "Returns album_id, story_ids, count, total and optional next_offset.",
        properties={
            "album_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story album id from get_story_albums.",
            },
            "offset": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Offset into the album stories (default 0).",
            },
            "limit": limit_schema(50, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["album_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "create_story_album",
        "Create a story album for the current account's own stories "
        "(stories.createAlbum). Title is 1-12 characters; optional story_ids "
        "adds existing own story ids to the new album. Returns created, "
        "album_id, title and optional icon ids.",
        properties={
            "title": {
                "type": "string",
                "minLength": 1,
                "maxLength": 12,
                "description": "Album title (1-12 characters).",
            },
            "story_ids": {
                "type": "array",
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Optional own story ids to include in the new album.",
            },
            "account_index": account_index_schema(),
        },
        required=["title"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "update_story_album",
        "Update a story album of the current account's own stories "
        "(stories.updateAlbum). Provide at least one of title (1-12 "
        "characters), add_story_ids, delete_story_ids or order (full ordered "
        "list of story ids in the album). Returns updated, album_id, title "
        "and optional icon ids.",
        properties={
            "album_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story album id from get_story_albums.",
            },
            "title": {
                "type": "string",
                "minLength": 1,
                "maxLength": 12,
                "description": "Optional new album title (1-12 characters).",
            },
            "add_story_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Story ids to add to the album.",
            },
            "delete_story_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Story ids to remove from the album.",
            },
            "order": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Full ordered list of story ids in the album.",
            },
            "account_index": account_index_schema(),
        },
        required=["album_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "delete_story_album",
        "Delete a story album of the current account's own stories "
        "(stories.deleteAlbum). The stories themselves are not deleted. "
        "Returns deleted and album_id.",
        properties={
            "album_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story album id from get_story_albums.",
            },
            "account_index": account_index_schema(),
        },
        required=["album_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "reorder_story_albums",
        "Reorder the current account's story albums (stories.reorderAlbums). "
        "order must list the album ids in the desired order. Returns "
        "reordered and order.",
        properties={
            "order": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Album ids in the desired order.",
            },
            "account_index": account_index_schema(),
        },
        required=["order"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "switch_account",
        "Switch the active Telegram Desktop account to the given account_index "
        "(from list_accounts). The account must be logged in. Returns "
        "switched, already_active, active_account_index and user info.",
        properties={
            "account_index": account_index_schema(),
        },
        required=["account_index"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "list_forum_topic_icons",
        "List the built-in forum topic icon colors and names supported by "
        "Telegram Desktop.",
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "search_global_messages",
        "Search messages across all chats on the server "
        "(messages.searchGlobal). Supports a text query, content filter, "
        "date range, scope (all/channels/groups/users) and pagination. "
        "Returns matching messages newest first with chat_id, chat_title, "
        "chat_type and chat_username on each item.",
        properties={
            "query": {
                "type": "string",
                "description": (
                    "Text query. Required unless filter is set to something "
                    "other than all."
                ),
            },
            "filter": search_filter_schema(),
            "scope": {
                "type": "string",
                "enum": ["all", "channels", "groups", "users"],
                "default": "all",
                "description": "Optional chat type scope for the search.",
            },
            "min_date": unix_date_schema(
                "Optional minimum message date (Unix seconds, 0 = no limit)."
            ),
            "max_date": unix_date_schema(
                "Optional maximum message date (Unix seconds, 0 = no limit)."
            ),
            "limit": limit_schema(20, 1, 50),
            "offset_rate": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_id": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_peer": {
                "type": "string",
                "description": (
                    "Optional pagination peer from a previous result's "
                    "next_offset_peer (chat id or @username)."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=[],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_chat_members",
        "List members or admins of a group, supergroup or channel. Supports "
        "supergroups/channels via channels.getParticipants and basic groups "
        "via messages.getFullChat.",
        properties={
            "chat": chat_schema(),
            "filter": {
                "type": "string",
                "enum": ["recent", "admins", "banned", "kicked", "bots", "search"],
                "default": "recent",
                "description": (
                    "Participant filter. banned/kicked/search accept an "
                    "optional query; basic groups only support recent/admins."
                ),
            },
            "query": {
                "type": "string",
                "description": "Optional search text for banned/kicked/search filters.",
            },
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_invite_links",
        "List invite links exported by an admin of a group or channel "
        "(messages.getExportedChatInvites). Defaults to links created by the "
        "current account; use admin to inspect another admin's links.",
        properties={
            "chat": chat_schema(),
            "admin": {
                "type": "string",
                "description": (
                    "Optional admin user id or @username whose links to list "
                    "(defaults to the current account)."
                ),
            },
            "limit": limit_schema(50, 1, 100),
            "revoked": bool_schema(False, "List revoked invite links instead of active ones."),
            "offset_date": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_link": {
                "type": "string",
                "description": "Pagination link from the last returned invite.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_common_chats",
        "List groups and channels that the current account shares with a "
        "user (messages.getCommonChats).",
        properties={
            "user": {
                "type": "string",
                "description": "User id or @username.",
            },
            "limit": limit_schema(50, 1, 100),
            "max_id": {
                "type": "integer",
                "minimum": 0,
                "maximum": 9007199254740991,
                "description": "Pagination cursor: next_max_id from a previous call.",
            },
            "account_index": account_index_schema(),
        },
        required=["user"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "list_forum_topics",
        "List topics of a forum supergroup (messages.getForumTopics), newest "
        "first. Supports text query, closed filter and offset pagination.",
        properties={
            "chat": chat_schema(),
            "query": {
                "type": "string",
                "description": "Optional topic title search query.",
            },
            "closed": {
                "type": "boolean",
                "description": "Optional filter: true for closed topics only, false for open only.",
            },
            "limit": limit_schema(20, 1, 100),
            "offset_date": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_id": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_topic": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_topic_messages",
        "Read messages inside a forum topic (messages.getReplies). Use "
        "topic_id from list_forum_topics and before_id for older messages. "
        "Alternatively pass message_id to locate the topic and return the "
        "page of messages ending at that message (topic_id is derived from "
        "the message when omitted).",
        properties={
            "chat": chat_schema(),
            "topic_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Forum topic id (root message id).",
            },
            "message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Message id inside a topic to locate context around.",
            },
            "limit": limit_schema(20, 1, 100),
            "before_id": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "pin_chat",
        "Pin a chat in the main chat list (messages.toggleDialogPin).",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "unpin_chat",
        "Unpin a chat from the main chat list (messages.toggleDialogPin).",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_draft",
        "Get the saved draft (cloud or local) of a chat, including text, "
        "entities and optional reply_to_id.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_draft",
        "Save a draft in a chat via Telegram's cloud drafts, with optional "
        "rich text via parse_mode/entities and an optional reply_to_id.",
        properties={
            "chat": chat_schema(),
            "text": {"type": "string", "description": "Draft text to save."},
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        required=["chat", "text"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "clear_draft",
        "Clear the saved draft of a chat.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_message_reads",
        "Get read receipts of a message: for private chats returns the "
        "read date (messages.getOutboxReadDate); for groups and channels "
        "returns the list of readers with dates (messages.getMessageReadParticipants).",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_call_history",
        "List call history entries (messages.search with the phone calls "
        "filter), newest first, with duration, video flag, state and peer info.",
        properties={
            "limit": limit_schema(50, 1, 100),
            "before_id": limit_schema(0, 0, 0x7FFFFFFF),
            "missed_only": bool_schema(False, "Only return missed calls."),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_channel_stats",
        "Get channel or supergroup statistics (stats.getBroadcastStats / "
        "stats.getMegagroupStats): period, followers/members, views, shares, "
        "reactions and top posters/admins/inviters for supergroups.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_event_cursor",
        "Get the current event cursor: head_event_id, oldest_event_id, "
        "buffered_count, dropped_count and epoch. Use head_event_id as "
        "since_id for get_events / wait_for_events, and epoch to detect a "
        "Telegram Desktop restart (epoch changes; event ids keep increasing "
        "for persisted events).",
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_events",
        "Read buffered events (new_message, offline_message, message_edited, "
        "message_deleted, reaction, read_outbox, poll_updated, "
        "pinned_changed, member_changed, chat_title_changed, admin_changed). "
        "If since_id is omitted, only events arriving after this call are "
        "considered. With timeout_ms > 0 (max 10000) the call long-polls until "
        "a matching event arrives or the timeout expires. Results are paged: "
        "at most 100 events per call; use next_event_id as the next since_id "
        "while has_more is true (or continue until count is 0). Optional "
        "types filters by event type.",
        properties={
            "since_id": {
                "type": "integer",
                "minimum": 0,
                "maximum": 9007199254740991,
                "description": "Return events with event_id > since_id. Omit to start from the current head.",
            },
            "timeout_ms": {
                "type": "integer",
                "minimum": 0,
                "maximum": 10000,
                "default": 0,
                "description": "Long-poll timeout in milliseconds; 0 returns immediately.",
            },
            "limit": limit_schema(20, 1, 100),
            "types": {
                "type": "array",
                "items": {"type": "string"},
                "maxItems": 32,
                "description": (
                    "Optional event type filter, e.g. [\"new_message\", "
                    "\"reaction\"]. Empty/omitted returns all types."
                ),
            },
            "account_index": account_index_schema(),
            "chat": {
                "type": "string",
                "description": "Optional chat filter: chat id, @username or alias.",
            },
            "incoming_only": bool_schema(
                True,
                "Skip events for messages sent by your own accounts.",
            ),
            "epoch": {
                "type": "string",
                "description": "Optional epoch from get_event_cursor; mismatch returns epoch_changed=true immediately.",
            },
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "wait_for_events",
        "Wait for events across chats/accounts (sidecar wrapper around "
        "long-polling get_events, up to 120 seconds). Returns as soon as at "
        "least one matching event arrives, or empty events with "
        "timed_out=true when the timeout expires. Supports the same filters "
        "as get_events (types/account_index/chat/incoming_only/epoch). Other "
        "tools keep working while this waits.",
        properties={
            "timeout_seconds": {
                "type": "integer",
                "minimum": 1,
                "maximum": 120,
                "default": 30,
                "description": "Total wait timeout in seconds (1..120).",
            },
            "since_id": {
                "type": "integer",
                "minimum": 0,
                "maximum": 9007199254740991,
                "description": "Return events with event_id > since_id. Omit to start from the current head.",
            },
            "limit": limit_schema(20, 1, 100),
            "types": {
                "type": "array",
                "items": {"type": "string"},
                "maxItems": 32,
                "description": (
                    "Optional event type filter, e.g. [\"new_message\"]. "
                    "Empty/omitted returns all types."
                ),
            },
            "account_index": account_index_schema(),
            "chat": {
                "type": "string",
                "description": "Optional chat filter: chat id, @username or alias.",
            },
            "incoming_only": bool_schema(
                True,
                "Skip events for messages sent by your own accounts.",
            ),
            "epoch": {
                "type": "string",
                "description": "Optional epoch from get_event_cursor; mismatch returns epoch_changed=true immediately.",
            },
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_message_stats",
        "Get statistics of a channel/supergroup message: views/forwards/"
        "reactions counts, views and reactions graphs (stats.getMessageStats "
        "+ channels.getMessages) and public forwards list "
        "(stats.getMessagePublicForwards). Requires channel admin rights; "
        "message stats are primarily supported for broadcast channel posts.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "limit": limit_schema(20, 1, 100),
            "offset": {
                "type": "string",
                "description": "Optional pagination token (next_offset from a previous call).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_user_photos",
        "List profile photos of a user (photos.getUserPhotos): photo_id, "
        "date, dc_id and sizes. Use next_after_id as after_id for pagination.",
        properties={
            "user": {
                "type": "string",
                "description": "User id or @username.",
            },
            "limit": limit_schema(20, 1, 100),
            "after_id": {
                "type": ["string", "integer"],
                "description": "Optional photo id to continue after (next_after_id from a previous call).",
            },
            "account_index": account_index_schema(),
        },
        required=["user"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "send_scheduled_now",
        "Send one scheduled message immediately (messages.sendScheduledMessages). "
        "Use message_id from get_scheduled_messages. This sends a real message; "
        "confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "message_id": scheduled_message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "edit_scheduled_message",
        "Edit the text of a scheduled message (message_id from "
        "get_scheduled_messages). Supports parse_mode (Markdown / MarkdownV2 / "
        "HTML) or explicit entities like edit_message.",
        properties={
            "chat": chat_schema(),
            "message_id": scheduled_message_id_schema(),
            "text": {
                "type": "string",
                "description": "New non-empty message text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "text"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_media_info",
        "Get media metadata of a cached message: type (photo/document/"
        "sticker/voice/video_note/animation/video/audio/poll/location/"
        "webpage/contact/call/todo/story/other), document_id/photo_id, "
        "file_name, size, mime, width/height, duration_ms and related fields.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "send_existing_media",
        "Resend an existing Telegram photo or document (file, video, "
        "sticker, GIF, voice, audio) without uploading: reference a source "
        "message via message_id (+ optional from_chat, default chat), a "
        "cached document_id, or a cached photo_id. Optional caption with "
        "parse_mode/entities, reply_to_id, silent and schedule_date. Sends "
        "a real message; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "from_chat": {
                "type": "string",
                "description": "Source chat for message_id; defaults to chat.",
            },
            "message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Source message id containing the media (cached locally).",
            },
            "document_id": {
                "type": ["string", "integer"],
                "description": "Cached Telegram document id to resend instead of message_id.",
            },
            "photo_id": {
                "type": ["string", "integer"],
                "description": "Cached Telegram photo id to resend instead of message_id.",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_photo",
        "Upload a local image file and send it as a photo (falls back to a "
        "document if it cannot be sent as a photo). Optional caption with "
        "parse_mode/entities, reply_to_id, silent and schedule_date. Sends a "
        "real message; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "file_path": {
                "type": "string",
                "description": "Absolute or relative local path to the image file.",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "spoiler": spoiler_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_document",
        "Upload a local file and send it as a document. Optional caption with "
        "parse_mode/entities, reply_to_id, silent and schedule_date. Sends a "
        "real message; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "file_path": {
                "type": "string",
                "description": "Absolute or relative local path to the file.",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "spoiler": spoiler_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_voice",
        "Upload a local OGG/OPUS audio file and send it as a voice message. "
        "Optional caption with parse_mode/entities, reply_to_id, silent and "
        "schedule_date. Sends a real message; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "file_path": {
                "type": "string",
                "description": "Local path to an OGG/OPUS audio file.",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_video",
        "Upload a local video file and send it as a native video message "
        "(mp4, mov, m4v, webm; other formats may be transcoded). Optional "
        "caption with parse_mode/entities, spoiler, reply_to_id, silent and "
        "schedule_date. Sends a real message; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "file_path": {
                "type": "string",
                "description": "Local path to the video file (mp4, mov, m4v, webm).",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "spoiler": spoiler_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_animation",
        "Upload a local animated GIF or video file and send it as an "
        "animation (GIF) message. Optional caption with parse_mode/entities, "
        "spoiler, reply_to_id, silent and schedule_date. Sends a real "
        "message; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "file_path": {
                "type": "string",
                "description": "Local path to an animated GIF or video file (mp4, mov, m4v, webm).",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "spoiler": spoiler_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_audio",
        "Upload a local audio file and send it as a music/audio message "
        "(mp3, m4a, aac, ogg, oga, opus, flac). Optional caption with "
        "parse_mode/entities, title/performer metadata overrides, "
        "reply_to_id, silent and schedule_date. Sends a real message; "
        "confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "file_path": {
                "type": "string",
                "description": "Local path to the audio file.",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "title": {
                "type": "string",
                "description": "Optional audio title metadata override.",
            },
            "performer": {
                "type": "string",
                "description": "Optional audio performer metadata override.",
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_video_note",
        "Upload a local short video file and send it as a round video note "
        "(mp4, mov, m4v, webm). Optional reply_to_id, silent and "
        "schedule_date. Sends a real message; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "file_path": {
                "type": "string",
                "description": "Local path to the video file (mp4, mov, m4v, webm).",
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "file_path"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_send_status",
        "Check the delivery status of a send started by send_message, "
        "reply_to_message, send_contact, send_location, send_dice, send_poll, "
        "send_todo_list, send_existing_media, send_photo, send_document or "
        "send_voice. Those tools return send_id (and message_id when known); "
        "use it to refresh queued/pending sends. Omit send_id to list the 50 "
        "most recent tracked sends.",
        properties={
            "send_id": {
                "type": ["string", "integer"],
                "description": (
                    "Send id returned by a send tool. Omit to list recent "
                    "tracked sends."
                ),
            },
        },
        required=[],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "sync_offline_events",
        "Scan unread chats and emit offline_message events for messages that "
        "arrived while not being tracked in real time (for example while "
        "Telegram Desktop was offline or the event buffer did not exist). "
        "Events are appended to the event buffer, persisted, delivered to "
        "waiters/webhook, and returned directly. Already emitted messages are "
        "skipped; each message is emitted at most once per run.",
        properties={
            "account_index": account_index_schema(),
            "chat": {
                "type": "string",
                "description": (
                    "Optional chat filter (chat_id, @username or alias). "
                    "Only unread chats are scanned."
                ),
            },
            "limit_per_chat": limit_schema(20, 1, 100),
            "max_chats": limit_schema(50, 1, 100),
            "incoming_only": bool_schema(
                True,
                "When true (default) skip outgoing messages.",
            ),
        },
        required=[],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "vote_poll",
        "Vote in a poll or quiz (messages.sendVote). options is a non-empty "
        "array of 0-based option indices or exact option texts; single-choice "
        "polls accept only one option, multiple_choice polls accept several. "
        "Returns the updated poll state (chosen/votes/total_voters) and "
        "voted=true. Voting changes your account state; confirm with the "
        "user before calling it.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "options": {
                "type": "array",
                "minItems": 1,
                "maxItems": 32,
                "items": {"type": ["integer", "string"]},
                "description": (
                    "0-based option indices or exact option texts to vote "
                    "for."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "options"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_poll_results",
        "Get results of a poll or quiz: question, flags (quiz, closed, "
        "public_votes, multiple_choice, voted, ...), total_voters and "
        "options with text, option code, votes, chosen and correct. With "
        "refresh=true (default) asks Telegram for fresh results "
        "(messages.getPollResults); refresh=false returns cached state "
        "immediately.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "refresh": bool_schema(
                True,
                "Request fresh results from Telegram (default true).",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "close_poll",
        "Close a poll or quiz so nobody can vote anymore (messages.editMessage "
        "with the poll media). Returns closed=true and the updated poll state; "
        "if the poll was already closed returns already_closed=true. Confirm "
        "with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    ),
    tool_schema(
        "download_media",
        "Download the photo or document attached to a cached message to a "
        "local file path (maximum 50 MB). Parent directories are created; "
        "existing files are kept unless overwrite=true. Returns path, size, "
        "media_type, file_name, document_id/photo_id, mime and dimensions.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "output_path": {
                "type": "string",
                "description": "Destination file path (absolute, or relative to the sidecar root).",
            },
            "overwrite": bool_schema(
                False,
                "Overwrite output_path if it already exists.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "output_path"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "forward_messages_bulk",
        "Forward 1-100 messages from one chat to another in a single batch "
        "(messages.forwardMessages), keeping the original sender info and "
        "album grouping when all items of an album are included. Source "
        "messages must be cached locally. Supports optional silent and "
        "schedule_date. Returns source_message_ids, forwarded message_ids "
        "and count; queued=true if Telegram did not confirm within 12 "
        "seconds. Sends real messages.",
        properties={
            "from_chat": {
                "type": "string",
                "description": "Source chat id or @username.",
            },
            "to_chat": {
                "type": "string",
                "description": "Target chat id or @username.",
            },
            "message_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 0x7FFFFFFF,
                },
                "description": "Server message ids in from_chat (cached locally).",
            },
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["from_chat", "to_chat", "message_ids"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_album",
        "Upload and send 2-10 local files as one album (grouped media). "
        "Files must be either all photos/videos or all documents; photos are "
        "compressed as photos, other files are sent as documents. Optional "
        "caption with parse_mode/entities (applies to the album), "
        "reply_to_id, silent and schedule_date. Sends real messages; confirm "
        "with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "file_paths": {
                "type": "array",
                "minItems": 2,
                "maxItems": 10,
                "items": {"type": "string"},
                "description": "2-10 local file paths (all photos/videos or all documents).",
            },
            "caption": {
                "type": "string",
                "description": "Optional album caption text.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "spoiler": spoiler_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "file_paths"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "translate_message",
        "Translate a message (chat + message_id) or arbitrary text via "
        "messages.translateText. Provide to_lang (e.g. en, ru, zh-Hans) and "
        "either chat + message_id or text. Returns translations array, text "
        "(first translation), count and to_lang.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "text": {
                "type": "string",
                "description": "Arbitrary text to translate (instead of chat + message_id).",
            },
            "to_lang": {
                "type": "string",
                "description": "Target language code, e.g. en, ru, zh-Hans.",
            },
            "account_index": account_index_schema(),
        },
        required=["to_lang"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "list_archived_chats",
        "List archived chats (folder id 1) with the same fields as "
        "list_chats. Supports type and query filtering and limit/offset "
        "paging. With fetch=true the archive is requested from Telegram when "
        "not loaded yet (waits up to 8 seconds).",
        properties={
            "limit": limit_schema(20, 1, 100),
            "offset": limit_schema(0, 0, 1000000),
            "type": {
                "type": "string",
                "enum": ["all", "user", "bot", "group", "channel"],
                "default": "all",
                "description": "Optional chat type filter.",
            },
            "query": {
                "type": "string",
                "description": "Optional case-insensitive title/username filter.",
            },
            "fetch": bool_schema(
                False,
                "Request archived chats from Telegram if not loaded.",
            ),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "list_folders",
        "List chat folders/filters (dialog filters) with folder_id, title, "
        "icon_emoji, color_index, is_default, chatlist flags, rules "
        "(contacts/non_contacts/groups/channels/bots/no_muted/no_read/"
        "no_archived), pinned/always/never counts. Use folder_id with "
        "get_folder_chats; folder_id 0 is the default All chats list.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_folder_chats",
        "List chats that belong to a folder from list_folders (folder_id 0 "
        "returns the main chat list). Supports query filtering and "
        "limit/offset paging. Membership is read from the locally loaded "
        "folder chat list; with fetch=true the main dialog list is "
        "requested from Telegram first when it is not loaded (waits up to "
        "8 seconds).",
        properties={
            "folder_id": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Folder id from list_folders (0 = All chats).",
            },
            "limit": limit_schema(20, 1, 100),
            "offset": limit_schema(0, 0, 1000000),
            "type": {
                "type": "string",
                "enum": ["all", "user", "bot", "group", "channel"],
                "default": "all",
                "description": "Optional chat type filter.",
            },
            "query": {
                "type": "string",
                "description": "Optional case-insensitive title/username filter.",
            },
            "fetch": bool_schema(
                False,
                "Request dialogs from Telegram if the main list is not loaded.",
            ),
            "account_index": account_index_schema(),
        },
        required=["folder_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "list_stories",
        "List active story sources (story strip) with peer info, unread "
        "counts and story ids/dates/expiry. Set include_hidden=true to also "
        "include hidden sources. With fetch=true (default) missing sources "
        "are requested from Telegram (waits up to 8 seconds).",
        properties={
            "include_hidden": bool_schema(
                False,
                "Also include hidden story sources.",
            ),
            "fetch": bool_schema(
                True,
                "Request story sources from Telegram when not loaded.",
            ),
            "limit": limit_schema(50, 1, 100),
            "limit_stories": limit_schema(20, 1, 100),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "edit_caption",
        "Edit the caption of a media message (photo, document, video, "
        "voice, GIF, etc.) or an album item. Supports parse_mode (Markdown / "
        "MarkdownV2 / HTML) or explicit entities like edit_message. Pass an "
        "empty caption to remove it. Only works for media whose caption can "
        "be edited; sends a real edit to Telegram.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "caption": {
                "type": "string",
                "description": "New caption text; empty string removes the caption.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "caption"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_story",
        "Get details of a story by chat and story_id: date/expires, privacy, "
        "caption, views/forwards/reactions, repost info, album ids and media "
        "metadata (photo_id/document_id/file_name/size/mime/dimensions). "
        "With fetch=true (default) an unknown story is resolved from "
        "Telegram first (waits up to 8 seconds).",
        properties={
            "chat": chat_schema(),
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story id from list_stories.",
            },
            "fetch": bool_schema(
                True,
                "Resolve the story from Telegram if not cached.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "story_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "download_story_media",
        "Download the photo or document of a story to a local file path "
        "(maximum 50 MB). Parent directories are created; existing files "
        "are kept unless overwrite=true. With fetch=true (default) an "
        "unknown story is resolved from Telegram first.",
        properties={
            "chat": chat_schema(),
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story id from list_stories.",
            },
            "output_path": {
                "type": "string",
                "description": "Destination file path (absolute, or relative to the sidecar root).",
            },
            "overwrite": bool_schema(
                False,
                "Overwrite output_path if it already exists.",
            ),
            "fetch": bool_schema(
                True,
                "Resolve the story from Telegram if not cached.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "story_id", "output_path"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "list_communities",
        "List joined communities (communities.getJoinedCommunities) with "
        "chat_id, title, username, about, collapsed_in_dialogs and linked "
        "peer chats (linked_peers: chat_id, type, title, username, visible, "
        "can_view_history, joined). Pass community (chat id or @username) "
        "to return only that community's details. Set refresh=true to "
        "request full info from Telegram first (waits up to 8 seconds).",
        properties={
            "community": {
                "type": "string",
                "description": "Optional community chat id or @username to return only that community.",
            },
            "include_peers": bool_schema(
                True,
                "Include the linked_peers array for each community.",
            ),
            "refresh": bool_schema(
                False,
                "Request full community info from Telegram before returning.",
            ),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_poll_voters",
        "List voters of a poll or quiz (messages.getPollVotes). Supports "
        "optional option filter (0-based index, exact option text or "
        "option code), offset pagination and limit. Returns votes with "
        "peer info, date, kind (vote/input_option/multiple) and option "
        "index/text; public_votes polls show who voted.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "option": {
                "type": ["integer", "string"],
                "description": "Optional option index (0-based), exact option text or option code.",
            },
            "offset": {
                "type": "string",
                "description": "Optional pagination token (next_offset from a previous call).",
            },
            "limit": limit_schema(50, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_story_views",
        "List viewers of a story (stories.getStoryViewsList): counts "
        "(views_count/forwards_count/reactions_count), total, viewer "
        "entries (kind view/repost/forward, peer info, date, blocked flags, "
        "reaction emoji/custom_emoji_id) and next_offset for pagination.",
        properties={
            "chat": chat_schema(),
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story id from list_stories.",
            },
            "offset": {
                "type": "string",
                "description": "Optional pagination token (next_offset from a previous call).",
            },
            "limit": limit_schema(50, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["chat", "story_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_story_reactions",
        "List reactions and reposts/forwards of a story "
        "(stories.getStoryReactionsList): entries with kind "
        "(reaction/repost/forward), peer info, date, reaction "
        "emoji/custom_emoji_id, total and next_offset for pagination.",
        properties={
            "chat": chat_schema(),
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story id from list_stories.",
            },
            "offset": {
                "type": "string",
                "description": "Optional pagination token (next_offset from a previous call).",
            },
            "limit": limit_schema(50, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["chat", "story_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "join_chat",
        "Join a public channel/group by @username, chat id, t.me/username "
        "link, or join by invite link (t.me/+hash, t.me/joinchat/hash, "
        "tg://join?invite=hash). Already-joined chats return "
        "already_member=true; join-request chats return request_sent=true. "
        "This changes real account membership; confirm with the user before "
        "calling it.",
        properties={
            "chat": {
                "type": "string",
                "description": (
                    "@username, t.me/username link, chat id, or invite link "
                    "(t.me/+hash, t.me/joinchat/hash)."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "leave_chat",
        "Leave a channel, supergroup or basic group. Uses chat id, "
        "@username or t.me/username link (channels via channels.leaveChannel, "
        "basic groups via messages.deleteChatUser). Returns "
        "already_left=true if the account is not a member. This changes real "
        "account membership; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "create_group",
        "Create a new basic group (small group, messages.createChat) with "
        "the given members. members is an array of user ids or @usernames "
        "(at least one other user; the current account is added "
        "automatically and duplicates/self are ignored). Returns "
        "created=true, chat_id, chat_id_bare, title, kind='group', "
        "members_count, requested_member_ids and missing_invitees when "
        "some users could not be added due to privacy settings. This "
        "creates real account data; confirm with the user before calling "
        "it.",
        properties={
            "title": {
                "type": "string",
                "description": "Group title (non-empty).",
            },
            "members": {
                "type": "array",
                "minItems": 1,
                "maxItems": 200,
                "items": {
                    "type": ["string", "integer"],
                    "description": "User id or @username (t.me links accepted).",
                },
                "description": "Initial members other than the current account.",
            },
            "ttl_period": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Optional auto-delete timer in seconds.",
            },
            "account_index": account_index_schema(),
        },
        required=["title", "members"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "add_chat_members",
        "Add members to a group or channel. members is an array of user "
        "ids or @usernames. Basic groups use messages.addChatUser per "
        "user (forward_messages = recent messages shared with added "
        "users, 0-100); supergroups/channels use channels.inviteToChannel "
        "in batches. Returns added=true, chat_id, title, type, "
        "requested_user_ids, count, self_skipped? and missing_invitees "
        "when Telegram reports users that could not be added. This "
        "changes real group membership; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "members": {
                "type": "array",
                "minItems": 1,
                "maxItems": 200,
                "items": {
                    "type": ["string", "integer"],
                    "description": "User id or @username.",
                },
                "description": "Users to add.",
            },
            "forward_messages": {
                "type": "integer",
                "minimum": 0,
                "maximum": 100,
                "description": (
                    "Basic groups only: number of recent messages shared "
                    "with added users (default 0)."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "members"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "remove_chat_member",
        "Remove (kick) a member from a group, supergroup or channel. "
        "Basic groups use messages.deleteChatUser; supergroups/channels "
        "use channels.editBanned with kicked rights. Use leave_chat to "
        "leave as the current account. Returns removed=true, chat_id, "
        "title, type, user_id, user_name, user_username?. This changes "
        "real group membership; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "User id or @username to remove.",
            },
            "revoke_history": bool_schema(
                False,
                "Basic groups only: revoke the removed user's message "
                "history (messages.deleteChatUser revoke_history).",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "user"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "edit_chat_info",
        "Edit the title and/or about text of a group, supergroup or "
        "channel. Provide at least one of title (non-empty) or about "
        "(string; empty string clears it). Basic groups use "
        "messages.editChatTitle; supergroups/channels use "
        "channels.editTitle; about uses messages.editChatAbout. Returns "
        "edited=true, chat_id, title, about, title_updated?, "
        "about_updated?. This changes real chat info; confirm with the "
        "user before calling it.",
        properties={
            "chat": chat_schema(),
            "title": {
                "type": "string",
                "description": "New title (non-empty).",
            },
            "about": {
                "type": "string",
                "description": (
                    "New about/description text (empty string clears it)."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "export_invite_link",
        "Create/export an invite link for a group, supergroup or channel "
        "(messages.exportChatInvite). Supports an optional title/label, "
        "expire_date (unix timestamp), usage_limit, and request_needed "
        "(require admin approval). Returns exported=true, chat_id, link, "
        "admin_id, date, title?, expire_date?, usage_limit?, usage?, "
        "requested?, request_needed, permanent, revoked. This creates a "
        "real invite link; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "title": {
                "type": "string",
                "description": "Optional invite link label (max 32 chars).",
            },
            "expire_date": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Optional expiry unix timestamp (0 = never).",
            },
            "usage_limit": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Optional max number of uses (0 = unlimited).",
            },
            "request_needed": bool_schema(
                False,
                "Require admin approval for users joining via this link.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "edit_invite_link",
        "Edit an exported invite link of a group, supergroup or channel "
        "(messages.editExportedChatInvite): title, expire_date, "
        "usage_limit and/or request_needed. Provide at least one. Returns "
        "edited=true, chat_id and the updated invite fields (link, "
        "admin_id, date, expire_date?, usage_limit?, usage?, title?, "
        "request_needed, permanent, revoked). This changes a real invite "
        "link; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "link": {
                "type": "string",
                "description": "Invite link to edit (e.g. https://t.me/+hash).",
            },
            "title": {
                "type": "string",
                "description": "New label (empty string clears it).",
            },
            "expire_date": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "New expiry unix timestamp (0 = never).",
            },
            "usage_limit": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "New max number of uses (0 = unlimited).",
            },
            "request_needed": bool_schema(
                False,
                "Require admin approval for users joining via this link.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "link"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "revoke_invite_link",
        "Revoke an exported invite link of a group, supergroup or channel "
        "(messages.editExportedChatInvite with revoked=true). Returns "
        "revoked=true, chat_id and the revoked invite fields. This makes "
        "the link unusable; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "link": {
                "type": "string",
                "description": "Invite link to revoke (e.g. https://t.me/+hash).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "link"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "set_chat_photo",
        "Set the photo of a group, supergroup or channel: reuse a cached "
        "photo via photo_id (messages.editChatPhoto / channels.editPhoto) "
        "or upload a local image via file_path (PeerPhoto upload, "
        "PNG/JPG/WebP). Provide exactly one of photo_id or file_path. "
        "Returns updated=true, chat_id, title, type and photo_id when "
        "known. Requires admin rights; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "photo_id": {
                "type": ["string", "integer"],
                "description": "Cached Telegram photo id to use as chat photo.",
            },
            "file_path": {
                "type": "string",
                "description": "Local image file path to upload as chat photo.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "remove_chat_photo",
        "Remove the photo of a group, supergroup or channel "
        "(messages.editChatPhoto / channels.editPhoto with "
        "inputChatPhotoEmpty). Returns removed=true, chat_id, title and "
        "type. Requires admin rights; confirm with the user before calling "
        "it.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_peer_photo",
        "Download the avatar/photo of a user, group, supergroup or channel "
        "through Telegram and save it to a local file (160x160; .png paths "
        "save PNG, other extensions save JPEG quality 92). Parent "
        "directories are created; existing files are kept unless "
        "overwrite=true. Returns chat_id, title, photo_id when known, path, "
        "size, width and height.",
        properties={
            "chat": chat_schema(),
            "output_path": {
                "type": "string",
                "description": "Destination file path (absolute, or relative to the sidecar root).",
            },
            "overwrite": bool_schema(
                False,
                "Overwrite output_path if it already exists.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "output_path"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "download_user_photo",
        "Download one profile photo of a user's album (photo_id from "
        "get_user_photos) through Telegram and save it to a local file in "
        "the largest size. Pass user (id or @username) to fetch the photo "
        "list fresh and refresh file references; without user the photo "
        "must already be loaded by get_user_photos. Parent directories "
        "are created; existing files are kept unless overwrite=true. "
        "Returns photo_id, user_id (when user is given), path, size, "
        "media_type, file_name, width and height.",
        properties={
            "photo_id": {
                "type": ["string", "integer"],
                "description": "Photo id from get_user_photos.",
            },
            "user": {
                "type": "string",
                "description": "Optional user id or @username whose album contains the photo. Recommended: refreshes the photo list and file reference.",
            },
            "output_path": {
                "type": "string",
                "description": "Destination file path (absolute, or relative to the sidecar root).",
            },
            "overwrite": bool_schema(
                False,
                "Overwrite output_path if it already exists.",
            ),
            "account_index": account_index_schema(),
        },
        required=["photo_id", "output_path"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "delete_invite_link",
        "Delete an exported invite link of a group, supergroup or channel "
        "(messages.deleteExportedChatInvite). Returns deleted=true, "
        "chat_id and link. This permanently removes the link; confirm with "
        "the user before calling it.",
        properties={
            "chat": chat_schema(),
            "link": {
                "type": "string",
                "description": "Invite link to delete (e.g. https://t.me/+hash).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "link"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "delete_revoked_invite_links",
        "Delete all revoked invite links of a group, supergroup or channel "
        "(messages.deleteRevokedExportedChatInvites). Optionally specify "
        "the admin whose revoked links to delete (defaults to the current "
        "account). Returns deleted=true, chat_id and admin_id.",
        properties={
            "chat": chat_schema(),
            "admin": {
                "type": "string",
                "description": "Optional admin user id or @username (defaults to current account).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "update_chat_settings",
        "Update group or channel settings (admin only): slow_mode_seconds, "
        "history_visible, join_to_send, request_to_join, signatures, "
        "allows_forwarding, forum (convert supergroup to/from forum), "
        "ttl_period, default_restrictions (array of restriction names such "
        "as send_stickers, send_photos, add_participants, pin_messages, "
        "send_reactions). Provide at least one; multiple settings are "
        "applied sequentially. Returns updated=true and the applied values. "
        "This changes real chat settings; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "slow_mode_seconds": limit_schema(0, 0, 86400),
            "history_visible": bool_schema(True, "Whether history is visible to new members."),
            "join_to_send": bool_schema(False, "Members must join to send messages."),
            "request_to_join": bool_schema(False, "Require admin approval to join."),
            "signatures": bool_schema(False, "Add signatures to messages."),
            "allows_forwarding": bool_schema(True, "Allow forwarding of messages."),
            "forum": bool_schema(False, "Enable or disable forum mode (supergroups only)."),
            "ttl_period": limit_schema(0, 0, 0x7FFFFFFF),
            "default_restrictions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Default member restrictions (restriction names).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_chat_available_reactions",
        "Read the allowed reactions configuration of a group or channel: "
        "mode (all/default/some/none), max_count, paid_enabled and "
        "reactions (emoji or custom_emoji_id). Set fetch=true to refresh "
        "FullPeer info first.",
        properties={
            "chat": chat_schema(),
            "fetch": bool_schema(False, "Request FullPeer info from Telegram before returning."),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_forum_topics_by_id",
        "Read specific forum topics by id (messages.getForumTopicsByID). "
        "chat must be a forum supergroup; topic_ids is an array of 1-100 "
        "topic ids. Returns topics with the same fields as list_forum_topics.",
        properties={
            "chat": chat_schema(),
            "topic_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 0x7FFFFFFF,
                },
                "description": "Topic ids to read.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "topic_ids"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "approve_join_request",
        "Approve a pending join request of a group or channel "
        "(messages.hideChatJoinRequest with approved=true). Requires admin "
        "rights. Returns approved=true, declined=false, chat_id, title, "
        "type, user_id, user_name and user_username when available. This "
        "adds the user to the chat; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "User id or @username of the requester.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "user"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "decline_join_request",
        "Decline a pending join request of a group or channel "
        "(messages.hideChatJoinRequest with approved=false). Requires admin "
        "rights. Returns approved=false, declined=true, chat_id, title, "
        "type, user_id and user info. This rejects the join request; "
        "confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "User id or @username of the requester.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "user"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "set_chat_available_reactions",
        "Set allowed reactions of a group or channel "
        "(messages.setChatAvailableReactions). mode=all (all including "
        "custom), default (Telegram default set), some (requires reactions "
        "array of emoji strings or custom emoji ids) or none. Optional "
        "reactions_limit (0 = omit) and paid_enabled (broadcast channels "
        "only). Returns updated=true and the applied configuration. This "
        "changes real chat settings; confirm with the user before calling "
        "it.",
        properties={
            "chat": chat_schema(),
            "mode": {
                "type": "string",
                "enum": ["all", "default", "some", "none"],
                "description": "Reaction mode to apply.",
            },
            "reactions": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "description": "Emoji strings or custom emoji ids (required when mode=some).",
            },
            "reactions_limit": limit_schema(0, 0, 0x7FFFFFFF),
            "paid_enabled": bool_schema(
                False,
                "Enable paid reactions (broadcast channels only).",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat", "mode"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "delete_forum_topic",
        "Delete a forum topic and its history (messages.deleteTopicHistory). "
        "Requires admin rights in a forum supergroup. Returns deleted=true, "
        "chat_id and topic_id. This deletes the topic messages; confirm "
        "with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "topic_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Topic root message id.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "topic_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "reorder_pinned_forum_topics",
        "Reorder pinned forum topics (messages.reorderPinnedForumTopics). "
        "topic_ids is the new order of pinned topic root ids (1-100). "
        "force defaults to true. Returns updated=true, chat_id, topic_ids "
        "and count. Requires admin rights in a forum supergroup; confirm "
        "with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "topic_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 0x7FFFFFFF,
                },
                "description": "Pinned topic ids in the desired order.",
            },
            "force": bool_schema(True, "Force reorder even if order differs."),
            "account_index": account_index_schema(),
        },
        required=["chat", "topic_ids"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "create_channel",
        "Create a new broadcast channel, supergroup (megagroup) or forum. "
        "Returns created=true, chat_id, title, kind and invite_link when "
        "available (a permanent invite link is created for the new channel). "
        "This creates real account data; confirm with the user before calling "
        "it.",
        properties={
            "title": {
                "type": "string",
                "description": "Channel/group title (non-empty).",
            },
            "about": {
                "type": "string",
                "description": "Optional description/about text.",
            },
            "type": {
                "type": "string",
                "enum": ["broadcast", "megagroup", "forum"],
                "default": "broadcast",
                "description": "broadcast = channel, megagroup = supergroup, forum = forum supergroup.",
            },
            "ttl_period": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Optional auto-delete timer in seconds (megagroup only).",
            },
            "account_index": account_index_schema(),
        },
        required=["title"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_channel_admin_log",
        "Read the admin log of a channel or supergroup "
        "(channels.getAdminLog). Requires admin rights. Supports query, "
        "admins filter (user ids or @usernames), events_filter (event type "
        "names), max_id/min_id pagination and limit. Returns events with "
        "event_id, date, user info and "
        "action (type plus prev/new values or message ids for common "
        "actions); use next_max_id as max_id to load older events.",
        properties={
            "chat": chat_schema(),
            "limit": limit_schema(50, 1, 100),
            "query": {
                "type": "string",
                "description": "Optional search query.",
            },
            "admins": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "maxItems": 100,
                "description": "Optional admin user ids or @usernames to filter events.",
            },
            "events_filter": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Optional event type filter: join, leave, invite, ban, "
                    "unban, kick, unkick, promote, demote, info, settings, "
                    "pinned, edit, delete, group_call, invites, send, "
                    "forums, sub_extend, edit_rank."
                ),
            },
            "max_id": {
                "type": ["string", "integer"],
                "description": "Optional pagination cursor (next_max_id from a previous call).",
            },
            "min_id": {
                "type": ["string", "integer"],
                "description": "Optional minimum event id.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_post_comments",
        "Read comments of a channel post (messages.getReplies with the "
        "channel peer and post message_id). Supports before_id/limit "
        "pagination. Returns messages (same shape as get_messages), count, "
        "total and limit.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "limit": limit_schema(20, 1, 100),
            "before_id": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "qr_login_start",
        "Start a QR-code login flow to add an account "
        "(auth.exportLoginToken). Creates a temporary session-less account "
        "and returns a login token to render as a QR code. Returns "
        "status='pending' with account_index, token (base64url), qr_link "
        "(tg://login?token=...), expires_at and expires_in; or "
        "status='password_needed' when the account has two-factor "
        "authentication enabled (then call qr_login_submit_password). Have "
        "an already logged-in Telegram app scan the link and call "
        "qr_login_accept there, then call qr_login_poll until status is "
        "'success' or 'password_needed'. The token grants account login; "
        "do not share it.",
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "qr_login_poll",
        "Poll the pending QR login started by qr_login_start "
        "(auth.exportLoginToken). Returns status='pending' with a refreshed "
        "token, qr_link, expires_at and expires_in; status='password_needed' "
        "(call qr_login_submit_password); or status='success' with user_id, "
        "user_name, user_username, user, duplicate and account_index. On "
        "success the new account session is created and persisted; when "
        "the account is already logged in, duplicate=true, account_index is "
        "the existing account and the temporary session is logged out. "
        "Returns an error when no QR login is in progress.",
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "qr_login_submit_password",
        "Submit the two-factor cloud password for a pending QR login "
        "(auth.checkPassword with SRP). Call after qr_login_start or "
        "qr_login_poll returned status='password_needed'. Returns the same "
        "success shape as qr_login_poll (status='success', user_id, "
        "user_name, user_username, user, duplicate, account_index). The "
        "password is used only for the SRP check and is not stored.",
        properties={
            "password": {
                "type": "string",
                "minLength": 1,
                "description": "Telegram two-factor cloud password.",
            },
        },
        required=["password"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "qr_login_cancel",
        "Cancel the pending QR login started by qr_login_start and remove "
        "its temporary account. Returns cancelled=true and account_index "
        "when a login was pending, or cancelled=false when nothing was in "
        "progress.",
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "qr_login_accept",
        "Accept a QR login token from another device "
        "(auth.acceptLoginToken) using an already logged-in account. token "
        "accepts a tg://login?token=... link or the raw base64url token "
        "returned by qr_login_start/qr_login_poll. account_index selects "
        "the accepting account (defaults to the active account). Returns "
        "accepted=true and authorization info (current, official_app, "
        "device_model, platform, system_version, api_id, app_name, "
        "app_version, date_created, date_active, ip, country). This "
        "authorizes the other device to log in as the accepting account; "
        "confirm with the user before calling it.",
        properties={
            "token": {
                "type": "string",
                "minLength": 1,
                "description": (
                    "tg://login?token=... link or base64url token from "
                    "qr_login_start/qr_login_poll."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["token"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "import_tdata_account",
        "Import logged-in account(s) from another Telegram Desktop tdata "
        "folder into this client. path may point to a tdata folder or to a "
        "working directory containing tdata (detected by its key_data file). "
        "Reads each account's MTP authorization (auth key, user id, main DC) "
        "and adds it as a new account; the source local cache (dialogs, "
        "settings) is not copied and is synced from the server after login. "
        "Returns tdata_path, data_name, accounts_found, imported "
        "(source_index, account_index, user_id, main_dc_id, keys, "
        "environment, verified), skipped (duplicates: reason='duplicate', "
        "existing_account_index, user_id) and failed (source_index, error). "
        "Passcode-protected tdata requires passcode; wrong passcode or "
        "corrupt/unreadable files return an error without changing anything. "
        "With verify=true (default) each imported authorization is checked "
        "with users.getFullUser: if Telegram rejects it (for example "
        "AUTH_KEY_UNREGISTERED or SESSION_REVOKED), the account is rolled "
        "back and reported in failed; if the check times out the account is "
        "kept with verified=false and is logged out automatically if the "
        "authorization turns out to be invalid.",
        properties={
            "path": {
                "type": "string",
                "minLength": 1,
                "description": (
                    "Path to a tdata folder or to a Telegram Desktop working "
                    "directory containing tdata."
                ),
            },
            "passcode": {
                "type": "string",
                "description": (
                    "Optional local passcode of the source tdata folder."
                ),
            },
            "account_indexes": {
                "type": "array",
                "items": {"type": "integer"},
                "description": (
                    "Optional source account indexes to import (default: all "
                    "accounts in the tdata)."
                ),
            },
            "verify": {
                "type": "boolean",
                "description": (
                    "Verify each imported authorization against Telegram "
                    "(default true); invalid authorizations are rolled back."
                ),
            },
        },
        required=["path"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "phone_login_start",
        "Start a login by phone number (auth.sendCode) to add an account. "
        "Creates a temporary session-less account and sends a login code to "
        "the phone number (delivered via Telegram app, SMS or call depending "
        "on code_type). Returns status='code_sent' with account_index, phone, "
        "code_type (app/sms/call/flash_call/missed_call/email_code/"
        "fragment_sms/...), code_length, next_type?, timeout?, "
        "email_pattern?, fragment_url?; or status='success' if no code is "
        "needed. Then call phone_login_submit_code with the received code. "
        "Use phone_login_resend_code to request another code and "
        "phone_login_cancel to abort.",
        properties={
            "phone": {
                "type": "string",
                "minLength": 5,
                "description": (
                    "Phone number with country code, e.g. +905551234567."
                ),
            },
        },
        required=["phone"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "phone_login_submit_code",
        "Submit the login code for a pending phone login (auth.signIn with "
        "phone_code or email_verification). Returns status='success' with "
        "user_id, user_name, user_username, user, duplicate and "
        "account_index (duplicate=true when the account is already logged "
        "in: the temporary account is logged out and account_index is the "
        "existing account); or status='password_needed' with account_index, "
        "has_password and hint? when two-factor authentication is enabled "
        "(then call phone_login_submit_password). On a wrong code the pending "
        "login stays active and an error is returned so the code can be "
        "retried.",
        properties={
            "code": {
                "type": "string",
                "minLength": 1,
                "description": "Login code received on the phone/Telegram.",
            },
        },
        required=["code"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "phone_login_resend_code",
        "Request another login code for a pending phone login "
        "(auth.resendCode). Returns the same shape as phone_login_start "
        "(status='code_sent' with refreshed code_type/code_length/next_type/"
        "timeout).",
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "phone_login_submit_password",
        "Submit the two-factor cloud password for a pending phone login "
        "(auth.checkPassword with SRP). Call after phone_login_submit_code "
        "returned status='password_needed'. Returns the same success shape "
        "as phone_login_submit_code. The password is used only for the SRP "
        "check and is not stored.",
        properties={
            "password": {
                "type": "string",
                "minLength": 1,
                "description": "Telegram two-factor cloud password.",
            },
        },
        required=["password"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "phone_login_cancel",
        "Cancel the pending phone login and remove its temporary account "
        "(also sends auth.cancelCode when a code was sent). Returns "
        "cancelled=true and account_index when a phone login was pending, "
        "or cancelled=false otherwise.",
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "passkey_login_start",
        "Start a login with a passkey (auth.initPasskeyLogin) to add an "
        "account. Creates a temporary session-less account and returns the "
        "WebAuthn request options: status='options_ready' with account_index, "
        "challenge (base64url), rp_id, timeout, user_verification and "
        "allow_credentials [{id, type}]. Produce an assertion with an "
        "authenticator for rp_id/challenge and call "
        "passkey_login_submit_assertion; or pass platform=true to run the "
        "OS WebAuthn prompt (Windows Hello / security key / hybrid QR) on "
        "this desktop, which may block until the user completes it (returns "
        "status='waiting_for_authenticator' for the hybrid QR path, then use "
        "passkey_login_poll).",
        properties={
            "platform": {
                "type": "boolean",
                "description": (
                    "Use the platform authenticator prompt on this desktop "
                    "(default false: return WebAuthn options for an external "
                    "authenticator)."
                ),
            },
        },
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "passkey_login_poll",
        "Poll a pending passkey login. Returns status='waiting_for_authenticator' "
        "while the platform prompt is in progress; status='options_ready' "
        "with the WebAuthn options for an external authenticator; "
        "status='password_needed' (call passkey_login_submit_password); or "
        "the final status='success' / error once the login completes.",
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "passkey_login_submit_assertion",
        "Finish a passkey login with a WebAuthn assertion produced by an "
        "external authenticator (auth.finishPasskeyLogin). client_data_json "
        "is the raw JSON string; credential_id, authenticator_data and "
        "signature are base64url strings; user_handle is the user handle "
        "string (e.g. '2:123456789'). Returns status='success' (same shape "
        "as phone_login_submit_code) or status='password_needed'.",
        properties={
            "client_data_json": {
                "type": "string",
                "minLength": 1,
                "description": "Raw WebAuthn clientDataJSON string.",
            },
            "credential_id": {
                "type": "string",
                "minLength": 1,
                "description": "Base64url credential id.",
            },
            "authenticator_data": {
                "type": "string",
                "minLength": 1,
                "description": "Base64url authenticator data.",
            },
            "signature": {
                "type": "string",
                "minLength": 1,
                "description": "Base64url assertion signature.",
            },
            "user_handle": {
                "type": "string",
                "minLength": 1,
                "description": "User handle string returned by the passkey.",
            },
        },
        required=[
            "client_data_json",
            "credential_id",
            "authenticator_data",
            "signature",
            "user_handle",
        ],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "passkey_login_submit_password",
        "Submit the two-factor cloud password for a pending passkey login "
        "(auth.checkPassword with SRP). Call after passkey_login_submit_assertion "
        "or passkey_login_poll returned status='password_needed'. Returns the "
        "same success shape as phone_login_submit_code. The password is used "
        "only for the SRP check and is not stored.",
        properties={
            "password": {
                "type": "string",
                "minLength": 1,
                "description": "Telegram two-factor cloud password.",
            },
        },
        required=["password"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "passkey_login_cancel",
        "Cancel the pending passkey login and remove its temporary account. "
        "Returns cancelled=true and account_index when a passkey login was "
        "pending, or cancelled=false otherwise.",
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "passkey_register_start",
        "Start registering a new passkey on the current account "
        "(account.initPasskeyRegistration). Returns WebAuthn creation "
        "options: status='options_ready' with account_index, challenge "
        "(base64url), rp_id, rp_name, user_handle, user_id, user_name, "
        "user_display_name, timeout, pub_key_cred_params [{type, alg}] and "
        "options_json (raw server JSON). A software authenticator can create "
        "an ES256 credential for these options and submit it with "
        "passkey_register_submit, so tests can use a local private key "
        "instead of a hardware/platform authenticator. This adds a login "
        "credential to the real account; delete it with passkey_delete when "
        "done.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "passkey_register_submit",
        "Finish registering a passkey on the current account "
        "(account.registerPasskey). credential_id and attestation_object are "
        "base64url strings; client_data_json is the raw WebAuthn "
        "clientDataJSON string. A software authenticator can send a 'none' "
        "attestation with an ES256 (P-256) credential public key. Returns "
        "registered=true, id, name, date, account_index (and optional "
        "software_emoji_id / last_usage_date).",
        properties={
            "credential_id": {
                "type": "string",
                "minLength": 1,
                "description": "Base64url credential id.",
            },
            "client_data_json": {
                "type": "string",
                "minLength": 1,
                "description": "Raw WebAuthn clientDataJSON string.",
            },
            "attestation_object": {
                "type": "string",
                "minLength": 1,
                "description": "Base64url WebAuthn attestation object.",
            },
            "account_index": account_index_schema(),
        },
        required=["credential_id", "client_data_json", "attestation_object"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "passkey_list",
        "List passkeys registered on the current account "
        "(account.getPasskeys). Returns account_index, count and passkeys "
        "[{id, name, date, software_emoji_id?, last_usage_date?}].",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "passkey_delete",
        "Delete a passkey from the current account (account.deletePasskey). "
        "Returns deleted=true, id and account_index.",
        properties={
            "id": {
                "type": "string",
                "minLength": 1,
                "description": "Passkey id from passkey_list or passkey_register_submit.",
            },
            "account_index": account_index_schema(),
        },
        required=["id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "promote_chat_member",
        "Promote a member to admin (channels.editAdmin for supergroups and "
        "channels; messages.editChatAdmin for basic groups). Optional rights "
        "is an array of admin right names: change_info, post_messages, "
        "edit_messages, delete_messages, ban_users, invite_by_link_or_add, "
        "pin_messages, add_admins, anonymous, manage_call, other, "
        "manage_topics, post_stories, edit_stories, delete_stories, "
        "manage_direct, manage_ranks, process_join_requests, "
        "manage_linked_peers, manage_welcome_messages. When rights is omitted "
        "a standard default set is applied (change_info, delete_messages, "
        "ban_users, invite_by_link_or_add, pin_messages, manage_call, "
        "other). Optional rank (max 16 chars) is only supported for "
        "supergroups and channels. Basic groups only support promoting "
        "without rights/rank. This changes real admin rights; confirm with "
        "the user before calling it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "User id or @username to promote.",
            },
            "rights": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Admin right names to grant (supergroups/channels only).",
            },
            "rank": {
                "type": "string",
                "description": "Optional admin rank/title (max 16 chars, supergroups/channels only).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "user"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "demote_chat_member",
        "Remove admin rights from a member (channels.editAdmin with empty "
        "rights for supergroups/channels; messages.editChatAdmin with "
        "is_admin=false for basic groups). Returns demoted=true, admin=false "
        "and user info. This changes real admin rights; confirm with the "
        "user before calling it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "User id or @username to demote.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "user"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "set_chat_member_rank",
        "Set or clear the admin rank/title of an existing admin in a "
        "supergroup or channel (channels.getParticipant then "
        "channels.editAdmin with the current admin rights and rank). rank "
        "may be an empty string to clear it (max 16 characters). Returns "
        "updated=true, rank and user info. The creator's rank cannot be "
        "changed. This changes real chat data; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "Admin user id or @username.",
            },
            "rank": {
                "type": "string",
                "description": "New rank/title (max 16 chars); empty string clears it.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "user", "rank"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "restrict_chat_member",
        "Restrict a member in a supergroup or channel (channels.editBanned "
        "with the given restrictions). restrictions is a non-empty array of "
        "restriction names: view_messages, send_stickers, send_gifs, "
        "send_games, send_inline, send_polls, send_photos, send_videos, "
        "send_video_messages, send_music, send_voice_messages, send_files, "
        "send_other, embed_links, change_info, add_participants, "
        "pin_messages, create_topics, edit_rank, send_reactions, "
        "manage_linked_peers. until_date is 0 for forever or a future Unix "
        "timestamp. Returns restricted=true, restrictions and until_date. "
        "This restricts a real member; confirm with the user before calling "
        "it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "User id or @username to restrict.",
            },
            "restrictions": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Restriction names to apply.",
            },
            "until_date": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "default": 0,
                "description": "Unix timestamp when restrictions expire; 0 means forever.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "user", "restrictions"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "unban_chat_member",
        "Lift a ban or all restrictions from a user in a supergroup or "
        "channel (channels.editBanned with empty banned rights). Returns "
        "unbanned=true and user info. This changes real member status; "
        "confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "User id or @username to unban/unrestrict.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "user"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_chat_member",
        "Get one member's status in a group or channel: type (creator, "
        "admin, member, restricted, banned, left), rank, admin_rights, "
        "restrictions, until_date, since and by_id when present. Uses "
        "channels.getParticipant for supergroups/channels and "
        "messages.getFullChat for basic groups. Returns chat_id, found, "
        "member (and user info at top level in member).",
        properties={
            "chat": chat_schema(),
            "user": {
                "type": "string",
                "description": "User id (cached) or @username.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "user"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_chat_username",
        "Set or remove the public username of a supergroup or channel "
        "(channels.updateUsername). username is a string; pass an empty "
        "string to remove the public username (make it private). Leading @ "
        "is stripped; 4-32 letters, digits or underscores when non-empty. "
        "Returns updated=true, username and is_public. This changes the "
        "chat's public link; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "username": {
                "type": "string",
                "description": "New public username (empty string removes it).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "username"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "clear_chat_history",
        "Clear the chat history (messages.deleteHistory with just_clear for "
        "basic groups, channels.deleteHistory for supergroups/channels). "
        "for_everyone=true also deletes the history for other members "
        "(requires admin/creator rights); false clears only for the current "
        "account. Returns cleared=true, chat_id, title, type and "
        "for_everyone. This deletes real messages; confirm with the user "
        "before calling it.",
        properties={
            "chat": chat_schema(),
            "for_everyone": bool_schema(
                False,
                "Delete history for everyone (requires admin/creator); false clears only for this account.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "delete_chat",
        "Delete a group or channel: channels.deleteChannel for "
        "supergroups/channels (requires creator) or messages.deleteChat for "
        "basic groups (creator). Also removes the conversation locally. "
        "Returns deleted=true, chat_id, title and type. This permanently "
        "deletes the chat; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "migrate_chat_to_supergroup",
        "Upgrade a basic group to a supergroup (messages.migrateChat; "
        "requires the current account to be the creator). Returns "
        "migrated=true, old chat_id/title and new_chat_id/new_title/"
        "new_type. This permanently changes the chat type; confirm with the "
        "user before calling it.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "bulk_remove_members",
        "Remove (kick) multiple members from a group or channel in one "
        "call. Select targets with users (explicit list), filter (recent, "
        "admins, banned, kicked, bots, search; optional query) or "
        "invite_link (users who joined via that invite link). By default "
        "excludes the creator, admins (for filter/invite_link sources), "
        "the current account and exclude_users. Supports dry_run to preview "
        "targets, limit (max selected), delay_ms between requests and "
        "revoke_history (basic groups). Stops with paused=true and "
        "flood_wait_seconds when Telegram returns FLOOD_WAIT, returning the "
        "remaining targets. Returns summary counts and per-user results. "
        "This changes real group membership; confirm with the user before "
        "calling it.",
        properties={
            "chat": chat_schema(),
            "users": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "description": "Explicit user ids or @usernames to remove (cannot be combined with filter/invite_link).",
            },
            "filter": {
                "type": "string",
                "enum": ["recent", "admins", "banned", "kicked", "bots", "search"],
                "description": "Member list filter used to pick targets.",
            },
            "query": {
                "type": "string",
                "description": "Optional search text for filter=search/banned/kicked.",
            },
            "invite_link": {
                "type": "string",
                "description": "Target users who joined via this invite link (get_invite_importers).",
            },
            "exclude_users": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "description": "Users to protect from removal (ids or @usernames).",
            },
            "exclude_admins": {
                "type": "boolean",
                "description": "Exclude creator/admins (default true for filter/invite_link, false for explicit users).",
            },
            "revoke_history": bool_schema(False, "Basic groups: revoke removed users' message history."),
            "limit": limit_schema(100, 1, 1000),
            "dry_run": bool_schema(False, "Only return the selected targets without removing anyone."),
            "delay_ms": limit_schema(1000, 0, 60000),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "bulk_add_members",
        "Add multiple members to a group or channel in one call, one user "
        "per control request with delay_ms between requests. Supports "
        "dry_run, forward_messages (0-100, basic groups), limit (max users "
        "processed) and FLOOD_WAIT pause reporting (paused=true, "
        "flood_wait_seconds, remaining). Returns summary counts and "
        "per-user results. This changes real group membership; confirm with "
        "the user before calling it.",
        properties={
            "chat": chat_schema(),
            "members": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "minItems": 1,
                "description": "User ids or @usernames to add.",
            },
            "forward_messages": limit_schema(0, 0, 100),
            "limit": limit_schema(100, 1, 1000),
            "dry_run": bool_schema(False, "Only return the selected members without adding anyone."),
            "delay_ms": limit_schema(1000, 0, 60000),
            "account_index": account_index_schema(),
        },
        required=["chat", "members"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "bulk_restrict_members",
        "Restrict multiple members in a supergroup or channel in one call. "
        "Select targets like bulk_remove_members (users, filter+query or "
        "invite_link) and apply the same restrictions/until_date to each "
        "with delay_ms between requests. Supports dry_run, limit, "
        "exclude_users and exclude_admins; stops with paused=true on "
        "FLOOD_WAIT. Returns summary counts and per-user results. This "
        "restricts real members; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "users": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "description": "Explicit user ids or @usernames to restrict.",
            },
            "filter": {
                "type": "string",
                "enum": ["recent", "admins", "banned", "kicked", "bots", "search"],
                "description": "Member list filter used to pick targets.",
            },
            "query": {
                "type": "string",
                "description": "Optional search text for filter=search/banned/kicked.",
            },
            "invite_link": {
                "type": "string",
                "description": "Target users who joined via this invite link.",
            },
            "restrictions": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Restriction names to apply to every target.",
            },
            "until_date": limit_schema(0, 0, 0x7FFFFFFF),
            "exclude_users": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "description": "Users to protect (ids or @usernames).",
            },
            "exclude_admins": {
                "type": "boolean",
                "description": "Exclude creator/admins (default true for filter/invite_link, false for explicit users).",
            },
            "limit": limit_schema(100, 1, 1000),
            "dry_run": bool_schema(False, "Only return the selected targets without restricting anyone."),
            "delay_ms": limit_schema(1000, 0, 60000),
            "account_index": account_index_schema(),
        },
        required=["chat", "restrictions"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "bulk_approve_join_requests",
        "Approve multiple pending join requests of a group or channel in "
        "one call. Select targets with users (explicit list) or from the "
        "pending join request list (optional query and invite link filter), "
        "with limit and delay_ms between approvals. Supports dry_run and "
        "stops with paused=true on FLOOD_WAIT. Returns summary counts and "
        "per-user results. This approves real join requests; confirm with "
        "the user before calling it.",
        properties={
            "chat": chat_schema(),
            "users": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "description": "Explicit user ids or @usernames to approve.",
            },
            "query": {
                "type": "string",
                "description": "Optional search query for pending join requests.",
            },
            "link": {
                "type": "string",
                "description": "Optional invite link filter for pending join requests.",
            },
            "limit": limit_schema(100, 1, 1000),
            "dry_run": bool_schema(False, "Only return the selected requests without approving them."),
            "delay_ms": limit_schema(1000, 0, 60000),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "export_channel_admin_log",
        "Export the admin log of a channel or supergroup to a local JSON "
        "file by paging through get_channel_admin_log (newest first). "
        "Supports query, admins, events_filter, min_id, page_size (1-100), "
        "limit (max events to export, default 1000, max 10000). Returns "
        "path, chat_id, event_count and pages_fetched.",
        properties={
            "chat": chat_schema(),
            "output_path": {
                "type": "string",
                "description": "Local file path to write the JSON export.",
            },
            "query": {
                "type": "string",
                "description": "Optional search query.",
            },
            "admins": {
                "type": "array",
                "items": {"type": ["string", "integer"]},
                "maxItems": 100,
                "description": "Optional admin user ids or @usernames to filter events.",
            },
            "events_filter": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional event type names to filter events.",
            },
            "min_id": {
                "type": ["string", "integer"],
                "description": "Optional minimum event id.",
            },
            "page_size": limit_schema(100, 1, 100),
            "limit": limit_schema(1000, 1, 10000),
            "account_index": account_index_schema(),
        },
        required=["chat", "output_path"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_privacy_settings",
        "Read the current account's privacy settings (account.getPrivacy). "
        "Provide key to read one setting or omit it to read all keys. Keys: "
        "phone_number, added_by_phone, last_seen, calls, invites, calls_p2p, "
        "forwards, profile_photo, voices, about, birthday, gifts_auto_save, "
        "no_paid_messages, saved_music. Returns settings {key: {option "
        "(everyone/contacts/close_friends/nobody), allow_users, "
        "exclude_users, allow_premiums?, allow_miniapps?, "
        "exclude_miniapps?}} and count (plus key when a single key was "
        "requested).",
        properties={
            "key": {
                "type": "string",
                "enum": [
                    "phone_number",
                    "added_by_phone",
                    "last_seen",
                    "calls",
                    "invites",
                    "calls_p2p",
                    "forwards",
                    "profile_photo",
                    "voices",
                    "about",
                    "birthday",
                    "gifts_auto_save",
                    "no_paid_messages",
                    "saved_music",
                ],
                "description": "Optional privacy key to read; omit to read all keys.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_privacy_setting",
        "Update one privacy setting of the current account "
        "(account.setPrivacy). key is one of phone_number, added_by_phone, "
        "last_seen, calls, invites, calls_p2p, forwards, profile_photo, "
        "voices, about, birthday, gifts_auto_save, no_paid_messages, "
        "saved_music. option is the base visibility: everyone, contacts, "
        "close_friends or nobody. Optional allow_users (user ids or "
        "@usernames always allowed, e.g. exceptions for contacts/nobody) "
        "and exclude_users (users always excluded). Optional "
        "allow_premiums / allow_miniapps / exclude_miniapps booleans. "
        "Returns updated=true, key and the applied setting. This changes "
        "real account privacy; confirm with the user before calling it.",
        properties={
            "key": {
                "type": "string",
                "enum": [
                    "phone_number",
                    "added_by_phone",
                    "last_seen",
                    "calls",
                    "invites",
                    "calls_p2p",
                    "forwards",
                    "profile_photo",
                    "voices",
                    "about",
                    "birthday",
                    "gifts_auto_save",
                    "no_paid_messages",
                    "saved_music",
                ],
                "description": "Privacy setting key to update.",
            },
            "option": {
                "type": "string",
                "enum": ["everyone", "contacts", "close_friends", "nobody"],
                "description": "Base visibility for this privacy key.",
            },
            "allow_users": {
                "type": "array",
                "items": {"type": "string"},
                "description": "User ids or @usernames always allowed (exceptions to the base option).",
            },
            "exclude_users": {
                "type": "array",
                "items": {"type": "string"},
                "description": "User ids or @usernames always excluded.",
            },
            "allow_premiums": bool_schema(False, "Allow premium users (for contacts/close_friends/nobody options)."),
            "allow_miniapps": bool_schema(False, "Allow mini apps/bots (for non-everyone options)."),
            "exclude_miniapps": bool_schema(False, "Exclude mini apps/bots."),
            "account_index": account_index_schema(),
        },
        required=["key", "option"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "delete_dialog",
        "Remove a chat from the current account's chat list without deleting "
        "the group/channel for other members (delete conversation for self). "
        "For basic groups and private chats/bots sends messages.deleteHistory "
        "with just_clear=false and removes the dialog locally; for joined "
        "channels leaves the channel and removes the dialog. Useful for "
        "clearing leftover dialogs of groups the account has already left. "
        "Returns deleted=true, chat_id, title, type (and left=true for "
        "channels). This removes the chat and its local history for the "
        "current account; confirm with the user before calling it.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "create_folder",
        "Create a chat folder (dialog filter, messages.updateDialogFilter). "
        "title is required. Optional icon_emoji, color_index (0-255), rules "
        "(array of contacts, non_contacts, groups, channels, bots, no_muted, "
        "no_read, no_archived), chats (array of chat ids/@usernames included "
        "in the folder), pinned_chats (included and pinned) and exclude_chats. "
        "Returns created=true and the new folder fields including folder_id.",
        properties={
            "title": {"type": "string", "description": "Folder title."},
            "icon_emoji": {"type": "string", "description": "Optional folder emoji."},
            "color_index": {"type": "integer", "minimum": 0, "maximum": 255, "description": "Optional folder color index."},
            "rules": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "contacts",
                        "non_contacts",
                        "groups",
                        "channels",
                        "bots",
                        "no_muted",
                        "no_read",
                        "no_archived",
                    ],
                },
                "description": "Optional automatic inclusion rules.",
            },
            "chats": {
                "type": "array",
                "maxItems": 200,
                "items": {"type": "string"},
                "description": "Optional chats to include in the folder.",
            },
            "pinned_chats": {
                "type": "array",
                "maxItems": 200,
                "items": {"type": "string"},
                "description": "Optional chats to include and pin at the top of the folder.",
            },
            "exclude_chats": {
                "type": "array",
                "maxItems": 200,
                "items": {"type": "string"},
                "description": "Optional chats excluded from the folder.",
            },
            "account_index": account_index_schema(),
        },
        required=["title"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "update_folder",
        "Update an existing chat folder (messages.updateDialogFilter). "
        "folder_id is required; provide any of title, icon_emoji (empty string "
        "clears), color_index (-1 clears, 0-255 sets), rules, chats, "
        "pinned_chats, exclude_chats (each provided chat array replaces the "
        "corresponding list). Returns updated=true and the updated folder.",
        properties={
            "folder_id": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF, "description": "Folder id from list_folders."},
            "title": {"type": "string", "description": "Optional new folder title."},
            "icon_emoji": {"type": "string", "description": "Optional new folder emoji; empty string clears it."},
            "color_index": {"type": "integer", "minimum": -1, "maximum": 255, "description": "Optional new color index; -1 clears the color."},
            "rules": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "contacts",
                        "non_contacts",
                        "groups",
                        "channels",
                        "bots",
                        "no_muted",
                        "no_read",
                        "no_archived",
                    ],
                },
                "description": "Optional replacement automatic inclusion rules.",
            },
            "chats": {
                "type": "array",
                "maxItems": 200,
                "items": {"type": "string"},
                "description": "Optional replacement list of chats included in the folder.",
            },
            "pinned_chats": {
                "type": "array",
                "maxItems": 200,
                "items": {"type": "string"},
                "description": "Optional replacement list of pinned chats.",
            },
            "exclude_chats": {
                "type": "array",
                "maxItems": 200,
                "items": {"type": "string"},
                "description": "Optional replacement list of excluded chats.",
            },
            "account_index": account_index_schema(),
        },
        required=["folder_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "delete_folder",
        "Delete a chat folder (messages.updateDialogFilter without filter). "
        "folder_id must be an existing folder id >= 1. Returns deleted=true "
        "and folder_id. This removes the folder from the account; confirm with "
        "the user before calling it.",
        properties={
            "folder_id": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF, "description": "Folder id from list_folders."},
            "account_index": account_index_schema(),
        },
        required=["folder_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "reorder_folders",
        "Reorder chat folders (messages.updateDialogFiltersOrder). folder_ids "
        "must contain every existing folder id from list_folders exactly once "
        "(include 0 for All chats if present) in the desired order. Returns "
        "reordered=true and folder_ids.",
        properties={
            "folder_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 0},
                "description": "Complete new folder order.",
            },
            "account_index": account_index_schema(),
        },
        required=["folder_ids"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "add_chat_to_folder",
        "Add a chat to a chat folder. folder_id is required (>=1) and chat is "
        "a chat id or @username. Optional pinned=true also pins the chat at "
        "the top of the folder. Returns updated=true, added=true, chat_id, "
        "title and the updated folder.",
        properties={
            "folder_id": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF, "description": "Folder id from list_folders."},
            "chat": chat_schema(),
            "pinned": bool_schema(False, "Also pin the chat in the folder."),
            "account_index": account_index_schema(),
        },
        required=["folder_id", "chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "remove_chat_from_folder",
        "Remove a chat from a chat folder. folder_id is required (>=1) and "
        "chat is a chat id or @username. Returns updated=true, removed=true, "
        "chat_id, title and the updated folder.",
        properties={
            "folder_id": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF, "description": "Folder id from list_folders."},
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["folder_id", "chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "block_user",
        "Block a user (contacts.block). user is a user id or @username. "
        "Returns blocked=true, user_id, name and username. This changes the "
        "account's block list; confirm with the user before calling it.",
        properties={
            "user": {"type": "string", "description": "User id or @username to block."},
            "account_index": account_index_schema(),
        },
        required=["user"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "unblock_user",
        "Unblock a previously blocked user (contacts.unblock). user is a user "
        "id or @username. Returns unblocked=true, user_id, name and username.",
        properties={
            "user": {"type": "string", "description": "User id or @username to unblock."},
            "account_index": account_index_schema(),
        },
        required=["user"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "list_blocked",
        "List blocked peers (contacts.getBlocked). Optional offset and limit "
        "(1-100, default 50). Returns blocked array (chat_id, user_id, type, "
        "title, username, date), count, total and offset.",
        properties={
            "offset": {"type": "integer", "minimum": 0, "maximum": 1000000, "description": "Pagination offset."},
            "limit": limit_schema(50, 1, 100),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "create_community",
        "Create a community (communities.create) linked to chat (a group or "
        "channel you own). title is required; optional about and hidden. "
        "Returns created=true, chat_id, title, username and about. Creates a "
        "real community; confirm with the user before calling it.",
        properties={
            "title": {"type": "string", "description": "Community title."},
            "chat": {"type": "string", "description": "Chat id or @username of the group/channel to link."},
            "about": {"type": "string", "description": "Optional community description."},
            "hidden": bool_schema(False, "Hide the community from the profile/list."),
            "account_index": account_index_schema(),
        },
        required=["title", "chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "edit_community",
        "Edit a community title and/or about text (channels.editTitle / "
        "messages.editChatAbout). community is the community chat id or "
        "@username; provide at least one of title or about. Returns edited=true "
        "and updated fields.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "title": {"type": "string", "description": "Optional new community title."},
            "about": {"type": "string", "description": "Optional new community description."},
            "account_index": account_index_schema(),
        },
        required=["community"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "delete_community",
        "Delete a community (channels.deleteChannel on the community). "
        "community is the community chat id or @username. Returns deleted=true, "
        "chat_id and title. This deletes the community; confirm with the user "
        "before calling it.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "account_index": account_index_schema(),
        },
        required=["community"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "add_community_chat",
        "Link a chat to a community (communities.togglePeerLink). community "
        "and chat are required; visible controls whether the link is shown "
        "(default true). May create an approval request instead (returned as "
        "request_created=true). Returns updated=true, added=true, "
        "community_id, chat_id and title.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "chat": {"type": "string", "description": "Chat id or @username to link."},
            "visible": bool_schema(True, "Show the linked chat visibly in the community."),
            "account_index": account_index_schema(),
        },
        required=["community", "chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "remove_community_chat",
        "Unlink a chat from a community (communities.togglePeerLink deleted). "
        "community and chat are required. Returns updated=true, removed=true, "
        "community_id, chat_id and title.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "chat": {"type": "string", "description": "Chat id or @username to unlink."},
            "account_index": account_index_schema(),
        },
        required=["community", "chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "set_community_collapsed",
        "Collapse or expand a community in the chat list "
        "(communities.toggleCommunityCollapsedInDialogs). collapsed is "
        "required. Returns updated=true, chat_id and collapsed.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "collapsed": {"type": "boolean", "description": "Whether the community is collapsed in dialogs."},
            "account_index": account_index_schema(),
        },
        required=["community", "collapsed"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_community_peer_link_requests",
        "List pending chat link requests of a community "
        "(communities.getPeerLinkRequests). Optional offset and limit (1-100, "
        "default 50). Returns requests (chat_id, type, title, username, "
        "visible, date, requested_by), count, total_count and next_offset.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "offset": {"type": "string", "description": "Pagination offset from next_offset."},
            "limit": limit_schema(50, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["community"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "approve_community_request",
        "Approve a pending chat link request of a community "
        "(communities.togglePeerLinkRequestApproval). community and chat are "
        "required. Returns updated=true, approved=true, community_id, chat_id "
        "and title.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "chat": {"type": "string", "description": "Chat id or @username whose request is approved."},
            "account_index": account_index_schema(),
        },
        required=["community", "chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "decline_community_request",
        "Decline a pending chat link request of a community "
        "(communities.togglePeerLinkRequestApproval reject). community and "
        "chat are required. Returns updated=true, declined=true, community_id, "
        "chat_id and title.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "chat": {"type": "string", "description": "Chat id or @username whose request is declined."},
            "account_index": account_index_schema(),
        },
        required=["community", "chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "approve_all_community_requests",
        "Approve all pending chat link requests of a community "
        "(communities.toggleAllPeerLinkRequestApproval). Returns updated=true, "
        "approved_all=true, community_id and title.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "account_index": account_index_schema(),
        },
        required=["community"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "decline_all_community_requests",
        "Decline all pending chat link requests of a community "
        "(communities.toggleAllPeerLinkRequestApproval reject). Returns "
        "updated=true, declined_all=true, community_id and title.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "account_index": account_index_schema(),
        },
        required=["community"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "ban_community_participant",
        "Ban a participant from a community "
        "(communities.toggleParticipantBanned). community and user are "
        "required. Returns updated=true, banned=true, community_id, user_id "
        "and name.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "user": {"type": "string", "description": "User id or @username to ban."},
            "account_index": account_index_schema(),
        },
        required=["community", "user"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "unban_community_participant",
        "Unban a participant from a community "
        "(communities.toggleParticipantBanned unban). community and user are "
        "required. Returns updated=true, unbanned=true, community_id, user_id "
        "and name.",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "user": {"type": "string", "description": "User id or @username to unban."},
            "account_index": account_index_schema(),
        },
        required=["community", "user"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_community_participant_chats",
        "List chats a participant created or joined inside a community "
        "(communities.getParticipantJoinedChats). community and user are "
        "required. Returns community_id, user_id, creator_chats and "
        "joined_chats arrays (chat_id, type, title, username).",
        properties={
            "community": {"type": "string", "description": "Community chat id or @username."},
            "user": {"type": "string", "description": "User id or @username."},
            "account_index": account_index_schema(),
        },
        required=["community", "user"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_bot_commands",
        "Get bot commands for a scope (bots.getBotCommands). scope defaults to "
        "default; peer/peer_admins require chat, peer_user requires chat and "
        "user. Optional lang_code. Intended for bot accounts. Returns scope, "
        "lang_code, commands (command, description, optional ephemeral) and "
        "count.",
        properties={
            **bot_command_scope_properties(),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_bot_commands",
        "Set bot commands for a scope (bots.setBotCommands). commands is an "
        "array of {command, description, ephemeral?}; command may omit the "
        "leading slash. scope defaults to default; peer/peer_admins require "
        "chat, peer_user requires chat and user. Optional lang_code. Intended "
        "for bot accounts. Returns updated=true, scope, lang_code and count.",
        properties={
            "commands": {
                "type": "array",
                "maxItems": 100,
                "items": {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string"},
                        "description": {"type": "string"},
                        "ephemeral": {"type": "boolean"},
                    },
                    "required": ["command", "description"],
                },
                "description": "Bot command entries.",
            },
            **bot_command_scope_properties(),
            "account_index": account_index_schema(),
        },
        required=["commands"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "reset_bot_commands",
        "Reset/delete bot commands for a scope (bots.resetBotCommands). "
        "scope defaults to default; peer/peer_admins require chat, peer_user "
        "requires chat and user. Optional lang_code. Intended for bot "
        "accounts. Returns reset=true, scope and lang_code.",
        properties={
            **bot_command_scope_properties(),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "set_chat_discussion",
        "Link a supergroup (megagroup) as the discussion group of a broadcast "
        "channel (channels.setDiscussionGroup). chat must be a broadcast "
        "channel; group must be a non-forum megagroup. Hidden pre-history on "
        "the group is disabled automatically when needed. Returns updated, "
        "chat_id, discussion_chat_id, discussion_title and "
        "history_visibility_enabled when changed.",
        properties={
            "chat": {
                "type": "string",
                "description": "Broadcast channel id or @username.",
            },
            "group": {
                "type": "string",
                "description": "Supergroup (megagroup) id or @username to link as discussion group.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "group"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "unlink_chat_discussion",
        "Unlink the discussion group from a broadcast channel "
        "(channels.setDiscussionGroup with inputChannelEmpty). chat must be a "
        "broadcast channel. Returns updated, chat_id and unlinked=true.",
        properties={
            "chat": {
                "type": "string",
                "description": "Broadcast channel id or @username.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_active_sessions",
        "List active login sessions of the current account "
        "(account.getAuthorizations): hash, current flag, device_model, "
        "platform, system_version, api_id, app_name, app_version, "
        "date_created, date_active, ip, country, region and optional flags "
        "(official_app?, password_pending?, calls_disabled?, "
        "encrypted_requests_disabled?). Returns sessions, count and "
        "authorization_ttl_days.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "terminate_session",
        "Terminate one active login session by hash from get_active_sessions "
        "(account.resetAuthorization). hash is the unsigned 64-bit decimal "
        "string returned by get_active_sessions (0..18446744073709551615); "
        "0 is the current device and cannot be terminated. This logs that "
        "device out; confirm before calling. Returns terminated=true and "
        "hash (decimal string).",
        properties={
            "hash": {
                "type": ["string", "integer"],
                "description": (
                    "Session hash from get_active_sessions: unsigned 64-bit "
                    "decimal string (0..18446744073709551615, e.g. "
                    "\"13686323059202991765\"); pass the string as returned. "
                    "0 (current device) cannot be terminated."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["hash"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "terminate_other_sessions",
        "Terminate all other login sessions of the current account except "
        "this one (auth.resetAuthorizations). This logs other devices out; "
        "confirm before calling. Returns terminated=true and others=true.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "mark_chat_unread",
        "Mark a chat as unread in the chat list (messages.markDialogUnread "
        "with unread=true), the counterpart of mark_chat_read. Returns "
        "chat_id, marked_unread=true and unread_mark=true.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "retract_vote",
        "Retract the current account's vote in a poll (messages.sendVote with "
        "an empty option list). Returns the updated poll fields plus "
        "retracted=true.",
        properties={
            "chat": chat_schema(),
            "message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Poll message id in the local cache.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "toggle_todo_item",
        "Mark todo-list items completed or incomplete "
        "(messages.toggleTodoCompleted). completed/incompleted are arrays of "
        "todo item ids (1-based, see send_todo_list/get_messages todo data); "
        "provide at least one id. Returns updated, chat_id, message_id, "
        "completed, incompleted and the updated todo object.",
        properties={
            "chat": chat_schema(),
            "message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Todo list message id in the local cache.",
            },
            "completed": {
                "type": "array",
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Todo item ids to mark completed.",
            },
            "incompleted": {
                "type": "array",
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Todo item ids to mark incomplete.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_bot_menu_button",
        "Get the bot menu button and command list for a bot private chat "
        "(bots.getBotMenuButton + botInfo commands; refreshes bot info with "
        "users.getFullUser when commands are not loaded). chat must be a bot "
        "user. Returns chat_id, title, username, type "
        "(default|commands|web_app), text (empty means default 'Menu' label), "
        "url (non-empty for web_app), commands [{command, description, "
        "ephemeral?}] (command has no leading '/'), count and optional "
        "refresh_error.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "click_bot_button",
        "Click an inline callback button on a cached message "
        "(messages.getBotCallbackAnswer). row and column are 0-based indexes "
        "matching reply_markup.rows from get_messages. Supports callback and "
        "callback_with_password buttons (for callback_with_password pass "
        "password; the SRP check is computed locally and a wrong password "
        "returns 'Current password is incorrect.'); other button types return "
        "explicit errors. Waits for the callback answer and returns clicked, "
        "chat_id, message_id, row, column, with_password (when used), button "
        "{text, type, data} and answer {text?, url?, alert, cache_time}. "
        "Confirm before clicking buttons with side effects.",
        properties={
            "chat": chat_schema(),
            "message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Message id in the local cache containing inline buttons.",
            },
            "row": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "0-based row index in reply_markup.rows.",
            },
            "column": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "0-based button index in the selected row.",
            },
            "password": {
                "type": "string",
                "description": (
                    "Cloud (2FA) password; required for "
                    "callback_with_password buttons, ignored for regular "
                    "callback buttons."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "row", "column"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "logout_account",
        "Log out the selected account (account_index, default active) and "
        "clear its local session (Account::logOut). The account slot is "
        "removed by Telegram Desktop after logout completes. This signs the "
        "account out on this client; confirm before calling. Returns "
        "logged_out=true, account_index, user_id and user_name.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "delete_account",
        "Permanently delete the selected Telegram account on the server "
        "(account.deleteAccount). If the account has a cloud password, pass "
        "password (SRP check is computed locally); otherwise password may be "
        "omitted. reason defaults to 'MCP delete_account'. This is "
        "irreversible: the account and its data are destroyed and the local "
        "session is cleared. Confirm with the user before calling. Returns "
        "deleted=true, account_index, user_id and user_name.",
        properties={
            "password": {
                "type": "string",
                "description": "Cloud (2FA) password, required when the account has one.",
            },
            "reason": {
                "type": "string",
                "description": "Optional deletion reason (default MCP delete_account).",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_password_state",
        "Read the selected account's cloud password (2FA) state via "
        "account.getPassword. Returns account_index, has_password, hint, "
        "has_recovery, has_secure_values, login_email_pattern, "
        "unconfirmed_pattern, pending_reset_date (unix time, 0 when none) "
        "and outdated_client. Read-only; does not require the password.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_cloud_password",
        "Enable or change the selected account's cloud password (2FA) via "
        "account.updatePasswordSettings (SRP). When no cloud password is set, "
        "password is required and inputCheckPasswordEmpty is sent. When a "
        "cloud password is already set, current_password is required and the "
        "SRP check is computed locally (an existing secure secret is "
        "re-encrypted when present). hint is optional (default empty). "
        "Returns updated=true, account_index, has_password=true, hint and "
        "the refreshed password state fields; email_code_length is included "
        "when the server requires email confirmation (EMAIL_UNCONFIRMED_<n>). "
        "Errors include 'current_password is required when a cloud password "
        "is already set.' and 'Current password is incorrect.'. Confirm "
        "before changing 2FA.",
        properties={
            "password": {
                "type": "string",
                "description": "New cloud (2FA) password, must be non-empty.",
            },
            "current_password": {
                "type": "string",
                "description": (
                    "Current cloud password; required when a cloud password "
                    "is already set."
                ),
            },
            "hint": {
                "type": "string",
                "description": "Optional password hint (default empty).",
            },
            "account_index": account_index_schema(),
        },
        required=["password"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "remove_cloud_password",
        "Disable the selected account's cloud password (2FA) via "
        "account.updatePasswordSettings with an SRP check for "
        "current_password (new_algo/new_password_hash empty, hint cleared). "
        "Returns removed=true, account_index, has_password=false and the "
        "refreshed password state fields. Errors include 'Current password "
        "is incorrect.' and 'No cloud password is set for this account.'. "
        "Confirm before removing 2FA.",
        properties={
            "current_password": {
                "type": "string",
                "description": "Current cloud (2FA) password.",
            },
            "account_index": account_index_schema(),
        },
        required=["current_password"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "set_cloud_password_email",
        "Set or change the cloud password recovery email via "
        "account.updatePasswordSettings (f_email). current_password is "
        "required when a cloud password is already set (the SRP check is "
        "computed locally; inputCheckPasswordEmpty is sent when no password "
        "is set). Returns updated=true, account_index, email, "
        "email_code_length (0 when no confirmation is required, otherwise "
        "the EMAIL_UNCONFIRMED_<n> code length) and refreshed password state "
        "fields. Confirm before changing account recovery settings.",
        properties={
            "email": {
                "type": "string",
                "description": "Recovery email address.",
            },
            "current_password": {
                "type": "string",
                "description": (
                    "Current cloud password; required when a cloud password "
                    "is already set."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["email"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "confirm_cloud_password_email",
        "Confirm the cloud password recovery email with the code sent by "
        "Telegram via account.confirmPasswordEmail. Returns confirmed=true, "
        "account_index and refreshed password state fields (has_recovery, "
        "unconfirmed_pattern, ...).",
        properties={
            "code": {
                "type": "string",
                "description": "Email confirmation code.",
            },
            "account_index": account_index_schema(),
        },
        required=["code"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_login_email_code",
        "Send a verification code to a new login email address "
        "(account.sendVerifyEmailCode with emailVerifyPurposeLoginChange); "
        "the cloud password is not required. The code is sent to the new "
        "address and must then be confirmed with verify_login_email. Returns "
        "sent=true, account_index, email, length (code digits) and "
        "email_pattern (from account.sentEmailCode). Errors keep the server "
        "type, e.g. 'Send login email code failed: EMAIL_INVALID' "
        "(EMAIL_INVALID / EMAIL_NOT_ALLOWED / EMAIL_HASH_EXPIRED / "
        "FLOOD_WAIT_<n>).",
        properties={
            "email": {
                "type": "string",
                "description": "New login email address (trimmed, non-empty).",
            },
            "account_index": account_index_schema(),
        },
        required=["email"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "verify_login_email",
        "Confirm a new login email address with the code sent by "
        "send_login_email_code (account.verifyEmail with "
        "emailVerifyPurposeLoginChange); the cloud password is not required. "
        "Returns verified=true, account_index, relogin_required (true when "
        "the server answers account.emailVerifiedLogin; email_pattern and "
        "code_length are then included when available), email when present, "
        "and the refreshed password state fields (including "
        "login_email_pattern). CODE_INVALID is mapped to 'Email confirmation "
        "code is incorrect.'; other errors keep the server type, e.g. "
        "'Verify login email failed: EMAIL_HASH_EXPIRED'.",
        properties={
            "code": {
                "type": "string",
                "description": "Email verification code (trimmed, non-empty).",
            },
            "account_index": account_index_schema(),
        },
        required=["code"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_message_replies",
        "Read replies to a message (messages.getReplies). Works for any chat: "
        "users, basic groups, supergroups and channels. For broadcast channel "
        "posts it first resolves the linked discussion group "
        "(messages.getDiscussionMessage) and returns the comments with "
        "discussion_chat_id/discussion_root_id; for other chats it reads "
        "replies directly. Supports limit (1-100, default 20) and before_id "
        "pagination. Returns chat_id, message_id, channel_post, messages "
        "(same shape as get_messages), count, total, limit and optionally "
        "discussion_chat_id/discussion_root_id.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "limit": limit_schema(20, 1, 100),
            "before_id": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "default": 0,
                "description": "Pagination cursor: only replies with id less than this value.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "resolve_username",
        "Resolve a public @username or t.me/username link to a chat/user via "
        "contacts.resolveUsername (read-only). Accepts @name, a raw username "
        "or t.me/telegram.me/telegram.dog links. Returns resolved=true, query, "
        "peer_id, chat_id, type, title, name, username, about, verified, "
        "premium, bot, is_self and type-specific fields (user: user_id, "
        "is_contact, phone; channel/supergroup: broadcast, megagroup, forum, "
        "is_public, am_in, am_creator, members_count?, usernames). Errors: "
        "Invalid username: <input>, Failed to resolve username: <TYPE> "
        "(e.g. USERNAME_NOT_OCCUPIED), Resolving username timed out.",
        properties={
            "username": {
                "type": "string",
                "description": "@username, raw username or t.me/username link.",
            },
            "account_index": account_index_schema(),
        },
        required=["username"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "resolve_phone",
        "Resolve a phone number to a Telegram user via contacts.resolvePhone "
        "(read-only). Accepts international format with or without '+', "
        "spaces, dashes and parentheses (normalized to digits, e.g. "
        "\"+1 555-0100\" -> \"15555550100\"). Returns resolved=true, "
        "query, normalized_phone, peer_id, chat_id, type, title, name, "
        "username, about, verified, premium, bot, is_self, user_id, "
        "is_contact and phone. Errors: phone is required and must be a "
        "non-empty string., Invalid phone number: <input>, Failed to resolve "
        "phone: <TYPE> (e.g. PHONE_NOT_OCCUPIED, PHONE_NUMBER_INVALID), "
        "Phone number not found: <input>, Resolving phone timed out.",
        properties={
            "phone": {
                "type": "string",
                "description": "Phone number in international format, e.g. +1 555-0100 or 15555550100.",
            },
            "account_index": account_index_schema(),
        },
        required=["phone"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_peer_settings",
        "Read Telegram's action/bar settings for a chat (messages.getPeerSettings). "
        "Returns chat_id, flags (report_spam, add_contact, block_contact, "
        "share_contact, need_contacts_exception, report_geo, autoarchived, "
        "invite_members, request_chat_broadcast, business_bot_paused, "
        "business_bot_can_reply, spam) and optional fields when present "
        "(geo_distance, request_chat_title, request_chat_date, "
        "business_bot_id, business_bot_manage_url, "
        "charge_paid_message_stars, phone_country, registration_month, "
        "name_change_date, photo_change_date, bot_inviter_id, "
        "bot_owner_id). Read-only.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "check_username",
        "Check whether a username is available (account.checkUsername for the "
        "current account, or channels.checkUsername when chat is given for a "
        "channel/supergroup you administer). Accepts @name, raw username or "
        "t.me/name link. Returns checked=true, available (bool), username, "
        "target (account|channel) and chat_id for channel checks. Read-only. "
        "Errors: username is required and must be a non-empty string., "
        "Invalid username: <input>, chat must be a non-empty string., Chat "
        "not found in the loaded chat list: ..., chat must be a channel or "
        "supergroup., Check username failed: <TYPE> (e.g. USERNAME_INVALID, "
        "CHAT_ADMIN_REQUIRED), Checking username timed out.",
        properties={
            "username": {
                "type": "string",
                "description": "Username to check (@name, raw username or t.me/name link).",
            },
            "chat": {
                "type": "string",
                "description": (
                    "Optional channel/supergroup to check the username for; "
                    "omit to check the current account's username."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["username"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_chat_invite_info",
        "Preview a chat invite link or hash via messages.checkChatInvite "
        "without joining (read-only). Accepts t.me/+hash, "
        "t.me/joinchat/hash, tg://join?invite=hash or a raw hash. Returns "
        "checked=true, hash, already_member and either invite preview fields "
        "(title, about, type, channel, broadcast, megagroup, public, "
        "request_needed, verified, scam, fake, participants_count, "
        "subscription_required?, photo_id?, participants?) or, when already "
        "a member/peek, chat fields (chat_id, type, title, username, "
        "members_count?, about, verified, ...; peek=true and expires for "
        "chatInvitePeek). Errors: link is required and must be a non-empty "
        "string., Invalid invite link or hash: <input>, Check invite link "
        "failed: <TYPE> (e.g. INVITE_HASH_EXPIRED, INVITE_HASH_INVALID), "
        "Checking invite link timed out.",
        properties={
            "link": {
                "type": "string",
                "description": "Invite link (t.me/+hash, t.me/joinchat/hash, tg://join?invite=hash) or raw hash.",
            },
            "account_index": account_index_schema(),
        },
        required=["link"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "send_story_reaction",
        "React to a story (stories.sendReaction). Provide either emoji or "
        "custom_emoji_id (not both); add_to_recent=true adds the reaction to "
        "recent reactions. Returns chat_id, story_id, reacted=true, "
        "add_to_recent and emoji/custom_emoji_id. Errors: chat/story_id/"
        "emoji validation, Paid reactions are not supported., Send story "
        "reaction failed: <TYPE> (e.g. STORY_NOT_FOUND), Sending story "
        "reaction timed out. Confirm before reacting.",
        properties={
            "chat": chat_schema(),
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story id from list_stories/get_story.",
            },
            "emoji": {
                "type": "string",
                "description": "Emoji reaction (e.g. \"❤\").",
            },
            "custom_emoji_id": {
                "type": ["string", "integer"],
                "description": "Custom emoji document id for a custom reaction.",
            },
            "add_to_recent": {
                "type": "boolean",
                "default": False,
                "description": "Also add the reaction to recent reactions.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "story_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_chat_notify_settings",
        "Read per-chat notification settings (account.getNotifySettings) and "
        "refresh the local cache. Returns chat_id, muted, mute_until (unix "
        "time, 0 when not muted), muted_forever, show_previews, silent, "
        "sound ({type: default|none|local|ringtone, title?/data?/id?}), "
        "stories_muted, stories_hide_sender and stories_sound when present. "
        "Read-only.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_web_page_preview",
        "Preview a URL or text containing links via messages.getWebPagePreview "
        "(read-only). Returns url, found (bool) and, when a web page preview "
        "exists: id, page_url, display_url, type?, site_name?, title?, "
        "description?, author?, duration?, has_large_media?, embed_url?, "
        "embed_type?, photo_id?/photo_width?/photo_height?, "
        "document_id?/file_name?/size?/mime?; pending=true + date for "
        "webPagePending; empty=true for webPageEmpty; not_modified=true for "
        "webPageNotModified. Errors: url is required and must be a non-empty "
        "string., Get web page preview failed: <TYPE>, Loading web page "
        "preview timed out.",
        properties={
            "url": {
                "type": "string",
                "description": "URL or message text containing a link (backend also accepts text as an alias).",
            },
            "account_index": account_index_schema(),
        },
        required=["url"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_bot_info",
        "Get information about a bot user (bots.getBotInfo + users.getFullUser "
        "fallback; read-only). chat must be a bot private chat (chat id or "
        "@username). lang_code is optional (default empty). Returns chat_id, "
        "user_id, title, name, username, verified, premium, bot=true, about "
        "(short description), description (long description), commands "
        "[{command, description, ephemeral?}], count, menu_button {type: "
        "default|commands|web_app, text, url}, privacy_policy_url, "
        "has_preview_medias, description_photo_id?, description_document_id?, "
        "lang_code and bots_info_error? when bots.getBotInfo fails and the "
        "result falls back to full user bot_info. Errors: chat is required and "
        "must be a non-empty string., lang_code must be a string., Chat not "
        "found in the loaded chat list: ..., Chat is not a bot: <chat>, Get "
        "bot info failed: <TYPE>, Loading bot info timed out.",
        properties={
            "chat": chat_schema(),
            "lang_code": {
                "type": "string",
                "description": "Optional language code for localized bot info (default empty).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_channel_recommendations",
        "Get recommended/similar channels via channels.getChannelRecommendations "
        "(read-only). Without chat returns global recommendations; with chat "
        "(channel/supergroup) returns recommendations for that channel. "
        "Returns chat_id? (when chat is given), recommendations [{chat_id, "
        "type, title, username, members_count?, about, verified, premium, "
        "broadcast, megagroup, forum, is_public, am_in, am_creator}], count, "
        "total. May return PREMIUM_ACCOUNT_REQUIRED for non-Premium accounts. "
        "Errors: chat must be a non-empty string., Chat not found in the "
        "loaded chat list: ..., chat must be a channel or supergroup., Get "
        "channel recommendations failed: <TYPE>, Loading channel "
        "recommendations timed out.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_available_effects",
        "List available message effects via messages.getAvailableEffects "
        "(read-only). Optional hash for cache validation (default 0). Returns "
        "{hash, effects: [{id, emoticon, premium_required, "
        "effect_sticker_id, static_icon_id?, effect_animation_id?}], count, "
        "not_modified?}. Use effect ids with the effect parameter of send "
        "tools. Errors: Get available effects failed: <TYPE>, Loading "
        "available effects timed out.",
        properties={
            "hash": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "send_story_to_chat",
        "Send a story as media into a chat (messages.sendMedia with "
        "inputMediaStory; story mention/reply). story_chat is the story owner "
        "chat id/@username and story_id the story id. Optional caption with "
        "parse_mode/entities, reply_to_id, silent, schedule_date, noforwards, "
        "invert_media, send_as and effect. Returns chat_id, sent, kind='story', "
        "story_chat_id, story_id, send_id?, message_id?, scheduled?, "
        "queued?/confirmed?. Errors: chat/story_chat/story_id validation, "
        "Story chat not found in the loaded chat list: ..., Send failed: "
        "<TYPE>. Sends a real message; confirm before calling.",
        properties={
            "chat": chat_schema(),
            "story_chat": {
                "type": "string",
                "description": "Chat id or @username of the story owner.",
            },
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Story id from list_stories/get_story.",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption for the story message.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "story_chat", "story_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "transcribe_voice",
        "Transcribe a voice message or video note to text "
        "(messages.transcribeAudio). Returns {chat_id, message_id, pending, "
        "transcription_id, text, trial_remains_num?, "
        "trial_remains_until_date?}. If pending=true the server is still "
        "transcribing; call again later to check. Errors: chat/message_id "
        "validation, Chat not found in the loaded chat list: ..., Transcribe "
        "voice failed: <TYPE> (e.g. MSG_VOICE_TOO_LONG), Transcribing voice "
        "message timed out.; timeout 12 seconds.",
        properties={
            "chat": chat_schema(),
            "message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Voice message or video note message id.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_admined_public_channels",
        "List public channels/supergroups the current account owns or "
        "administers (channels.getAdminedPublicChannels, read-only). Optional "
        "by_location and check_limit flags. Returns {channels: [{chat_id, "
        "type, title, username, members_count?, about, verified, premium, "
        "broadcast, megagroup, forum, is_public, am_in, am_creator, "
        "usernames}], count, total}. Errors: by_location/check_limit must be "
        "a boolean, Get admined public channels failed: <TYPE>, Loading "
        "admined public channels timed out.; timeout 12 seconds.",
        properties={
            "by_location": bool_schema(
                False,
                "Request channels sorted by location (TL by_location).",
            ),
            "check_limit": bool_schema(
                False,
                "Ask the server to check the public channel limit (TL check_limit).",
            ),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "report_messages",
        "Report one or more messages in a chat to Telegram moderators "
        "(messages.report). message_ids: 1-100 ids in chat. option is the "
        "base64 option id returned by a previous choose_option result; omit "
        "it for the first call to get the option list. comment is optional "
        "extra text. Returns chat_id, message_ids and result: choose_option "
        "(title, options [{option, text}]), add_comment (optional, option) or "
        "reported (reported=true). Errors: chat/message_ids validation, "
        "option must be a string., comment must be a string., Chat not found "
        "in the loaded chat list: ..., Report failed: <TYPE>, Reporting "
        "messages timed out.; timeout 12 seconds. This is a real report; "
        "confirm before calling.",
        properties={
            "chat": chat_schema(),
            "message_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 0x7FFFFFFF,
                },
                "description": "1-100 message ids to report.",
            },
            "option": {
                "type": "string",
                "description": (
                    "Optional base64 option id from a choose_option result."
                ),
            },
            "comment": {
                "type": "string",
                "description": "Optional extra comment for the report.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_ids"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "report_spam",
        "Report a chat/user or channel messages for spam. Without message_ids "
        "calls messages.reportSpam(peer) and returns {chat_id, "
        "mode: 'messages', reported}. With message_ids (1-100) requires a "
        "channel/supergroup chat and sender (user id/@username) and calls "
        "channels.reportSpam(channel, sender, ids), returning {chat_id, "
        "mode: 'channel', reported, sender_id, message_ids}. Errors: "
        "chat/message_ids validation, chat must be a channel or supergroup "
        "when message_ids are provided., sender is required when message_ids "
        "are provided., Sender chat not found in the loaded chat list: ..., "
        "sender must be a user., Chat not found in the loaded chat list: ..., "
        "Report spam failed: <TYPE>, Reporting spam timed out.; timeout 12 "
        "seconds. This is a real report; confirm before calling.",
        properties={
            "chat": chat_schema(),
            "sender": {
                "type": "string",
                "description": (
                    "User id or @username of the spam sender (required with "
                    "message_ids; channel mode only)."
                ),
            },
            "message_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 0x7FFFFFFF,
                },
                "description": (
                    "Optional 1-100 channel message ids for channel spam "
                    "reporting."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_external_media",
        "Send a photo or document by remote URL (messages.sendMedia with "
        "inputMediaPhotoExternal / inputMediaDocumentExternal). url must "
        "start with http:// or https://; kind='photo' (default) or "
        "'document'. Optional caption with parse_mode/entities, spoiler, "
        "ttl_seconds, reply_to_id, silent, schedule_date, noforwards, "
        "invert_media, send_as, effect. Returns chat_id, sent, kind, "
        "send_id?, message_id?, scheduled?, queued?/confirmed?. Errors: "
        "chat/url validation, url must start with http:// or https://., kind "
        "must be \"photo\" or \"document\"., caption/entities errors, Chat "
        "not found in the loaded chat list: ..., Send failed: <TYPE>. Sends a "
        "real message; confirm before calling.",
        properties={
            "chat": chat_schema(),
            "url": {
                "type": "string",
                "description": "Remote http(s) URL of the photo or document.",
            },
            "kind": {
                "type": "string",
                "enum": ["photo", "document"],
                "default": "photo",
                "description": "Media type to send (default photo).",
            },
            "caption": {
                "type": "string",
                "description": "Optional caption.",
            },
            "parse_mode": parse_mode_schema(),
            "entities": entities_schema(),
            "spoiler": {
                "type": "boolean",
                "description": "Optional; hide media with spoiler.",
            },
            "ttl_seconds": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Optional self-destruct TTL in seconds (0 = off).",
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "url"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "send_live_location",
        "Send a live location message (messages.sendMedia with "
        "inputMediaGeoLive). latitude/longitude required; period in seconds "
        "60-86400 (default 900), optional heading (0-359) and "
        "proximity_notification_radius (0-100000). Also supports reply_to_id, "
        "silent, schedule_date, noforwards, send_as, effect. Returns chat_id, "
        "sent, kind='geo_live', period, heading?, "
        "proximity_notification_radius?, send_id?, message_id?, scheduled?, "
        "queued?/confirmed?. Errors: latitude and longitude are required "
        "numbers., Chat not found in the loaded chat list: ..., Send failed: "
        "<TYPE>. Sends a real location; confirm before calling.",
        properties={
            "chat": chat_schema(),
            "latitude": {
                "type": "number",
                "minimum": -90,
                "maximum": 90,
                "description": "Latitude in degrees.",
            },
            "longitude": {
                "type": "number",
                "minimum": -180,
                "maximum": 180,
                "description": "Longitude in degrees.",
            },
            "period": {
                "type": "integer",
                "minimum": 60,
                "maximum": 86400,
                "default": 900,
                "description": "Live location update period in seconds.",
            },
            "heading": {
                "type": "integer",
                "minimum": 0,
                "maximum": 359,
                "description": "Optional heading in degrees.",
            },
            "proximity_notification_radius": {
                "type": "integer",
                "minimum": 0,
                "maximum": 100000,
                "description": "Optional proximity notification radius in meters.",
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "latitude", "longitude"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "stop_live_location",
        "Stop a live location message sent earlier (messages.editMessage with "
        "inputMediaGeoLive stopped=true). chat and message_id are required; "
        "optional latitude/longitude supply the geo point (otherwise "
        "inputGeoPointEmpty is sent). Returns {chat_id, message_id, "
        "stopped: true}. Errors: chat/message_id validation, latitude and "
        "longitude must be provided together as numbers., Chat not found in "
        "the loaded chat list: ..., Stop live location failed: <TYPE>, "
        "Stopping live location timed out.; timeout 12 seconds.",
        properties={
            "chat": chat_schema(),
            "message_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Live location message id.",
            },
            "latitude": {
                "type": "number",
                "minimum": -90,
                "maximum": 90,
                "description": "Optional latitude of the location point.",
            },
            "longitude": {
                "type": "number",
                "minimum": -180,
                "maximum": 180,
                "description": "Optional longitude of the location point.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "set_chat_notify_settings",
        "Update per-chat notification settings (account.updateNotifySettings). "
        "Fetches the current settings first and merges the provided fields. "
        "Optional show_previews, silent, mute_until (Unix timestamp, 0 = "
        "unmute, 2147483647 = forever), sound (\"default\"/\"none\" or "
        "{type: default|none|local|ringtone, title?, data?, id?}), "
        "stories_muted, stories_hide_sender, stories_sound. Returns "
        "updated=true plus the refreshed notification state (same fields as "
        "get_chat_notify_settings; state_refresh_error when the refresh "
        "fails). Errors: chat is required..., Chat not found in the loaded "
        "chat list: ..., Failed to load notification settings: <TYPE>, "
        "Update notification settings failed: <TYPE>, Updating notification "
        "settings timed out.",
        properties={
            "chat": chat_schema(),
            "show_previews": {
                "type": "boolean",
                "description": "Show message previews.",
            },
            "silent": {
                "type": "boolean",
                "description": "Send notifications silently.",
            },
            "mute_until": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": (
                    "Unix timestamp to mute until (0 = unmute, "
                    "2147483647 = forever)."
                ),
            },
            "sound": {
                "type": ["string", "object"],
                "description": (
                    "\"default\", \"none\", or {type: \"default\"|\"none\"|"
                    "\"local\"|\"ringtone\", title?, data?, id?}."
                ),
            },
            "stories_muted": {
                "type": "boolean",
                "description": "Mute stories notifications.",
            },
            "stories_hide_sender": {
                "type": "boolean",
                "description": "Hide story sender in notifications.",
            },
            "stories_sound": {
                "type": ["string", "object"],
                "description": "Stories notification sound (same format as sound).",
            },
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_faved_stickers",
        "List favorite stickers (messages.getFavedStickers, read-only). "
        "Returns {stickers: [{index, document_id, emoji?, format?, width?, "
        "height?}], count, total, packs: [{emoticon, documents}], hash, "
        "offset, limit, not_modified?}. Errors: limit/offset validation, "
        "Failed to load faved stickers: <TYPE>, Loading faved stickers timed out.",
        properties={
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_recent_stickers",
        "List recently used stickers (messages.getRecentStickers, read-only). "
        "Optional attached=true requests attached stickers. Returns "
        "{stickers, dates?, count, total, packs, hash, offset, limit, "
        "attached, not_modified?}. Errors: limit/offset/attached validation, "
        "Failed to load recent stickers: <TYPE>, Loading recent stickers timed out.",
        properties={
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "attached": bool_schema(
                False,
                "Request attached stickers (TL attached flag).",
            ),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "fave_sticker",
        "Add or remove a sticker from favorites (messages.faveSticker). "
        "document_id must be a cached sticker document (e.g. from "
        "get_faved_stickers/get_recent_stickers/search_stickers). unfave=true "
        "removes it from favorites. Returns updated, document_id, faved, "
        "toggled. Errors: document_id validation, Document not found in local "
        "cache: ..., Document is not a sticker: ..., Fave sticker failed: "
        "<TYPE>, Faving sticker timed out.",
        properties={
            "document_id": {
                "type": ["string", "integer"],
                "description": "Sticker document id (from sticker tools).",
            },
            "unfave": bool_schema(False, "Remove from favorites instead of adding."),
            "account_index": account_index_schema(),
        },
        required=["document_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "toggle_sticker_set",
        "Install, uninstall, archive or unarchive a sticker set "
        "(messages.toggleStickerSets). set is a short name (e.g. "
        "\"AnimatedEmojis\") or a cached numeric set id; omit all flags to "
        "install. Returns updated, set, action (install/uninstall/archive/"
        "unarchive), toggled. Errors: set is required..., uninstall/archive/"
        "unarchive validation, Provide only one of uninstall, archive or "
        "unarchive., Sticker set not found in local cache: ..., Toggle "
        "sticker set failed: <TYPE>, Toggling sticker set timed out.",
        properties={
            "set": {
                "type": "string",
                "description": "Sticker set short name or cached numeric id.",
            },
            "uninstall": bool_schema(False, "Uninstall the sticker set."),
            "archive": bool_schema(False, "Archive the sticker set."),
            "unarchive": bool_schema(False, "Unarchive the sticker set."),
            "account_index": account_index_schema(),
        },
        required=["set"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "save_gif",
        "Save or unsave a GIF (messages.saveGif). document_id must be a cached "
        "GIF document (e.g. from get_saved_gifs or a received animation "
        "message). unsave=true removes it. Returns updated, document_id, "
        "saved, toggled. Errors: document_id validation, Document not found "
        "in local cache: ..., Document is not a GIF: ..., Save GIF failed: "
        "<TYPE>, Saving GIF timed out.",
        properties={
            "document_id": {
                "type": ["string", "integer"],
                "description": "GIF document id.",
            },
            "unsave": bool_schema(False, "Remove the GIF from saved GIFs."),
            "account_index": account_index_schema(),
        },
        required=["document_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_inline_bot_results",
        "Query an inline bot (messages.getInlineBotResults, read-only), e.g. "
        "bot=\"@gif\" with query=\"cats\". bot can be @username or a cached "
        "chat id; query may be empty; offset is the next_offset from a "
        "previous page; optional chat sets the peer context (defaults to the "
        "current account). Returns {bot_id, bot_username, query, offset, "
        "chat_id?, query_id, gallery, cache_time, next_offset?, switch_pm?, "
        "switch_webview?, results: [{id, type, title?, description?, url?, "
        "thumb?, content?, photo_id?, document_id?, send_message: {type, "
        "message?, ...}}], count, users}. Errors: bot/query/offset validation, "
        "Chat not found in the loaded chat list: ..., Bot not found in the "
        "loaded chat list: ..., Chat is not a bot: ..., Failed to resolve "
        "username: <TYPE>, Get inline bot results failed: <TYPE>, Loading "
        "inline bot results timed out.",
        properties={
            "bot": {
                "type": "string",
                "description": "Inline bot @username or chat id.",
            },
            "query": {
                "type": "string",
                "default": "",
                "description": "Inline query text (may be empty).",
            },
            "offset": {
                "type": "string",
                "description": "Pagination offset (next_offset from previous result).",
            },
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["bot"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "send_inline_bot_result",
        "Send an inline bot result into a chat (messages.sendInlineBotResult). "
        "Use query_id and result id from get_inline_bot_results. Supports "
        "reply_to_id, silent, schedule_date, hide_via and send_as. Returns "
        "chat_id, sent, kind='inline', query_id, result_id, send_id?, "
        "message_id?, scheduled?, queued?/confirmed?. Errors: chat/query_id/"
        "result_id validation, Chat not found in the loaded chat list: ..., "
        "Send failed: <TYPE>. Sends a real message; confirm before calling.",
        properties={
            "chat": chat_schema(),
            "query_id": {
                "type": ["string", "integer"],
                "description": "query_id from get_inline_bot_results.",
            },
            "result_id": {
                "type": "string",
                "description": "Result id from get_inline_bot_results.",
            },
            "reply_to_id": limit_schema(0, 0, 0x7FFFFFFF),
            "silent": silent_schema(),
            "schedule_date": schedule_date_schema(),
            "hide_via": bool_schema(
                False,
                "Hide the via @bot label (TL hide_via flag).",
            ),
            "send_as": {
                "type": "string",
                "description": "Optional user/channel chat id or @username to send as.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "query_id", "result_id"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "get_left_channels",
        "List channels/supergroups the current account has left "
        "(channels.getLeftChannels, read-only). Optional offset for "
        "pagination. Returns {channels: [...], count, total, offset}. Errors: "
        "offset validation, Get left channels failed: <TYPE>, Loading left "
        "channels timed out.",
        properties={
            "offset": limit_schema(0, 0, 1000000),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_contact_statuses",
        "Get online statuses of contacts (contacts.getStatuses, read-only). "
        "Returns {statuses: [{user_id, name?, username?, status: online|"
        "offline|recently|last_week|last_month|empty, expires?, was_online?, "
        "by_me?}], count}. Errors: Get contact statuses failed: <TYPE>, "
        "Loading contact statuses timed out.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_top_reactions",
        "List top reactions (messages.getTopReactions, read-only). limit "
        "1-100 (default 100). Returns {reactions: [{type: emoji|"
        "custom_emoji|paid|empty, emoji?, custom_emoji_id?}], count, hash, "
        "not_modified?}. Errors: limit validation, Get top reactions failed: "
        "<TYPE>, Loading top reactions timed out.",
        properties={
            "limit": limit_schema(100, 1, 100),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_recent_reactions",
        "List recently used reactions (messages.getRecentReactions, "
        "read-only). limit 1-100 (default 100). Returns {reactions: [{type, "
        "emoji?, custom_emoji_id?}], count, hash, not_modified?}. Errors: "
        "limit validation, Get recent reactions failed: <TYPE>, Loading "
        "recent reactions timed out.",
        properties={
            "limit": limit_schema(100, 1, 100),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_default_reaction",
        "Set the default reaction (messages.setDefaultReaction). Provide "
        "either emoji (e.g. \"👍\") or custom_emoji_id, not both. Returns "
        "updated, emoji?/custom_emoji_id?, toggled. Errors: Provide either "
        "emoji or custom_emoji_id, not both., emoji or custom_emoji_id is "
        "required., emoji must be a non-empty string., custom_emoji_id "
        "validation, Set default reaction failed: <TYPE>, Setting default "
        "reaction timed out.",
        properties={
            "emoji": {
                "type": "string",
                "description": "Emoji reaction to set as default.",
            },
            "custom_emoji_id": {
                "type": ["string", "integer"],
                "description": "Custom emoji document id as default reaction.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "clear_recent_reactions",
        "Clear the recent reactions list (messages.clearRecentReactions). "
        "Returns {cleared: true, toggled}. Errors: Clear recent reactions "
        "failed: <TYPE>, Clearing recent reactions timed out.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_reactions_notify_settings",
        "Get reaction notification settings (account.getReactionsNotifySettings, "
        "read-only). Returns {messages_notify_from: contacts|all|none, "
        "stories_notify_from, poll_votes_notify_from, show_previews, sound}. "
        "Errors: Get reactions notify settings failed: <TYPE>, Loading "
        "reactions notify settings timed out.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_reactions_notify_settings",
        "Update reaction notification settings "
        "(account.setReactionsNotifySettings). Fetches current settings and "
        "merges provided fields. Optional messages_notify_from, "
        "stories_notify_from, poll_votes_notify_from (contacts|all|none), "
        "show_previews (bool), sound (\"default\"/\"none\" or object). "
        "Returns updated=true plus the updated settings fields. Errors: "
        "messages_notify_from/stories_notify_from/poll_votes_notify_from "
        "must be one of: contacts, all, none., show_previews validation, "
        "sound validation, Failed to load reactions notify settings: <TYPE>, "
        "Update reactions notify settings failed: <TYPE>, Updating reactions "
        "notify settings timed out.",
        properties={
            "messages_notify_from": {
                "type": "string",
                "enum": ["contacts", "all", "none"],
                "description": "Who can trigger message reaction notifications.",
            },
            "stories_notify_from": {
                "type": "string",
                "enum": ["contacts", "all", "none"],
                "description": "Who can trigger story reaction notifications.",
            },
            "poll_votes_notify_from": {
                "type": "string",
                "enum": ["contacts", "all", "none"],
                "description": "Who can trigger poll vote notifications.",
            },
            "show_previews": {
                "type": "boolean",
                "description": "Show reaction notification previews.",
            },
            "sound": {
                "type": ["string", "object"],
                "description": "Reaction notification sound (same format as sound).",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_emoji_status",
        "Get the current emoji status and available emoji statuses "
        "(account.getDefaultEmojiStatuses / getRecentEmojiStatuses / "
        "getChannelDefaultEmojiStatuses / getCollectibleEmojiStatuses, "
        "read-only). Optional scope selects the status list: default "
        "(default), recent, channel_default or collectible. Optional chat "
        "reads a channel's/peer's current status; omit for the current "
        "account. Returns {scope, chat_id?/user_id?, has_status, "
        "document_id?, collectible_id?, title?, statuses: [{document_id?, "
        "collectible_id?, title?, slug?, pattern_document_id?, until?, "
        "empty?}], count, hash, not_modified?}. Errors: scope validation, "
        "chat validation, Chat not found in the loaded chat list: ..., Get "
        "emoji status failed: <TYPE>, Loading emoji statuses timed out.",
        properties={
            "scope": {
                "type": "string",
                "enum": ["default", "recent", "channel_default", "collectible"],
                "default": "default",
                "description": "Which emoji status list to fetch.",
            },
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_emoji_status",
        "Set or clear the emoji status (account.updateEmojiStatus or "
        "channels.updateEmojiStatus). Provide document_id (omit or 0 to "
        "clear) and optional until (Unix timestamp, 0 = permanent); optional "
        "chat sets a channel's status instead of the account. Returns "
        "updated, target (account|channel), user_id/chat_id, document_id, "
        "until, cleared. Errors: document_id validation, until validation, "
        "chat validation, chat must be a channel or supergroup., Set emoji "
        "status failed: <TYPE> (e.g. PREMIUM_ACCOUNT_REQUIRED), Setting emoji "
        "status timed out.",
        properties={
            "chat": chat_schema(),
            "document_id": {
                "type": ["string", "integer"],
                "description": "Emoji status document id; omit or 0 to clear.",
            },
            "until": {
                "type": "integer",
                "minimum": 0,
                "maximum": 0x7FFFFFFF,
                "description": "Optional Unix timestamp until which the status lasts.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_search_results_calendar",
        "Get search results calendar periods for a chat "
        "(messages.getSearchResultsCalendar, read-only). Optional filter "
        "(all/photo/video/photo_video/document/url/gif/voice/music/"
        "chat_photos/phone_calls/round_voice/round_video/mentions/geo/"
        "contacts/pinned/poll), offset_id and offset_date. Returns {chat_id, "
        "filter, offset_id, offset_date, inexact, count, min_date, "
        "min_msg_id, offset_id_offset?, periods: [{date, min_msg_id, "
        "max_msg_id, count}], messages, messages_count}. Errors: chat/filter/"
        "offset validation, Unsupported filter: ..., Chat not found in the "
        "loaded chat list: ..., Get search results calendar failed: <TYPE>, "
        "Loading search results calendar timed out.",
        properties={
            "chat": chat_schema(),
            "filter": {
                "type": "string",
                "description": "Optional search filter (default all).",
            },
            "offset_id": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_date": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_search_results_positions",
        "Get search result positions for a chat "
        "(messages.getSearchResultsPositions, read-only). Optional filter, "
        "offset_id and limit (1-100, default 100). Returns {chat_id, filter, "
        "offset_id, limit, count, positions: [{msg_id, date, offset}], "
        "positions_count}. Errors: chat/filter/offset validation, Unsupported "
        "filter: ..., Chat not found in the loaded chat list: ..., Get search "
        "results positions failed: <TYPE>, Loading search results positions "
        "timed out.",
        properties={
            "chat": chat_schema(),
            "filter": {
                "type": "string",
                "description": "Optional search filter (default all).",
            },
            "offset_id": limit_schema(0, 0, 0x7FFFFFFF),
            "limit": limit_schema(100, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_message_edit_data",
        "Check whether a message can be edited and whether its caption is "
        "editable (messages.getMessageEditData, read-only). Returns {chat_id, "
        "message_id, caption}. Errors: chat/message_id validation, Chat not "
        "found in the loaded chat list: ..., Get message edit data failed: "
        "<TYPE>, Loading message edit data timed out.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_outbox_read_date",
        "Get the read date of an outgoing message in a private chat "
        "(messages.getOutboxReadDate, read-only). Returns {chat_id, "
        "message_id, date}. Errors: chat/message_id validation, Chat not "
        "found in the loaded chat list: ..., Get outbox read date failed: "
        "<TYPE> (e.g. USER_PRIVACY_RESTRICTED, MESSAGE_TOO_OLD), Loading "
        "outbox read date timed out.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_admined_bots",
        "List bots created/owned by the current account (bots.getAdminedBots, "
        "read-only). Returns {bots: [{user_id, name, username, phone, "
        "is_contact, bot, verified, premium, is_self}], count}. Errors: Get "
        "admined bots failed: <TYPE>, Loading admined bots timed out.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_chats_to_send_story",
        "List chats/channels where the current account can post stories "
        "(stories.getChatsToSend, read-only). Returns {channels: [...], "
        "count, total}. Errors: Get story chats failed: <TYPE>, Loading story "
        "chats timed out.",
        properties={
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "report_reaction",
        "Report a reaction on a message in a group/channel "
        "(messages.reportReaction). sender is the user id or @username of "
        "the reaction author. Returns {chat_id, message_id, sender_id, "
        "reported}. Errors: chat/message_id/sender validation, Chat not found "
        "in the loaded chat list: ..., Sender chat not found in the loaded "
        "chat list: ..., Report reaction failed: <TYPE>, Reporting reaction "
        "timed out. This is a real report; confirm before calling.",
        properties={
            "chat": chat_schema(),
            "message_id": message_id_schema(),
            "sender": {
                "type": "string",
                "description": "User id or @username of the reaction author.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_id", "sender"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "search_sticker_sets",
        "Search sticker sets/packs by name (messages.searchStickerSets, "
        "read-only). query is required and non-empty; exclude_featured=true "
        "skips featured packs. Optional limit (1-200, default 50), offset "
        "and stickers_per_set (0-200, default 0; covers are always "
        "returned). Returns {query, exclude_featured, sets: [{set_id, "
        "access_hash, title, short_name, count, installed, archived, "
        "official, masks, emoji, creator, special, not_loaded, install_date?, "
        "stickers_loaded, stickers?, covers, featured, unread}], count, "
        "total, hash, offset, limit, stickers_per_set, not_modified?}. "
        "Errors: query is required and must be a non-empty string., "
        "exclude_featured must be a boolean, limit/offset/stickers_per_set "
        "validation, Search sticker sets failed: <TYPE>, Searching sticker "
        "sets timed out.",
        properties={
            "query": {
                "type": "string",
                "description": "Search query (pack name/keywords).",
            },
            "exclude_featured": bool_schema(
                False,
                "Exclude featured sets (TL exclude_featured flag).",
            ),
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        required=["query"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_featured_stickers",
        "List featured sticker sets (messages.getFeaturedStickers, "
        "read-only). Optional limit (1-200, default 50), offset and "
        "stickers_per_set (0-200, default 0). Returns {sets: [...same set "
        "shape as search_sticker_sets...], count, total, count_total, hash, "
        "premium, unread: [set_id strings], offset, limit, stickers_per_set, "
        "not_modified?}. Errors: limit/offset/stickers_per_set validation, "
        "Get featured stickers failed: <TYPE>, Loading featured stickers "
        "timed out.",
        properties={
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "save_recent_sticker",
        "Add or remove a sticker from the recent stickers list "
        "(messages.saveRecentSticker). document_id must be a cached sticker "
        "document; unsave=true removes it; attached=true uses the attached "
        "recent list (TL attached flag). Returns {updated: true, "
        "document_id, recent, attached, toggled}. Errors: document_id "
        "validation, Document not found in local cache: ..., Document is not "
        "a sticker: ..., Save recent sticker failed: <TYPE>, Saving recent "
        "sticker timed out.",
        properties={
            "document_id": {
                "type": ["string", "integer"],
                "description": "Sticker document id.",
            },
            "unsave": bool_schema(False, "Remove from recent stickers instead of adding."),
            "attached": bool_schema(
                False,
                "Use the attached recent stickers list (TL attached flag).",
            ),
            "account_index": account_index_schema(),
        },
        required=["document_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_my_stickers",
        "List sticker sets created/owned by the current account "
        "(messages.getMyStickers, read-only). Optional offset_id, limit "
        "(1-100, default 30) and stickers_per_set (0-200, default 0). "
        "Returns {sets: [...set shape with covers/featured/unread...], count, "
        "total, offset_id, limit, stickers_per_set}. Errors: offset_id/"
        "limit/stickers_per_set validation, Get my stickers failed: <TYPE>, "
        "Loading my stickers timed out.",
        properties={
            "offset_id": {
                "type": ["string", "integer"],
                "description": "Optional pagination offset (set id, default 0).",
            },
            "limit": limit_schema(30, 1, 100),
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "read_featured_stickers",
        "Mark featured sticker sets as read (messages.readFeaturedStickers). "
        "ids: 1-200 set id strings/integers (from get_featured_stickers "
        "unread list). Returns {updated: true, count, toggled}. Errors: ids "
        "validation, Read featured stickers failed: <TYPE>, Reading featured "
        "stickers timed out.",
        properties={
            "ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 200,
                "items": {"type": ["string", "integer"]},
                "description": "Featured sticker set ids to mark as read.",
            },
            "account_index": account_index_schema(),
        },
        required=["ids"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_featured_emoji_stickers",
        "List featured emoji sticker sets (messages.getFeaturedEmojiStickers, "
        "read-only; refreshes the local emoji featured cache). Optional "
        "limit (1-200, default 50), offset and stickers_per_set (0-200). "
        "Returns {kind: 'emoji', sets: [...], count, total, count_total, "
        "hash, premium, unread, offset, limit, stickers_per_set, "
        "not_modified?}. Errors: paging validation, Get featured emoji "
        "stickers failed: <TYPE>, Loading featured emoji stickers timed out.",
        properties={
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "search_emoji_sticker_sets",
        "Search emoji sticker sets by name (messages.searchEmojiStickerSets, "
        "read-only). query required non-empty; optional exclude_featured, "
        "limit (1-200, default 50), offset, stickers_per_set (0-200). Returns "
        "{kind: 'emoji', query, exclude_featured, sets, count, total, hash, "
        "offset, limit, stickers_per_set, not_modified?}. Errors: query "
        "validation, Search emoji sticker sets failed: <TYPE>, Searching "
        "emoji sticker sets timed out.",
        properties={
            "query": {"type": "string", "description": "Search query."},
            "exclude_featured": bool_schema(False, "Exclude featured sets."),
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        required=["query"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_groups_for_discussion",
        "List groups that can be linked as a channel discussion group "
        "(channels.getGroupsForDiscussion, read-only). Returns {channels, "
        "count, total}. Errors: Get groups for discussion failed: <TYPE>, "
        "Loading discussion groups timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_pinned_stories",
        "List pinned stories of a peer (stories.getPinnedStories, read-only). "
        "chat required; optional offset_id, limit (1-100, default 20). "
        "Returns {chat_id, kind: 'pinned', stories, count, total, "
        "pinned_to_top?, offset_id, limit}. Errors: chat/offset validation, "
        "Chat not found in the loaded chat list: ..., Get pinned stories "
        "failed: <TYPE>, Loading pinned stories timed out.",
        properties={
            "chat": chat_schema(),
            "offset_id": limit_schema(0, 0, 0x7FFFFFFF),
            "limit": limit_schema(20, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_archived_stories",
        "List archived stories of a peer (stories.getStoriesArchive, "
        "read-only). chat required; optional offset_id, limit (1-100, default "
        "20). Returns {chat_id, kind: 'archived', stories, count, total, "
        "pinned_to_top?, offset_id, limit}. Errors: chat/offset validation, "
        "Chat not found in the loaded chat list: ..., Get archived stories "
        "failed: <TYPE>, Loading archived stories timed out.",
        properties={
            "chat": chat_schema(),
            "offset_id": limit_schema(0, 0, 0x7FFFFFFF),
            "limit": limit_schema(20, 1, 100),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_messages_reactions",
        "Refresh and return reactions for up to 100 messages in one call "
        "(messages.getMessagesReactions, read-only). Returns {chat_id, "
        "message_ids, results: [{message_id, reactions?, count?, missing?}], "
        "count}. Errors: chat/message_ids validation, Chat not found in the "
        "loaded chat list: ..., Get messages reactions failed: <TYPE>, "
        "Getting messages reactions timed out.",
        properties={
            "chat": chat_schema(),
            "message_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "1-100 message ids.",
            },
            "account_index": account_index_schema(),
        },
        required=["chat", "message_ids"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_available_reactions",
        "List globally available reactions (messages.getAvailableReactions, "
        "read-only). Optional hash (int, default 0). Returns {reactions: "
        "[{reaction, title, premium, inactive, static_icon_id, "
        "appear_animation_id, select_animation_id, activate_animation_id, "
        "effect_animation_id, around_animation_id?, center_icon_id?}], count, "
        "hash, not_modified?}. Errors: hash validation, Get available "
        "reactions failed: <TYPE>, Loading available reactions timed out.",
        properties={
            "hash": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_default_tag_reactions",
        "List default reactions for saved tags (messages.getDefaultTagReactions, "
        "read-only). Returns {reactions: [{type, emoji?, custom_emoji_id?}], "
        "count, hash, not_modified?}. Errors: Get default tag reactions "
        "failed: <TYPE>, Loading default tag reactions timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_authorization_ttl",
        "Get the account login session TTL in days (account.getAuthorizations, "
        "read-only). Returns {authorization_ttl_days, count}. Errors: Get "
        "authorization TTL failed: <TYPE>, Loading authorization TTL timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_authorization_ttl",
        "Set how many days a login session stays active before expiring "
        "(account.setAuthorizationTTL). days: 1-365 (client UI commonly uses "
        "7/30/90/180/365). Returns {updated: true, authorization_ttl_days, "
        "toggled}. Errors: days validation, Set authorization TTL failed: "
        "<TYPE>, Setting authorization TTL timed out.",
        properties={
            "days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 365,
                "description": "Session TTL in days.",
            },
            "account_index": account_index_schema(),
        },
        required=["days"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "change_authorization_settings",
        "Change per-session authorization settings "
        "(account.changeAuthorizationSettings). hash defaults to 0 (current "
        "session; use a hash from get_active_sessions for another session). "
        "Optional calls_disabled, encrypted_requests_disabled and confirmed "
        "(TL confirmed flag). Returns {updated: true, hash, calls_disabled?, "
        "encrypted_requests_disabled?, confirmed?, toggled}. Errors: hash/"
        "boolean validation, Change authorization settings failed: <TYPE>, "
        "Changing authorization settings timed out.",
        properties={
            "hash": {
                "type": ["string", "integer"],
                "description": "Session hash (0 = current session).",
            },
            "calls_disabled": {
                "type": "boolean",
                "description": "Disable calls for that session.",
            },
            "encrypted_requests_disabled": {
                "type": "boolean",
                "description": "Disable encrypted requests for that session.",
            },
            "confirmed": {
                "type": "boolean",
                "description": "Send the TL confirmed flag.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
    tool_schema(
        "update_personal_channel",
        "Set the personal channel shown on the profile "
        "(account.updatePersonalChannel). chat must be a channel/supergroup. "
        "Returns {updated: true, chat_id, title, toggled}. Errors: chat "
        "validation, chat must be a channel or supergroup., Update personal "
        "channel failed: <TYPE>, Updating personal channel timed out.",
        properties={
            "chat": chat_schema(),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_contact_sign_up_notification",
        "Get whether contact sign-up notifications are enabled "
        "(account.getContactSignUpNotification, read-only). Returns "
        "{enabled}. Errors: Get contact sign up notification failed: <TYPE>, "
        "Loading contact sign up notification timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "set_contact_sign_up_notification",
        "Set contact sign-up notifications (account.setContactSignUpNotification). "
        "silent required boolean. Returns {updated: true, silent, toggled}. "
        "Errors: silent is required and must be a boolean., Set contact sign "
        "up notification failed: <TYPE>, Setting contact sign up notification "
        "timed out.",
        properties={
            "silent": {
                "type": "boolean",
                "description": "Silent flag for contact sign-up notifications.",
            },
            "account_index": account_index_schema(),
        },
        required=["silent"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_saved_ringtones",
        "List saved ringtones (account.getSavedRingtones, read-only). Returns "
        "{ringtones: [{document_id, file_name, mime_type, size, "
        "duration_ms?}], count, hash, not_modified?}. Errors: Get saved "
        "ringtones failed: <TYPE>, Loading saved ringtones timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "save_ringtone",
        "Save or unsave a ringtone (account.saveRingtone). document_id must "
        "be a cached audio document; unsave=true removes it. Returns "
        "{updated: true, document_id, saved, converted, converted_document?}. "
        "Errors: document_id validation, Document not found in local cache: "
        "..., Save ringtone failed: <TYPE>, Saving ringtone timed out.",
        properties={
            "document_id": {
                "type": ["string", "integer"],
                "description": "Ringtone document id.",
            },
            "unsave": bool_schema(False, "Remove the saved ringtone."),
            "account_index": account_index_schema(),
        },
        required=["document_id"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_saved_dialogs",
        "List Saved Messages dialogs (messages.getSavedDialogs, read-only). "
        "Optional exclude_pinned, limit (1-100, default 50), offset_id, "
        "offset_date. Returns {dialogs: [{chat_id, type?, title?, username?, "
        "pinned, top_message}], count, total, pinned_only, exclude_pinned, "
        "offset_id, offset_date, limit, not_modified?}. Errors: paging "
        "validation, Get saved dialogs failed: <TYPE>, Loading saved dialogs "
        "timed out.",
        properties={
            "exclude_pinned": bool_schema(False, "Exclude pinned saved dialogs."),
            "limit": limit_schema(50, 1, 100),
            "offset_id": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_date": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_pinned_saved_dialogs",
        "List pinned Saved Messages dialogs (messages.getPinnedSavedDialogs, "
        "read-only). Returns {dialogs, count, total, pinned_only: true, "
        "not_modified?}. Errors: Get saved dialogs failed: <TYPE>, Loading "
        "saved dialogs timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_saved_history",
        "Read history of a Saved Messages dialog (messages.getSavedHistory, "
        "read-only). chat required; optional limit (1-100, default 50), "
        "offset_id, offset_date, add_offset, max_id, min_id. Returns "
        "{chat_id, messages, count, total, offset_id, offset_date, "
        "add_offset, limit, max_id, min_id}. Errors: chat/paging validation, "
        "Chat not found in the loaded chat list: ..., Get saved history "
        "failed: <TYPE>, Loading saved history timed out.",
        properties={
            "chat": chat_schema(),
            "limit": limit_schema(50, 1, 100),
            "offset_id": limit_schema(0, 0, 0x7FFFFFFF),
            "offset_date": limit_schema(0, 0, 0x7FFFFFFF),
            "add_offset": limit_schema(0, -1000, 1000),
            "max_id": limit_schema(0, 0, 0x7FFFFFFF),
            "min_id": limit_schema(0, 0, 0x7FFFFFFF),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "toggle_saved_dialog_pin",
        "Pin or unpin a Saved Messages dialog (messages.toggleSavedDialogPin). "
        "chat and pinned required. Returns {updated: true, chat_id, pinned, "
        "toggled}. Errors: chat/pinned validation, Chat not found in the "
        "loaded chat list: ..., Toggle saved dialog pin failed: <TYPE>, "
        "Toggling saved dialog pin timed out.",
        properties={
            "chat": chat_schema(),
            "pinned": {"type": "boolean", "description": "Pin (true) or unpin (false)."},
            "account_index": account_index_schema(),
        },
        required=["chat", "pinned"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_quick_replies",
        "List quick replies (messages.getQuickReplies, read-only). Returns "
        "{quick_replies: [{shortcut_id, shortcut, top_message, count}], "
        "count, messages, messages_count, not_modified?}. Errors: Get quick "
        "replies failed: <TYPE>, Loading quick replies timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_quick_reply_messages",
        "List messages of a quick reply shortcut (messages.getQuickReplyMessages, "
        "read-only). shortcut_id required; optional ids (1-100), limit "
        "(1-100, default 50), offset. Returns {shortcut_id, messages, count, "
        "total, offset, limit}. Errors: shortcut_id/ids/paging validation, "
        "Get quick reply messages failed: <TYPE>, Loading quick reply "
        "messages timed out.",
        properties={
            "shortcut_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Quick reply shortcut id.",
            },
            "ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Optional specific message ids.",
            },
            "limit": limit_schema(50, 1, 100),
            "offset": limit_schema(0, 0, 1000000),
            "account_index": account_index_schema(),
        },
        required=["shortcut_id"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_attach_menu_bots",
        "List bots in the attachment menu (messages.getAttachMenuBots, "
        "read-only). Returns {bots: [{bot_id, short_name, inactive, "
        "has_settings, request_write_access, show_in_attach_menu, "
        "show_in_side_menu, side_menu_disclaimer_needed, peer_types?, "
        "icons}], count, users, hash, not_modified?}. Errors: Get attach "
        "menu bots failed: <TYPE>, Loading attach menu bots timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_attach_menu_bot",
        "Get one attach-menu bot (messages.getAttachMenuBot, read-only). bot "
        "is a user id or @username (resolved by username if not cached). "
        "Returns {bot: {...}, users}. Errors: bot validation, Bot not found "
        "in the loaded chat list: ..., Chat is not a bot: ..., Failed to "
        "resolve username: <TYPE>, Get attach menu bot failed: <TYPE>, "
        "Loading attach menu bot timed out.",
        properties={
            "bot": {"type": "string", "description": "Bot user id or @username."},
            "account_index": account_index_schema(),
        },
        required=["bot"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "toggle_bot_in_attach_menu",
        "Enable or disable a bot in the attachment menu "
        "(messages.toggleBotInAttachMenu). bot, enabled required; optional "
        "write_allowed. Returns {updated: true, bot_id, enabled, "
        "write_allowed, toggled}. Errors: bot/enabled validation, Chat is "
        "not a bot: ..., Toggle bot in attach menu failed: <TYPE>, Toggling "
        "bot in attach menu timed out.",
        properties={
            "bot": {"type": "string", "description": "Bot user id or @username."},
            "enabled": {"type": "boolean", "description": "Enable (true) or disable (false)."},
            "write_allowed": bool_schema(False, "Send TL write_allowed flag."),
            "account_index": account_index_schema(),
        },
        required=["bot", "enabled"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_emoji_keywords",
        "Get emoji keyword list for a language (messages.getEmojiKeywords, "
        "read-only). Optional lang_code (default 'en'). Returns {lang_code, "
        "from_version, version, keywords: [{keyword, emoticons, deleted?}], "
        "count}. Errors: lang_code validation, Get emoji keywords failed: "
        "<TYPE>, Loading emoji keywords timed out.",
        properties={
            "lang_code": {
                "type": "string",
                "default": "en",
                "description": "Language code such as en or zh-hans.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_emoji_keywords_languages",
        "Get emoji keyword language list (messages.getEmojiKeywordsLanguages, "
        "read-only). Optional lang_codes array (default ['en']). Returns "
        "{languages: [{lang_code}], count}. Errors: lang_codes validation, "
        "Get emoji keyword languages failed: <TYPE>, Loading emoji keyword "
        "languages timed out.",
        properties={
            "lang_codes": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "string"},
                "description": "Optional language codes to query.",
            },
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_attached_stickers",
        "Get sticker sets attached to a photo or document "
        "(messages.getAttachedStickers, read-only). Provide photo_id or "
        "document_id (not both); optional stickers_per_set (0-200, default "
        "0). Returns {sets, count, stickers_per_set}. Errors: id validation, "
        "Photo/Document not found in local cache: ..., Get attached stickers "
        "failed: <TYPE>, Loading attached stickers timed out.",
        properties={
            "photo_id": {
                "type": ["string", "integer"],
                "description": "Cached photo id.",
            },
            "document_id": {
                "type": ["string", "integer"],
                "description": "Cached document id.",
            },
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_suggested_dialog_filters",
        "Get suggested folder filters (messages.getSuggestedDialogFilters, "
        "read-only). Returns {filters: [{description, type, id?, title?, "
        "emoticon?, color?, contacts?, non_contacts?, groups?, broadcasts?, "
        "bots?, exclude_muted?, exclude_read?, exclude_archived?, "
        "has_my_invites?, pinned_peers_count?, include_peers_count?, "
        "exclude_peers_count?}], count}. Errors: Get suggested dialog "
        "filters failed: <TYPE>, Loading suggested dialog filters timed out.",
        properties={"account_index": account_index_schema()},
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "download_sticker",
        "Export the original file of a cached sticker or custom emoji document "
        "(webp/tgs/webm, from get_sticker_set / get_featured_stickers / "
        "get_featured_emoji_stickers / get_faved_stickers / "
        "get_recent_stickers / search_stickers) to a local file path (maximum "
        "50 MB). Parent directories are created; existing files are kept "
        "unless overwrite=true. With thumb=true exports a static preview "
        "image decoded from the sticker thumbnail instead (PNG, or JPEG for "
        ".jpg/.jpeg output paths). Raw response: {document_id, path, size, "
        "media_type: \"document\", format: \"webp\"|\"tgs\"|\"webm\", mime, "
        "width?, height?, file_name, emoji?, thumb: false}. Thumb response: "
        "{document_id, path, size, thumb: true, format: \"png\"|\"jpg\", "
        "mime: \"image/png\"|\"image/jpeg\", width, height, source_format?, "
        "emoji?}. Errors: document_id validation, output_path validation, "
        "Sticker document not found in local cache: ..., Media is too large "
        "to download (...), Failed to download media., Media download timed "
        "out., Sticker has no thumbnail., Sticker thumbnail is not "
        "available., Failed to save sticker thumbnail., Sticker thumbnail "
        "download timed out.",
        properties={
            "document_id": {
                "type": ["string", "integer"],
                "description": (
                    "Cached sticker / custom emoji document id (from sticker "
                    "tools, search_stickers or message custom emoji)."
                ),
            },
            "output_path": {
                "type": "string",
                "description": (
                    "Destination file path (absolute, or relative to the "
                    "sidecar root)."
                ),
            },
            "overwrite": bool_schema(
                False,
                "Overwrite output_path if it already exists.",
            ),
            "thumb": bool_schema(
                False,
                "Export a static preview thumbnail (PNG/JPEG) instead of the "
                "original sticker file.",
            ),
            "account_index": account_index_schema(),
        },
        required=["document_id", "output_path"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_archived_stickers",
        "List archived sticker sets (messages.getArchivedStickers, "
        "read-only). Optional offset_id (set id, default 0), limit (1-100, "
        "default 30), masks (default false; list mask sets instead of "
        "regular sets) and stickers_per_set (0-200, default 0). Returns "
        "{sets: [...same set shape as search_sticker_sets...], count, total, "
        "offset_id, limit, masks, stickers_per_set}. Errors: offset_id/"
        "limit/masks/stickers_per_set validation, Get archived stickers "
        "failed: <TYPE>, Loading archived stickers timed out.",
        properties={
            "offset_id": {
                "type": ["string", "integer"],
                "description": "Optional pagination offset (set id, default 0).",
            },
            "limit": limit_schema(30, 1, 100),
            "masks": bool_schema(
                False,
                "List archived mask sets instead of regular sticker sets.",
            ),
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "get_old_featured_stickers",
        "List older official featured sticker sets "
        "(messages.getOldFeaturedStickers, read-only). Optional limit "
        "(1-200, default 50), offset (default 0) and stickers_per_set "
        "(0-200, default 0). Returns {sets, count, total, count_total, hash, "
        "premium, unread: [set_id strings], offset, limit, stickers_per_set, "
        "not_modified?} (same shape as get_featured_stickers). Errors: "
        "limit/offset/stickers_per_set validation, Get old featured stickers "
        "failed: <TYPE>, Loading old featured stickers timed out.",
        properties={
            "limit": limit_schema(50, 1, 200),
            "offset": limit_schema(0, 0, 1000000),
            "stickers_per_set": limit_schema(0, 0, 200),
            "account_index": account_index_schema(),
        },
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "toggle_story_pinned",
        "Pin or unpin one or more stories to the profile "
        "(stories.togglePinned). Provide story_id or story_ids (1-100) and "
        "pinned (true to pin, false to unpin); optional chat defaults to own "
        "account. Returns {updated: true, chat_id, pinned, story_ids: "
        "[changed ids], count}. Errors: story_id/story_ids/pinned/chat "
        "validation, Toggle story pinned failed: <TYPE>, Toggle story pinned "
        "timed out.",
        properties={
            "chat": {
                "type": "string",
                "description": "Optional channel id/@username; omit for own stories.",
            },
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Single story id to pin or unpin.",
            },
            "story_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Multiple story ids to pin or unpin.",
            },
            "pinned": bool_schema(True, "True to pin to the profile, false to unpin."),
            "account_index": account_index_schema(),
        },
        required=["pinned"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "toggle_story_pinned_to_top",
        "Pin or unpin one or more stories to the top of the profile "
        "(stories.togglePinnedToTop; the server expects the full ordered "
        "list, computed here from the locally known pinned-to-top list, "
        "maximum stories_pinned_to_top_count_max, default 3). Provide "
        "story_id or story_ids (1-100) and pinned (true to pin, false to "
        "unpin); optional chat defaults to own account. Returns {updated: "
        "true, chat_id, pinned, story_ids, pinned_to_top: [full ordered "
        "list], count}. Errors: story_id/story_ids/pinned/chat validation, "
        "Too many pinned-to-top stories (maximum is N)., Loading pinned "
        "stories timed out., Toggle story pinned to top failed: <TYPE>, "
        "Toggle story pinned to top timed out.",
        properties={
            "chat": {
                "type": "string",
                "description": "Optional channel id/@username; omit for own stories.",
            },
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Single story id to pin or unpin.",
            },
            "story_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Multiple story ids to pin or unpin.",
            },
            "pinned": bool_schema(True, "True to pin to the top, false to unpin."),
            "account_index": account_index_schema(),
        },
        required=["pinned"],
        annotations={"readOnlyHint": False, "destructiveHint": False},
    ),
    tool_schema(
        "get_stories_by_id",
        "Get stories by id for a chat (stories.getStoriesByID via local "
        "resolution). Provide chat and story_id or story_ids (1-100); "
        "fetch=true (default) resolves uncached stories from the server "
        "(up to 8 seconds). Returns {chat_id, title, stories: [...same story "
        "shape as get_story...], count, missing_ids, missing_count}. Errors: "
        "chat/story_id/story_ids/fetch validation, Chat not found in the "
        "loaded chat list: ..., Session was closed.",
        properties={
            "chat": {
                "type": "string",
                "description": "Chat id, @username or numeric peer id owning the stories.",
            },
            "story_id": {
                "type": "integer",
                "minimum": 1,
                "maximum": 0x7FFFFFFF,
                "description": "Single story id to fetch.",
            },
            "story_ids": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "items": {"type": "integer", "minimum": 1, "maximum": 0x7FFFFFFF},
                "description": "Multiple story ids to fetch.",
            },
            "fetch": bool_schema(
                True,
                "Resolve uncached stories from the server instead of only reading the local cache.",
            ),
            "account_index": account_index_schema(),
        },
        required=["chat"],
        annotations={"readOnlyHint": True},
    ),
    tool_schema(
        "edit_close_friends",
        "Replace the close friends list (contacts.editCloseFriends). users "
        "is an array of user ids, numeric strings or @usernames from the "
        "loaded chat list; an empty array clears the list. Returns "
        "{updated: true, users: [{user_id, name, username}], count}. Errors: "
        "users validation (users is required and must be an array., users[i] "
        "must be a user id, @username or numeric string., users must contain "
        "at most 1000 entries.), User not found in the loaded chat list: "
        "..., Not a user account: ..., Edit close friends failed: <TYPE>, "
        "Editing close friends timed out.",
        properties={
            "users": {
                "type": "array",
                "maxItems": 1000,
                "items": {"type": ["string", "integer"]},
                "description": (
                    "Complete new close friends list (user ids, numeric "
                    "strings or @usernames); empty array clears it."
                ),
            },
            "account_index": account_index_schema(),
        },
        required=["users"],
        annotations={"readOnlyHint": False, "destructiveHint": True},
    ),
]

COMMON_SEND_OPTION_TOOLS = {
    "send_message",
    "reply_to_message",
    "send_photo",
    "send_document",
    "send_voice",
    "send_video",
    "send_animation",
    "send_audio",
    "send_video_note",
    "send_album",
    "send_existing_media",
    "send_sticker",
    "send_contact",
    "send_location",
    "send_dice",
    "send_poll",
    "send_todo_list",
    "send_story_to_chat",
    "send_external_media",
    "send_live_location",
}

for _tool in TOOLS:
    if _tool["name"] not in COMMON_SEND_OPTION_TOOLS:
        continue
    _props = _tool["inputSchema"]["properties"]
    _props.setdefault(
        "noforwards",
        {
            "type": "boolean",
            "description": (
                "Disable forwarding/saving of the sent message (TL "
                "noforwards flag)."
            ),
        },
    )
    _props.setdefault(
        "invert_media",
        {
            "type": "boolean",
            "description": (
                "Move the media above the caption (TL invert_media flag)."
            ),
        },
    )
    _props.setdefault(
        "send_as",
        {
            "type": "string",
            "description": (
                "Chat id or @username of a user/channel to send as (TL "
                "send_as); must be in the loaded chat list."
            ),
        },
    )
    _props.setdefault(
        "effect",
        {
            "type": ["string", "integer"],
            "description": (
                "Message effect id from get_available_effects (TL effect)."
            ),
        },
    )

TOOL_NAMES = {tool["name"] for tool in TOOLS}
TOOL_BY_NAME = {tool["name"]: tool for tool in TOOLS}

# Audit/normalize MCP tool annotations: every tool gets all four hints.
LOCAL_ONLY_TOOLS = {"list_contact_aliases", "delete_contact_alias"}
for _tool in TOOLS:
    _ann = dict(_tool.get("annotations") or {})
    _readonly = bool(_ann.get("readOnlyHint", False))
    _ann.setdefault("readOnlyHint", _readonly)
    _ann.setdefault("destructiveHint", False if _readonly else True)
    _ann.setdefault("idempotentHint", True if _readonly else False)
    _ann.setdefault("openWorldHint", _tool["name"] not in LOCAL_ONLY_TOOLS)
    _tool["annotations"] = _ann


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _env_tool_list(name: str) -> list[str]:
    raw = os.environ.get(name, "")
    return [
        part.strip()
        for part in raw.replace(";", ",").split(",")
        if part.strip()
    ]


TOOL_PROFILES = ("full", "readonly", "chat", "admin")

# Write tools considered "chat" operations: sending, editing, reactions,
# stories, media and personal chat state. Admin tools are everything except
# account/security/login tools.
CHAT_WRITE_TOOLS = frozenset({
    "send_message", "reply_to_message", "send_contact", "send_location",
    "send_dice", "send_poll", "send_todo_list", "delete_scheduled_message",
    "send_sticker", "mark_chat_read", "mark_chats_read", "mute_chat",
    "unmute_chat", "edit_message", "delete_message", "delete_messages_bulk",
    "forward_message", "forward_messages_bulk", "set_contact_alias",
    "delete_contact_alias", "send_typing", "pin_message", "unpin_message",
    "unpin_all_messages", "send_reaction", "remove_reaction",
    "archive_chat", "unarchive_chat", "add_contact", "delete_contact",
    "import_contacts", "delete_contacts", "send_story", "edit_message_media",
    "delete_story", "edit_story", "create_story_album", "update_story_album",
    "delete_story_album", "reorder_story_albums", "pin_chat", "unpin_chat",
    "set_draft", "clear_draft", "send_scheduled_now",
    "edit_scheduled_message", "send_existing_media", "send_photo",
    "send_document", "send_voice", "send_video", "send_animation",
    "send_audio", "send_video_note", "sync_offline_events", "vote_poll",
    "close_poll", "download_media", "send_album", "edit_caption",
    "download_story_media", "get_peer_photo", "download_user_photo",
    "mark_chat_unread", "retract_vote", "toggle_todo_item",
    "click_bot_button", "send_story_reaction", "send_story_to_chat",
    "transcribe_voice", "send_external_media", "send_live_location",
    "stop_live_location", "set_chat_notify_settings", "fave_sticker",
    "toggle_sticker_set", "save_gif", "send_inline_bot_result",
    "set_default_reaction", "clear_recent_reactions",
    "set_reactions_notify_settings", "set_emoji_status",
    "save_recent_sticker", "read_featured_stickers",
    "toggle_saved_dialog_pin", "download_sticker", "toggle_story_pinned",
    "toggle_story_pinned_to_top", "edit_close_friends",
})

ACCOUNT_SECURITY_TOOLS = frozenset({
    "qr_login_start", "qr_login_poll", "qr_login_submit_password",
    "qr_login_cancel", "qr_login_accept", "phone_login_start",
    "phone_login_submit_code", "phone_login_resend_code",
    "phone_login_submit_password", "phone_login_cancel",
    "passkey_login_start", "passkey_login_poll",
    "passkey_login_submit_assertion", "passkey_login_submit_password",
    "passkey_login_cancel", "passkey_register_start",
    "passkey_register_submit", "passkey_delete", "import_tdata_account",
    "switch_account", "logout_account", "delete_account",
    "set_cloud_password", "remove_cloud_password",
    "set_cloud_password_email", "confirm_cloud_password_email",
    "send_login_email_code", "verify_login_email",
    "set_authorization_ttl", "change_authorization_settings",
    "terminate_session", "terminate_other_sessions", "set_privacy_setting",
    "update_profile", "update_username", "update_birthday",
    "set_profile_photo", "remove_profile_photo", "update_personal_channel",
    "set_contact_sign_up_notification",
})


def _env_tool_profile() -> str:
    raw = os.environ.get("TDESKTOP_MCP_PROFILE", "").strip().lower()
    if not raw:
        return "full"
    if raw not in TOOL_PROFILES:
        log(
            f"ignoring unknown TDESKTOP_MCP_PROFILE value: {raw} "
            f"(expected one of: {', '.join(TOOL_PROFILES)})"
        )
        return "full"
    return raw


def _profile_allows(tool: dict[str, Any], profile: str) -> bool:
    name = tool["name"]
    readonly = bool(tool["annotations"].get("readOnlyHint"))
    if profile == "full":
        return True
    if profile == "readonly":
        return readonly
    if profile == "chat":
        return readonly or name in CHAT_WRITE_TOOLS
    if profile == "admin":
        return name not in ACCOUNT_SECURITY_TOOLS
    return True


def _build_tool_access() -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Apply the optional TDESKTOP_MCP_PROFILE / READ_ONLY / ENABLE / DISABLE policy.

    Order: profile filter -> ENABLE_TOOLS allowlist -> READ_ONLY filter ->
    DISABLE_TOOLS denylist. Without any of these variables every tool is
    exposed (profile=full).
    """
    profile = _env_tool_profile()
    read_only = _env_flag("TDESKTOP_MCP_READ_ONLY")
    enabled_raw = _env_tool_list("TDESKTOP_MCP_ENABLE_TOOLS")
    disabled_raw = _env_tool_list("TDESKTOP_MCP_DISABLE_TOOLS")
    enabled = set(enabled_raw)
    disabled = set(disabled_raw)
    for unknown in sorted((enabled | disabled) - TOOL_NAMES):
        log(f"ignoring unknown tool name in access policy: {unknown}")
    exposed: list[dict[str, Any]] = []
    blocked: dict[str, str] = {}
    for tool in TOOLS:
        name = tool["name"]
        if not _profile_allows(tool, profile):
            blocked[name] = (
                f"Tool '{name}' is not available in profile '{profile}' "
                "(TDESKTOP_MCP_PROFILE)."
            )
            continue
        if enabled_raw and name not in enabled:
            blocked[name] = (
                f"Tool '{name}' is not enabled "
                "(not listed in TDESKTOP_MCP_ENABLE_TOOLS)."
            )
            continue
        if read_only and not tool["annotations"].get("readOnlyHint"):
            blocked[name] = (
                f"Tool '{name}' is disabled in read-only mode "
                "(TDESKTOP_MCP_READ_ONLY)."
            )
            continue
        if name in disabled:
            blocked[name] = (
                f"Tool '{name}' is disabled by TDESKTOP_MCP_DISABLE_TOOLS."
            )
            continue
        exposed.append(tool)
    return exposed, blocked


EXPOSED_TOOLS, TOOL_BLOCKED_REASONS = _build_tool_access()

CHAT_ARGUMENT_KEYS = ("chat", "from_chat", "to_chat", "user", "community")


# ---------------------------------------------------------------------------
# Output path handling
# ---------------------------------------------------------------------------


def resolve_output_path(raw_path: Any) -> tuple[str | None, str | None]:
    if not isinstance(raw_path, str) or not raw_path.strip():
        return None, "output_path is required and must be a non-empty string."
    expanded = os.path.expanduser(raw_path.strip())
    path = os.path.realpath(os.path.abspath(expanded))
    if os.path.isdir(path):
        return None, f"output_path is a directory, not a file: {path}"
    return path, None


# ---------------------------------------------------------------------------
# Contact aliases (local sidecar JSON file)
# ---------------------------------------------------------------------------


def alias_file_path() -> str:
    port_file = os.environ.get("TDESKTOP_CONTROL_PORT_FILE", "").strip()
    if port_file:
        directory = os.path.dirname(os.path.abspath(port_file))
        if directory:
            return os.path.join(directory, "contact_aliases.json")
    return DEFAULT_ALIAS_FILE


def normalize_alias(alias: str) -> str:
    return str(alias or "").strip().lower()


def load_aliases() -> dict[str, dict[str, Any]]:
    path = alias_file_path()
    try:
        with _ALIAS_LOCK:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
    except FileNotFoundError:
        return {}
    except Exception as error:  # noqa: BLE001
        log(f"failed to read alias file {path}: {error}")
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        normalize_alias(key): value
        for key, value in data.items()
        if normalize_alias(key) and isinstance(value, dict)
    }


def save_aliases(aliases: dict[str, dict[str, Any]]) -> str | None:
    path = alias_file_path()
    try:
        with _ALIAS_LOCK:
            directory = os.path.dirname(os.path.abspath(path)) or "."
            os.makedirs(directory, exist_ok=True)
            temporary = path + ".tmp"
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(aliases, file, ensure_ascii=False, indent=2, sort_keys=True)
                file.write("\n")
            os.replace(temporary, path)
    except Exception as error:  # noqa: BLE001
        return f"Failed to save aliases to {path}: {error}"
    return None


def resolve_chat_alias(value: str) -> str:
    normalized = normalize_alias(value)
    if not normalized:
        return value
    entry = load_aliases().get(normalized)
    if entry and entry.get("chat_id"):
        return str(entry["chat_id"])
    return value


# ---------------------------------------------------------------------------
# Control channel client
# ---------------------------------------------------------------------------


def read_control_port_file(path: str) -> int | None:
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
        port = int(data.get("port", 0))
        if 1 <= port <= 65535:
            return port
    except Exception as error:  # noqa: BLE001
        log(f"failed to read control port file {path}: {error}")
    return None


def control_url() -> str:
    explicit = os.environ.get("TDESKTOP_CONTROL_URL", "").strip()
    if explicit:
        return explicit
    port_file = os.environ.get("TDESKTOP_CONTROL_PORT_FILE", "").strip()
    if port_file:
        port = read_control_port_file(port_file)
        if port:
            return f"http://127.0.0.1:{port}/control"
    return DEFAULT_CONTROL_URL


def control_token() -> str:
    return os.environ.get("TDESKTOP_MCP_TOKEN", "").strip()


# The control channel is always loopback; never route it through system proxies.
_CONTROL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call_control(
    command: str,
    args: dict[str, Any],
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> tuple[dict[str, Any] | None, str | None]:
    payload = json.dumps(
        {"command": command, "args": args},
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    token = control_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    explicit_url = bool(os.environ.get("TDESKTOP_CONTROL_URL", "").strip())
    port_file = os.environ.get("TDESKTOP_CONTROL_PORT_FILE", "").strip()
    can_rediscover = (not explicit_url) and bool(port_file)
    body = b""
    last_url = control_url()
    for attempt in range(2):
        url = control_url()
        last_url = url
        request = urllib.request.Request(
            url,
            data=payload,
            headers=headers,
            method="POST",
        )
        try:
            with _CONTROL_OPENER.open(request, timeout=timeout) as response:
                body = response.read()
            break
        except urllib.error.HTTPError as error:
            detail = ""
            try:
                detail = error.read().decode("utf-8", errors="replace").strip()
            except Exception:
                detail = str(error)
            hint = ""
            if error.code == 401:
                hint = " (check TDESKTOP_MCP_TOKEN matches the value used to start Telegram Desktop)"
            elif error.code == 403:
                hint = " (Host header rejected by Telegram Desktop)"
            return None, f"Control channel HTTP {error.code}: {detail or error.reason}{hint}"
        except urllib.error.URLError as error:
            if attempt == 0 and can_rediscover:
                time.sleep(0.2)
                continue
            return None, (
                f"Cannot reach Telegram Desktop control channel at {last_url}: "
                f"{error.reason}. Make sure Telegram Desktop is running with "
                "TDESKTOP_MCP_PORT set, or set TDESKTOP_CONTROL_URL."
            )
        except Exception as error:  # noqa: BLE001
            return None, f"Control channel request failed: {error}"
    else:
        return None, (
            f"Cannot reach Telegram Desktop control channel at {last_url}."
        )

    try:
        decoded = json.loads(body.decode("utf-8"))
    except Exception as error:  # noqa: BLE001
        return None, f"Control channel returned invalid JSON: {error}"

    if not isinstance(decoded, dict):
        return None, "Control channel returned a non-object JSON response."
    if decoded.get("ok") is not True:
        return None, str(decoded.get("error") or "Telegram Desktop returned an error.")
    result = decoded.get("result")
    if not isinstance(result, dict):
        result = {}
    return result, None


def tool_result_from_error(message: str) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": message}],
        "structuredContent": {"error": message},
        "isError": True,
    }


def tool_result_from_result(result: dict[str, Any]) -> dict[str, Any]:
    text = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
    return {
        "content": [{"type": "text", "text": text}],
        "structuredContent": result,
        "isError": False,
    }


def control_tool_result(
    command: str,
    args: dict[str, Any],
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    result, error = call_control(command, args, timeout=timeout)
    if error is not None:
        log(f"tool {command} failed: {error}")
        return tool_result_from_error(error)
    return tool_result_from_result(result)


# ---------------------------------------------------------------------------
# Rich text parsing (Markdown / HTML -> plain text + Telegram entities)
# ---------------------------------------------------------------------------


def utf16_length(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


_LANGUAGE_RE = re.compile(r"^[A-Za-z0-9_+\-]+$")
MAX_MESSAGE_TEXT = 4096
_MARKDOWN_MARKERS = (
    ("**", "bold"),
    ("__", "underline"),
    ("~~", "strike"),
    ("||", "spoiler"),
    ("^^", "underline"),
    ("*", "bold"),
    ("_", "italic"),
    ("~", "strike"),
)


def _find_closing_paren(text: str, start: int) -> int:
    depth = 1
    index = start
    while index < len(text):
        ch = text[index]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return -1


def _parse_markdown_inline(text: str) -> tuple[str, list[dict[str, Any]]]:
    out: list[str] = []
    entities: list[dict[str, Any]] = []
    offset = 0
    stack: list[dict[str, Any]] = []
    i = 0
    n = len(text)

    def append(value: str) -> None:
        nonlocal offset
        if not value:
            return
        out.append(value)
        offset += utf16_length(value)

    def close_entry(entry: dict[str, Any]) -> None:
        length = offset - entry["start"]
        if length <= 0:
            return
        entity: dict[str, Any] = {
            "type": entry["type"],
            "offset": entry["start"],
            "length": length,
        }
        if entry.get("language"):
            entity["language"] = entry["language"]
        entities.append(entity)

    while i < n:
        ch = text[i]

        if ch == "\\" and i + 1 < n and text[i + 1] in "\\*_~|`^[]()>":
            append(text[i + 1])
            i += 2
            continue

        if text.startswith("```", i):
            close = text.find("```", i + 3)
            if close != -1:
                inner = text[i + 3:close]
                language = ""
                if "\n" in inner:
                    first, rest = inner.split("\n", 1)
                    if first and _LANGUAGE_RE.fullmatch(first):
                        language = first
                        inner = rest
                    elif not first:
                        inner = rest
                if inner.endswith("\n"):
                    inner = inner[:-1]
                start = offset
                append(inner)
                length = offset - start
                if length > 0:
                    entity: dict[str, Any] = {
                        "type": "pre",
                        "offset": start,
                        "length": length,
                    }
                    if language:
                        entity["language"] = language
                    entities.append(entity)
                i = close + 3
                continue

        if ch == "`":
            close = text.find("`", i + 1)
            if close != -1:
                inner = text[i + 1:close]
                if inner and "\n" not in inner:
                    start = offset
                    append(inner)
                    entities.append(
                        {
                            "type": "code",
                            "offset": start,
                            "length": offset - start,
                        }
                    )
                    i = close + 1
                    continue

        if ch == "[":
            close_bracket = text.find("]", i + 1)
            if (
                close_bracket != -1
                and close_bracket + 1 < n
                and text[close_bracket + 1] == "("
            ):
                close_paren = _find_closing_paren(text, close_bracket + 2)
                if close_paren != -1:
                    label = text[i + 1:close_bracket]
                    url = text[close_bracket + 2:close_paren].strip()
                    if label and url:
                        start = offset
                        inner_plain, inner_entities = _parse_markdown_inline(label)
                        append(inner_plain)
                        for entity in inner_entities:
                            entity["offset"] += start
                            entities.append(entity)
                        entities.append(
                            {
                                "type": "text_link",
                                "offset": start,
                                "length": offset - start,
                                "url": url,
                            }
                        )
                        i = close_paren + 1
                        continue

        if ch == ">" and (i == 0 or text[i - 1] == "\n"):
            content_start = i + 1
            if content_start < n and text[content_start] == " ":
                content_start += 1
            line_end = text.find("\n", content_start)
            if line_end == -1:
                line_end = n
            content = text[content_start:line_end]
            start = offset
            inner_plain, inner_entities = _parse_markdown_inline(content)
            append(inner_plain)
            for entity in inner_entities:
                entity["offset"] += start
                entities.append(entity)
            if offset > start:
                entities.append(
                    {
                        "type": "blockquote",
                        "offset": start,
                        "length": offset - start,
                    }
                )
            i = line_end
            continue

        matched = None
        for marker, kind in _MARKDOWN_MARKERS:
            if text.startswith(marker, i):
                matched = (marker, kind)
                break
        if matched is not None:
            marker, kind = matched
            stack_index = None
            for index in range(len(stack) - 1, -1, -1):
                if stack[index]["marker"] == marker:
                    stack_index = index
                    break
            if stack_index is not None:
                while len(stack) - 1 >= stack_index:
                    close_entry(stack.pop())
                i += len(marker)
                continue
            if i + len(marker) < n and not text[i + len(marker)].isspace():
                stack.append({"marker": marker, "type": kind, "start": offset})
                i += len(marker)
                continue
            append(marker)
            i += len(marker)
            continue

        append(ch)
        i += 1

    while stack:
        close_entry(stack.pop())

    return "".join(out), entities


class _TelegramHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.utf16_offset = 0
        self.entities: list[dict[str, Any]] = []
        self.open_entries: list[dict[str, Any]] = []

    def _append(self, value: str) -> None:
        if not value:
            return
        self.parts.append(value)
        self.utf16_offset += utf16_length(value)

    def _close_entry(self, entry: dict[str, Any]) -> None:
        length = self.utf16_offset - entry["start"]
        if length <= 0:
            return
        entity: dict[str, Any] = {
            "type": entry["type"],
            "offset": entry["start"],
            "length": length,
        }
        if entry.get("url"):
            entity["url"] = entry["url"]
        if entry.get("language"):
            entity["language"] = entry["language"]
        self.entities.append(entity)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attributes = {key.lower(): (value or "") for key, value in attrs}
        if tag == "br":
            self._append("\n")
            return
        if tag == "tg-emoji":
            return
        kind = None
        close_tags = (tag,)
        extra: dict[str, Any] = {}
        if tag in ("b", "strong"):
            kind = "bold"
            close_tags = ("b", "strong")
        elif tag in ("i", "em"):
            kind = "italic"
            close_tags = ("i", "em")
        elif tag in ("u", "ins"):
            kind = "underline"
            close_tags = ("u", "ins")
        elif tag in ("s", "strike", "del"):
            kind = "strike"
            close_tags = ("s", "strike", "del")
        elif tag == "code":
            if self.open_entries and self.open_entries[-1]["tag"] == "pre":
                classes = attributes.get("class", "").split()
                for item in classes:
                    if item.startswith("language-"):
                        self.open_entries[-1]["language"] = item[len("language-"):]
                        break
                return
            kind = "code"
        elif tag == "pre":
            kind = "pre"
        elif tag == "blockquote":
            kind = "blockquote"
        elif tag == "a":
            href = attributes.get("href", "").strip()
            if not href:
                return
            kind = "text_link"
            extra["url"] = href
        elif tag == "span":
            classes = attributes.get("class", "").split()
            if "tg-spoiler" not in classes:
                return
            kind = "spoiler"
        elif tag == "tg-spoiler":
            kind = "spoiler"
        if kind is None:
            return
        entry: dict[str, Any] = {
            "tag": tag,
            "close_tags": close_tags,
            "type": kind,
            "start": self.utf16_offset,
        }
        entry.update(extra)
        self.open_entries.append(entry)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "br":
            self._append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        stack_index = None
        for index in range(len(self.open_entries) - 1, -1, -1):
            if tag in self.open_entries[index]["close_tags"]:
                stack_index = index
                break
        if stack_index is None:
            return
        while len(self.open_entries) - 1 >= stack_index:
            self._close_entry(self.open_entries.pop())

    def handle_data(self, data: str) -> None:
        self._append(data)


def parse_markdown_text(text: str) -> tuple[str, list[dict[str, Any]]]:
    plain, entities = _parse_markdown_inline(text)
    entities.sort(key=lambda item: (item["offset"], -item["length"]))
    return plain, entities


def parse_html_text(text: str) -> tuple[str, list[dict[str, Any]]]:
    parser = _TelegramHTMLParser()
    parser.feed(text)
    parser.close()
    while parser.open_entries:
        parser._close_entry(parser.open_entries.pop())
    parser.entities.sort(key=lambda item: (item["offset"], -item["length"]))
    return "".join(parser.parts), parser.entities


def prepare_rich_text(
    arguments: dict[str, Any],
    text: str,
) -> tuple[str | None, list[dict[str, Any]] | None, str | None]:
    parse_mode = arguments.get("parse_mode")
    entities = arguments.get("entities")
    if parse_mode is not None and entities is not None:
        return None, None, "parse_mode and entities cannot be used together."
    if parse_mode is not None:
        if not isinstance(parse_mode, str) or not parse_mode.strip():
            return None, None, "parse_mode must be a non-empty string."
        mode = parse_mode.strip().lower()
        if mode in ("markdown", "markdownv2", "md"):
            plain, parsed = parse_markdown_text(text)
        elif mode == "html":
            plain, parsed = parse_html_text(text)
        else:
            return None, None, "parse_mode must be one of: Markdown, MarkdownV2, HTML."
        if not plain:
            return None, None, "text is empty after parsing parse_mode markup."
        if utf16_length(plain) > MAX_MESSAGE_TEXT:
            return None, None, (
                f"text is too long (maximum is {MAX_MESSAGE_TEXT} characters)."
            )
        return plain, parsed, None
    if entities is not None:
        if not isinstance(entities, list):
            return None, None, "entities must be an array of entity objects."
        if utf16_length(text) > MAX_MESSAGE_TEXT:
            return None, None, (
                f"text is too long (maximum is {MAX_MESSAGE_TEXT} characters)."
            )
        return text, entities, None
    if utf16_length(text) > MAX_MESSAGE_TEXT:
        return None, None, (
            f"text is too long (maximum is {MAX_MESSAGE_TEXT} characters)."
        )
    return text, None, None


# ---------------------------------------------------------------------------
# Tool call handling and composite tools
# ---------------------------------------------------------------------------


def _env_positive_int(name: str) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return 0
    try:
        value = int(raw)
    except ValueError:
        return 0
    return max(0, value)


def check_rate_limit(tool_name: str) -> str | None:
    """Optional sliding-window rate limit for tools/call (60s window)."""
    all_limit = _env_positive_int("TDESKTOP_MCP_RATE_LIMIT")
    write_limit = _env_positive_int("TDESKTOP_MCP_WRITE_RATE_LIMIT")
    if all_limit <= 0 and write_limit <= 0:
        return None
    tool = TOOL_BY_NAME.get(tool_name)
    is_write = not bool(
        tool and tool.get("annotations", {}).get("readOnlyHint")
    )
    now = time.monotonic()
    with _RATE_LOCK:
        def prepare(bucket: str, limit: int) -> str | None:
            if limit <= 0:
                return None
            stamps = _RATE_CALLS[bucket]
            cutoff = now - 60.0
            while stamps and stamps[0] <= cutoff:
                stamps.pop(0)
            if len(stamps) >= limit:
                retry = max(0.1, 60.0 - (now - stamps[0]))
                label = "all tools" if bucket == "all" else "write tools"
                return (
                    f"Rate limit exceeded ({label}: {limit} calls per 60s); "
                    f"retry in {retry:.1f}s."
                )
            return None

        error = prepare("all", all_limit)
        if error is None and is_write:
            error = prepare("write", write_limit)
        if error is not None:
            return error
        if all_limit > 0:
            _RATE_CALLS["all"].append(now)
        if is_write and write_limit > 0:
            _RATE_CALLS["write"].append(now)
    return None


def handle_tools_call(params: Any) -> dict[str, Any]:
    if not isinstance(params, dict):
        return tool_result_from_error("Invalid params: expected an object.")
    name = params.get("name")
    if not isinstance(name, str) or not name:
        return tool_result_from_error("Invalid params: missing tool name.")
    if name not in TOOL_NAMES:
        return tool_result_from_error(f"Unknown tool: {name}")
    blocked_reason = TOOL_BLOCKED_REASONS.get(name)
    if blocked_reason is not None:
        return tool_result_from_error(blocked_reason)
    arguments = params.get("arguments")
    if arguments is None:
        arguments = {}
    if not isinstance(arguments, dict):
        return tool_result_from_error("Invalid params: arguments must be an object.")
    arguments = dict(arguments)

    for key in CHAT_ARGUMENT_KEYS:
        value = arguments.get(key)
        if isinstance(value, str):
            arguments[key] = resolve_chat_alias(value)

    meta = params.get("_meta")
    token = meta.get("progressToken") if isinstance(meta, dict) else None
    if isinstance(token, bool) or not isinstance(token, (str, int)):
        token = None
    rate_error = check_rate_limit(name)
    if rate_error is not None:
        return tool_result_from_error(rate_error)
    _PROGRESS_LOCAL.token = token
    try:
        return _dispatch_tools_call(name, arguments)
    finally:
        _PROGRESS_LOCAL.token = None


def _dispatch_tools_call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "list_unread_chats":
        return handle_list_unread_chats(arguments)
    if name == "get_chat_summary":
        return handle_get_chat_summary(arguments)
    if name == "mark_chats_read":
        return handle_mark_chats_read(arguments)
    if name == "get_history":
        return handle_get_history(arguments)
    if name == "unmute_chat":
        return handle_unmute_chat(arguments)
    if name == "send_message":
        return handle_send_message(arguments)
    if name == "reply_to_message":
        return handle_reply_to_message(arguments)
    if name == "edit_message":
        return handle_edit_message(arguments)
    if name == "edit_scheduled_message":
        return handle_edit_message(arguments, "edit_scheduled_message")
    if name == "edit_caption":
        return handle_edit_caption(arguments)
    if name == "wait_for_events":
        return handle_wait_for_events(arguments)
    if name in (
        "send_existing_media",
        "send_photo",
        "send_document",
        "send_album",
        "send_voice",
        "send_video",
        "send_animation",
        "send_audio",
        "send_story",
        "send_story_to_chat",
        "send_external_media",
    ):
        return handle_send_media_with_caption(arguments, name)
    if name == "edit_message_media":
        return handle_edit_message_media(arguments)
    if name == "edit_story":
        return handle_edit_story(arguments)
    if name in ("delete_story",):
        return control_tool_result(name, arguments, timeout=35.0)
    if name == "send_video_note":
        return control_tool_result(name, arguments, timeout=60.0)
    if name == "send_poll":
        return control_tool_result(name, arguments, timeout=60.0)
    if name in ("add_contact", "delete_contact", "import_contacts", "delete_contacts"):
        return control_tool_result(name, arguments, timeout=35.0)
    if name == "download_media":
        return handle_download_media(arguments)
    if name == "download_sticker":
        return handle_download_sticker(arguments)
    if name == "edit_close_friends":
        return handle_edit_close_friends(arguments)
    if name == "download_story_media":
        return handle_download_story_media(arguments)
    if name == "get_peer_photo":
        return handle_get_peer_photo(arguments)
    if name == "download_user_photo":
        return handle_download_user_photo(arguments)
    if name in (
        "join_chat",
        "leave_chat",
        "create_channel",
        "create_group",
        "add_chat_members",
        "remove_chat_member",
        "edit_chat_info",
        "export_invite_link",
        "edit_invite_link",
        "revoke_invite_link",
        "delete_invite_link",
        "delete_revoked_invite_links",
        "update_chat_settings",
        "approve_join_request",
        "decline_join_request",
        "set_chat_available_reactions",
        "delete_forum_topic",
        "reorder_pinned_forum_topics",
        "qr_login_start",
        "qr_login_poll",
        "qr_login_submit_password",
        "qr_login_cancel",
        "qr_login_accept",
    ):
        return control_tool_result(name, arguments, timeout=35.0)
    if name in ("set_profile_photo", "set_chat_photo"):
        return control_tool_result(name, arguments, timeout=60.0)
    if name == "import_tdata_account":
        return control_tool_result(name, arguments, timeout=60.0)
    if name == "passkey_login_start":
        return control_tool_result(name, arguments, timeout=120.0)
    if name in (
        "phone_login_start",
        "phone_login_submit_code",
        "phone_login_resend_code",
        "phone_login_submit_password",
        "phone_login_cancel",
        "passkey_login_poll",
        "passkey_login_submit_assertion",
        "passkey_login_submit_password",
        "passkey_login_cancel",
        "passkey_register_start",
        "passkey_register_submit",
        "passkey_list",
        "passkey_delete",
    ):
        return control_tool_result(name, arguments, timeout=35.0)
    if name == "set_draft":
        return handle_set_draft(arguments)
    if name == "send_contact":
        return handle_send_contact(arguments)
    if name == "delete_messages_bulk":
        return handle_delete_messages_bulk(arguments)
    if name == "export_chat_history":
        return handle_export_chat_history(arguments)
    if name == "export_unread_messages":
        return handle_export_unread_messages(arguments)
    if name == "wait_for_new_message":
        return handle_wait_for_new_message(arguments)
    if name == "set_contact_alias":
        return handle_set_contact_alias(arguments)
    if name == "list_contact_aliases":
        return handle_list_contact_aliases(arguments)
    if name == "delete_contact_alias":
        return handle_delete_contact_alias(arguments)
    if name in (
        "promote_chat_member",
        "demote_chat_member",
        "set_chat_member_rank",
        "restrict_chat_member",
        "unban_chat_member",
        "get_chat_member",
        "set_chat_username",
        "delete_chat",
    ):
        return control_tool_result(name, arguments, timeout=35.0)
    if name == "clear_chat_history":
        return control_tool_result(name, arguments, timeout=60.0)
    if name == "migrate_chat_to_supergroup":
        return control_tool_result(name, arguments, timeout=40.0)
    if name == "bulk_remove_members":
        return handle_bulk_remove_members(arguments)
    if name == "bulk_add_members":
        return handle_bulk_add_members(arguments)
    if name == "bulk_restrict_members":
        return handle_bulk_restrict_members(arguments)
    if name == "bulk_approve_join_requests":
        return handle_bulk_approve_join_requests(arguments)
    if name == "export_channel_admin_log":
        return handle_export_channel_admin_log(arguments)
    if name in ("get_privacy_settings", "set_privacy_setting"):
        return control_tool_result(name, arguments, timeout=35.0)
    if name == "delete_dialog":
        return control_tool_result(name, arguments, timeout=35.0)
    if name in (
        "get_password_state",
        "set_cloud_password",
        "remove_cloud_password",
        "set_cloud_password_email",
        "confirm_cloud_password_email",
        "send_login_email_code",
        "verify_login_email",
        "get_message_replies",
        "resolve_username",
        "resolve_phone",
        "get_peer_settings",
        "check_username",
        "get_chat_invite_info",
        "send_story_reaction",
        "get_chat_notify_settings",
        "get_web_page_preview",
        "get_bot_info",
        "get_channel_recommendations",
        "get_available_effects",
        "send_story_to_chat",
        "transcribe_voice",
        "get_admined_public_channels",
        "report_messages",
        "report_spam",
        "send_live_location",
        "stop_live_location",
        "set_chat_notify_settings",
        "get_faved_stickers",
        "get_recent_stickers",
        "fave_sticker",
        "toggle_sticker_set",
        "save_gif",
        "search_sticker_sets",
        "get_featured_stickers",
        "save_recent_sticker",
        "get_inline_bot_results",
        "send_inline_bot_result",
        "get_left_channels",
        "get_contact_statuses",
        "get_top_reactions",
        "get_recent_reactions",
        "set_default_reaction",
        "clear_recent_reactions",
        "get_reactions_notify_settings",
        "set_reactions_notify_settings",
        "get_emoji_status",
        "set_emoji_status",
        "get_search_results_calendar",
        "get_search_results_positions",
        "get_message_edit_data",
        "get_outbox_read_date",
        "get_admined_bots",
        "get_chats_to_send_story",
        "report_reaction",
        "get_my_stickers",
        "read_featured_stickers",
        "get_featured_emoji_stickers",
        "search_emoji_sticker_sets",
        "get_groups_for_discussion",
        "get_pinned_stories",
        "get_archived_stories",
        "get_messages_reactions",
        "get_available_reactions",
        "get_default_tag_reactions",
        "get_authorization_ttl",
        "set_authorization_ttl",
        "change_authorization_settings",
        "update_personal_channel",
        "get_contact_sign_up_notification",
        "set_contact_sign_up_notification",
        "get_saved_ringtones",
        "save_ringtone",
        "get_saved_dialogs",
        "get_pinned_saved_dialogs",
        "get_saved_history",
        "toggle_saved_dialog_pin",
        "get_quick_replies",
        "get_quick_reply_messages",
        "get_attach_menu_bots",
        "get_attach_menu_bot",
        "toggle_bot_in_attach_menu",
        "get_emoji_keywords",
        "get_emoji_keywords_languages",
        "get_attached_stickers",
        "get_suggested_dialog_filters",
        "get_archived_stickers",
        "get_old_featured_stickers",
        "toggle_story_pinned",
        "toggle_story_pinned_to_top",
        "get_stories_by_id",
    ):
        return control_tool_result(name, arguments, timeout=35.0)
    if name in (
        "create_folder",
        "update_folder",
        "delete_folder",
        "reorder_folders",
        "add_chat_to_folder",
        "remove_chat_from_folder",
        "block_user",
        "unblock_user",
        "list_blocked",
        "create_community",
        "edit_community",
        "delete_community",
        "add_community_chat",
        "remove_community_chat",
        "set_community_collapsed",
        "get_community_peer_link_requests",
        "approve_community_request",
        "decline_community_request",
        "approve_all_community_requests",
        "decline_all_community_requests",
        "ban_community_participant",
        "unban_community_participant",
        "get_community_participant_chats",
        "get_bot_commands",
        "set_bot_commands",
        "reset_bot_commands",
    ):
        return control_tool_result(name, arguments, timeout=35.0)

    return control_tool_result(name, arguments)


_FLOOD_WAIT_RE = re.compile(r"FLOOD_WAIT_(\d+)", re.IGNORECASE)


def _parse_flood_wait_seconds(text: str | None) -> int | None:
    if not text:
        return None
    match = _FLOOD_WAIT_RE.search(text)
    return int(match.group(1)) if match else None


def _bulk_delay_seconds(arguments: dict[str, Any], default_ms: int = 1000) -> tuple[float | None, str | None]:
    delay_ms = arguments.get("delay_ms", default_ms)
    if isinstance(delay_ms, bool) or not isinstance(delay_ms, int) or delay_ms < 0 or delay_ms > 60000:
        return None, "delay_ms must be an integer in range 0..60000."
    return delay_ms / 1000.0, None


def _bulk_limit_value(arguments: dict[str, Any], default: int = 100, maximum: int = 1000) -> tuple[int | None, str | None]:
    limit = arguments.get("limit", default)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > maximum:
        return None, f"limit must be an integer in range 1..{maximum}."
    return limit, None


def _account_args(arguments: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    if "account_index" in arguments and arguments["account_index"] is not None:
        extra["account_index"] = arguments["account_index"]
    return extra


def _normalize_user_token(value: Any) -> str | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return str(value) if value > 0 else None
    if isinstance(value, str):
        text = value.strip()
        return text if text else None
    return None


def _user_key(value: str) -> str:
    return value.lstrip("@").lower()


def _parse_user_token_list(value: Any, name: str, required: bool = False) -> tuple[list[str] | None, str | None]:
    if value is None:
        if required:
            return None, f"{name} is required and must be a non-empty array."
        return [], None
    if not isinstance(value, list) or (required and not value):
        return None, f"{name} must be a non-empty array of user ids or @usernames."
    out: list[str] = []
    for item in value:
        token = _normalize_user_token(item)
        if token is None:
            return None, f"{name} must contain user ids or @usernames."
        if token not in out:
            out.append(token)
    return out, None


def _fetch_admin_ids(chat: str, account_index: Any) -> tuple[set[str] | None, str | None]:
    admin_ids: set[str] = set()
    offset = 0
    for _ in range(50):
        args: dict[str, Any] = {"chat": chat, "filter": "admins", "limit": 200, "offset": offset}
        if account_index is not None:
            args["account_index"] = account_index
        result, error = call_control("get_chat_members", args, timeout=25.0)
        if error is not None:
            return None, error
        members = result.get("members", [])
        for member in members:
            if isinstance(member, dict):
                uid = member.get("user_id")
                if uid is not None:
                    admin_ids.add(str(uid))
                username = member.get("username")
                if isinstance(username, str) and username:
                    admin_ids.add("@" + username.lower())
                if member.get("type") in ("creator", "admin"):
                    if uid is not None:
                        admin_ids.add(str(uid))
        if not result.get("has_more") or not members:
            break
        offset += len(members)
    return admin_ids, None


def _collect_member_targets(arguments: dict[str, Any]) -> tuple[list[dict[str, Any]] | None, dict[str, Any], str | None]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return None, {}, "chat is required and must be a non-empty string."
    users, error = _parse_user_token_list(arguments.get("users"), "users")
    if error is not None:
        return None, {}, error
    invite_link = arguments.get("invite_link")
    if invite_link is not None and (not isinstance(invite_link, str) or not invite_link.strip()):
        return None, {}, "invite_link must be a non-empty string."
    filter_name = arguments.get("filter")
    if filter_name is not None and filter_name not in ("recent", "admins", "banned", "kicked", "bots", "search"):
        return None, {}, "filter must be one of: recent, admins, banned, kicked, bots, search."
    sources = int(bool(users)) + int(bool(invite_link)) + int(bool(filter_name))
    if sources == 0:
        return None, {}, "Provide users, filter or invite_link."
    if sources > 1:
        return None, {}, "Provide only one of users, filter or invite_link."
    limit, error = _bulk_limit_value(arguments)
    if error is not None:
        return None, {}, error
    exclude_users, error = _parse_user_token_list(arguments.get("exclude_users"), "exclude_users")
    if error is not None:
        return None, {}, error
    exclude_admins = arguments.get("exclude_admins")
    if exclude_admins is None:
        exclude_admins = not bool(users)
    if not isinstance(exclude_admins, bool):
        return None, {}, "exclude_admins must be a boolean."
    account_index = arguments.get("account_index")
    excluded = {_user_key(item) for item in exclude_users}
    excluded_ids = {item for item in exclude_users if item.isdigit()}
    self_id: str | None = None
    me_args = _account_args(arguments, {})
    me, me_error = call_control("get_me", me_args, timeout=25.0)
    if me_error is None and isinstance(me, dict):
        uid = me.get("user_id")
        if uid is not None:
            self_id = str(uid)
    admin_keys: set[str] = set()
    if exclude_admins:
        admins, admin_error = _fetch_admin_ids(chat, account_index)
        if admin_error is not None:
            return None, {}, admin_error
        admin_keys = admins or set()

    candidates: list[dict[str, Any]] = []
    if users:
        for token in users:
            candidates.append({"user": token, "user_id": token if token.isdigit() else None, "username": token if token.startswith("@") else None, "type": None})
    elif invite_link:
        link = invite_link.strip()
        offset_date = 0
        offset_user = ""
        for _ in range(50):
            args: dict[str, Any] = {"chat": chat, "link": link, "limit": 100, "offset_date": offset_date}
            if offset_user:
                args["offset_user"] = offset_user
            args = _account_args(arguments, args)
            result, error = call_control("get_invite_importers", args, timeout=25.0)
            if error is not None:
                return None, {}, error
            importers = result.get("importers", [])
            for item in importers:
                if not isinstance(item, dict) or item.get("user_id") is None:
                    continue
                uid = str(item["user_id"])
                username = item.get("username")
                candidates.append({
                    "user": uid,
                    "user_id": uid,
                    "username": ("@" + username) if isinstance(username, str) and username else None,
                    "name": item.get("name"),
                    "type": None,
                })
            if not result.get("has_more") or not importers:
                break
            offset_date = int(result.get("next_offset_date") or 0)
            offset_user = str(result.get("next_offset_user") or "")
            if offset_date <= 0 or not offset_user:
                break
    else:
        query = arguments.get("query")
        if query is not None and not isinstance(query, str):
            return None, {}, "query must be a string."
        if filter_name == "search" and not (isinstance(query, str) and query.strip()):
            return None, {}, "query is required when filter is search."
        offset = 0
        for _ in range(50):
            args: dict[str, Any] = {"chat": chat, "filter": filter_name, "limit": 100, "offset": offset}
            if isinstance(query, str) and query.strip():
                args["query"] = query.strip()
            args = _account_args(arguments, args)
            result, error = call_control("get_chat_members", args, timeout=25.0)
            if error is not None:
                return None, {}, error
            members = result.get("members", [])
            for item in members:
                if not isinstance(item, dict) or item.get("user_id") is None:
                    continue
                uid = str(item["user_id"])
                username = item.get("username")
                candidates.append({
                    "user": uid,
                    "user_id": uid,
                    "username": ("@" + username) if isinstance(username, str) and username else None,
                    "name": item.get("name"),
                    "type": item.get("type"),
                })
            if not result.get("has_more") or not members:
                break
            offset += len(members)

    selected: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in candidates:
        uid = item.get("user_id")
        username = item.get("username")
        key = str(uid) if uid else _user_key(str(item.get("user", "")))
        if key in seen:
            continue
        seen.add(key)
        reason = None
        if self_id and uid and str(uid) == self_id:
            reason = "self"
        elif item.get("type") in ("creator", "admin") and exclude_admins:
            reason = "admin"
        elif exclude_admins and (uid and str(uid) in admin_keys or (username and username.lower() in admin_keys)):
            reason = "admin"
        elif (uid and str(uid) in excluded_ids) or (username and _user_key(username) in excluded) or (not uid and _user_key(str(item.get("user", ""))) in excluded):
            reason = "excluded"
        if reason is not None:
            skipped.append({"user": item.get("user"), "user_id": uid, "reason": reason})
            continue
        selected.append(item)
        if len(selected) >= limit:
            break
    return selected, {"skipped": skipped, "exclude_admins": exclude_admins}, None


def _run_bulk_action(
    chat: str,
    targets: list[dict[str, Any]],
    action_name: str,
    build_args: Any,
    delay: float,
    dry_run: bool,
    account_index: Any,
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    succeeded = 0
    failed = 0
    paused = False
    flood_wait_seconds = None
    remaining: list[dict[str, Any]] = []
    for index, item in enumerate(targets):
        user = str(item.get("user"))
        entry: dict[str, Any] = {
            "user": user,
            "user_id": item.get("user_id"),
            "name": item.get("name"),
            "username": item.get("username"),
        }
        if dry_run:
            entry["ok"] = True
            entry["dry_run"] = True
            results.append(entry)
            succeeded += 1
            continue
        args = _account_args({"account_index": account_index}, build_args(user))
        result, error = call_control(action_name, args, timeout=25.0)
        if error is not None:
            wait = _parse_flood_wait_seconds(error)
            if wait is not None:
                paused = True
                flood_wait_seconds = wait
                remaining = [str(x.get("user")) for x in targets[index:]]
                entry["ok"] = False
                entry["error"] = error
                results.append(entry)
                failed += 1
                break
            entry["ok"] = False
            entry["error"] = error
            failed += 1
        else:
            entry["ok"] = True
            succeeded += 1
            for key in ("removed", "restricted", "added", "approved", "already_member", "request_sent"):
                if key in result:
                    entry[key] = result[key]
        results.append(entry)
        if delay > 0 and index + 1 < len(targets):
            time.sleep(delay)
    summary: dict[str, Any] = {
        "chat": chat,
        "dry_run": dry_run,
        "selected": len(targets),
        "processed": len(results),
        "succeeded": succeeded,
        "failed": failed,
        "results": results,
    }
    if paused:
        summary["paused"] = True
        summary["flood_wait_seconds"] = flood_wait_seconds
        summary["remaining"] = remaining
    return summary


def handle_bulk_remove_members(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    delay, error = _bulk_delay_seconds(arguments)
    if error is not None:
        return tool_result_from_error(error)
    dry_run = arguments.get("dry_run", False)
    if not isinstance(dry_run, bool):
        return tool_result_from_error("dry_run must be a boolean.")
    revoke_history = arguments.get("revoke_history", False)
    if not isinstance(revoke_history, bool):
        return tool_result_from_error("revoke_history must be a boolean.")
    targets, meta, error = _collect_member_targets(arguments)
    if error is not None:
        return tool_result_from_error(error)
    assert targets is not None and delay is not None
    def build(user: str) -> dict[str, Any]:
        args: dict[str, Any] = {"chat": chat, "user": user}
        if revoke_history:
            args["revoke_history"] = True
        return args
    summary = _run_bulk_action(
        chat, targets, "remove_chat_member", build, delay, dry_run, arguments.get("account_index")
    )
    summary["skipped"] = meta.get("skipped", [])
    return tool_result_from_result(summary)


def handle_bulk_add_members(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    members, error = _parse_user_token_list(arguments.get("members"), "members", required=True)
    if error is not None:
        return tool_result_from_error(error)
    delay, error = _bulk_delay_seconds(arguments)
    if error is not None:
        return tool_result_from_error(error)
    limit, error = _bulk_limit_value(arguments)
    if error is not None:
        return tool_result_from_error(error)
    dry_run = arguments.get("dry_run", False)
    if not isinstance(dry_run, bool):
        return tool_result_from_error("dry_run must be a boolean.")
    forward_messages = arguments.get("forward_messages", 0)
    if isinstance(forward_messages, bool) or not isinstance(forward_messages, int) or forward_messages < 0 or forward_messages > 100:
        return tool_result_from_error("forward_messages must be an integer in range 0..100.")
    assert members is not None and delay is not None and limit is not None
    targets = [{"user": m, "user_id": m if m.isdigit() else None, "username": m if m.startswith("@") else None} for m in members[:limit]]
    def build(user: str) -> dict[str, Any]:
        return {"chat": chat, "members": [user], "forward_messages": forward_messages}
    summary = _run_bulk_action(
        chat, targets, "add_chat_members", build, delay, dry_run, arguments.get("account_index")
    )
    summary["skipped"] = []
    return tool_result_from_result(summary)


def handle_bulk_restrict_members(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    restrictions = arguments.get("restrictions")
    if not isinstance(restrictions, list) or not restrictions or not all(isinstance(x, str) and x.strip() for x in restrictions):
        return tool_result_from_error("restrictions must be a non-empty array of restriction names.")
    until_date = arguments.get("until_date", 0)
    if isinstance(until_date, bool) or not isinstance(until_date, int) or until_date < 0 or until_date > 0x7FFFFFFF:
        return tool_result_from_error("until_date must be an integer in range 0..2147483647.")
    delay, error = _bulk_delay_seconds(arguments)
    if error is not None:
        return tool_result_from_error(error)
    dry_run = arguments.get("dry_run", False)
    if not isinstance(dry_run, bool):
        return tool_result_from_error("dry_run must be a boolean.")
    targets, meta, error = _collect_member_targets(arguments)
    if error is not None:
        return tool_result_from_error(error)
    assert targets is not None and delay is not None
    def build(user: str) -> dict[str, Any]:
        return {"chat": chat, "user": user, "restrictions": restrictions, "until_date": until_date}
    summary = _run_bulk_action(
        chat, targets, "restrict_chat_member", build, delay, dry_run, arguments.get("account_index")
    )
    summary["skipped"] = meta.get("skipped", [])
    summary["restrictions"] = restrictions
    summary["until_date"] = until_date
    return tool_result_from_result(summary)


def handle_bulk_approve_join_requests(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    users, error = _parse_user_token_list(arguments.get("users"), "users")
    if error is not None:
        return tool_result_from_error(error)
    delay, error = _bulk_delay_seconds(arguments)
    if error is not None:
        return tool_result_from_error(error)
    limit, error = _bulk_limit_value(arguments)
    if error is not None:
        return tool_result_from_error(error)
    dry_run = arguments.get("dry_run", False)
    if not isinstance(dry_run, bool):
        return tool_result_from_error("dry_run must be a boolean.")
    assert delay is not None and limit is not None
    targets: list[dict[str, Any]] = []
    if users:
        targets = [{"user": u, "user_id": u if u.isdigit() else None, "username": u if u.startswith("@") else None} for u in users[:limit]]
    else:
        query = arguments.get("query")
        if query is not None and not isinstance(query, str):
            return tool_result_from_error("query must be a string.")
        link = arguments.get("link")
        if link is not None and (not isinstance(link, str) or not link.strip()):
            return tool_result_from_error("link must be a non-empty string.")
        offset_date = 0
        offset_user = ""
        for _ in range(50):
            args: dict[str, Any] = {"chat": chat, "limit": 100, "offset_date": offset_date}
            if isinstance(query, str) and query.strip():
                args["query"] = query.strip()
            if isinstance(link, str) and link.strip():
                args["link"] = link.strip()
            if offset_user:
                args["offset_user"] = offset_user
            args = _account_args(arguments, args)
            result, error = call_control("get_join_requests", args, timeout=25.0)
            if error is not None:
                return tool_result_from_error(error)
            requests = result.get("requests", [])
            for item in requests:
                if not isinstance(item, dict) or item.get("user_id") is None:
                    continue
                uid = str(item["user_id"])
                username = item.get("username")
                targets.append({
                    "user": uid,
                    "user_id": uid,
                    "username": ("@" + username) if isinstance(username, str) and username else None,
                    "name": item.get("name"),
                })
                if len(targets) >= limit:
                    break
            if len(targets) >= limit or not result.get("has_more") or not requests:
                break
            offset_date = int(result.get("next_offset_date") or 0)
            offset_user = str(result.get("next_offset_user") or "")
            if offset_date <= 0 or not offset_user:
                break
    def build(user: str) -> dict[str, Any]:
        return {"chat": chat, "user": user}
    summary = _run_bulk_action(
        chat, targets, "approve_join_request", build, delay, dry_run, arguments.get("account_index")
    )
    summary["skipped"] = []
    return tool_result_from_result(summary)


def handle_export_channel_admin_log(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    output_path, path_error = resolve_output_path(arguments.get("output_path"))
    if path_error is not None:
        return tool_result_from_error(path_error)
    assert output_path is not None
    page_size = arguments.get("page_size", 100)
    if isinstance(page_size, bool) or not isinstance(page_size, int) or page_size < 1 or page_size > 100:
        return tool_result_from_error("page_size must be an integer in range 1..100.")
    limit = arguments.get("limit", 1000)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 10000:
        return tool_result_from_error("limit must be an integer in range 1..10000.")
    events: list[dict[str, Any]] = []
    pages_fetched = 0
    next_max_id: Any = None
    chat_id = chat
    while len(events) < limit and pages_fetched < 200:
        args: dict[str, Any] = {"chat": chat, "limit": min(page_size, limit - len(events))}
        for key in ("query", "admins", "events_filter", "min_id"):
            if key in arguments and arguments[key] is not None:
                args[key] = arguments[key]
        if next_max_id is not None:
            args["max_id"] = next_max_id
        args = _account_args(arguments, args)
        result, error = call_control("get_channel_admin_log", args, timeout=30.0)
        if error is not None:
            return tool_result_from_error(error)
        pages_fetched += 1
        chat_id = str(result.get("chat_id") or chat_id)
        page_events = result.get("events", [])
        if not isinstance(page_events, list) or not page_events:
            break
        events.extend(page_events)
        next_max_id = result.get("next_max_id")
        if not next_max_id or len(page_events) < args["limit"]:
            break
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "chat_id": chat_id,
        "event_count": len(events),
        "events": events,
    }
    for key in ("query", "admins", "events_filter", "min_id"):
        if key in arguments and arguments[key] is not None:
            payload[key] = arguments[key]
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)
            file.write("\n")
    except OSError as error:
        return tool_result_from_error(f"Failed to write export file {output_path}: {error}")
    return tool_result_from_result(
        {
            "path": output_path,
            "chat_id": chat_id,
            "event_count": len(events),
            "pages_fetched": pages_fetched,
        }
    )


def handle_list_unread_chats(arguments: dict[str, Any]) -> dict[str, Any]:
    limit = arguments.get("limit", 20)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 100:
        return tool_result_from_error("limit must be an integer in range 1..100.")
    control_args: dict[str, Any] = {"limit": 100, "offset": 0}
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    result, error = call_control("list_chats", control_args)
    if error is not None:
        log(f"tool list_unread_chats failed: {error}")
        return tool_result_from_error(error)
    unread = [
        chat
        for chat in result.get("chats", [])
        if isinstance(chat, dict) and int(chat.get("unread", 0) or 0) > 0
    ]
    return tool_result_from_result(
        {
            "chats": unread[:limit],
            "total": len(unread),
            "has_more": len(unread) > limit,
            "scanned_chats": int(result.get("total", len(result.get("chats", [])))),
            "note": "Computed from up to the 100 most recent chats in the main chat list.",
        }
    )


def handle_get_chat_summary(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    limit = arguments.get("limit", 10)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 50:
        return tool_result_from_error("limit must be an integer in range 1..50.")
    fetch = arguments.get("fetch", True)
    if not isinstance(fetch, bool):
        return tool_result_from_error("fetch must be a boolean.")
    info_args: dict[str, Any] = {"chat": chat, "fetch": fetch}
    if "account_index" in arguments:
        info_args["account_index"] = arguments["account_index"]
    info, error = call_control("get_chat_info", info_args)
    if error is not None:
        log(f"tool get_chat_summary get_chat_info failed: {error}")
        return tool_result_from_error(error)
    msg_args: dict[str, Any] = {"chat": chat, "limit": limit, "fetch": fetch}
    if "account_index" in arguments:
        msg_args["account_index"] = arguments["account_index"]
    messages_result, error = call_control("get_messages", msg_args)
    if error is not None:
        log(f"tool get_chat_summary get_messages failed: {error}")
        return tool_result_from_error(error)
    messages = messages_result.get("messages", [])
    if not isinstance(messages, list):
        messages = []
    return tool_result_from_result(
        {
            "chat_id": info.get("chat_id", messages_result.get("chat_id")),
            "title": info.get("title", messages_result.get("title")),
            "type": info.get("type"),
            "unread": info.get("unread"),
            "muted": info.get("muted"),
            "info": info,
            "messages": messages,
            "count": len(messages),
            "total": messages_result.get(
                "total", messages_result.get("count")
            ),
        }
    )


def handle_mark_chats_read(arguments: dict[str, Any]) -> dict[str, Any]:
    chats = arguments.get("chats")
    if not isinstance(chats, list) or not chats:
        return tool_result_from_error(
            "chats is required and must be a non-empty array."
        )
    if len(chats) > 100:
        return tool_result_from_error("chats must contain at most 100 entries.")
    normalized: list[str] = []
    for i, item in enumerate(chats):
        if not isinstance(item, str) or not item.strip():
            return tool_result_from_error(
                f"chats[{i}] must be a non-empty string."
            )
        normalized.append(resolve_chat_alias(item.strip()))
    results: list[dict[str, Any]] = []
    marked = 0
    failed = 0
    for chat in normalized:
        control_args: dict[str, Any] = {"chat": chat}
        if "account_index" in arguments:
            control_args["account_index"] = arguments["account_index"]
        result, error = call_control("mark_chat_read", control_args)
        if error is not None:
            failed += 1
            results.append({"chat": chat, "ok": False, "error": error})
        else:
            marked += 1
            results.append({"chat": chat, "ok": True, "result": result})
    return tool_result_from_result(
        {
            "results": results,
            "count": len(results),
            "marked_count": marked,
            "failed_count": failed,
        }
    )


def handle_unmute_chat(arguments: dict[str, Any]) -> dict[str, Any]:
    control_args: dict[str, Any] = {
        "chat": arguments.get("chat"),
        "muted": False,
    }
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    return control_tool_result("mute_chat", control_args)


def handle_send_message(arguments: dict[str, Any]) -> dict[str, Any]:
    text = arguments.get("text")
    if not isinstance(text, str) or not text:
        return tool_result_from_error("text is required and must be a non-empty string.")
    plain, entities, error = prepare_rich_text(arguments, text)
    if error is not None:
        return tool_result_from_error(error)
    control_args = {
        key: value
        for key, value in arguments.items()
        if key not in ("parse_mode", "entities")
    }
    control_args["text"] = plain
    if entities:
        control_args["entities"] = entities
    return control_tool_result("send_message", control_args)


def handle_reply_to_message(arguments: dict[str, Any]) -> dict[str, Any]:
    text = arguments.get("text")
    message_id = arguments.get("message_id")
    if not isinstance(text, str) or not text:
        return tool_result_from_error("text is required and must be a non-empty string.")
    if isinstance(message_id, bool) or not isinstance(message_id, int) or message_id < 1:
        return tool_result_from_error("message_id is required and must be a positive integer.")
    plain, entities, error = prepare_rich_text(arguments, text)
    if error is not None:
        return tool_result_from_error(error)
    control_args: dict[str, Any] = {
        "chat": arguments.get("chat"),
        "text": plain,
        "reply_to_id": message_id,
    }
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    for key in (
        "silent",
        "schedule_date",
        "disable_web_page_preview",
        "web_page_preview",
        "force_large_media",
        "force_small_media",
        "webpage_url",
        "webpage_optional",
        "noforwards",
        "invert_media",
        "send_as",
        "effect",
    ):
        if key in arguments:
            control_args[key] = arguments[key]
    if entities:
        control_args["entities"] = entities
    return control_tool_result("send_message", control_args)


def handle_send_media_with_caption(
    arguments: dict[str, Any],
    command: str,
) -> dict[str, Any]:
    caption = arguments.get("caption", "")
    if caption is None:
        caption = ""
    if not isinstance(caption, str):
        return tool_result_from_error("caption must be a string.")
    plain, entities, error = prepare_rich_text(arguments, caption)
    if error is not None:
        return tool_result_from_error(error)
    control_args = {
        key: value
        for key, value in arguments.items()
        if key not in ("parse_mode", "entities")
    }
    control_args["caption"] = plain
    if entities:
        control_args["entities"] = entities
    timeout = (
        60.0
        if command in ("send_video", "send_animation", "send_audio", "send_voice", "send_story")
        else DEFAULT_TIMEOUT_SECONDS
    )
    return control_tool_result(command, control_args, timeout=timeout)


def handle_edit_story(arguments: dict[str, Any]) -> dict[str, Any]:
    control_args = {
        key: value
        for key, value in arguments.items()
        if key not in ("parse_mode", "entities")
    }
    if "caption" in arguments and arguments.get("caption") is not None:
        caption = arguments.get("caption")
        if not isinstance(caption, str):
            return tool_result_from_error("caption must be a string.")
        plain, entities, error = prepare_rich_text(arguments, caption)
        if error is not None:
            return tool_result_from_error(error)
        control_args["caption"] = plain
        if entities:
            control_args["entities"] = entities
    else:
        control_args.pop("caption", None)
    return control_tool_result("edit_story", control_args, timeout=60.0)


def handle_edit_message_media(arguments: dict[str, Any]) -> dict[str, Any]:
    control_args = {
        key: value
        for key, value in arguments.items()
        if key not in ("parse_mode", "entities")
    }
    if "caption" in arguments and arguments.get("caption") is not None:
        caption = arguments.get("caption")
        if not isinstance(caption, str):
            return tool_result_from_error("caption must be a string.")
        plain, entities, error = prepare_rich_text(arguments, caption)
        if error is not None:
            return tool_result_from_error(error)
        control_args["caption"] = plain
        if entities:
            control_args["entities"] = entities
    else:
        control_args.pop("caption", None)
    return control_tool_result("edit_message_media", control_args, timeout=60.0)


def handle_download_media(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    message_id = arguments.get("message_id")
    if isinstance(message_id, bool) or not isinstance(message_id, int) or message_id < 1:
        return tool_result_from_error("message_id is required and must be a positive integer.")
    output_path, path_error = resolve_output_path(arguments.get("output_path"))
    if path_error is not None:
        return tool_result_from_error(path_error)
    assert output_path is not None
    overwrite = arguments.get("overwrite", False)
    if not isinstance(overwrite, bool):
        return tool_result_from_error("overwrite must be a boolean.")
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    except OSError as error:
        return tool_result_from_error(
            f"Failed to create output directory for {output_path}: {error}"
        )
    control_args: dict[str, Any] = {
        "chat": chat,
        "message_id": message_id,
        "output_path": output_path,
        "overwrite": overwrite,
    }
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    return control_tool_result("download_media", control_args, timeout=55.0)


def handle_edit_close_friends(arguments: dict[str, Any]) -> dict[str, Any]:
    users = arguments.get("users")
    if not isinstance(users, list):
        return tool_result_from_error("users is required and must be an array.")
    if len(users) > 1000:
        return tool_result_from_error("users must contain at most 1000 entries.")
    normalized: list[Any] = []
    for index, item in enumerate(users):
        valid = False
        if isinstance(item, bool):
            valid = False
        elif isinstance(item, int):
            valid = 0 < item <= 9007199254740991
        elif isinstance(item, str):
            valid = bool(item.strip())
        if not valid:
            return tool_result_from_error(
                f"users[{index}] must be a user id, @username or numeric string."
            )
        normalized.append(item.strip() if isinstance(item, str) else item)
    forwarded = dict(arguments)
    forwarded["users"] = normalized
    return control_tool_result("edit_close_friends", forwarded, timeout=35.0)


def handle_download_sticker(arguments: dict[str, Any]) -> dict[str, Any]:
    document_id = arguments.get("document_id")
    if isinstance(document_id, bool):
        return tool_result_from_error(
            "document_id is required and must be a positive integer or numeric string."
        )
    if isinstance(document_id, int):
        if document_id < 1:
            return tool_result_from_error(
                "document_id is required and must be a positive integer or numeric string."
            )
        document_id_value: str | int = document_id
    elif isinstance(document_id, str) and document_id.strip().isdigit() and int(document_id.strip()) > 0:
        document_id_value = document_id.strip()
    else:
        return tool_result_from_error(
            "document_id is required and must be a positive integer or numeric string."
        )
    output_path, path_error = resolve_output_path(arguments.get("output_path"))
    if path_error is not None:
        return tool_result_from_error(path_error)
    assert output_path is not None
    overwrite = arguments.get("overwrite", False)
    if not isinstance(overwrite, bool):
        return tool_result_from_error("overwrite must be a boolean.")
    thumb = arguments.get("thumb", False)
    if not isinstance(thumb, bool):
        return tool_result_from_error("thumb must be a boolean.")
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    except OSError as error:
        return tool_result_from_error(
            f"Failed to create output directory for {output_path}: {error}"
        )
    control_args: dict[str, Any] = {
        "document_id": document_id_value,
        "output_path": output_path,
        "overwrite": overwrite,
        "thumb": thumb,
    }
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    return control_tool_result("download_sticker", control_args, timeout=55.0)


def handle_get_peer_photo(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    output_path, path_error = resolve_output_path(arguments.get("output_path"))
    if path_error is not None:
        return tool_result_from_error(path_error)
    assert output_path is not None
    overwrite = arguments.get("overwrite", False)
    if not isinstance(overwrite, bool):
        return tool_result_from_error("overwrite must be a boolean.")
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    except OSError as error:
        return tool_result_from_error(
            f"Failed to create output directory for {output_path}: {error}"
        )
    control_args: dict[str, Any] = {
        "chat": chat,
        "output_path": output_path,
        "overwrite": overwrite,
    }
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    return control_tool_result("get_peer_photo", control_args, timeout=35.0)


def handle_download_user_photo(arguments: dict[str, Any]) -> dict[str, Any]:
    photo_id = arguments.get("photo_id")
    if isinstance(photo_id, bool):
        return tool_result_from_error(
            "photo_id is required and must be a positive integer or numeric string."
        )
    if isinstance(photo_id, int):
        if photo_id < 1:
            return tool_result_from_error(
                "photo_id is required and must be a positive integer or numeric string."
            )
        photo_id_value: str | int = photo_id
    elif isinstance(photo_id, str) and photo_id.strip().isdigit() and int(photo_id.strip()) > 0:
        photo_id_value = photo_id.strip()
    else:
        return tool_result_from_error(
            "photo_id is required and must be a positive integer or numeric string."
        )
    output_path, path_error = resolve_output_path(arguments.get("output_path"))
    if path_error is not None:
        return tool_result_from_error(path_error)
    assert output_path is not None
    overwrite = arguments.get("overwrite", False)
    if not isinstance(overwrite, bool):
        return tool_result_from_error("overwrite must be a boolean.")
    user = arguments.get("user")
    if user is not None and (not isinstance(user, str) or not user.strip()):
        return tool_result_from_error("user must be a chat id or @username.")
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    except OSError as error:
        return tool_result_from_error(
            f"Failed to create output directory for {output_path}: {error}"
        )
    control_args: dict[str, Any] = {
        "photo_id": photo_id_value,
        "output_path": output_path,
        "overwrite": overwrite,
    }
    if user is not None:
        control_args["user"] = user.strip()
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    return control_tool_result("download_user_photo", control_args, timeout=55.0)


def handle_edit_message(
    arguments: dict[str, Any],
    command: str = "edit_message",
) -> dict[str, Any]:
    text = arguments.get("text")
    message_id = arguments.get("message_id")
    if not isinstance(text, str) or not text:
        return tool_result_from_error("text is required and must be a non-empty string.")
    if isinstance(message_id, bool) or not isinstance(message_id, int) or message_id < 1:
        return tool_result_from_error("message_id is required and must be a positive integer.")
    plain, entities, error = prepare_rich_text(arguments, text)
    if error is not None:
        return tool_result_from_error(error)
    control_args: dict[str, Any] = {
        "chat": arguments.get("chat"),
        "message_id": message_id,
        "text": plain,
    }
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    if entities:
        control_args["entities"] = entities
    return control_tool_result(command, control_args)


def handle_download_story_media(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    story_id = arguments.get("story_id")
    if isinstance(story_id, bool) or not isinstance(story_id, int) or story_id < 1:
        return tool_result_from_error("story_id is required and must be a positive integer.")
    output_path, path_error = resolve_output_path(arguments.get("output_path"))
    if path_error is not None:
        return tool_result_from_error(path_error)
    assert output_path is not None
    overwrite = arguments.get("overwrite", False)
    fetch = arguments.get("fetch", True)
    if not isinstance(overwrite, bool):
        return tool_result_from_error("overwrite must be a boolean.")
    if not isinstance(fetch, bool):
        return tool_result_from_error("fetch must be a boolean.")
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    except OSError as error:
        return tool_result_from_error(
            f"Failed to create output directory for {output_path}: {error}"
        )
    control_args: dict[str, Any] = {
        "chat": chat,
        "story_id": story_id,
        "output_path": output_path,
        "overwrite": overwrite,
        "fetch": fetch,
    }
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    return control_tool_result("download_story_media", control_args, timeout=55.0)


def handle_edit_caption(arguments: dict[str, Any]) -> dict[str, Any]:
    caption = arguments.get("caption")
    message_id = arguments.get("message_id")
    if not isinstance(caption, str):
        return tool_result_from_error(
            "caption is required and must be a string (use an empty string to remove it)."
        )
    if isinstance(message_id, bool) or not isinstance(message_id, int) or message_id < 1:
        return tool_result_from_error("message_id is required and must be a positive integer.")
    plain, entities, error = prepare_rich_text(arguments, caption)
    if error is not None:
        return tool_result_from_error(error)
    control_args: dict[str, Any] = {
        "chat": arguments.get("chat"),
        "message_id": message_id,
        "caption": plain,
    }
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    if entities:
        control_args["entities"] = entities
    return control_tool_result("edit_caption", control_args)


def handle_set_draft(arguments: dict[str, Any]) -> dict[str, Any]:
    text = arguments.get("text")
    if not isinstance(text, str) or not text:
        return tool_result_from_error("text is required and must be a non-empty string.")
    plain, entities, error = prepare_rich_text(arguments, text)
    if error is not None:
        return tool_result_from_error(error)
    control_args = {
        key: value
        for key, value in arguments.items()
        if key not in ("parse_mode", "entities")
    }
    control_args["text"] = plain
    if entities:
        control_args["entities"] = entities
    return control_tool_result("set_draft", control_args)


def handle_send_contact(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    user = arguments.get("user")
    phone = arguments.get("phone")
    first_name = arguments.get("first_name")
    last_name = arguments.get("last_name")
    has_user = isinstance(user, str) and bool(user.strip())
    has_phone = isinstance(phone, str) and bool(phone.strip())
    if has_user and has_phone:
        return tool_result_from_error("Provide either user or phone, not both.")
    if not has_user and not has_phone:
        return tool_result_from_error("Either user or phone (+ first_name) is required.")
    control_args: dict[str, Any] = {"chat": chat}
    if "account_index" in arguments:
        control_args["account_index"] = arguments["account_index"]
    if "reply_to_id" in arguments:
        control_args["reply_to_id"] = arguments["reply_to_id"]
    for key in ("silent", "schedule_date"):
        if key in arguments:
            control_args[key] = arguments[key]
    if has_user:
        control_args["user"] = user
    else:
        if not isinstance(first_name, str) or not first_name.strip():
            return tool_result_from_error("first_name is required when phone is provided.")
        if last_name is not None and not isinstance(last_name, str):
            return tool_result_from_error("last_name must be a string.")
        control_args["phone"] = phone
        control_args["first_name"] = first_name
        if last_name:
            control_args["last_name"] = last_name
    return control_tool_result("send_contact", control_args)


def handle_delete_messages_bulk(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    message_ids = arguments.get("message_ids")
    revoke = arguments.get("revoke", True)
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    if not isinstance(message_ids, list) or not message_ids:
        return tool_result_from_error("message_ids must be a non-empty array of integers.")
    if len(message_ids) > 100:
        return tool_result_from_error("message_ids supports at most 100 ids per call.")
    if not isinstance(revoke, bool):
        return tool_result_from_error("revoke must be a boolean.")
    cleaned: list[int] = []
    for value in message_ids:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1 or value > 0x7FFFFFFF:
            return tool_result_from_error(
                "message_ids must contain positive integers in range 1..2147483647."
            )
        cleaned.append(value)

    deleted: list[int] = []
    failed: list[dict[str, Any]] = []
    for message_id in cleaned:
        control_args: dict[str, Any] = {
            "chat": chat,
            "message_id": message_id,
            "revoke": revoke,
        }
        if "account_index" in arguments:
            control_args["account_index"] = arguments["account_index"]
        result, error = call_control("delete_message", control_args)
        if error is None:
            deleted.append(message_id)
        else:
            failed.append({"message_id": message_id, "error": error})
    return tool_result_from_result(
        {
            "chat": chat,
            "requested": len(cleaned),
            "deleted": deleted,
            "deleted_count": len(deleted),
            "failed": failed,
            "failed_count": len(failed),
            "revoked": revoke,
        }
    )


def collect_history(
    chat: str,
    limit: int,
    fetch: bool,
    account_index: Any,
    pages_limit: int = 50,
) -> tuple[dict[str, Any] | None, str | None]:
    collected: list[dict[str, Any]] = []
    before_id = 0
    pages = 0
    incomplete = False
    title = ""
    chat_id = chat
    while len(collected) < limit and pages < pages_limit:
        chunk = min(100, limit - len(collected))
        control_args: dict[str, Any] = {
            "chat": chat,
            "limit": chunk,
            "fetch": fetch,
        }
        if before_id > 0:
            control_args["before_id"] = before_id
        if account_index is not None:
            control_args["account_index"] = account_index
        result, error = call_control("get_messages", control_args)
        if error is not None:
            return None, error
        messages = result.get("messages", [])
        if not isinstance(messages, list) or not messages:
            break
        if pages == 0:
            title = str(result.get("title", ""))
            chat_id = str(result.get("chat_id", chat))
        valid = [
            message
            for message in messages
            if isinstance(message, dict) and isinstance(message.get("message_id"), int)
        ]
        if not valid:
            break
        collected.extend(valid)
        pages += 1
        send_progress(
            min(len(collected), limit),
            limit,
            f"fetched {len(collected)} message(s)",
        )
        incomplete = bool(result.get("incomplete", False)) or incomplete
        oldest = min(int(message["message_id"]) for message in valid)
        if oldest <= 0 or (before_id > 0 and oldest >= before_id):
            break
        before_id = oldest
        if len(valid) < chunk or result.get("incomplete"):
            break
    ordered = list(reversed(collected[:limit]))
    return {
        "chat_id": chat_id,
        "title": title,
        "order": "oldest_first",
        "message_count": len(ordered),
        "incomplete": incomplete,
        "pages_fetched": pages,
        "messages": ordered,
    }, None


def handle_get_history(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    limit = arguments.get("limit", 100)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 500:
        return tool_result_from_error("limit must be an integer in range 1..500.")
    fetch = arguments.get("fetch", True)
    if not isinstance(fetch, bool):
        return tool_result_from_error("fetch must be a boolean.")
    result, error = collect_history(
        chat,
        limit,
        fetch,
        arguments.get("account_index"),
    )
    if error is not None:
        return tool_result_from_error(error)
    assert result is not None
    payload = {
        "chat_id": result["chat_id"],
        "title": result["title"],
        "order": result["order"],
        "count": result["message_count"],
        "incomplete": result["incomplete"],
        "pages_fetched": result["pages_fetched"],
        "messages": result["messages"],
    }
    return tool_result_from_result(payload)


def handle_export_chat_history(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    output_path, path_error = resolve_output_path(arguments.get("output_path"))
    if path_error is not None:
        return tool_result_from_error(path_error)
    assert output_path is not None
    limit = arguments.get("limit", 100)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 1000:
        return tool_result_from_error("limit must be an integer in range 1..1000.")
    fetch = arguments.get("fetch", True)
    if not isinstance(fetch, bool):
        return tool_result_from_error("fetch must be a boolean.")
    result, error = collect_history(
        chat,
        limit,
        fetch,
        arguments.get("account_index"),
    )
    if error is not None:
        return tool_result_from_error(error)
    assert result is not None
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "chat_id": result["chat_id"],
        "title": result["title"],
        "order": result["order"],
        "message_count": result["message_count"],
        "incomplete": result["incomplete"],
        "messages": result["messages"],
    }
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)
            file.write("\n")
    except OSError as error:
        return tool_result_from_error(f"Failed to write export file {output_path}: {error}")
    return tool_result_from_result(
        {
            "path": output_path,
            "chat_id": result["chat_id"],
            "title": result["title"],
            "message_count": result["message_count"],
            "incomplete": result["incomplete"],
            "pages_fetched": result["pages_fetched"],
            "order": result["order"],
        }
    )


def handle_export_unread_messages(arguments: dict[str, Any]) -> dict[str, Any]:
    output_path, path_error = resolve_output_path(arguments.get("output_path"))
    if path_error is not None:
        return tool_result_from_error(path_error)
    assert output_path is not None
    limit_per_chat = arguments.get("limit_per_chat", 20)
    if (
        isinstance(limit_per_chat, bool)
        or not isinstance(limit_per_chat, int)
        or limit_per_chat < 1
        or limit_per_chat > 100
    ):
        return tool_result_from_error("limit_per_chat must be an integer in range 1..100.")
    max_chats = arguments.get("max_chats", 20)
    if isinstance(max_chats, bool) or not isinstance(max_chats, int) or max_chats < 1 or max_chats > 100:
        return tool_result_from_error("max_chats must be an integer in range 1..100.")
    fetch = arguments.get("fetch", True)
    if not isinstance(fetch, bool):
        return tool_result_from_error("fetch must be a boolean.")

    list_args: dict[str, Any] = {"limit": 100, "offset": 0}
    if "account_index" in arguments:
        list_args["account_index"] = arguments["account_index"]
    listed, error = call_control("list_chats", list_args)
    if error is not None:
        return tool_result_from_error(error)
    unread_chats = [
        chat
        for chat in listed.get("chats", [])
        if isinstance(chat, dict) and int(chat.get("unread", 0) or 0) > 0
    ][:max_chats]

    exported_chats: list[dict[str, Any]] = []
    total_messages = 0
    send_progress(0, len(unread_chats), "exporting unread chats")
    for index, chat in enumerate(unread_chats):
        chat_id = str(chat.get("chat_id", ""))
        send_progress(
            index,
            len(unread_chats),
            f"exporting {chat_id}",
        )
        if not chat_id:
            continue
        unread_count = int(chat.get("unread", 0) or 0)
        count = min(limit_per_chat, max(1, unread_count))
        control_args: dict[str, Any] = {
            "chat": chat_id,
            "limit": count,
            "fetch": fetch,
        }
        if "account_index" in arguments:
            control_args["account_index"] = arguments["account_index"]
        messages_result, messages_error = call_control("get_messages", control_args)
        entry: dict[str, Any] = {
            "chat_id": chat_id,
            "title": str(chat.get("title", "")),
            "username": str(chat.get("username", "")),
            "unread": unread_count,
            "messages": [],
            "count": 0,
        }
        if messages_error is not None:
            entry["error"] = messages_error
        else:
            messages = messages_result.get("messages", [])
            if isinstance(messages, list):
                entry["messages"] = messages
                entry["count"] = len(messages)
                total_messages += len(messages)
            if messages_result.get("title"):
                entry["title"] = str(messages_result["title"])
        exported_chats.append(entry)

    send_progress(len(unread_chats), len(unread_chats), "export complete")
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "order": "newest_first_per_chat",
        "note": (
            "Messages are recent messages up to each chat's unread count; "
            "exact unread boundaries are approximated."
        ),
        "chat_count": len(exported_chats),
        "message_count": total_messages,
        "chats": exported_chats,
    }
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)
            file.write("\n")
    except OSError as error:
        return tool_result_from_error(f"Failed to write export file {output_path}: {error}")
    return tool_result_from_result(
        {
            "path": output_path,
            "chat_count": len(exported_chats),
            "message_count": total_messages,
            "chats": [
                {
                    "chat_id": entry["chat_id"],
                    "title": entry.get("title", ""),
                    "unread": entry.get("unread", 0),
                    "count": entry.get("count", 0),
                    "error": entry.get("error"),
                }
                for entry in exported_chats
            ],
        }
    )


def handle_wait_for_new_message(arguments: dict[str, Any]) -> dict[str, Any]:
    chat = arguments.get("chat")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    timeout_seconds = arguments.get("timeout_seconds", 30)
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or timeout_seconds < 1
        or timeout_seconds > 120
    ):
        return tool_result_from_error("timeout_seconds must be an integer in range 1..120.")
    since_value = arguments.get("since_message_id")
    if since_value is not None and (
        isinstance(since_value, bool)
        or not isinstance(since_value, int)
        or since_value < 0
        or since_value > 0x7FFFFFFF
    ):
        return tool_result_from_error("since_message_id must be an integer in range 0..2147483647.")

    base_args: dict[str, Any] = {"chat": chat, "limit": 1, "fetch": False}
    if "account_index" in arguments:
        base_args["account_index"] = arguments["account_index"]
    initial, error = call_control("get_messages", base_args)
    if error is not None:
        return tool_result_from_error(error)
    chat_id = str(initial.get("chat_id", chat))
    title = str(initial.get("title", ""))
    initial_messages = initial.get("messages", [])
    latest_id = 0
    if isinstance(initial_messages, list) and initial_messages:
        first = initial_messages[0]
        if isinstance(first, dict) and isinstance(first.get("message_id"), int):
            latest_id = int(first["message_id"])
    baseline = int(since_value) if since_value is not None else latest_id

    poll_args = dict(base_args)
    poll_args["limit"] = 20
    started = time.monotonic()
    deadline = started + timeout_seconds
    send_progress(0, timeout_seconds, f"waiting for new messages in {chat}")
    while True:
        current, poll_error = call_control("get_messages", poll_args)
        if poll_error is not None:
            return tool_result_from_error(poll_error)
        messages = current.get("messages", [])
        if not isinstance(messages, list):
            messages = []
        fresh = [
            message
            for message in messages
            if isinstance(message, dict)
            and isinstance(message.get("message_id"), int)
            and int(message["message_id"]) > baseline
        ]
        if fresh:
            fresh.sort(key=lambda message: int(message["message_id"]))
            send_progress(
                timeout_seconds,
                timeout_seconds,
                f"received {len(fresh)} new message(s)",
            )
            return tool_result_from_result(
                {
                    "chat_id": chat_id,
                    "title": str(current.get("title", title)),
                    "since_message_id": baseline,
                    "new_messages": fresh,
                    "count": len(fresh),
                    "timed_out": False,
                }
            )
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return tool_result_from_result(
                {
                    "chat_id": chat_id,
                    "title": title,
                    "since_message_id": baseline,
                    "new_messages": [],
                    "count": 0,
                    "timed_out": True,
                }
            )
        send_progress(
            round(min(timeout_seconds, time.monotonic() - started), 2),
            timeout_seconds,
            f"waiting for new messages in {chat}",
        )
        time.sleep(min(1.5, remaining))


def handle_wait_for_events(arguments: dict[str, Any]) -> dict[str, Any]:
    timeout_seconds = arguments.get("timeout_seconds", 30)
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or timeout_seconds < 1
        or timeout_seconds > 120
    ):
        return tool_result_from_error("timeout_seconds must be an integer in range 1..120.")
    limit = arguments.get("limit", 20)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 100:
        return tool_result_from_error("limit must be an integer in range 1..100.")
    since_value = arguments.get("since_id")
    next_id: int | None = None
    if since_value is not None:
        if (
            isinstance(since_value, bool)
            or not isinstance(since_value, int)
            or since_value < 0
            or since_value > 9007199254740991
        ):
            return tool_result_from_error("since_id must be a non-negative integer.")
        next_id = since_value
    incoming_only = arguments.get("incoming_only", True)
    if not isinstance(incoming_only, bool):
        return tool_result_from_error("incoming_only must be a boolean.")
    epoch = arguments.get("epoch")
    if epoch is not None and not isinstance(epoch, str):
        return tool_result_from_error("epoch must be a string.")
    base_args: dict[str, Any] = {"limit": limit, "incoming_only": incoming_only}
    for key in ("account_index", "chat", "types"):
        if key in arguments and arguments[key] is not None:
            base_args[key] = arguments[key]

    started = time.monotonic()
    deadline = started + timeout_seconds
    current_epoch = epoch
    send_progress(0, timeout_seconds, "waiting for events")
    while True:
        remaining = deadline - time.monotonic()
        remaining_ms = int(max(0.0, remaining) * 1000)
        if (remaining <= 0 and next_id is not None) or _STOP_EVENT.is_set():
            return tool_result_from_result(
                {
                    "events": [],
                    "count": 0,
                    "next_event_id": next_id if next_id is not None else 0,
                    "epoch": current_epoch or "",
                    "dropped_count": 0,
                    "has_more": False,
                    "timed_out": True,
                }
            )
        send_progress(
            round(min(timeout_seconds, time.monotonic() - started), 2),
            timeout_seconds,
            "waiting for events",
        )
        poll_args = dict(base_args)
        poll_args["timeout_ms"] = min(10000, max(0, remaining_ms))
        if next_id is not None:
            poll_args["since_id"] = next_id
        if current_epoch:
            poll_args["epoch"] = current_epoch
        result, error = call_control("get_events", poll_args)
        if error is not None:
            return tool_result_from_error(error)
        if result.get("epoch_changed"):
            return tool_result_from_result(
                {
                    "events": [],
                    "count": 0,
                    "next_event_id": int(result.get("next_event_id", 0) or 0),
                    "epoch": str(result.get("epoch", "")),
                    "epoch_changed": True,
                    "timed_out": False,
                }
            )
        current_epoch = str(result.get("epoch", current_epoch or ""))
        if result.get("next_event_id") is not None:
            next_id = int(result.get("next_event_id"))
        events = result.get("events", [])
        if not isinstance(events, list):
            events = []
        if events:
            send_progress(
                timeout_seconds,
                timeout_seconds,
                f"received {len(events)} event(s)",
            )
            return tool_result_from_result(
                {
                    "events": events,
                    "count": len(events),
                    "next_event_id": int(result.get("next_event_id", next_id or 0)),
                    "epoch": current_epoch,
                    "dropped_count": int(result.get("dropped_count", 0) or 0),
                    "has_more": bool(result.get("has_more", False)),
                    "timed_out": False,
                }
            )
        if time.monotonic() >= deadline:
            return tool_result_from_result(
                {
                    "events": [],
                    "count": 0,
                    "next_event_id": next_id if next_id is not None else 0,
                    "epoch": current_epoch or "",
                    "dropped_count": 0,
                    "has_more": False,
                    "timed_out": True,
                }
            )


def handle_set_contact_alias(arguments: dict[str, Any]) -> dict[str, Any]:
    alias = arguments.get("alias")
    chat = arguments.get("chat")
    if not isinstance(alias, str) or not alias.strip():
        return tool_result_from_error("alias is required and must be a non-empty string.")
    if not isinstance(chat, str) or not chat.strip():
        return tool_result_from_error("chat is required and must be a non-empty string.")
    if len(alias.strip()) > 100:
        return tool_result_from_error("alias must be at most 100 characters.")
    query: dict[str, Any] = {"chat": chat}
    if "account_index" in arguments:
        query["account_index"] = arguments["account_index"]
    info, error = call_control("get_chat_info", query)
    if error is not None:
        return tool_result_from_error(error)
    chat_id = str(info.get("chat_id", ""))
    if not chat_id:
        return tool_result_from_error("Telegram Desktop did not return a chat_id for that chat.")
    normalized = normalize_alias(alias)
    aliases = load_aliases()
    aliases[normalized] = {
        "alias": alias.strip(),
        "chat_id": chat_id,
        "title": str(info.get("title", "")),
        "username": str(info.get("username", "")),
        "type": str(info.get("type", "")),
    }
    save_error = save_aliases(aliases)
    if save_error is not None:
        return tool_result_from_error(save_error)
    return tool_result_from_result(
        {
            "alias": alias.strip(),
            "chat_id": chat_id,
            "title": str(info.get("title", "")),
            "username": str(info.get("username", "")),
            "saved": True,
        }
    )


def handle_list_contact_aliases(arguments: dict[str, Any]) -> dict[str, Any]:
    aliases = load_aliases()
    items = [
        {
            "alias": entry.get("alias") or key,
            "chat_id": str(entry.get("chat_id", "")),
            "title": str(entry.get("title", "")),
            "username": str(entry.get("username", "")),
        }
        for key, entry in aliases.items()
        if entry.get("chat_id")
    ]
    items.sort(key=lambda item: item["alias"].lower())
    return tool_result_from_result({"aliases": items, "count": len(items)})


def handle_delete_contact_alias(arguments: dict[str, Any]) -> dict[str, Any]:
    alias = arguments.get("alias")
    if not isinstance(alias, str) or not alias.strip():
        return tool_result_from_error("alias is required and must be a non-empty string.")
    normalized = normalize_alias(alias)
    aliases = load_aliases()
    if normalized not in aliases:
        return tool_result_from_error(f"Alias not found: {alias.strip()}")
    removed = aliases.pop(normalized)
    save_error = save_aliases(aliases)
    if save_error is not None:
        return tool_result_from_error(save_error)
    return tool_result_from_result(
        {
            "alias": removed.get("alias") or alias.strip(),
            "chat_id": str(removed.get("chat_id", "")),
            "deleted": True,
        }
    )


RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "telegram://accounts",
        "name": "accounts",
        "description": "Logged-in Telegram accounts (same data as list_accounts).",
        "mimeType": "application/json",
    },
    {
        "uri": "telegram://chats",
        "name": "chats",
        "description": "The 50 most recent chats from the main chat list.",
        "mimeType": "application/json",
    },
    {
        "uri": "telegram://unread",
        "name": "unread",
        "description": "Unread chats from up to the 100 most recent chats.",
        "mimeType": "application/json",
    },
    {
        "uri": "telegram://events",
        "name": "events",
        "description": "Event cursor and the 50 most recent buffered events.",
        "mimeType": "application/json",
    },
]
SUBSCRIBABLE_RESOURCES = {
    "telegram://events",
    "telegram://chats",
    "telegram://unread",
}
RESOURCE_TEMPLATES: list[dict[str, Any]] = [
    {
        "uriTemplate": "telegram://chats/{account_index}",
        "name": "chats_by_account",
        "description": "The 50 most recent chats for a specific account index.",
        "mimeType": "application/json",
    },
    {
        "uriTemplate": "telegram://unread/{account_index}",
        "name": "unread_by_account",
        "description": "Unread chats for a specific account index.",
        "mimeType": "application/json",
    },
    {
        "uriTemplate": "telegram://events/{since_id}",
        "name": "events_since",
        "description": "Up to 100 buffered events with event_id > since_id.",
        "mimeType": "application/json",
    },
]


def handle_resources_list(params: Any) -> dict[str, Any]:
    return {"resources": RESOURCES}


def handle_resources_templates_list(params: Any) -> dict[str, Any]:
    return {"resourceTemplates": RESOURCE_TEMPLATES}


def handle_resources_read(params: Any) -> dict[str, Any]:
    if not isinstance(params, dict):
        raise ValueError("Invalid params: expected an object.")
    uri = params.get("uri")
    if not isinstance(uri, str) or not uri:
        raise ValueError("uri is required and must be a non-empty string.")
    data: dict[str, Any] | None = None
    error: str | None = None
    if uri == "telegram://accounts":
        data, error = call_control("list_accounts", {})
    elif uri == "telegram://chats":
        data, error = call_control("list_chats", {"limit": 50, "offset": 0})
    elif uri == "telegram://unread":
        listed, error = call_control("list_chats", {"limit": 100, "offset": 0})
        if error is None:
            chats = [
                chat
                for chat in listed.get("chats", [])
                if isinstance(chat, dict) and int(chat.get("unread", 0) or 0) > 0
            ]
            data = {"chats": chats, "count": len(chats)}
    elif uri == "telegram://events":
        cursor, error = call_control("get_event_cursor", {})
        if error is None:
            head = int(cursor.get("head_event_id", 0) or 0)
            events, error = call_control(
                "get_events",
                {
                    "since_id": max(0, head - 49),
                    "limit": 50,
                    "timeout_ms": 0,
                    "incoming_only": False,
                },
            )
            if error is None:
                data = {
                    "cursor": cursor,
                    "events": events.get("events", []),
                    "count": int(events.get("count", 0) or 0),
                    "epoch": str(events.get("epoch", cursor.get("epoch", ""))),
                    "dropped_count": int(events.get("dropped_count", 0) or 0),
                }
    elif (match := re.fullmatch(r"telegram://chats/(\d+)", uri)):
        account_index = int(match.group(1))
        data, error = call_control(
            "list_chats",
            {"limit": 50, "offset": 0, "account_index": account_index},
        )
        if error is None:
            data = {"account_index": account_index, **data}
    elif (match := re.fullmatch(r"telegram://unread/(\d+)", uri)):
        account_index = int(match.group(1))
        listed, error = call_control(
            "list_chats",
            {"limit": 100, "offset": 0, "account_index": account_index},
        )
        if error is None:
            chats = [
                chat
                for chat in listed.get("chats", [])
                if isinstance(chat, dict) and int(chat.get("unread", 0) or 0) > 0
            ]
            data = {
                "account_index": account_index,
                "chats": chats,
                "count": len(chats),
            }
    elif (match := re.fullmatch(r"telegram://events/(\d+)", uri)):
        since_id = int(match.group(1))
        data, error = call_control(
            "get_events",
            {
                "since_id": since_id,
                "limit": 100,
                "timeout_ms": 0,
                "incoming_only": False,
            },
        )
    else:
        raise ValueError(f"Unknown resource: {uri}")
    if error is not None:
        raise ValueError(error)
    return {
        "contents": [
            {
                "uri": uri,
                "mimeType": "application/json",
                "text": json.dumps(data if data is not None else {}, ensure_ascii=False, indent=2),
            }
        ]
    }


def handle_resources_subscribe(params: Any) -> dict[str, Any]:
    global _RESOURCE_WATCHER_STARTED
    if not isinstance(params, dict):
        raise ValueError("Invalid params: expected an object.")
    uri = params.get("uri")
    if uri not in SUBSCRIBABLE_RESOURCES:
        raise ValueError(f"Resource cannot be subscribed: {uri}")
    with _RESOURCE_LOCK:
        _RESOURCE_SUBSCRIPTIONS.add(uri)
        if not _RESOURCE_WATCHER_STARTED:
            _RESOURCE_WATCHER_STARTED = True
            threading.Thread(
                target=_resource_events_watcher,
                name="mcp-resource-watcher",
                daemon=True,
            ).start()
    return {}


def handle_resources_unsubscribe(params: Any) -> dict[str, Any]:
    if not isinstance(params, dict):
        raise ValueError("Invalid params: expected an object.")
    uri = params.get("uri")
    if not isinstance(uri, str) or not uri:
        raise ValueError("uri is required and must be a non-empty string.")
    with _RESOURCE_LOCK:
        _RESOURCE_SUBSCRIPTIONS.discard(uri)
    return {}


def _resource_events_watcher() -> None:
    global _RESOURCE_WATCHER_STARTED
    cursor: int | None = None
    epoch = ""
    result, error = call_control("get_event_cursor", {})
    if error is None:
        cursor = int(result.get("head_event_id", 0) or 0)
        epoch = str(result.get("epoch", ""))
    try:
        while not _STOP_EVENT.is_set():
            with _RESOURCE_LOCK:
                if not _RESOURCE_SUBSCRIPTIONS:
                    break
            poll_args: dict[str, Any] = {
                "timeout_ms": 5000,
                "limit": 100,
                "incoming_only": False,
            }
            if cursor is not None:
                poll_args["since_id"] = cursor
            if epoch:
                poll_args["epoch"] = epoch
            result, error = call_control("get_events", poll_args)
            if error is not None:
                log(f"resource watcher: get_events failed: {error}")
                _STOP_EVENT.wait(2.0)
                continue
            if result.get("epoch_changed"):
                epoch = str(result.get("epoch", ""))
                cursor = int(result.get("next_event_id", 0) or 0)
                continue
            epoch = str(result.get("epoch", epoch or ""))
            events = result.get("events", [])
            if isinstance(events, list) and events:
                cursor = int(result.get("next_event_id", cursor or 0) or 0)
                types = {
                    event.get("type")
                    for event in events
                    if isinstance(event, dict)
                }
                with _RESOURCE_LOCK:
                    subscribed = set(_RESOURCE_SUBSCRIPTIONS)
                uris: list[str] = []
                if "telegram://events" in subscribed:
                    uris.append("telegram://events")
                if "telegram://chats" in subscribed and types & {
                    "new_message",
                    "offline_message",
                    "message_deleted",
                    "chat_title_changed",
                }:
                    uris.append("telegram://chats")
                if "telegram://unread" in subscribed and types & {
                    "new_message",
                    "offline_message",
                    "message_deleted",
                    "read_outbox",
                }:
                    uris.append("telegram://unread")
                for uri in uris:
                    write_message(
                        {
                            "jsonrpc": "2.0",
                            "method": "notifications/resources/updated",
                            "params": {"uri": uri},
                        }
                    )
            elif result.get("next_event_id") is not None and cursor is None:
                cursor = int(result.get("next_event_id") or 0)
    finally:
        with _RESOURCE_LOCK:
            _RESOURCE_WATCHER_STARTED = False
            if _RESOURCE_SUBSCRIPTIONS and not _STOP_EVENT.is_set():
                _RESOURCE_WATCHER_STARTED = True
                threading.Thread(
                    target=_resource_events_watcher,
                    name="mcp-resource-watcher",
                    daemon=True,
                ).start()


PROMPTS: list[dict[str, Any]] = [
    {
        "name": "summarize_unread",
        "description": "Summarize unread Telegram chats and messages for the user.",
        "arguments": [
            {
                "name": "account_index",
                "description": "Optional account index from list_accounts.",
                "required": False,
            },
            {
                "name": "limit",
                "description": "Maximum unread chats to include (default 10).",
                "required": False,
            },
        ],
    },
    {
        "name": "draft_reply",
        "description": "Draft a reply to a message in a Telegram chat.",
        "arguments": [
            {
                "name": "chat",
                "description": "Chat id, @username or contact alias.",
                "required": True,
            },
            {
                "name": "message_id",
                "description": "Optional message id to reply to.",
                "required": False,
            },
            {
                "name": "tone",
                "description": "Optional desired tone, e.g. concise or friendly.",
                "required": False,
            },
        ],
    },
    {
        "name": "export_chat",
        "description": "Export recent chat history to JSON and summarize it.",
        "arguments": [
            {
                "name": "chat",
                "description": "Chat id, @username or contact alias.",
                "required": True,
            },
            {
                "name": "limit",
                "description": "Number of messages to include (default 50).",
                "required": False,
            },
        ],
    },
]


def handle_prompts_list(params: Any) -> dict[str, Any]:
    return {"prompts": PROMPTS}


def handle_prompts_get(params: Any) -> dict[str, Any]:
    if not isinstance(params, dict):
        raise ValueError("Invalid params: expected an object.")
    name = params.get("name")
    raw_args = params.get("arguments")
    if raw_args is None:
        raw_args = {}
    if not isinstance(raw_args, dict):
        raise ValueError("arguments must be an object.")
    if name == "summarize_unread":
        account = raw_args.get("account_index")
        limit = raw_args.get("limit", 10)
        account_hint = f" (account_index={account})" if account is not None else ""
        text = (
            f"Use list_unread_chats with limit={limit}{account_hint} to get unread chats, "
            "then read the latest messages in each with get_messages (fetch=false first). "
            "Summarize per chat: chat title, unread count, who wrote and the key points. "
            "Finish with a short prioritized action list. Do not send or modify anything."
        )
    elif name == "draft_reply":
        chat = raw_args.get("chat")
        if not isinstance(chat, str) or not chat.strip():
            raise ValueError("chat is required for prompt draft_reply.")
        message_id = raw_args.get("message_id")
        tone = raw_args.get("tone")
        target = (
            f"message_id={message_id}"
            if message_id is not None
            else "the latest messages"
        )
        tone_text = (
            f" in a {tone} tone"
            if isinstance(tone, str) and tone.strip()
            else ""
        )
        text = (
            f"Read the recent context of chat {chat!r} with get_messages or "
            f"get_message_context ({target}). Draft a reply{tone_text}. "
            "Show the draft to the user and wait for confirmation before calling "
            "send_message or reply_to_message."
        )
    elif name == "export_chat":
        chat = raw_args.get("chat")
        if not isinstance(chat, str) or not chat.strip():
            raise ValueError("chat is required for prompt export_chat.")
        limit = raw_args.get("limit", 50)
        text = (
            f"Call export_chat_history for chat {chat!r} with limit={limit} and "
            "a sensible output_path in the workspace, then read the exported "
            "messages and give a concise summary with dates, participants and "
            "key topics. Do not send or modify anything."
        )
    else:
        raise ValueError(f"Unknown prompt: {name}")
    description = next(
        (prompt["description"] for prompt in PROMPTS if prompt["name"] == name),
        "",
    )
    return {
        "description": description,
        "messages": [
            {
                "role": "user",
                "content": {"type": "text", "text": text},
            }
        ],
    }


def build_result(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def build_error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }


def handle_request(message: dict[str, Any]) -> dict[str, Any] | None:
    if message.get("jsonrpc") != "2.0":
        if "id" in message:
            return build_error(message.get("id"), -32600, 'Invalid Request: jsonrpc must be "2.0"')
        return None
    method = message.get("method")
    if not isinstance(method, str) or not method:
        if "id" in message:
            return build_error(message.get("id"), -32600, "Invalid Request: missing method")
        return None
    has_id = "id" in message
    request_id = message.get("id")
    # Notifications never get a response, including notifications/initialized.
    if not has_id or method.startswith("notifications/"):
        return None

    if method == "initialize":
        params = message.get("params")
        requested = params.get("protocolVersion") if isinstance(params, dict) else None
        version = requested if requested in SUPPORTED_PROTOCOL_VERSIONS else DEFAULT_PROTOCOL_VERSION
        return build_result(
            request_id,
            {
                "protocolVersion": version,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": True, "listChanged": False},
                    "prompts": {"listChanged": False},
                },
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "Tools for the locally running Telegram Desktop client of the "
                    "current user. The sidecar talks to Telegram Desktop over a "
                    "loopback control channel. Use get_status and list_accounts "
                    "first, then list_chats/list_unread_chats/get_chat_info "
                    "(fetch=true refreshes FullPeer info), get_messages/"
                    "search_messages/search_global_messages/get_pinned_messages, "
                    "and write tools such as send_message/reply_to_message/"
                    "send_contact/send_location/send_dice/send_poll/"
                    "send_todo_list/send_photo/send_document/send_voice/"
                    "send_existing_media/edit_message/delete_message/"
                    "delete_messages_bulk/forward_message/mark_chat_read/"
                    "mute_chat/unmute_chat/pin_chat/unpin_chat/set_draft/"
                    "clear_draft. Use get_media_info to inspect message media, "
                    "get_reaction_users to list who reacted, and get_send_status "
                    "with the send_id returned by send tools to check queued "
                    "sends. search_messages/search_global_messages support "
                    "content filters, date ranges and (for chat search) a sender "
                    "filter. Scheduled messages can be listed with "
                    "get_scheduled_messages, edited with edit_scheduled_message, "
                    "sent immediately with send_scheduled_now and removed with "
                    "delete_scheduled_message. For real-time events (new_message, "
                    "offline_message, message_edited, message_deleted, reaction, "
                    "read_outbox, poll_updated, pinned_changed, member_changed, "
                    "chat_title_changed, admin_changed) use get_event_cursor + "
                    "wait_for_events (or get_events); sync_offline_events emits "
                    "offline_message events for unread chats. wait_for_events "
                    "runs concurrently with other tools. MCP resources "
                    "(telegram://accounts, chats, unread, events) and prompts "
                    "(summarize_unread, draft_reply, export_chat) are also "
                    "available. Group read tools include get_chat_members/"
                    "get_invite_links/get_common_chats/list_forum_topics/"
                    "get_topic_messages; also get_draft, get_message_reads, "
                    "get_call_history, get_channel_stats, get_message_stats and "
                    "get_user_photos. Export and polling helpers plus contact "
                    "aliases live in the sidecar. Write tools act on the user's "
                    "real account; confirm with the user first."
                ),
            },
        )
    if method == "ping":
        return build_result(request_id, {})
    if method == "tools/list":
        return build_result(request_id, {"tools": EXPOSED_TOOLS})
    if method == "tools/call":
        return build_result(request_id, handle_tools_call(message.get("params")))
    if method == "resources/list":
        return build_result(request_id, handle_resources_list(message.get("params")))
    if method == "resources/templates/list":
        return build_result(
            request_id,
            handle_resources_templates_list(message.get("params")),
        )
    if method == "resources/read":
        try:
            return build_result(request_id, handle_resources_read(message.get("params")))
        except ValueError as error:
            return build_error(request_id, -32002, str(error))
    if method == "resources/subscribe":
        try:
            return build_result(
                request_id,
                handle_resources_subscribe(message.get("params")),
            )
        except ValueError as error:
            return build_error(request_id, -32602, str(error))
    if method == "resources/unsubscribe":
        try:
            return build_result(
                request_id,
                handle_resources_unsubscribe(message.get("params")),
            )
        except ValueError as error:
            return build_error(request_id, -32602, str(error))
    if method == "prompts/list":
        return build_result(request_id, handle_prompts_list(message.get("params")))
    if method == "prompts/get":
        try:
            return build_result(request_id, handle_prompts_get(message.get("params")))
        except ValueError as error:
            return build_error(request_id, -32602, str(error))
    return build_error(request_id, -32601, f"Method not found: {method}")


def write_message(message: Any) -> None:
    data = json.dumps(message, ensure_ascii=False, separators=(",", ":"))
    with _STDOUT_LOCK:
        try:
            sys.stdout.write(data + "\n")
            sys.stdout.flush()
        except (BrokenPipeError, ValueError):
            pass


def _process_message(message: Any) -> None:
    try:
        if isinstance(message, list):
            # JSON-RPC batch: emit responses for all requests in the batch.
            responses = []
            for item in message:
                if isinstance(item, dict):
                    response = handle_request(item)
                    if response is not None:
                        responses.append(response)
                else:
                    responses.append(build_error(None, -32600, "Invalid Request"))
            if responses:
                write_message(responses)
            return
        if not isinstance(message, dict):
            write_message(build_error(None, -32600, "Invalid Request"))
            return
        response = handle_request(message)
        if response is not None:
            write_message(response)
    except Exception as error:  # noqa: BLE001
        log(f"request processing failed: {error}")
        if isinstance(message, dict) and "id" in message:
            write_message(
                build_error(message.get("id"), -32603, f"Internal error: {error}")
            )


def _post_webhook(
    url: str,
    token: str,
    payload: dict[str, Any],
    secret: str = "",
) -> bool:
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if secret:
        signature = hmac.new(
            secret.encode("utf-8"),
            data,
            hashlib.sha256,
        ).hexdigest()
        headers["X-Telegram-Signature"] = f"sha256={signature}"
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            response.read()
        return True
    except Exception as error:  # noqa: BLE001
        log(f"webhook POST failed: {error}")
        return False


def _post_webhook_with_retry(
    url: str,
    token: str,
    payload: dict[str, Any],
    secret: str,
    attempts: int = 5,
) -> bool:
    delay = 1.0
    for attempt in range(1, attempts + 1):
        if _STOP_EVENT.is_set():
            return False
        if _post_webhook(url, token, payload, secret):
            return True
        if attempt < attempts:
            log(f"webhook retry {attempt}/{attempts - 1} in {delay:.0f}s")
            if _STOP_EVENT.wait(delay):
                return False
            delay = min(delay * 2.0, 30.0)
    return False


def _webhook_event_filter() -> set[str] | None:
    raw = os.environ.get("TDESKTOP_MCP_WEBHOOK_EVENTS", "").strip()
    if not raw:
        return None
    return {part.strip() for part in raw.split(",") if part.strip()}


def _webhook_loop() -> None:
    url = os.environ.get("TDESKTOP_MCP_WEBHOOK_URL", "").strip()
    token = os.environ.get("TDESKTOP_MCP_WEBHOOK_TOKEN", "").strip()
    secret = os.environ.get("TDESKTOP_MCP_WEBHOOK_SECRET", "").strip()
    event_filter = _webhook_event_filter()
    cursor: int | None = None
    epoch: str | None = None
    result, error = call_control("get_event_cursor", {})
    if error is None:
        cursor = int(result.get("head_event_id", 0) or 0)
        epoch = str(result.get("epoch", ""))
    else:
        log(f"webhook: get_event_cursor failed: {error}")
    while not _STOP_EVENT.is_set():
        poll_args: dict[str, Any] = {
            "timeout_ms": 10000,
            "limit": 100,
            "incoming_only": False,
        }
        if cursor is not None:
            poll_args["since_id"] = cursor
        if epoch:
            poll_args["epoch"] = epoch
        result, error = call_control("get_events", poll_args)
        if error is not None:
            log(f"webhook: get_events failed: {error}")
            _STOP_EVENT.wait(2.0)
            continue
        if result.get("epoch_changed"):
            new_epoch = str(result.get("epoch", ""))
            new_head = int(result.get("next_event_id", 0) or 0)
            payload = {
                "type": "epoch_changed",
                "epoch": new_epoch,
                "previous_epoch": epoch or "",
                "next_event_id": new_head,
            }
            if not _post_webhook_with_retry(url, token, payload, secret):
                _STOP_EVENT.wait(5.0)
                continue
            epoch = new_epoch
            if cursor is None or new_head < cursor:
                cursor = new_head
            continue
        epoch = str(result.get("epoch", epoch or ""))
        events = result.get("events", [])
        if not isinstance(events, list):
            events = []
        if events:
            next_id = int(result.get("next_event_id", cursor or 0) or 0)
            selected = [
                event
                for event in events
                if event_filter is None
                or (
                    isinstance(event, dict)
                    and event.get("type") in event_filter
                )
            ]
            filtered_out = len(events) - len(selected)
            if filtered_out:
                log(
                    f"webhook: skipped {filtered_out} event(s) not matching "
                    "TDESKTOP_MCP_WEBHOOK_EVENTS"
                )
            if not selected:
                cursor = next_id
                continue
            payload = {
                "events": selected,
                "count": len(selected),
                "filtered_out": filtered_out,
                "next_event_id": next_id,
                "epoch": epoch,
                "dropped_count": int(result.get("dropped_count", 0) or 0),
            }
            if _post_webhook_with_retry(url, token, payload, secret):
                cursor = next_id
            else:
                log("webhook: delivery failed after retries; keeping cursor")
                _STOP_EVENT.wait(5.0)
        elif result.get("next_event_id") is not None and cursor is None:
            cursor = int(result.get("next_event_id") or 0)


def main() -> int:
    # MCP stdio is UTF-8 JSON; the default Windows console code page
    # (e.g. cp1252) cannot encode emoji/symbols in tool schemas.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    log(
        f"started; control_url={control_url()} "
        f"token={'set' if control_token() else 'unset'} "
        f"tools={len(EXPOSED_TOOLS)}/{len(TOOLS)} "
        f"read_only={_env_flag('TDESKTOP_MCP_READ_ONLY')} "
        f"profile={_env_tool_profile()} "
        f"alias_file={alias_file_path()}"
    )
    webhook_url = os.environ.get("TDESKTOP_MCP_WEBHOOK_URL", "").strip()
    if webhook_url:
        log(f"webhook enabled: {webhook_url}")
        threading.Thread(
            target=_webhook_loop,
            name="mcp-webhook",
            daemon=True,
        ).start()
    executor = ThreadPoolExecutor(max_workers=16, thread_name_prefix="mcp-worker")
    try:
        for raw_line in sys.stdin.buffer:
            line = raw_line.strip()
            if not line:
                continue
            try:
                message = json.loads(line.decode("utf-8"))
            except Exception as error:  # noqa: BLE001
                write_message(build_error(None, -32700, f"Parse error: {error}"))
                continue
            executor.submit(_process_message, message)
    finally:
        _STOP_EVENT.set()
        executor.shutdown(wait=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
    except BrokenPipeError:
        sys.exit(0)
