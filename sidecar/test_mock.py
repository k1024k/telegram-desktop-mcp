#!/usr/bin/env python3
"""Offline tests for the telegram-mcp sidecar using a mock control server.

Starts an in-process mock HTTP control endpoint, launches the real sidecar as
a child process (same stdio protocol as an MCP client), and verifies tool
schemas, structuredContent, rich-text parsing, new tools, aliases, resources
and rate limiting. Requires no running Telegram Desktop instance.

Usage:
  python sidecar/test_mock.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from test_client import McpClient  # noqa: E402

TOKEN = "mocktoken"

NEW_TOOLS = [
    "vote_poll",
    "get_poll_results",
    "close_poll",
    "download_media",
    "forward_messages_bulk",
    "send_album",
    "translate_message",
    "list_archived_chats",
    "list_folders",
    "get_folder_chats",
    "list_stories",
    "edit_caption",
    "get_story",
    "download_story_media",
    "list_communities",
    "get_poll_voters",
    "get_story_views",
    "get_story_reactions",
    "join_chat",
    "leave_chat",
    "create_channel",
    "create_group",
    "add_chat_members",
    "remove_chat_member",
    "edit_chat_info",
    "export_invite_link",
    "get_channel_admin_log",
    "get_post_comments",
    "get_chat_settings",
    "get_join_requests",
    "get_invite_importers",
    "get_message_by_link",
    "get_sticker_sets",
    "search_stickers",
    "send_sticker",
    "get_message_views",
    "get_chat_boost_status",
    "get_sticker_set",
    "get_saved_gifs",
    "get_chat_boost_list",
    "create_forum_topic",
    "edit_forum_topic",
    "close_forum_topic",
    "reopen_forum_topic",
    "pin_forum_topic",
    "unpin_forum_topic",
    "update_profile",
    "update_username",
    "update_birthday",
    "set_profile_photo",
    "remove_profile_photo",
    "edit_invite_link",
    "revoke_invite_link",
    "set_chat_photo",
    "remove_chat_photo",
    "delete_invite_link",
    "delete_revoked_invite_links",
    "update_chat_settings",
    "get_chat_available_reactions",
    "get_forum_topics_by_id",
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
    "import_tdata_account",
    "phone_login_start",
    "phone_login_submit_code",
    "phone_login_resend_code",
    "phone_login_submit_password",
    "phone_login_cancel",
    "passkey_login_start",
    "passkey_login_poll",
    "passkey_login_submit_assertion",
    "passkey_login_submit_password",
    "passkey_login_cancel",
    "passkey_register_start",
    "passkey_register_submit",
    "passkey_list",
    "passkey_delete",
    "send_video",
    "send_animation",
    "send_audio",
    "send_video_note",
    "add_contact",
    "delete_contact",
    "send_story",
    "edit_message_media",
    "import_contacts",
    "delete_contacts",
    "list_my_stories",
    "delete_story",
    "edit_story",
    "get_story_albums",
    "get_story_album_stories",
    "create_story_album",
    "update_story_album",
    "delete_story_album",
    "reorder_story_albums",
    "set_chat_discussion",
    "unlink_chat_discussion",
    "get_active_sessions",
    "terminate_session",
    "terminate_other_sessions",
    "mark_chat_unread",
    "retract_vote",
    "toggle_todo_item",
    "get_bot_menu_button",
    "click_bot_button",
    "logout_account",
    "delete_account",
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
    "send_external_media",
    "send_live_location",
    "stop_live_location",
    "set_chat_notify_settings",
    "get_faved_stickers",
    "get_recent_stickers",
    "fave_sticker",
    "toggle_sticker_set",
    "save_gif",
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
    "search_sticker_sets",
    "get_featured_stickers",
    "save_recent_sticker",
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
    "switch_account",
    "promote_chat_member",
    "demote_chat_member",
    "set_chat_member_rank",
    "restrict_chat_member",
    "unban_chat_member",
    "get_chat_member",
    "set_chat_username",
    "clear_chat_history",
    "delete_chat",
    "migrate_chat_to_supergroup",
    "bulk_remove_members",
    "bulk_add_members",
    "bulk_restrict_members",
    "bulk_approve_join_requests",
    "export_channel_admin_log",
    "get_privacy_settings",
    "set_privacy_setting",
    "delete_dialog",
    "get_peer_photo",
    "download_user_photo",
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
    "download_sticker",
    "get_archived_stickers",
    "get_old_featured_stickers",
    "toggle_story_pinned",
    "toggle_story_pinned_to_top",
    "get_stories_by_id",
    "edit_close_friends",
]

PASSED = 0


def check(condition: bool, label: str) -> None:
    global PASSED
    if not condition:
        raise AssertionError(f"FAILED: {label}")
    PASSED += 1
    print(f"[PASS] {label}")


class MockState:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.lock = threading.Lock()

    def record(self, command: str, args: dict[str, Any]) -> None:
        with self.lock:
            self.calls.append((command, args))

    def last_call(self, command: str) -> dict[str, Any] | None:
        with self.lock:
            for name, args in reversed(self.calls):
                if name == command:
                    return args
        return None

    def respond(self, command: str, args: dict[str, Any]) -> dict[str, Any]:
        if command == "get_status":
            return {"app": "Telegram Desktop", "version": "mock-1.0"}
        if command == "list_chats":
            return {
                "chats": [],
                "count": 0,
                "total": 0,
                "has_more": False,
                "chats_loaded": True,
            }
        if command == "get_chat_info":
            return {
                "chat_id": args.get("chat"),
                "title": "Mock Chat",
                "type": "user",
                "username": "",
            }
        if command == "get_chat_members":
            return {
                "chat_id": args.get("chat"),
                "filter": args.get("filter", "recent"),
                "members": [{"user_id": "1", "type": "member", "name": "Mock User"}],
                "count": 1,
                "total": 1,
            }
        if command == "list_archived_chats":
            return {
                "chats": [],
                "count": 0,
                "total": 0,
                "has_more": False,
                "chats_loaded": True,
            }
        if command == "list_folders":
            return {
                "folders": [
                    {"folder_id": 0, "title": "", "is_default": True},
                    {"folder_id": 2, "title": "Work", "is_default": False, "rules": ["groups"]},
                ],
                "count": 2,
                "loaded": True,
            }
        if command == "get_folder_chats":
            return {
                "folder_id": args.get("folder_id"),
                "title": "Work",
                "chats": [],
                "count": 0,
                "total": 0,
                "has_more": False,
                "chats_loaded": True,
            }
        if command == "list_stories":
            return {
                "sources": [],
                "count": 0,
                "known": True,
                "include_hidden": bool(args.get("include_hidden", False)),
            }
        if command == "edit_caption":
            return {
                "chat_id": args.get("chat"),
                "message_id": args.get("message_id"),
                "edited": True,
                "caption": args.get("caption"),
            }
        if command == "get_story":
            return {
                "chat_id": args.get("chat"),
                "story_id": args.get("story_id"),
                "caption": "mock story",
                "media": {"type": "photo", "photo_id": "1"},
            }
        if command == "download_story_media":
            return {
                "chat_id": args.get("chat"),
                "story_id": args.get("story_id"),
                "path": args.get("output_path"),
                "size": 321,
                "media_type": "photo",
                "photo_id": "1",
            }
        if command == "list_communities":
            return {
                "communities": [
                    {"chat_id": "1", "title": "Mock Community", "linked_peers": []}
                ],
                "count": 1,
            }
        if command == "get_poll_voters":
            return {
                "chat_id": args.get("chat"),
                "message_id": args.get("message_id"),
                "votes": [{"peer_id": "42", "kind": "vote", "option": "0"}],
                "count": 1,
                "total": 1,
            }
        if command == "get_story_views":
            return {
                "chat_id": args.get("chat"),
                "story_id": args.get("story_id"),
                "views": [{"kind": "view", "peer_id": "42"}],
                "count": 1,
                "total": 1,
                "views_count": 1,
            }
        if command == "get_story_reactions":
            return {
                "chat_id": args.get("chat"),
                "story_id": args.get("story_id"),
                "reactions": [{"kind": "reaction", "peer_id": "42", "emoji": "❤"}],
                "count": 1,
                "total": 1,
            }
        if command == "join_chat":
            return {
                "joined": True,
                "chat_id": "99",
                "title": "Mock Channel",
                "type": "channel",
                "username": "mockchannel",
            }
        if command == "leave_chat":
            return {
                "left": True,
                "chat_id": args.get("chat"),
                "title": "Mock Channel",
                "type": "channel",
            }
        if command == "create_group":
            return {
                "created": True,
                "chat_id": "123456789",
                "chat_id_bare": "5",
                "title": args.get("title"),
                "kind": "group",
                "members_count": len(args.get("members") or []) + 1,
                "requested_member_ids": ["42"],
            }
        if command == "add_chat_members":
            return {
                "added": True,
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "type": "group",
                "requested_user_ids": ["42"],
                "count": 1,
            }
        if command == "remove_chat_member":
            return {
                "removed": True,
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "type": "group",
                "user_id": str(args.get("user")),
                "user_name": "Mock User",
            }
        if command == "edit_chat_info":
            return {
                "edited": True,
                "chat_id": args.get("chat"),
                "title": args.get("title", "Mock Group"),
                "about": args.get("about", ""),
                "title_updated": "title" in args,
                "about_updated": "about" in args,
            }
        if command == "export_invite_link":
            return {
                "exported": True,
                "chat_id": args.get("chat"),
                "link": "https://t.me/+mockexport",
                "admin_id": "1",
                "date": 1700000000,
                "request_needed": args.get("request_needed", False),
                "permanent": True,
                "revoked": False,
            }
        if command == "get_chat_settings":
            return {
                "chat_id": args.get("chat"),
                "type": "group",
                "title": "Mock Group",
                "slowmode_seconds": 0,
                "default_restrictions": ["send_stickers"],
                "admin_rights": ["change_info"],
            }
        if command == "get_join_requests":
            return {
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "requested_only": True,
                "requests": [
                    {"user_id": "42", "name": "Mock User", "date": 1}
                ],
                "count": 1,
                "total": 1,
                "limit": 20,
                "has_more": False,
            }
        if command == "get_invite_importers":
            return {
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "requested_only": False,
                "importers": [
                    {"user_id": "42", "name": "Mock User", "date": 1}
                ],
                "count": 1,
                "total": 1,
                "limit": 20,
                "has_more": False,
            }
        if command == "get_message_by_link":
            return {
                "link": args.get("link"),
                "chat_id": "99",
                "title": "Mock Channel",
                "type": "channel",
                "username": "mockchannel",
                "message_id": 5,
                "message": {"message_id": 5, "text": "mock"},
            }
        if command == "get_sticker_sets":
            return {
                "type": args.get("type", "stickers"),
                "sets": [
                    {
                        "set_id": "1",
                        "short_name": "MockPack",
                        "title": "Mock Pack",
                        "count": 2,
                        "stickers": [
                            {"index": 0, "document_id": "777", "emoji": "🙂", "format": "webp"}
                        ],
                    }
                ],
                "count": 1,
                "total": 1,
            }
        if command == "search_stickers":
            if args.get("emoticon") or args.get("emojis"):
                return {
                    "query": args.get("query", ""),
                    "emoticon": args.get("emoticon", ""),
                    "emojis": args.get("emojis", False),
                    "stickers": [
                        {
                            "index": 0,
                            "document_id": "999",
                            "emoji": "😺",
                            "format": "webp",
                        }
                    ],
                    "count": 1,
                }
            return {
                "query": args.get("query"),
                "sets": [
                    {
                        "set_id": "2",
                        "short_name": "FoundPack",
                        "title": "Found Pack",
                        "count": 3,
                    }
                ],
                "count": 1,
                "total": 1,
            }
        if command == "send_sticker":
            return {
                "chat_id": args.get("chat"),
                "sent": True,
                "kind": "sticker",
                "message_id": 501,
            }
        if command == "get_message_views":
            return {
                "chat_id": args.get("chat"),
                "title": "Mock Channel",
                "increment": args.get("increment", False),
                "views": [{"message_id": 5, "views": 10, "forwards": 2, "replies": 1}],
                "count": 1,
            }
        if command == "get_topic_messages":
            return {
                "chat_id": args.get("chat"),
                "topic_id": args.get("topic_id", 1),
                "message_id": args.get("message_id"),
                "messages": [{"message_id": 1, "text": "topic"}],
                "count": 1,
                "total": 1,
            }
        if command == "get_chat_boost_status":
            return {
                "chat_id": args.get("chat"),
                "title": "Mock Channel",
                "level": 1,
                "current_level_boosts": 2,
                "boosts": 2,
                "boost_url": "https://t.me/boost/mockchannel",
                "my_boost": False,
            }
        if command == "get_sticker_set":
            return {
                "set_id": "1",
                "short_name": args.get("set"),
                "title": "Mock Pack",
                "count": 2,
                "stickers": [
                    {"index": 0, "document_id": "777", "emoji": "🙂", "format": "webp"}
                ],
                "stickers_loaded": 2,
            }
        if command == "get_saved_gifs":
            return {
                "gifs": [
                    {
                        "document_id": "888",
                        "mime_type": "video/mp4",
                        "width": 320,
                        "height": 240,
                        "size": 1024,
                    }
                ],
                "count": 1,
                "total": 1,
                "offset": 0,
                "limit": 50,
            }
        if command == "get_chat_boost_list":
            return {
                "chat_id": args.get("chat"),
                "title": "Mock Channel",
                "gifts": args.get("gifts", False),
                "boosts": [
                    {
                        "id": "b1",
                        "user_id": "42",
                        "date": 1,
                        "expires": 2,
                        "gift": False,
                        "giveaway": False,
                        "unclaimed": False,
                    }
                ],
                "count": 1,
                "total": 1,
                "has_more": False,
            }
        if command == "create_forum_topic":
            return {
                "created": True,
                "chat_id": args.get("chat"),
                "topic_id": 77,
                "title": args.get("title"),
                "icon_color": args.get("icon_color", 0),
            }
        if command == "edit_forum_topic":
            return {
                "edited": True,
                "chat_id": args.get("chat"),
                "topic_id": args.get("topic_id"),
                "title": args.get("title"),
            }
        if command in ("close_forum_topic", "reopen_forum_topic"):
            return {
                "updated": True,
                "chat_id": args.get("chat"),
                "topic_id": args.get("topic_id"),
                "closed": command == "close_forum_topic",
            }
        if command in ("pin_forum_topic", "unpin_forum_topic"):
            return {
                "updated": True,
                "chat_id": args.get("chat"),
                "topic_id": args.get("topic_id"),
                "pinned": command == "pin_forum_topic",
            }
        if command in ("update_profile", "update_username", "update_birthday"):
            return {
                "updated": True,
                "user_id": "42",
                "first_name": args.get("first_name", "Mock"),
                "last_name": args.get("last_name", "User"),
                "name": "Mock User",
                "username": args.get("username", "mockuser"),
                "about": args.get("about", "bio"),
            }
        if command == "set_profile_photo":
            return {
                "updated": True,
                "photo_id": str(args.get("photo_id", "777")),
                "user_id": "42",
            }
        if command == "remove_profile_photo":
            return {"removed": True, "user_id": "42"}
        if command == "edit_invite_link":
            return {
                "edited": True,
                "chat_id": args.get("chat"),
                "link": args.get("link"),
                "title": args.get("title", "Edited"),
                "usage_limit": args.get("usage_limit"),
                "revoked": False,
            }
        if command == "revoke_invite_link":
            return {
                "revoked": True,
                "chat_id": args.get("chat"),
                "link": args.get("link"),
            }
        if command == "set_chat_photo":
            return {
                "updated": True,
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "type": "group",
                "photo_id": "777",
            }
        if command == "remove_chat_photo":
            return {
                "removed": True,
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "type": "group",
            }
        if command == "delete_invite_link":
            return {
                "deleted": True,
                "chat_id": args.get("chat"),
                "link": args.get("link"),
            }
        if command == "delete_revoked_invite_links":
            return {
                "deleted": True,
                "chat_id": args.get("chat"),
                "admin_id": "42",
            }
        if command == "update_chat_settings":
            return {
                "updated": True,
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "type": "group",
                "slow_mode_seconds": args.get("slow_mode_seconds", 0),
                "forum": args.get("forum", False),
            }
        if command == "get_chat_available_reactions":
            return {
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "type": "group",
                "mode": "some",
                "max_count": 3,
                "paid_enabled": False,
                "reactions": [{"emoji": "❤"}],
                "count": 1,
            }
        if command == "get_forum_topics_by_id":
            return {
                "chat_id": args.get("chat"),
                "topics": [{"topic_id": 7, "title": "Topic"}],
                "count": 1,
                "total": 1,
            }
        if command in ("approve_join_request", "decline_join_request"):
            return {
                "approved": command == "approve_join_request",
                "declined": command == "decline_join_request",
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "type": "group",
                "user_id": "42",
                "user_name": "Mock User",
            }
        if command == "set_chat_available_reactions":
            return {
                "updated": True,
                "chat_id": args.get("chat"),
                "title": "Mock Group",
                "type": "group",
                "mode": args.get("mode"),
                "reactions_limit": args.get("reactions_limit", 0),
                "paid_enabled": args.get("paid_enabled", False),
                "reactions": args.get("reactions", []),
                "count": len(args.get("reactions") or []),
            }
        if command == "delete_forum_topic":
            return {
                "deleted": True,
                "chat_id": args.get("chat"),
                "topic_id": args.get("topic_id"),
            }
        if command == "reorder_pinned_forum_topics":
            return {
                "updated": True,
                "chat_id": args.get("chat"),
                "topic_ids": args.get("topic_ids", []),
                "count": len(args.get("topic_ids") or []),
                "force": args.get("force", True),
            }
        if command in ("qr_login_start", "qr_login_poll"):
            return {
                "status": "pending",
                "account_index": 10,
                "token": "bW9ja3Rva2Vu",
                "qr_link": "tg://login?token=bW9ja3Rva2Vu",
                "expires_at": 2000000000,
                "expires_in": 30,
            }
        if command == "qr_login_submit_password":
            return {
                "status": "success",
                "user_id": "42",
                "user_name": "Mock User",
                "user_username": "mockuser",
                "user": {
                    "user_id": "42",
                    "first_name": "Mock",
                    "last_name": "User",
                    "name": "Mock User",
                    "username": "mockuser",
                },
                "duplicate": False,
                "account_index": 10,
            }
        if command == "qr_login_cancel":
            return {"cancelled": True, "account_index": 10}
        if command in ("phone_login_start", "phone_login_resend_code"):
            return {
                "status": "code_sent",
                "method": "phone",
                "account_index": 10,
                "phone": "905551234567",
                "code_type": "app",
                "code_length": 5,
                "next_type": "sms",
                "timeout": 60,
            }
        if command == "phone_login_submit_code":
            return {
                "status": "password_needed",
                "method": "phone",
                "account_index": 10,
                "has_password": True,
                "hint": "hint",
            }
        if command == "phone_login_submit_password":
            return {
                "status": "success",
                "method": "phone",
                "user_id": "42",
                "user_name": "Mock User",
                "user_username": "mockuser",
                "user": {"user_id": "42", "name": "Mock User"},
                "duplicate": False,
                "account_index": 10,
            }
        if command == "phone_login_cancel":
            return {"cancelled": True, "account_index": 10}
        if command == "passkey_login_start":
            return {
                "status": "options_ready",
                "method": "passkey",
                "account_index": 10,
                "challenge": "Y2hhbGxlbmdl",
                "rp_id": "telegram.org",
                "timeout": 60000,
                "user_verification": "preferred",
                "allow_credentials": [
                    {"id": "Y3JlZGVudGlhbA", "type": "public-key"}
                ],
            }
        if command == "passkey_login_poll":
            return {
                "status": "waiting_for_authenticator",
                "method": "passkey",
                "account_index": 10,
            }
        if command in (
            "passkey_login_submit_assertion",
            "passkey_login_submit_password",
        ):
            return {
                "status": "success",
                "method": "passkey",
                "user_id": "42",
                "user_name": "Mock User",
                "user_username": "mockuser",
                "user": {"user_id": "42", "name": "Mock User"},
                "duplicate": False,
                "account_index": 10,
            }
        if command == "passkey_login_cancel":
            return {"cancelled": True, "account_index": 10}
        if command == "passkey_register_start":
            return {
                "status": "options_ready",
                "method": "passkey_register",
                "account_index": 0,
                "challenge": "cmVnY2hhbGxlbmdl",
                "rp_id": "telegram.org",
                "rp_name": "Telegram",
                "user_handle": "2:42",
                "user_id": "Mjo0Mg",
                "user_name": "mockuser",
                "user_display_name": "Mock User",
                "timeout": 60000,
                "pub_key_cred_params": [{"type": "public-key", "alg": -7}],
                "options_json": "{}",
            }
        if command == "passkey_register_submit":
            return {
                "registered": True,
                "account_index": 0,
                "id": "Y3JlZGVudGlhbA",
                "name": "Mock Passkey",
                "date": 1797810000,
            }
        if command == "passkey_list":
            return {
                "account_index": 0,
                "count": 1,
                "passkeys": [
                    {
                        "id": "Y3JlZGVudGlhbA",
                        "name": "Mock Passkey",
                        "date": 1797810000,
                    }
                ],
            }
        if command == "passkey_delete":
            return {
                "deleted": True,
                "id": args.get("id"),
                "account_index": 0,
            }
        if command == "import_tdata_account":
            return {
                "tdata_path": "C:/mock/tdata/",
                "data_name": "data",
                "accounts_found": 1,
                "imported": [
                    {
                        "source_index": 0,
                        "account_index": 11,
                        "user_id": "42",
                        "main_dc_id": 2,
                        "keys": 1,
                        "environment": "production",
                        "verified": True,
                    }
                ],
                "skipped": [],
                "failed": [],
                "imported_count": 1,
            }
        if command == "qr_login_accept":
            return {
                "accepted": True,
                "authorization": {
                    "current": True,
                    "official_app": False,
                    "device_model": "Mock Device",
                    "platform": "Mock Platform",
                    "system_version": "1.0",
                    "api_id": 1,
                    "app_name": "Mock App",
                    "app_version": "1.0",
                    "date_created": 1,
                    "date_active": 1,
                    "ip": "127.0.0.1",
                    "country": "US",
                },
            }
        if command == "create_channel":
            return {
                "created": True,
                "chat_id": "99",
                "title": args.get("title"),
                "kind": args.get("type", "broadcast"),
                "invite_link": "https://t.me/+mockhash",
            }
        if command == "get_channel_admin_log":
            return {
                "chat_id": args.get("chat"),
                "events": [
                    {
                        "event_id": "1",
                        "date": 1,
                        "user_id": "1",
                        "action": {"type": "change_title", "new_value": "New"},
                    }
                ],
                "count": 1,
                "next_max_id": "1",
            }
        if command == "get_post_comments":
            return {
                "chat_id": args.get("chat"),
                "message_id": args.get("message_id"),
                "messages": [{"message_id": 2, "text": "comment"}],
                "count": 1,
                "total": 1,
            }
        if command == "send_message":
            return {
                "chat_id": args.get("chat"),
                "sent": True,
                "send_id": "1",
            }
        if command == "get_messages":
            return {
                "chat_id": args.get("chat"),
                "messages": [],
                "count": 0,
                "incomplete": False,
            }
        if command == "mark_chat_read":
            return {
                "chat_id": args.get("chat"),
                "marked": True,
            }
        if command == "get_events":
            return {
                "events": [],
                "count": 0,
                "has_more": False,
                "head_event_id": 0,
                "oldest_event_id": 0,
                "dropped_count": 0,
                "epoch": "mock-epoch",
                "timed_out": False,
            }
        if command == "download_media":
            return {
                "chat_id": args.get("chat"),
                "message_id": args.get("message_id"),
                "path": args.get("output_path"),
                "size": 123,
                "media_type": "document",
                "file_name": "mock.bin",
            }
        if command == "get_archived_stickers":
            return {
                "echo": command,
                "sets": [],
                "count": 0,
                "total": 0,
                "offset_id": str(args.get("offset_id", "0")),
                "limit": args.get("limit", 30),
                "masks": bool(args.get("masks", False)),
                "stickers_per_set": args.get("stickers_per_set", 0),
            }
        if command == "get_old_featured_stickers":
            return {
                "echo": command,
                "sets": [],
                "count": 0,
                "total": 0,
                "count_total": 0,
                "hash": "0",
                "premium": False,
                "unread": [],
                "offset": args.get("offset", 0),
                "limit": args.get("limit", 50),
                "stickers_per_set": args.get("stickers_per_set", 0),
            }
        if command == "toggle_story_pinned":
            return {
                "echo": command,
                "updated": True,
                "chat_id": str(args.get("chat", "1")),
                "pinned": bool(args.get("pinned")),
                "story_ids": [1],
                "count": 1,
            }
        if command == "toggle_story_pinned_to_top":
            return {
                "echo": command,
                "updated": True,
                "chat_id": str(args.get("chat", "1")),
                "pinned": bool(args.get("pinned")),
                "story_ids": [1],
                "pinned_to_top": [1],
                "count": 1,
            }
        if command == "get_stories_by_id":
            return {
                "echo": command,
                "chat_id": str(args.get("chat")),
                "title": "Mock Chat",
                "stories": [{"chat_id": str(args.get("chat")), "story_id": 1}],
                "count": 1,
                "missing_ids": [],
                "missing_count": 0,
            }
        if command == "edit_close_friends":
            return {
                "echo": command,
                "updated": True,
                "users": [
                    {"user_id": str(user), "name": "Mock User", "username": ""}
                    for user in args.get("users", [])
                ],
                "count": len(args.get("users", [])),
            }
        if command == "download_sticker":
            if args.get("thumb"):
                return {
                    "document_id": str(args.get("document_id")),
                    "path": args.get("output_path"),
                    "size": 456,
                    "thumb": True,
                    "format": "png",
                    "mime": "image/png",
                    "width": 128,
                    "height": 128,
                    "source_format": "tgs",
                }
            return {
                "document_id": str(args.get("document_id")),
                "path": args.get("output_path"),
                "size": 789,
                "media_type": "document",
                "format": "tgs",
                "mime": "application/x-tgsticker",
                "width": 512,
                "height": 512,
                "file_name": "",
                "thumb": False,
            }
        if command == "vote_poll":
            return {
                "chat_id": args.get("chat"),
                "message_id": args.get("message_id"),
                "voted": True,
                "poll": {"question": "Q", "options": []},
            }
        if command == "get_poll_results":
            return {
                "chat_id": args.get("chat"),
                "message_id": args.get("message_id"),
                "poll": {"question": "Q", "options": []},
            }
        if command == "close_poll":
            return {
                "chat_id": args.get("chat"),
                "message_id": args.get("message_id"),
                "closed": True,
            }
        if command == "translate_message":
            return {
                "to_lang": args.get("to_lang"),
                "translations": ["Hola"],
                "text": "Hola",
                "count": 1,
            }
        if command == "send_album":
            return {
                "chat_id": args.get("chat"),
                "sent": True,
                "kind": "album",
                "message_ids": [1, 2],
                "count": 2,
            }
        if command == "forward_messages_bulk":
            return {
                "from_chat_id": args.get("from_chat"),
                "to_chat_id": args.get("to_chat"),
                "message_ids": [1],
                "forwarded": True,
                "count": 1,
            }
        if command in ("send_video", "send_animation", "send_audio", "send_video_note"):
            return {
                "chat_id": args.get("chat"),
                "sent": True,
                "kind": command[5:],
                "message_ids": [1],
                "count": 1,
                "send_id": "1",
            }
        if command == "forward_message":
            return {
                "from_chat_id": args.get("from_chat"),
                "to_chat_id": args.get("to_chat"),
                "source_message_id": args.get("message_id"),
                "message_ids": [1],
                "forwarded": True,
            }
        if command == "add_contact":
            return {
                "added": True,
                "mode": "user" if args.get("user") else "phone",
                "user_id": "42",
                "user_name": "Mock User",
                "was_contact": False,
            }
        if command == "delete_contact":
            return {
                "deleted": True,
                "was_contact": True,
                "user_id": "42",
                "user_name": "Mock User",
            }
        if command == "send_story":
            return {
                "sent": True,
                "kind": "story",
                "story_id": 7,
                "expires_at": 2000000000,
                "media": "photo",
                "pinned": args.get("pinned", True),
                "no_forwards": args.get("no_forwards", False),
                "period": args.get("period", 86400),
            }
        if command == "edit_message_media":
            return {
                "edited": True,
                "kind": "media",
                "media_type": "photo",
                "chat_id": args.get("chat"),
                "message_id": args.get("message_id"),
            }
        if command == "import_contacts":
            contacts = args.get("contacts") or []
            return {
                "imported_count": len(contacts),
                "imported": [
                    {
                        "index": i,
                        "phone": item.get("phone"),
                        "first_name": item.get("first_name"),
                        "last_name": item.get("last_name", ""),
                        "user_id": str(100 + i),
                        "user_name": item.get("first_name"),
                    }
                    for i, item in enumerate(contacts)
                    if isinstance(item, dict)
                ],
                "retry_contacts": [],
                "not_imported": [],
                "total": len(contacts),
            }
        if command == "delete_contacts":
            count = len(args.get("users") or args.get("phones") or [])
            return {"deleted_count": count, "deleted": []}
        if command == "list_my_stories":
            return {
                "chat_id": "1",
                "title": "Mock User",
                "stories": [{"story_id": 7, "date": 1, "expires": 2}],
                "count": 1,
                "sources_known": True,
            }
        if command == "delete_story":
            ids = args.get("story_ids") or [args.get("story_id")]
            return {
                "deleted": True,
                "chat_id": args.get("chat", "1"),
                "story_ids": ids,
                "count": len(ids),
            }
        if command == "edit_story":
            return {
                "edited": True,
                "chat_id": args.get("chat", "1"),
                "story_id": args.get("story_id"),
                "caption": args.get("caption", ""),
                "privacy": args.get("privacy", ""),
            }
        if command == "switch_account":
            return {
                "switched": True,
                "already_active": False,
                "active_account_index": args.get("account_index", 0),
                "user_id": "42",
                "name": "Mock User",
            }
        return {"echo": command, "args": args}


class MockHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send(self, code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send(200, {"ok": True, "service": "mock-control"})
        else:
            self._send(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/control":
            self._send(404, {"ok": False, "error": "not found"})
            return
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self._send(401, {"ok": False, "error": "unauthorized"})
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:  # noqa: BLE001
            self._send(400, {"ok": False, "error": "bad json"})
            return
        command = body.get("command", "")
        args = body.get("args") or {}
        state: MockState = self.server.mock_state  # type: ignore[attr-defined]
        state.record(command, args)
        self._send(200, {"ok": True, "result": state.respond(command, args)})


def initialize(client: McpClient) -> None:
    response = client.request(
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "mock-test", "version": "0.1.0"},
        },
    )
    assert "result" in response, response
    client.notify("notifications/initialized")


def call(client: McpClient, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    response = client.request(
        "tools/call",
        {"name": name, "arguments": arguments or {}},
    )
    assert "result" in response, response
    return response["result"]


def ok_result(client: McpClient, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    result = call(client, name, arguments)
    assert result.get("isError") is False, f"{name}: {result}"
    assert isinstance(result.get("structuredContent"), dict), result
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"]
    return result["structuredContent"]


def error_result(client: McpClient, name: str, arguments: dict[str, Any], needle: str) -> None:
    result = call(client, name, arguments)
    check(result.get("isError") is True, f"{name} returns isError for invalid input")
    text = result["content"][0]["text"]
    check(needle in text, f"{name} error mentions {needle!r}: {text}")
    check(result.get("structuredContent", {}).get("error") == text, f"{name} structuredContent.error matches")


def set_base_env(port: int, tmp: str) -> None:
    for key in (
        "TDESKTOP_MCP_RATE_LIMIT",
        "TDESKTOP_MCP_WRITE_RATE_LIMIT",
        "TDESKTOP_MCP_DEBUG",
        "TDESKTOP_MCP_READ_ONLY",
        "TDESKTOP_MCP_ENABLE_TOOLS",
        "TDESKTOP_MCP_DISABLE_TOOLS",
        "TDESKTOP_MCP_PROFILE",
    ):
        os.environ.pop(key, None)
    os.environ["TDESKTOP_CONTROL_URL"] = f"http://127.0.0.1:{port}/control"
    os.environ["TDESKTOP_MCP_TOKEN"] = TOKEN
    os.environ["TDESKTOP_CONTROL_PORT_FILE"] = os.path.join(tmp, "control_server.json")


def run_tests(client: McpClient, state: MockState, tmp: str) -> None:
    # 1. tools/list schema coverage
    tools_response = client.request("tools/list", {})
    tools = tools_response["result"]["tools"]
    names = [tool["name"] for tool in tools]
    check(len(tools) == 336, f"tools/list exposes 336 tools (got {len(tools)})")
    for name in NEW_TOOLS:
        check(name in names, f"tools/list includes {name}")
    check(
        all(isinstance(tool.get("outputSchema"), dict) for tool in tools),
        "every tool has outputSchema",
    )
    check(
        all(
            all(
                key in tool.get("annotations", {})
                for key in ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")
            )
            for tool in tools
        ),
        "every tool has all four annotation hints",
    )
    by_name = {tool["name"]: tool for tool in tools}
    check(
        "photo_id" in by_name["send_existing_media"]["inputSchema"]["properties"],
        "send_existing_media accepts photo_id",
    )
    for tool_name in ("send_photo", "send_document", "send_album", "send_video", "send_animation"):
        check(
            "spoiler" in by_name[tool_name]["inputSchema"]["properties"],
            f"{tool_name} accepts spoiler",
        )
    check(
        "caption" in by_name["send_voice"]["inputSchema"]["properties"],
        "send_voice accepts caption",
    )
    for tool_name in ("send_video", "send_animation", "send_audio", "send_video_note"):
        check(tool_name in names, f"tools/list includes {tool_name}")
    for venue_key in ("title", "address", "provider", "venue_id", "venue_type"):
        check(
            venue_key in by_name["send_location"]["inputSchema"]["properties"],
            f"send_location accepts {venue_key}",
        )
    for forward_key in ("silent", "schedule_date"):
        check(
            forward_key in by_name["forward_message"]["inputSchema"]["properties"],
            f"forward_message accepts {forward_key}",
        )
    for poll_key in ("photo", "media", "solution_media"):
        check(
            poll_key in by_name["send_poll"]["inputSchema"]["properties"],
            f"send_poll accepts {poll_key}",
        )
    for media_key in ("photo_id", "document_id", "media_message_id", "media_chat"):
        check(
            media_key in by_name["edit_message_media"]["inputSchema"]["properties"],
            f"edit_message_media accepts {media_key}",
        )
    for tool_name in (
        "send_story",
        "edit_message_media",
        "import_contacts",
        "delete_contacts",
        "list_my_stories",
        "delete_story",
        "edit_story",
        "switch_account",
    ):
        check(tool_name in names, f"tools/list includes {tool_name}")
    for story_key in ("allow_users", "exclude_users"):
        check(
            story_key in by_name["send_story"]["inputSchema"]["properties"],
            f"send_story accepts {story_key}",
        )
        check(
            story_key in by_name["edit_story"]["inputSchema"]["properties"],
            f"edit_story accepts {story_key}",
        )
    check(
        "selected" in by_name["send_story"]["inputSchema"]["properties"]["privacy"]["enum"],
        "send_story privacy supports selected",
    )
    check(
        "selected" in by_name["edit_story"]["inputSchema"]["properties"]["privacy"]["enum"],
        "edit_story privacy supports selected",
    )
    check(
        by_name["download_media"]["annotations"]["readOnlyHint"] is False,
        "download_media is marked as non-read-only",
    )
    check(
        by_name["download_sticker"]["annotations"]["readOnlyHint"] is False
        and by_name["download_sticker"]["annotations"]["destructiveHint"] is False,
        "download_sticker is marked as non-read-only, non-destructive",
    )
    check(
        "thumb" in by_name["download_sticker"]["inputSchema"]["properties"],
        "download_sticker accepts thumb",
    )
    for key in ("rights", "rank"):
        check(
            key in by_name["promote_chat_member"]["inputSchema"]["properties"],
            f"promote_chat_member accepts {key}",
        )
    for key in ("restrictions", "until_date"):
        check(
            key in by_name["restrict_chat_member"]["inputSchema"]["properties"],
            f"restrict_chat_member accepts {key}",
        )
    check(
        "link" in by_name["get_join_requests"]["inputSchema"]["properties"],
        "get_join_requests accepts link",
    )
    check(
        "events_filter" in by_name["get_channel_admin_log"]["inputSchema"]["properties"],
        "get_channel_admin_log accepts events_filter",
    )
    for tool_name in (
        "bulk_remove_members",
        "bulk_restrict_members",
        "bulk_approve_join_requests",
    ):
        props = by_name[tool_name]["inputSchema"]["properties"]
        check(
            "dry_run" in props and "delay_ms" in props and "limit" in props,
            f"{tool_name} supports dry_run/delay_ms/limit",
        )
    check(
        "members" in by_name["bulk_add_members"]["inputSchema"]["properties"],
        "bulk_add_members accepts members",
    )
    check(
        "output_path" in by_name["export_channel_admin_log"]["inputSchema"]["properties"],
        "export_channel_admin_log accepts output_path",
    )
    check(
        "key" in by_name["get_privacy_settings"]["inputSchema"]["properties"],
        "get_privacy_settings accepts key",
    )
    privacy_props = by_name["set_privacy_setting"]["inputSchema"]["properties"]
    for privacy_key in ("key", "option", "allow_users", "exclude_users"):
        check(
            privacy_key in privacy_props,
            f"set_privacy_setting accepts {privacy_key}",
        )
    check(
        "profile_photo" in privacy_props["key"]["enum"]
        and "nobody" in privacy_props["option"]["enum"],
        "set_privacy_setting schema lists profile_photo and options",
    )
    check(
        "chat" in by_name["delete_dialog"]["inputSchema"]["properties"],
        "delete_dialog accepts chat",
    )
    peer_photo_props = by_name["get_peer_photo"]["inputSchema"]["properties"]
    for peer_photo_key in ("chat", "output_path", "overwrite"):
        check(
            peer_photo_key in peer_photo_props,
            f"get_peer_photo accepts {peer_photo_key}",
        )
    check(
        by_name["get_peer_photo"]["annotations"]["readOnlyHint"] is False,
        "get_peer_photo is marked as non-read-only",
    )
    user_photo_props = by_name["download_user_photo"]["inputSchema"]["properties"]
    for user_photo_key in ("photo_id", "user", "output_path", "overwrite"):
        check(
            user_photo_key in user_photo_props,
            f"download_user_photo accepts {user_photo_key}",
        )
    check(
        by_name["download_user_photo"]["inputSchema"]["required"] == ["photo_id", "output_path"],
        "download_user_photo requires photo_id and output_path",
    )
    check(
        by_name["download_user_photo"]["annotations"]["readOnlyHint"] is False,
        "download_user_photo is marked as non-read-only",
    )
    for album_tool, album_keys, album_required in (
        ("get_story_albums", ("account_index",), []),
        ("get_story_album_stories", ("album_id", "offset", "limit"), ["album_id"]),
        ("create_story_album", ("title", "story_ids"), ["title"]),
        (
            "update_story_album",
            ("album_id", "title", "add_story_ids", "delete_story_ids", "order"),
            ["album_id"],
        ),
        ("delete_story_album", ("album_id",), ["album_id"]),
        ("reorder_story_albums", ("order",), ["order"]),
    ):
        props = by_name[album_tool]["inputSchema"]["properties"]
        for album_key in album_keys:
            check(
                album_key in props,
                f"{album_tool} accepts {album_key}",
            )
        check(
            by_name[album_tool]["inputSchema"].get("required", []) == album_required,
            f"{album_tool} required fields match",
        )
    check(
        by_name["get_story_albums"]["annotations"]["readOnlyHint"] is True
        and by_name["get_story_album_stories"]["annotations"]["readOnlyHint"] is True,
        "story album read tools are read-only",
    )
    check(
        by_name["delete_story_album"]["annotations"]["destructiveHint"] is True,
        "delete_story_album is destructive",
    )
    for extra_tool, extra_keys, extra_required in (
        ("set_chat_discussion", ("chat", "group"), ["chat", "group"]),
        ("unlink_chat_discussion", ("chat",), ["chat"]),
        ("get_active_sessions", ("account_index",), []),
        ("terminate_session", ("hash",), ["hash"]),
        ("terminate_other_sessions", ("account_index",), []),
        ("mark_chat_unread", ("chat",), ["chat"]),
        ("retract_vote", ("chat", "message_id"), ["chat", "message_id"]),
        (
            "toggle_todo_item",
            ("chat", "message_id", "completed", "incompleted"),
            ["chat", "message_id"],
        ),
        ("logout_account", ("account_index",), []),
        ("delete_account", ("password", "reason", "account_index"), []),
        (
            "click_bot_button",
            ("chat", "message_id", "row", "column", "password"),
            ["chat", "message_id", "row", "column"],
        ),
        ("get_bot_menu_button", ("chat",), ["chat"]),
        ("get_password_state", ("account_index",), []),
        (
            "set_cloud_password",
            ("password", "current_password", "hint", "account_index"),
            ["password"],
        ),
        (
            "remove_cloud_password",
            ("current_password", "account_index"),
            ["current_password"],
        ),
        (
            "set_cloud_password_email",
            ("email", "current_password", "account_index"),
            ["email"],
        ),
        (
            "confirm_cloud_password_email",
            ("code", "account_index"),
            ["code"],
        ),
        ("send_login_email_code", ("email", "account_index"), ["email"]),
        ("verify_login_email", ("code", "account_index"), ["code"]),
        (
            "get_message_replies",
            ("chat", "message_id", "limit", "before_id", "account_index"),
            ["chat", "message_id"],
        ),
        ("resolve_username", ("username", "account_index"), ["username"]),
        ("resolve_phone", ("phone", "account_index"), ["phone"]),
        ("get_peer_settings", ("chat", "account_index"), ["chat"]),
        ("check_username", ("username", "chat", "account_index"), ["username"]),
        ("get_chat_invite_info", ("link", "account_index"), ["link"]),
        (
            "send_story_reaction",
            ("chat", "story_id", "emoji", "custom_emoji_id", "add_to_recent", "account_index"),
            ["chat", "story_id"],
        ),
        ("get_chat_notify_settings", ("chat", "account_index"), ["chat"]),
        ("get_web_page_preview", ("url", "account_index"), ["url"]),
        ("get_bot_info", ("chat", "lang_code", "account_index"), ["chat"]),
        ("get_channel_recommendations", ("chat", "account_index"), []),
        ("get_available_effects", ("hash", "account_index"), []),
        (
            "send_story_to_chat",
            (
                "chat",
                "story_chat",
                "story_id",
                "caption",
                "parse_mode",
                "entities",
                "reply_to_id",
                "silent",
                "schedule_date",
                "noforwards",
                "invert_media",
                "send_as",
                "effect",
                "account_index",
            ),
            ["chat", "story_chat", "story_id"],
        ),
        ("transcribe_voice", ("chat", "message_id", "account_index"), ["chat", "message_id"]),
        (
            "get_admined_public_channels",
            ("by_location", "check_limit", "account_index"),
            [],
        ),
        (
            "report_messages",
            ("chat", "message_ids", "option", "comment", "account_index"),
            ["chat", "message_ids"],
        ),
        (
            "report_spam",
            ("chat", "sender", "message_ids", "account_index"),
            ["chat"],
        ),
        (
            "send_external_media",
            (
                "chat",
                "url",
                "kind",
                "caption",
                "parse_mode",
                "entities",
                "spoiler",
                "ttl_seconds",
                "reply_to_id",
                "silent",
                "schedule_date",
                "noforwards",
                "invert_media",
                "send_as",
                "effect",
                "account_index",
            ),
            ["chat", "url"],
        ),
        (
            "send_live_location",
            (
                "chat",
                "latitude",
                "longitude",
                "period",
                "heading",
                "proximity_notification_radius",
                "reply_to_id",
                "silent",
                "schedule_date",
                "noforwards",
                "invert_media",
                "send_as",
                "effect",
                "account_index",
            ),
            ["chat", "latitude", "longitude"],
        ),
        (
            "stop_live_location",
            ("chat", "message_id", "latitude", "longitude", "account_index"),
            ["chat", "message_id"],
        ),
        (
            "set_chat_notify_settings",
            (
                "chat",
                "show_previews",
                "silent",
                "mute_until",
                "sound",
                "stories_muted",
                "stories_hide_sender",
                "stories_sound",
                "account_index",
            ),
            ["chat"],
        ),
        (
            "get_faved_stickers",
            ("limit", "offset", "account_index"),
            [],
        ),
        (
            "get_recent_stickers",
            ("limit", "offset", "attached", "account_index"),
            [],
        ),
        (
            "fave_sticker",
            ("document_id", "unfave", "account_index"),
            ["document_id"],
        ),
        (
            "toggle_sticker_set",
            ("set", "uninstall", "archive", "unarchive", "account_index"),
            ["set"],
        ),
        ("save_gif", ("document_id", "unsave", "account_index"), ["document_id"]),
        (
            "get_inline_bot_results",
            ("bot", "query", "offset", "chat", "account_index"),
            ["bot"],
        ),
        (
            "send_inline_bot_result",
            (
                "chat",
                "query_id",
                "result_id",
                "reply_to_id",
                "silent",
                "schedule_date",
                "hide_via",
                "send_as",
                "account_index",
            ),
            ["chat", "query_id", "result_id"],
        ),
        ("get_left_channels", ("offset", "account_index"), []),
        ("get_contact_statuses", ("account_index",), []),
        ("get_top_reactions", ("limit", "account_index"), []),
        ("get_recent_reactions", ("limit", "account_index"), []),
        (
            "set_default_reaction",
            ("emoji", "custom_emoji_id", "account_index"),
            [],
        ),
        ("clear_recent_reactions", ("account_index",), []),
        ("get_reactions_notify_settings", ("account_index",), []),
        (
            "set_reactions_notify_settings",
            (
                "messages_notify_from",
                "stories_notify_from",
                "poll_votes_notify_from",
                "show_previews",
                "sound",
                "account_index",
            ),
            [],
        ),
        ("get_emoji_status", ("scope", "chat", "account_index"), []),
        (
            "set_emoji_status",
            ("chat", "document_id", "until", "account_index"),
            [],
        ),
        (
            "get_search_results_calendar",
            ("chat", "filter", "offset_id", "offset_date", "account_index"),
            ["chat"],
        ),
        (
            "get_search_results_positions",
            ("chat", "filter", "offset_id", "limit", "account_index"),
            ["chat"],
        ),
        (
            "get_message_edit_data",
            ("chat", "message_id", "account_index"),
            ["chat", "message_id"],
        ),
        (
            "get_outbox_read_date",
            ("chat", "message_id", "account_index"),
            ["chat", "message_id"],
        ),
        ("get_admined_bots", ("account_index",), []),
        ("get_chats_to_send_story", ("account_index",), []),
        (
            "report_reaction",
            ("chat", "message_id", "sender", "account_index"),
            ["chat", "message_id", "sender"],
        ),
        (
            "search_sticker_sets",
            (
                "query",
                "exclude_featured",
                "limit",
                "offset",
                "stickers_per_set",
                "account_index",
            ),
            ["query"],
        ),
        (
            "get_featured_stickers",
            ("limit", "offset", "stickers_per_set", "account_index"),
            [],
        ),
        (
            "save_recent_sticker",
            ("document_id", "unsave", "attached", "account_index"),
            ["document_id"],
        ),
        (
            "get_my_stickers",
            ("offset_id", "limit", "stickers_per_set", "account_index"),
            [],
        ),
        ("read_featured_stickers", ("ids", "account_index"), ["ids"]),
        (
            "get_featured_emoji_stickers",
            ("limit", "offset", "stickers_per_set", "account_index"),
            [],
        ),
        (
            "search_emoji_sticker_sets",
            (
                "query",
                "exclude_featured",
                "limit",
                "offset",
                "stickers_per_set",
                "account_index",
            ),
            ["query"],
        ),
        ("get_groups_for_discussion", ("account_index",), []),
        (
            "get_pinned_stories",
            ("chat", "offset_id", "limit", "account_index"),
            ["chat"],
        ),
        (
            "get_archived_stories",
            ("chat", "offset_id", "limit", "account_index"),
            ["chat"],
        ),
        (
            "get_messages_reactions",
            ("chat", "message_ids", "account_index"),
            ["chat", "message_ids"],
        ),
        ("get_available_reactions", ("hash", "account_index"), []),
        ("get_default_tag_reactions", ("account_index",), []),
        ("get_authorization_ttl", ("account_index",), []),
        ("set_authorization_ttl", ("days", "account_index"), ["days"]),
        (
            "change_authorization_settings",
            (
                "hash",
                "calls_disabled",
                "encrypted_requests_disabled",
                "confirmed",
                "account_index",
            ),
            [],
        ),
        ("update_personal_channel", ("chat", "account_index"), ["chat"]),
        ("get_contact_sign_up_notification", ("account_index",), []),
        (
            "set_contact_sign_up_notification",
            ("silent", "account_index"),
            ["silent"],
        ),
        ("get_saved_ringtones", ("account_index",), []),
        (
            "save_ringtone",
            ("document_id", "unsave", "account_index"),
            ["document_id"],
        ),
        (
            "get_saved_dialogs",
            (
                "exclude_pinned",
                "limit",
                "offset_id",
                "offset_date",
                "account_index",
            ),
            [],
        ),
        ("get_pinned_saved_dialogs", ("account_index",), []),
        (
            "get_saved_history",
            (
                "chat",
                "limit",
                "offset_id",
                "offset_date",
                "add_offset",
                "max_id",
                "min_id",
                "account_index",
            ),
            ["chat"],
        ),
        (
            "toggle_saved_dialog_pin",
            ("chat", "pinned", "account_index"),
            ["chat", "pinned"],
        ),
        ("get_quick_replies", ("account_index",), []),
        (
            "get_quick_reply_messages",
            ("shortcut_id", "ids", "limit", "offset", "account_index"),
            ["shortcut_id"],
        ),
        ("get_attach_menu_bots", ("account_index",), []),
        ("get_attach_menu_bot", ("bot", "account_index"), ["bot"]),
        (
            "toggle_bot_in_attach_menu",
            ("bot", "enabled", "write_allowed", "account_index"),
            ["bot", "enabled"],
        ),
        ("get_emoji_keywords", ("lang_code", "account_index"), []),
        ("get_emoji_keywords_languages", ("lang_codes", "account_index"), []),
        (
            "get_attached_stickers",
            ("photo_id", "document_id", "stickers_per_set", "account_index"),
            [],
        ),
        ("get_suggested_dialog_filters", ("account_index",), []),
        (
            "get_archived_stickers",
            ("offset_id", "limit", "masks", "stickers_per_set", "account_index"),
            [],
        ),
        (
            "get_old_featured_stickers",
            ("limit", "offset", "stickers_per_set", "account_index"),
            [],
        ),
        (
            "toggle_story_pinned",
            ("chat", "story_id", "story_ids", "pinned", "account_index"),
            ["pinned"],
        ),
        (
            "toggle_story_pinned_to_top",
            ("chat", "story_id", "story_ids", "pinned", "account_index"),
            ["pinned"],
        ),
        (
            "get_stories_by_id",
            ("chat", "story_id", "story_ids", "fetch", "account_index"),
            ["chat"],
        ),
        ("edit_close_friends", ("users", "account_index"), ["users"]),
    ):
        props = by_name[extra_tool]["inputSchema"]["properties"]
        for extra_key in extra_keys:
            check(
                extra_key in props,
                f"{extra_tool} accepts {extra_key}",
            )
        check(
            by_name[extra_tool]["inputSchema"].get("required", []) == extra_required,
            f"{extra_tool} required fields match",
        )
    check(
        by_name["get_active_sessions"]["annotations"]["readOnlyHint"] is True
        and by_name["mark_chat_unread"]["annotations"]["readOnlyHint"] is False,
        "session listing is read-only and mark_chat_unread is a write",
    )
    check(
        by_name["terminate_session"]["annotations"]["destructiveHint"] is True
        and by_name["terminate_other_sessions"]["annotations"]["destructiveHint"] is True,
        "session termination tools are destructive",
    )
    check(
        by_name["logout_account"]["annotations"]["destructiveHint"] is True
        and by_name["delete_account"]["annotations"]["destructiveHint"] is True,
        "logout_account and delete_account are destructive",
    )
    check(
        by_name["get_password_state"]["annotations"]["readOnlyHint"] is True
        and by_name["set_cloud_password"]["annotations"]["destructiveHint"] is True
        and by_name["remove_cloud_password"]["annotations"]["destructiveHint"] is True
        and by_name["set_cloud_password_email"]["annotations"]["destructiveHint"] is True
        and by_name["confirm_cloud_password_email"]["annotations"]["destructiveHint"] is True
        and by_name["send_login_email_code"]["annotations"]["destructiveHint"] is True
        and by_name["verify_login_email"]["annotations"]["destructiveHint"] is True,
        "password state is read-only and password mutations are destructive",
    )
    check(
        by_name["get_message_replies"]["annotations"]["readOnlyHint"] is True
        and by_name["resolve_username"]["annotations"]["readOnlyHint"] is True
        and by_name["resolve_phone"]["annotations"]["readOnlyHint"] is True
        and by_name["get_peer_settings"]["annotations"]["readOnlyHint"] is True
        and by_name["check_username"]["annotations"]["readOnlyHint"] is True
        and by_name["get_chat_invite_info"]["annotations"]["readOnlyHint"] is True
        and by_name["get_chat_notify_settings"]["annotations"]["readOnlyHint"] is True
        and by_name["get_web_page_preview"]["annotations"]["readOnlyHint"] is True
        and by_name["get_bot_info"]["annotations"]["readOnlyHint"] is True
        and by_name["get_channel_recommendations"]["annotations"]["readOnlyHint"] is True
        and by_name["get_available_effects"]["annotations"]["readOnlyHint"] is True
        and by_name["get_admined_public_channels"]["annotations"]["readOnlyHint"] is True,
        "replies, username resolve, invite preview, notify settings, web preview, bot info, channel recommendations, effects and admined channels are read-only",
    )
    check(
        by_name["transcribe_voice"]["annotations"]["readOnlyHint"] is False
        and by_name["transcribe_voice"]["annotations"]["destructiveHint"] is False,
        "transcribe_voice is a non-destructive write",
    )
    check(
        by_name["report_messages"]["annotations"]["destructiveHint"] is True
        and by_name["report_spam"]["annotations"]["destructiveHint"] is True
        and by_name["send_external_media"]["annotations"]["destructiveHint"] is True
        and by_name["send_live_location"]["annotations"]["destructiveHint"] is True
        and by_name["stop_live_location"]["annotations"]["destructiveHint"] is True,
        "report, external media, live location and stop tools are destructive",
    )
    check(
        by_name["get_faved_stickers"]["annotations"]["readOnlyHint"] is True
        and by_name["get_recent_stickers"]["annotations"]["readOnlyHint"] is True
        and by_name["get_inline_bot_results"]["annotations"]["readOnlyHint"] is True
        and by_name["get_left_channels"]["annotations"]["readOnlyHint"] is True
        and by_name["get_contact_statuses"]["annotations"]["readOnlyHint"] is True
        and by_name["get_top_reactions"]["annotations"]["readOnlyHint"] is True
        and by_name["get_recent_reactions"]["annotations"]["readOnlyHint"] is True
        and by_name["get_reactions_notify_settings"]["annotations"]["readOnlyHint"] is True
        and by_name["get_emoji_status"]["annotations"]["readOnlyHint"] is True
        and by_name["get_search_results_calendar"]["annotations"]["readOnlyHint"] is True
        and by_name["get_search_results_positions"]["annotations"]["readOnlyHint"] is True
        and by_name["get_message_edit_data"]["annotations"]["readOnlyHint"] is True
        and by_name["get_outbox_read_date"]["annotations"]["readOnlyHint"] is True
        and by_name["get_admined_bots"]["annotations"]["readOnlyHint"] is True
        and by_name["get_chats_to_send_story"]["annotations"]["readOnlyHint"] is True,
        "tier-2 lookup tools are read-only",
    )
    check(
        by_name["set_chat_notify_settings"]["annotations"]["destructiveHint"] is True
        and by_name["send_inline_bot_result"]["annotations"]["destructiveHint"] is True
        and by_name["report_reaction"]["annotations"]["destructiveHint"] is True
        and by_name["fave_sticker"]["annotations"]["destructiveHint"] is False
        and by_name["save_gif"]["annotations"]["destructiveHint"] is False
        and by_name["toggle_sticker_set"]["annotations"]["destructiveHint"] is False
        and by_name["set_default_reaction"]["annotations"]["destructiveHint"] is False
        and by_name["set_emoji_status"]["annotations"]["destructiveHint"] is False,
        "tier-2 write annotations match expectations",
    )
    check(
        by_name["search_sticker_sets"]["annotations"]["readOnlyHint"] is True
        and by_name["get_featured_stickers"]["annotations"]["readOnlyHint"] is True
        and by_name["save_recent_sticker"]["annotations"]["readOnlyHint"] is False
        and by_name["save_recent_sticker"]["annotations"]["destructiveHint"] is False,
        "sticker set search/featured are read-only and save_recent_sticker is a non-destructive write",
    )
    check(
        by_name["get_my_stickers"]["annotations"]["readOnlyHint"] is True
        and by_name["get_featured_emoji_stickers"]["annotations"]["readOnlyHint"] is True
        and by_name["search_emoji_sticker_sets"]["annotations"]["readOnlyHint"] is True
        and by_name["get_groups_for_discussion"]["annotations"]["readOnlyHint"] is True
        and by_name["get_pinned_stories"]["annotations"]["readOnlyHint"] is True
        and by_name["get_archived_stories"]["annotations"]["readOnlyHint"] is True
        and by_name["get_messages_reactions"]["annotations"]["readOnlyHint"] is True
        and by_name["get_available_reactions"]["annotations"]["readOnlyHint"] is True
        and by_name["get_default_tag_reactions"]["annotations"]["readOnlyHint"] is True
        and by_name["get_authorization_ttl"]["annotations"]["readOnlyHint"] is True
        and by_name["get_saved_dialogs"]["annotations"]["readOnlyHint"] is True
        and by_name["get_pinned_saved_dialogs"]["annotations"]["readOnlyHint"] is True
        and by_name["get_saved_history"]["annotations"]["readOnlyHint"] is True
        and by_name["get_quick_replies"]["annotations"]["readOnlyHint"] is True
        and by_name["get_quick_reply_messages"]["annotations"]["readOnlyHint"] is True
        and by_name["get_attach_menu_bots"]["annotations"]["readOnlyHint"] is True
        and by_name["get_attach_menu_bot"]["annotations"]["readOnlyHint"] is True
        and by_name["get_emoji_keywords"]["annotations"]["readOnlyHint"] is True
        and by_name["get_emoji_keywords_languages"]["annotations"]["readOnlyHint"] is True
        and by_name["get_attached_stickers"]["annotations"]["readOnlyHint"] is True
        and by_name["get_suggested_dialog_filters"]["annotations"]["readOnlyHint"] is True,
        "tier-1/2 lookup tools are read-only",
    )
    check(
        by_name["get_archived_stickers"]["annotations"]["readOnlyHint"] is True
        and by_name["get_old_featured_stickers"]["annotations"]["readOnlyHint"] is True
        and by_name["get_stories_by_id"]["annotations"]["readOnlyHint"] is True
        and by_name["toggle_story_pinned"]["annotations"]["readOnlyHint"] is False
        and by_name["toggle_story_pinned"]["annotations"]["destructiveHint"] is False
        and by_name["toggle_story_pinned_to_top"]["annotations"]["readOnlyHint"] is False
        and by_name["toggle_story_pinned_to_top"]["annotations"]["destructiveHint"] is False
        and by_name["edit_close_friends"]["annotations"]["readOnlyHint"] is False
        and by_name["edit_close_friends"]["annotations"]["destructiveHint"] is True,
        "archived/old featured stickers and stories-by-id are read-only; story pin tools are non-destructive writes; edit_close_friends is destructive",
    )
    check(
        by_name["read_featured_stickers"]["annotations"]["destructiveHint"] is False
        and by_name["set_authorization_ttl"]["annotations"]["destructiveHint"] is True
        and by_name["change_authorization_settings"]["annotations"]["destructiveHint"] is True
        and by_name["update_personal_channel"]["annotations"]["destructiveHint"] is False
        and by_name["save_ringtone"]["annotations"]["destructiveHint"] is False
        and by_name["toggle_saved_dialog_pin"]["annotations"]["destructiveHint"] is False
        and by_name["toggle_bot_in_attach_menu"]["annotations"]["destructiveHint"] is False,
        "tier-1/2 write annotations match expectations",
    )
    for send_tool in (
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
    ):
        send_props = by_name[send_tool]["inputSchema"]["properties"]
        for send_opt in ("noforwards", "invert_media", "send_as", "effect"):
            check(
                send_opt in send_props,
                f"{send_tool} accepts {send_opt}",
            )
    for preview_tool in ("send_message", "reply_to_message"):
        preview_props = by_name[preview_tool]["inputSchema"]["properties"]
        for preview_opt in (
            "force_large_media",
            "force_small_media",
            "webpage_url",
            "webpage_optional",
        ):
            check(
                preview_opt in preview_props,
                f"{preview_tool} accepts {preview_opt}",
            )
    check(
        by_name["send_story_reaction"]["annotations"]["readOnlyHint"] is False
        and by_name["send_story_reaction"]["annotations"]["destructiveHint"] is False,
        "send_story_reaction is a non-destructive write",
    )

    # 2. simple call + structuredContent
    status = ok_result(client, "get_status")
    check(status["version"] == "mock-1.0", "get_status structuredContent matches mock")

    # 3. rich text parsing for send_message
    state.calls.clear()
    sent = ok_result(
        client,
        "send_message",
        {
            "chat": "1",
            "text": "**bold** and `code`",
            "parse_mode": "Markdown",
            "silent": True,
        },
    )
    check(sent["sent"] is True, "send_message passthrough result")
    send_args = state.last_call("send_message")
    check(send_args is not None, "send_message reached control channel")
    assert send_args is not None
    check(send_args["text"] == "bold and code", "markdown text was converted to plain text")
    check(
        sorted(e["type"] for e in send_args.get("entities", [])) == ["bold", "code"],
        "markdown entities were produced",
    )
    check("parse_mode" not in send_args, "parse_mode is stripped before control call")

    # 4. send_album caption parsing and passthrough
    state.calls.clear()
    album = ok_result(
        client,
        "send_album",
        {
            "chat": "1",
            "file_paths": ["a.png", "b.png"],
            "caption": "**album** caption",
            "parse_mode": "Markdown",
        },
    )
    check(album["sent"] is True and album["count"] == 2, "send_album result passthrough")
    album_args = state.last_call("send_album")
    assert album_args is not None
    check(album_args["file_paths"] == ["a.png", "b.png"], "send_album forwards file_paths")
    check(album_args["caption"] == "album caption", "send_album caption converted to plain text")
    check(
        [e["type"] for e in album_args.get("entities", [])] == ["bold"],
        "send_album caption entities were produced",
    )

    # 4b. extra local media, venue, forward options and contacts
    state.calls.clear()
    video = ok_result(
        client,
        "send_video",
        {
            "chat": "1",
            "file_path": "v.mp4",
            "caption": "**vid**",
            "parse_mode": "Markdown",
            "spoiler": True,
            "silent": True,
        },
    )
    check(video["sent"] is True and video["kind"] == "video", "send_video passthrough")
    video_args = state.last_call("send_video")
    assert video_args is not None
    check(video_args["file_path"] == "v.mp4", "send_video forwards file_path")
    check(video_args["caption"] == "vid", "send_video caption converted to plain text")
    check(
        [e["type"] for e in video_args.get("entities", [])] == ["bold"],
        "send_video caption entities were produced",
    )
    check(video_args["spoiler"] is True and video_args["silent"] is True, "send_video forwards spoiler/silent")

    animation = ok_result(
        client,
        "send_animation",
        {"chat": "1", "file_path": "a.gif", "caption": "gif", "spoiler": True},
    )
    check(animation["sent"] is True and animation["kind"] == "animation", "send_animation passthrough")
    animation_args = state.last_call("send_animation")
    assert animation_args is not None
    check(animation_args["file_path"] == "a.gif" and animation_args["spoiler"] is True, "send_animation forwards args")

    audio = ok_result(
        client,
        "send_audio",
        {
            "chat": "1",
            "file_path": "a.mp3",
            "caption": "_audio_",
            "parse_mode": "Markdown",
            "title": "Title",
            "performer": "Artist",
        },
    )
    check(audio["sent"] is True and audio["kind"] == "audio", "send_audio passthrough")
    audio_args = state.last_call("send_audio")
    assert audio_args is not None
    check(audio_args["caption"] == "audio", "send_audio caption converted to plain text")
    check(
        [e["type"] for e in audio_args.get("entities", [])] == ["italic"],
        "send_audio caption entities were produced",
    )
    check(audio_args["title"] == "Title" and audio_args["performer"] == "Artist", "send_audio forwards title/performer")

    note = ok_result(
        client,
        "send_video_note",
        {"chat": "1", "file_path": "note.mp4", "silent": True},
    )
    check(note["sent"] is True and note["kind"] == "video_note", "send_video_note passthrough")
    note_args = state.last_call("send_video_note")
    assert note_args is not None
    check(note_args["file_path"] == "note.mp4" and note_args["silent"] is True, "send_video_note forwards args")

    voice = ok_result(
        client,
        "send_voice",
        {"chat": "1", "file_path": "voice.ogg", "caption": "**voice**", "parse_mode": "Markdown"},
    )
    check(voice["echo"] == "send_voice", "send_voice passthrough")
    voice_args = state.last_call("send_voice")
    assert voice_args is not None
    check(voice_args["caption"] == "voice", "send_voice caption converted to plain text")
    check(
        [e["type"] for e in voice_args.get("entities", [])] == ["bold"],
        "send_voice caption entities were produced",
    )

    photo = ok_result(
        client,
        "send_photo",
        {"chat": "1", "file_path": "p.png", "spoiler": True},
    )
    check(photo["echo"] == "send_photo", "send_photo passthrough")
    photo_args = state.last_call("send_photo")
    assert photo_args is not None
    check(photo_args["spoiler"] is True, "send_photo forwards spoiler")

    venue = ok_result(
        client,
        "send_location",
        {
            "chat": "1",
            "latitude": 55.75,
            "longitude": 37.62,
            "title": "Red Square",
            "address": "Moscow",
            "provider": "telegram",
            "venue_id": "v1",
            "venue_type": "landmark",
        },
    )
    check(venue["echo"] == "send_location", "send_location venue passthrough")
    venue_args = state.last_call("send_location")
    assert venue_args is not None
    check(
        venue_args["title"] == "Red Square"
        and venue_args["address"] == "Moscow"
        and venue_args["venue_id"] == "v1",
        "send_location forwards venue fields",
    )

    state.calls.clear()
    single_forward = ok_result(
        client,
        "forward_message",
        {
            "from_chat": "1",
            "message_id": 10,
            "to_chat": "2",
            "silent": True,
            "schedule_date": int(time.time()) + 3600,
        },
    )
    check(single_forward["forwarded"] is True, "forward_message passthrough")
    single_forward_args = state.last_call("forward_message")
    assert single_forward_args is not None
    check(
        single_forward_args["silent"] is True and "schedule_date" in single_forward_args,
        "forward_message forwards silent/schedule_date",
    )

    added_contact = ok_result(
        client,
        "add_contact",
        {
            "user": "42",
            "first_name": "Mock",
            "last_name": "User",
            "share_phone": True,
        },
    )
    check(added_contact["added"] is True, "add_contact passthrough")
    added_contact_args = state.last_call("add_contact")
    assert added_contact_args is not None
    check(
        added_contact_args["user"] == "42"
        and added_contact_args["first_name"] == "Mock"
        and added_contact_args["share_phone"] is True,
        "add_contact forwards args",
    )
    deleted_contact = ok_result(client, "delete_contact", {"user": "42"})
    check(deleted_contact["deleted"] is True, "delete_contact passthrough")
    deleted_contact_args = state.last_call("delete_contact")
    assert deleted_contact_args is not None
    check(deleted_contact_args["user"] == "42", "delete_contact forwards user")
    ok_result(client, "delete_contact", {"phone": "+1 555 0100"})
    deleted_phone_args = state.last_call("delete_contact")
    assert deleted_phone_args is not None
    check(deleted_phone_args["phone"] == "+1 555 0100", "delete_contact forwards phone")

    # 4c. third-priority tools: poll photo, story, edit media, batch contacts
    state.calls.clear()
    poll_photo = ok_result(
        client,
        "send_poll",
        {"chat": "1", "question": "Q", "options": ["A", "B"], "photo": "poll.png"},
    )
    check(poll_photo["echo"] == "send_poll", "send_poll with photo passthrough")
    poll_photo_args = state.last_call("send_poll")
    assert poll_photo_args is not None
    check(poll_photo_args["photo"] == "poll.png", "send_poll forwards photo")

    story = ok_result(
        client,
        "send_story",
        {
            "file_path": "story.png",
            "caption": "**story** caption",
            "parse_mode": "Markdown",
            "privacy": "contacts",
            "period": 3600,
            "pinned": False,
            "no_forwards": True,
        },
    )
    check(story["sent"] is True and story["kind"] == "story", "send_story passthrough")
    story_args = state.last_call("send_story")
    assert story_args is not None
    check(story_args["file_path"] == "story.png", "send_story forwards file_path")
    check(story_args["caption"] == "story caption", "send_story caption converted to plain text")
    check(
        [e["type"] for e in story_args.get("entities", [])] == ["bold"],
        "send_story caption entities were produced",
    )
    check(
        story_args["privacy"] == "contacts"
        and story_args["period"] == 3600
        and story_args["pinned"] is False
        and story_args["no_forwards"] is True,
        "send_story forwards privacy/period/pinned/no_forwards",
    )

    state.calls.clear()
    edited_media = ok_result(
        client,
        "edit_message_media",
        {
            "chat": "1",
            "message_id": 10,
            "file_path": "new.png",
            "caption": "_new_ caption",
            "parse_mode": "Markdown",
            "spoiler": True,
        },
    )
    check(edited_media["edited"] is True, "edit_message_media passthrough")
    edited_media_args = state.last_call("edit_message_media")
    assert edited_media_args is not None
    check(edited_media_args["caption"] == "new caption", "edit_message_media caption converted")
    check(
        [e["type"] for e in edited_media_args.get("entities", [])] == ["italic"],
        "edit_message_media caption entities were produced",
    )
    check(
        edited_media_args["message_id"] == 10
        and edited_media_args["file_path"] == "new.png"
        and edited_media_args["spoiler"] is True,
        "edit_message_media forwards args",
    )
    state.calls.clear()
    ok_result(
        client,
        "edit_message_media",
        {"chat": "1", "message_id": 10, "file_path": "new.png"},
    )
    edited_media_args = state.last_call("edit_message_media")
    assert edited_media_args is not None
    check(
        "caption" not in edited_media_args
        and "parse_mode" not in edited_media_args
        and "entities" not in edited_media_args,
        "edit_message_media omits caption when not provided",
    )

    state.calls.clear()
    imported_contacts = ok_result(
        client,
        "import_contacts",
        {
            "contacts": [
                {"phone": "+15550100", "first_name": "One"},
                {"phone": "+15550200", "first_name": "Two", "last_name": "Last"},
            ]
        },
    )
    check(imported_contacts["imported_count"] == 2, "import_contacts passthrough")
    imported_args = state.last_call("import_contacts")
    assert imported_args is not None
    check(len(imported_args["contacts"]) == 2, "import_contacts forwards contacts")

    state.calls.clear()
    deleted_contacts = ok_result(
        client,
        "delete_contacts",
        {"users": ["42", "@bob"]},
    )
    check(deleted_contacts["deleted_count"] == 2, "delete_contacts users passthrough")
    deleted_args = state.last_call("delete_contacts")
    assert deleted_args is not None
    check(deleted_args["users"] == ["42", "@bob"], "delete_contacts forwards users")
    ok_result(client, "delete_contacts", {"phones": ["+15550100", "+15550200"]})
    deleted_args = state.last_call("delete_contacts")
    assert deleted_args is not None
    check(deleted_args["phones"] == ["+15550100", "+15550200"], "delete_contacts forwards phones")

    # 4d. story management, poll media and existing-media edit
    state.calls.clear()
    ok_result(client, "send_poll", {"chat": "1", "question": "Q", "options": ["A", "B"], "media": "poll.mp4"})
    poll_media_args = state.last_call("send_poll")
    assert poll_media_args is not None
    check(poll_media_args["media"] == "poll.mp4", "send_poll forwards media")
    ok_result(
        client,
        "send_poll",
        {
            "chat": "1",
            "question": "Q",
            "options": ["A", "B"],
            "quiz": True,
            "correct_option": 0,
            "solution": "because A",
            "solution_media": "solution.png",
        },
    )
    poll_solution_args = state.last_call("send_poll")
    assert poll_solution_args is not None
    check(
        poll_solution_args["solution_media"] == "solution.png"
        and poll_solution_args["quiz"] is True,
        "send_poll forwards solution_media",
    )

    my_stories = ok_result(client, "list_my_stories", {"fetch": False})
    check(my_stories["count"] == 1, "list_my_stories passthrough")
    stories_args = state.last_call("list_my_stories")
    assert stories_args is not None
    check(stories_args["fetch"] is False, "list_my_stories forwards fetch")

    edited_story = ok_result(
        client,
        "edit_story",
        {
            "story_id": 7,
            "caption": "**new** story caption",
            "parse_mode": "Markdown",
            "privacy": "close_friends",
        },
    )
    check(edited_story["edited"] is True, "edit_story passthrough")
    edit_story_args = state.last_call("edit_story")
    assert edit_story_args is not None
    check(edit_story_args["caption"] == "new story caption", "edit_story caption converted to plain text")
    check(
        [e["type"] for e in edit_story_args.get("entities", [])] == ["bold"],
        "edit_story caption entities were produced",
    )
    check(
        edit_story_args["story_id"] == 7 and edit_story_args["privacy"] == "close_friends",
        "edit_story forwards story_id/privacy",
    )
    state.calls.clear()
    ok_result(client, "edit_story", {"story_id": 7, "privacy": "contacts"})
    edit_story_args = state.last_call("edit_story")
    assert edit_story_args is not None
    check("caption" not in edit_story_args, "edit_story omits caption when not provided")

    state.calls.clear()
    ok_result(
        client,
        "edit_story",
        {
            "story_id": 7,
            "privacy": "selected",
            "allow_users": ["42", "@bob"],
            "exclude_users": ["43"],
        },
    )
    edit_story_priv = state.last_call("edit_story")
    assert edit_story_priv is not None
    check(
        edit_story_priv["privacy"] == "selected"
        and edit_story_priv["allow_users"] == ["42", "@bob"]
        and edit_story_priv["exclude_users"] == ["43"],
        "edit_story forwards privacy exceptions",
    )

    state.calls.clear()
    story_selected = ok_result(
        client,
        "send_story",
        {
            "file_path": "story.png",
            "privacy": "selected",
            "allow_users": ["42", "@bob"],
            "exclude_users": ["43"],
        },
    )
    check(story_selected["sent"] is True, "send_story with privacy exceptions passthrough")
    story_priv_args = state.last_call("send_story")
    assert story_priv_args is not None
    check(
        story_priv_args["privacy"] == "selected"
        and story_priv_args["allow_users"] == ["42", "@bob"]
        and story_priv_args["exclude_users"] == ["43"],
        "send_story forwards privacy/allow_users/exclude_users",
    )

    switched = ok_result(client, "switch_account", {"account_index": 2})
    check(switched["active_account_index"] == 2, "switch_account passthrough")
    switch_args = state.last_call("switch_account")
    assert switch_args is not None
    check(switch_args["account_index"] == 2, "switch_account forwards account_index")

    state.calls.clear()
    promoted = ok_result(
        client,
        "promote_chat_member",
        {
            "chat": "1",
            "user": "@bob",
            "rights": ["delete_messages", "pin_messages"],
            "rank": "Mod",
        },
    )
    check(promoted["echo"] == "promote_chat_member", "promote_chat_member passthrough")
    promote_args = state.last_call("promote_chat_member")
    assert promote_args is not None
    check(
        promote_args["user"] == "@bob"
        and promote_args["rights"] == ["delete_messages", "pin_messages"]
        and promote_args["rank"] == "Mod",
        "promote_chat_member forwards args",
    )
    restricted = ok_result(
        client,
        "restrict_chat_member",
        {
            "chat": "1",
            "user": "42",
            "restrictions": ["send_media", "send_messages"],
            "until_date": 2000000000,
        },
    )
    check(restricted["echo"] == "restrict_chat_member", "restrict_chat_member passthrough")
    restricted_args = state.last_call("restrict_chat_member")
    assert restricted_args is not None
    check(
        restricted_args["restrictions"] == ["send_media", "send_messages"]
        and restricted_args["until_date"] == 2000000000,
        "restrict_chat_member forwards restrictions/until_date",
    )
    ok_result(client, "get_chat_member", {"chat": "1", "user": "@bob"})
    check(
        state.last_call("get_chat_member")["user"] == "@bob",
        "get_chat_member forwards user",
    )
    ok_result(client, "set_chat_username", {"chat": "1", "username": "mockgroup"})
    check(
        state.last_call("set_chat_username")["username"] == "mockgroup",
        "set_chat_username forwards username",
    )
    ok_result(client, "clear_chat_history", {"chat": "1", "for_everyone": True})
    check(
        state.last_call("clear_chat_history")["for_everyone"] is True,
        "clear_chat_history forwards for_everyone",
    )
    ok_result(client, "delete_chat", {"chat": "1"})
    check(state.last_call("delete_chat") is not None, "delete_chat passthrough")
    ok_result(client, "migrate_chat_to_supergroup", {"chat": "1"})
    check(
        state.last_call("migrate_chat_to_supergroup") is not None,
        "migrate_chat_to_supergroup passthrough",
    )
    ok_result(client, "get_join_requests", {"chat": "1", "link": "https://t.me/+mock"})
    check(
        state.last_call("get_join_requests")["link"] == "https://t.me/+mock",
        "get_join_requests forwards link",
    )
    ok_result(
        client,
        "get_channel_admin_log",
        {"chat": "1", "events_filter": ["promote", "demote"]},
    )
    check(
        state.last_call("get_channel_admin_log")["events_filter"] == ["promote", "demote"],
        "get_channel_admin_log forwards events_filter",
    )

    state.calls.clear()
    bulk_dry = ok_result(
        client,
        "bulk_remove_members",
        {
            "chat": "1",
            "users": ["42", "@bob"],
            "dry_run": True,
            "delay_ms": 0,
        },
    )
    check(
        bulk_dry["dry_run"] is True and bulk_dry["selected"] == 2 and bulk_dry["succeeded"] == 2,
        "bulk_remove_members dry_run selects users",
    )
    bulk_approve_dry = ok_result(
        client,
        "bulk_approve_join_requests",
        {"chat": "1", "dry_run": True, "delay_ms": 0, "limit": 5},
    )
    check(
        bulk_approve_dry["dry_run"] is True and bulk_approve_dry["selected"] == 1,
        "bulk_approve_join_requests dry_run lists pending requests",
    )
    export_path = os.path.join(tmp, "admin_log_export.json")
    exported_log = ok_result(
        client,
        "export_channel_admin_log",
        {
            "chat": "1",
            "output_path": export_path,
            "page_size": 1,
            "limit": 2,
        },
    )
    check(
        exported_log["event_count"] == 2 and os.path.isfile(export_path),
        "export_channel_admin_log writes JSON file",
    )

    privacy_args = {
        "key": "profile_photo",
        "option": "contacts",
        "allow_users": ["42", "@bob"],
        "exclude_users": ["43"],
    }
    privacy_set = ok_result(client, "set_privacy_setting", privacy_args)
    check(privacy_set["echo"] == "set_privacy_setting", "set_privacy_setting passthrough")
    privacy_forwarded = state.last_call("set_privacy_setting")
    assert privacy_forwarded is not None
    check(
        privacy_forwarded["key"] == "profile_photo"
        and privacy_forwarded["option"] == "contacts"
        and privacy_forwarded["allow_users"] == ["42", "@bob"]
        and privacy_forwarded["exclude_users"] == ["43"],
        "set_privacy_setting forwards key/option/users",
    )
    privacy_get = ok_result(client, "get_privacy_settings", {"key": "profile_photo"})
    check(privacy_get["echo"] == "get_privacy_settings", "get_privacy_settings passthrough")
    check(
        state.last_call("get_privacy_settings")["key"] == "profile_photo",
        "get_privacy_settings forwards key",
    )

    state.calls.clear()
    dialog_deleted = ok_result(client, "delete_dialog", {"chat": "1"})
    check(dialog_deleted["echo"] == "delete_dialog", "delete_dialog passthrough")
    check(state.last_call("delete_dialog")["chat"] == "1", "delete_dialog forwards chat")

    state.calls.clear()
    peer_photo_path = os.path.join(tmp, "peer-photo", "avatar.png")
    peer_photo = ok_result(client, "get_peer_photo", {"chat": "1", "output_path": peer_photo_path})
    check(peer_photo["echo"] == "get_peer_photo", "get_peer_photo passthrough")
    peer_photo_args = state.last_call("get_peer_photo")
    assert peer_photo_args is not None
    check(
        peer_photo_args["output_path"] == os.path.realpath(peer_photo_path)
        and peer_photo_args["overwrite"] is False,
        "get_peer_photo resolves output_path and defaults overwrite to false",
    )
    check(
        os.path.isdir(os.path.dirname(peer_photo_path)),
        "get_peer_photo creates parent directories",
    )
    ok_result(client, "get_peer_photo", {"chat": "1", "output_path": peer_photo_path, "overwrite": True})
    peer_photo_args = state.last_call("get_peer_photo")
    assert peer_photo_args is not None
    check(peer_photo_args["overwrite"] is True, "get_peer_photo forwards overwrite=true")
    error_result(client, "get_peer_photo", {"chat": "1"}, "output_path is required")

    state.calls.clear()
    user_photo_path = os.path.join(tmp, "user-photo", "album.jpg")
    user_photo = ok_result(
        client,
        "download_user_photo",
        {"photo_id": "4990274204775157162", "user": "1000000001", "output_path": user_photo_path},
    )
    check(user_photo["echo"] == "download_user_photo", "download_user_photo passthrough")
    user_photo_args = state.last_call("download_user_photo")
    assert user_photo_args is not None
    check(
        user_photo_args["photo_id"] == "4990274204775157162"
        and user_photo_args["user"] == "1000000001"
        and user_photo_args["output_path"] == os.path.realpath(user_photo_path)
        and user_photo_args["overwrite"] is False,
        "download_user_photo forwards photo_id/user and resolves output_path",
    )
    check(
        os.path.isdir(os.path.dirname(user_photo_path)),
        "download_user_photo creates parent directories",
    )
    ok_result(
        client,
        "download_user_photo",
        {"photo_id": 12345, "output_path": user_photo_path, "overwrite": True},
    )
    user_photo_args = state.last_call("download_user_photo")
    assert user_photo_args is not None
    check(
        user_photo_args["photo_id"] == 12345
        and "user" not in user_photo_args
        and user_photo_args["overwrite"] is True,
        "download_user_photo accepts integer photo_id and omits user when absent",
    )
    error_result(client, "download_user_photo", {"output_path": user_photo_path}, "photo_id is required")
    error_result(client, "download_user_photo", {"photo_id": "abc", "output_path": user_photo_path}, "photo_id is required")
    error_result(client, "download_user_photo", {"photo_id": 0, "output_path": user_photo_path}, "photo_id is required")
    error_result(client, "download_user_photo", {"photo_id": 1}, "output_path is required")
    error_result(client, "download_user_photo", {"photo_id": 1, "output_path": user_photo_path, "user": " "}, "user must be")

    deleted_story = ok_result(client, "delete_story", {"story_id": 7})
    check(deleted_story["deleted"] is True and deleted_story["count"] == 1, "delete_story passthrough")
    deleted_story_args = state.last_call("delete_story")
    assert deleted_story_args is not None
    check(deleted_story_args["story_id"] == 7, "delete_story forwards story_id")
    ok_result(client, "delete_story", {"story_ids": [7, 8]})
    deleted_story_args = state.last_call("delete_story")
    assert deleted_story_args is not None
    check(deleted_story_args["story_ids"] == [7, 8], "delete_story forwards story_ids")

    state.calls.clear()
    albums = ok_result(client, "get_story_albums")
    check(albums["echo"] == "get_story_albums", "get_story_albums passthrough")
    album_stories = ok_result(
        client,
        "get_story_album_stories",
        {"album_id": 5, "offset": 0, "limit": 20},
    )
    check(album_stories["echo"] == "get_story_album_stories", "get_story_album_stories passthrough")
    album_stories_args = state.last_call("get_story_album_stories")
    assert album_stories_args is not None
    check(
        album_stories_args["album_id"] == 5
        and album_stories_args["offset"] == 0
        and album_stories_args["limit"] == 20,
        "get_story_album_stories forwards album_id/offset/limit",
    )
    created_album = ok_result(
        client,
        "create_story_album",
        {"title": "Trips", "story_ids": [11, 12]},
    )
    check(created_album["echo"] == "create_story_album", "create_story_album passthrough")
    created_album_args = state.last_call("create_story_album")
    assert created_album_args is not None
    check(
        created_album_args["title"] == "Trips"
        and created_album_args["story_ids"] == [11, 12],
        "create_story_album forwards title/story_ids",
    )
    updated_album = ok_result(
        client,
        "update_story_album",
        {
            "album_id": 5,
            "title": "Trips 2",
            "add_story_ids": [13],
            "delete_story_ids": [11],
            "order": [12, 13],
        },
    )
    check(updated_album["echo"] == "update_story_album", "update_story_album passthrough")
    updated_album_args = state.last_call("update_story_album")
    assert updated_album_args is not None
    check(
        updated_album_args["album_id"] == 5
        and updated_album_args["title"] == "Trips 2"
        and updated_album_args["add_story_ids"] == [13]
        and updated_album_args["delete_story_ids"] == [11]
        and updated_album_args["order"] == [12, 13],
        "update_story_album forwards all fields",
    )
    deleted_album = ok_result(client, "delete_story_album", {"album_id": 5})
    check(deleted_album["echo"] == "delete_story_album", "delete_story_album passthrough")
    reordered_albums = ok_result(client, "reorder_story_albums", {"order": [5, 3]})
    check(reordered_albums["echo"] == "reorder_story_albums", "reorder_story_albums passthrough")
    reordered_albums_args = state.last_call("reorder_story_albums")
    assert reordered_albums_args is not None
    check(reordered_albums_args["order"] == [5, 3], "reorder_story_albums forwards order")

    state.calls.clear()
    linked_discussion = ok_result(
        client,
        "set_chat_discussion",
        {"chat": "100", "group": "200"},
    )
    check(linked_discussion["echo"] == "set_chat_discussion", "set_chat_discussion passthrough")
    check(
        state.last_call("set_chat_discussion")["chat"] == "100"
        and state.last_call("set_chat_discussion")["group"] == "200",
        "set_chat_discussion forwards chat/group",
    )
    unlinked_discussion = ok_result(client, "unlink_chat_discussion", {"chat": "100"})
    check(
        unlinked_discussion["echo"] == "unlink_chat_discussion",
        "unlink_chat_discussion passthrough",
    )
    active_sessions = ok_result(client, "get_active_sessions")
    check(active_sessions["echo"] == "get_active_sessions", "get_active_sessions passthrough")
    terminated = ok_result(client, "terminate_session", {"hash": "123456789012345"})
    check(terminated["echo"] == "terminate_session", "terminate_session passthrough")
    check(
        state.last_call("terminate_session")["hash"] == "123456789012345",
        "terminate_session forwards hash",
    )
    terminated_others = ok_result(client, "terminate_other_sessions")
    check(
        terminated_others["echo"] == "terminate_other_sessions",
        "terminate_other_sessions passthrough",
    )
    marked_unread = ok_result(client, "mark_chat_unread", {"chat": "1"})
    check(marked_unread["echo"] == "mark_chat_unread", "mark_chat_unread passthrough")
    retracted = ok_result(client, "retract_vote", {"chat": "1", "message_id": 9})
    check(retracted["echo"] == "retract_vote", "retract_vote passthrough")
    toggled_todo = ok_result(
        client,
        "toggle_todo_item",
        {"chat": "1", "message_id": 9, "completed": [1], "incompleted": [2]},
    )
    check(toggled_todo["echo"] == "toggle_todo_item", "toggle_todo_item passthrough")
    toggled_args = state.last_call("toggle_todo_item")
    assert toggled_args is not None
    check(
        toggled_args["completed"] == [1] and toggled_args["incompleted"] == [2],
        "toggle_todo_item forwards completed/incompleted",
    )
    logged_out = ok_result(client, "logout_account", {"account_index": 3})
    check(logged_out["echo"] == "logout_account", "logout_account passthrough")
    check(
        state.last_call("logout_account")["account_index"] == 3,
        "logout_account forwards account_index",
    )
    deleted_account = ok_result(
        client,
        "delete_account",
        {"password": "secret", "reason": "test cleanup", "account_index": 3},
    )
    check(deleted_account["echo"] == "delete_account", "delete_account passthrough")
    deleted_account_args = state.last_call("delete_account")
    assert deleted_account_args is not None
    check(
        deleted_account_args["password"] == "secret"
        and deleted_account_args["reason"] == "test cleanup"
        and deleted_account_args["account_index"] == 3,
        "delete_account forwards password/reason/account_index",
    )
    clicked_button = ok_result(
        client,
        "click_bot_button",
        {"chat": "178220800", "message_id": 33, "row": 0, "column": 1, "account_index": 0},
    )
    check(clicked_button["echo"] == "click_bot_button", "click_bot_button passthrough")
    clicked_button_args = state.last_call("click_bot_button")
    assert clicked_button_args is not None
    check(
        clicked_button_args["chat"] == "178220800"
        and clicked_button_args["message_id"] == 33
        and clicked_button_args["row"] == 0
        and clicked_button_args["column"] == 1,
        "click_bot_button forwards chat/message_id/row/column",
    )
    clicked_with_password = ok_result(
        client,
        "click_bot_button",
        {
            "chat": "178220800",
            "message_id": 33,
            "row": 0,
            "column": 1,
            "password": "secret",
            "account_index": 0,
        },
    )
    check(
        clicked_with_password["echo"] == "click_bot_button",
        "click_bot_button with password passthrough",
    )
    clicked_with_password_args = state.last_call("click_bot_button")
    assert clicked_with_password_args is not None
    check(
        clicked_with_password_args["password"] == "secret"
        and clicked_with_password_args["row"] == 0
        and clicked_with_password_args["column"] == 1,
        "click_bot_button forwards password",
    )
    bot_menu = ok_result(client, "get_bot_menu_button", {"chat": "178220800"})
    check(bot_menu["echo"] == "get_bot_menu_button", "get_bot_menu_button passthrough")
    check(
        state.last_call("get_bot_menu_button")["chat"] == "178220800",
        "get_bot_menu_button forwards chat",
    )
    password_state = ok_result(client, "get_password_state", {"account_index": 2})
    check(password_state["echo"] == "get_password_state", "get_password_state passthrough")
    check(
        state.last_call("get_password_state")["account_index"] == 2,
        "get_password_state forwards account_index",
    )
    password_set = ok_result(
        client,
        "set_cloud_password",
        {
            "password": "new-secret",
            "current_password": "old-secret",
            "hint": "my hint",
            "account_index": 2,
        },
    )
    check(password_set["echo"] == "set_cloud_password", "set_cloud_password passthrough")
    password_set_args = state.last_call("set_cloud_password")
    assert password_set_args is not None
    check(
        password_set_args["password"] == "new-secret"
        and password_set_args["current_password"] == "old-secret"
        and password_set_args["hint"] == "my hint"
        and password_set_args["account_index"] == 2,
        "set_cloud_password forwards password/current_password/hint/account_index",
    )
    password_removed = ok_result(
        client,
        "remove_cloud_password",
        {"current_password": "old-secret"},
    )
    check(
        password_removed["echo"] == "remove_cloud_password",
        "remove_cloud_password passthrough",
    )
    check(
        state.last_call("remove_cloud_password")["current_password"] == "old-secret",
        "remove_cloud_password forwards current_password",
    )
    password_email = ok_result(
        client,
        "set_cloud_password_email",
        {"email": "user@example.com", "current_password": "old-secret"},
    )
    check(
        password_email["echo"] == "set_cloud_password_email",
        "set_cloud_password_email passthrough",
    )
    password_email_args = state.last_call("set_cloud_password_email")
    assert password_email_args is not None
    check(
        password_email_args["email"] == "user@example.com"
        and password_email_args["current_password"] == "old-secret",
        "set_cloud_password_email forwards email/current_password",
    )
    password_email_confirmed = ok_result(
        client,
        "confirm_cloud_password_email",
        {"code": "12345"},
    )
    check(
        password_email_confirmed["echo"] == "confirm_cloud_password_email",
        "confirm_cloud_password_email passthrough",
    )
    check(
        state.last_call("confirm_cloud_password_email")["code"] == "12345",
        "confirm_cloud_password_email forwards code",
    )
    login_email_code = ok_result(
        client,
        "send_login_email_code",
        {"email": "new@example.com", "account_index": 5},
    )
    check(
        login_email_code["echo"] == "send_login_email_code",
        "send_login_email_code passthrough",
    )
    login_email_code_args = state.last_call("send_login_email_code")
    assert login_email_code_args is not None
    check(
        login_email_code_args["email"] == "new@example.com"
        and login_email_code_args["account_index"] == 5,
        "send_login_email_code forwards email/account_index",
    )
    login_email_verified = ok_result(
        client,
        "verify_login_email",
        {"code": "54321", "account_index": 5},
    )
    check(
        login_email_verified["echo"] == "verify_login_email",
        "verify_login_email passthrough",
    )
    login_email_verified_args = state.last_call("verify_login_email")
    assert login_email_verified_args is not None
    check(
        login_email_verified_args["code"] == "54321"
        and login_email_verified_args["account_index"] == 5,
        "verify_login_email forwards code/account_index",
    )
    replies = ok_result(
        client,
        "get_message_replies",
        {"chat": "100", "message_id": 2, "limit": 10, "before_id": 50},
    )
    check(replies["echo"] == "get_message_replies", "get_message_replies passthrough")
    replies_args = state.last_call("get_message_replies")
    assert replies_args is not None
    check(
        replies_args["chat"] == "100"
        and replies_args["message_id"] == 2
        and replies_args["limit"] == 10
        and replies_args["before_id"] == 50,
        "get_message_replies forwards chat/message_id/limit/before_id",
    )
    resolved = ok_result(
        client,
        "resolve_username",
        {"username": "@SpamBot", "account_index": 5},
    )
    check(resolved["echo"] == "resolve_username", "resolve_username passthrough")
    resolved_args = state.last_call("resolve_username")
    assert resolved_args is not None
    check(
        resolved_args["username"] == "@SpamBot"
        and resolved_args["account_index"] == 5,
        "resolve_username forwards username/account_index",
    )
    resolved_phone = ok_result(
        client,
        "resolve_phone",
        {"phone": "+1 555-0100", "account_index": 5},
    )
    check(resolved_phone["echo"] == "resolve_phone", "resolve_phone passthrough")
    resolved_phone_args = state.last_call("resolve_phone")
    assert resolved_phone_args is not None
    check(
        resolved_phone_args["phone"] == "+1 555-0100"
        and resolved_phone_args["account_index"] == 5,
        "resolve_phone forwards phone/account_index",
    )
    peer_settings = ok_result(
        client,
        "get_peer_settings",
        {"chat": "178220800", "account_index": 5},
    )
    check(peer_settings["echo"] == "get_peer_settings", "get_peer_settings passthrough")
    peer_settings_args = state.last_call("get_peer_settings")
    assert peer_settings_args is not None
    check(
        peer_settings_args["chat"] == "178220800"
        and peer_settings_args["account_index"] == 5,
        "get_peer_settings forwards chat/account_index",
    )
    checked_username = ok_result(
        client,
        "check_username",
        {"username": "@mcp_test_name", "chat": "100", "account_index": 5},
    )
    check(checked_username["echo"] == "check_username", "check_username passthrough")
    checked_username_args = state.last_call("check_username")
    assert checked_username_args is not None
    check(
        checked_username_args["username"] == "@mcp_test_name"
        and checked_username_args["chat"] == "100"
        and checked_username_args["account_index"] == 5,
        "check_username forwards username/chat/account_index",
    )
    invite_info = ok_result(
        client,
        "get_chat_invite_info",
        {"link": "https://t.me/+AbCdEf123", "account_index": 5},
    )
    check(
        invite_info["echo"] == "get_chat_invite_info",
        "get_chat_invite_info passthrough",
    )
    invite_info_args = state.last_call("get_chat_invite_info")
    assert invite_info_args is not None
    check(
        invite_info_args["link"] == "https://t.me/+AbCdEf123"
        and invite_info_args["account_index"] == 5,
        "get_chat_invite_info forwards link/account_index",
    )
    story_reaction = ok_result(
        client,
        "send_story_reaction",
        {
            "chat": "100",
            "story_id": 7,
            "emoji": "❤",
            "add_to_recent": True,
            "account_index": 5,
        },
    )
    check(
        story_reaction["echo"] == "send_story_reaction",
        "send_story_reaction passthrough",
    )
    story_reaction_args = state.last_call("send_story_reaction")
    assert story_reaction_args is not None
    check(
        story_reaction_args["chat"] == "100"
        and story_reaction_args["story_id"] == 7
        and story_reaction_args["emoji"] == "❤"
        and story_reaction_args["add_to_recent"] is True,
        "send_story_reaction forwards chat/story_id/emoji/add_to_recent",
    )
    notify_settings = ok_result(
        client,
        "get_chat_notify_settings",
        {"chat": "100", "account_index": 5},
    )
    check(
        notify_settings["echo"] == "get_chat_notify_settings",
        "get_chat_notify_settings passthrough",
    )
    notify_settings_args = state.last_call("get_chat_notify_settings")
    assert notify_settings_args is not None
    check(
        notify_settings_args["chat"] == "100"
        and notify_settings_args["account_index"] == 5,
        "get_chat_notify_settings forwards chat/account_index",
    )
    web_preview = ok_result(
        client,
        "get_web_page_preview",
        {"url": "https://example.com", "account_index": 5},
    )
    check(web_preview["echo"] == "get_web_page_preview", "get_web_page_preview passthrough")
    web_preview_args = state.last_call("get_web_page_preview")
    assert web_preview_args is not None
    check(
        web_preview_args["url"] == "https://example.com"
        and web_preview_args["account_index"] == 5,
        "get_web_page_preview forwards url/account_index",
    )
    bot_info = ok_result(
        client,
        "get_bot_info",
        {"chat": "178220800", "lang_code": "zh-hans", "account_index": 5},
    )
    check(bot_info["echo"] == "get_bot_info", "get_bot_info passthrough")
    bot_info_args = state.last_call("get_bot_info")
    assert bot_info_args is not None
    check(
        bot_info_args["chat"] == "178220800"
        and bot_info_args["lang_code"] == "zh-hans"
        and bot_info_args["account_index"] == 5,
        "get_bot_info forwards chat/lang_code/account_index",
    )
    recommendations = ok_result(
        client,
        "get_channel_recommendations",
        {"chat": "100", "account_index": 5},
    )
    check(
        recommendations["echo"] == "get_channel_recommendations",
        "get_channel_recommendations passthrough",
    )
    recommendations_args = state.last_call("get_channel_recommendations")
    assert recommendations_args is not None
    check(
        recommendations_args["chat"] == "100"
        and recommendations_args["account_index"] == 5,
        "get_channel_recommendations forwards chat/account_index",
    )
    effects = ok_result(
        client,
        "get_available_effects",
        {"hash": 123, "account_index": 5},
    )
    check(effects["echo"] == "get_available_effects", "get_available_effects passthrough")
    effects_args = state.last_call("get_available_effects")
    assert effects_args is not None
    check(
        effects_args["hash"] == 123 and effects_args["account_index"] == 5,
        "get_available_effects forwards hash/account_index",
    )
    story_to_chat = ok_result(
        client,
        "send_story_to_chat",
        {
            "chat": "100",
            "story_chat": "200",
            "story_id": 7,
            "caption": "**hi**",
            "parse_mode": "Markdown",
            "noforwards": True,
            "invert_media": True,
            "send_as": "300",
            "effect": "999",
            "account_index": 5,
        },
    )
    check(story_to_chat["echo"] == "send_story_to_chat", "send_story_to_chat passthrough")
    story_to_chat_args = state.last_call("send_story_to_chat")
    assert story_to_chat_args is not None
    check(
        story_to_chat_args["chat"] == "100"
        and story_to_chat_args["story_chat"] == "200"
        and story_to_chat_args["story_id"] == 7
        and story_to_chat_args["caption"] == "hi"
        and story_to_chat_args["noforwards"] is True
        and story_to_chat_args["invert_media"] is True
        and story_to_chat_args["send_as"] == "300"
        and story_to_chat_args["effect"] == "999"
        and story_to_chat_args["account_index"] == 5,
        "send_story_to_chat forwards story fields, rich caption and send options",
    )
    transcribe = ok_result(
        client,
        "transcribe_voice",
        {"chat": "100", "message_id": 42, "account_index": 5},
    )
    check(transcribe["echo"] == "transcribe_voice", "transcribe_voice passthrough")
    transcribe_args = state.last_call("transcribe_voice")
    assert transcribe_args is not None
    check(
        transcribe_args["chat"] == "100"
        and transcribe_args["message_id"] == 42
        and transcribe_args["account_index"] == 5,
        "transcribe_voice forwards chat/message_id/account_index",
    )
    admined = ok_result(
        client,
        "get_admined_public_channels",
        {"by_location": True, "check_limit": True, "account_index": 5},
    )
    check(
        admined["echo"] == "get_admined_public_channels",
        "get_admined_public_channels passthrough",
    )
    admined_args = state.last_call("get_admined_public_channels")
    assert admined_args is not None
    check(
        admined_args["by_location"] is True
        and admined_args["check_limit"] is True
        and admined_args["account_index"] == 5,
        "get_admined_public_channels forwards flags/account_index",
    )
    report = ok_result(
        client,
        "report_messages",
        {
            "chat": "100",
            "message_ids": [3, 4],
            "option": "c3BhbQ==",
            "comment": "spam",
            "account_index": 5,
        },
    )
    check(report["echo"] == "report_messages", "report_messages passthrough")
    report_args = state.last_call("report_messages")
    assert report_args is not None
    check(
        report_args["chat"] == "100"
        and report_args["message_ids"] == [3, 4]
        and report_args["option"] == "c3BhbQ=="
        and report_args["comment"] == "spam"
        and report_args["account_index"] == 5,
        "report_messages forwards chat/message_ids/option/comment",
    )
    report_spam = ok_result(
        client,
        "report_spam",
        {
            "chat": "100",
            "sender": "200",
            "message_ids": [5],
            "account_index": 5,
        },
    )
    check(report_spam["echo"] == "report_spam", "report_spam passthrough")
    report_spam_args = state.last_call("report_spam")
    assert report_spam_args is not None
    check(
        report_spam_args["chat"] == "100"
        and report_spam_args["sender"] == "200"
        and report_spam_args["message_ids"] == [5]
        and report_spam_args["account_index"] == 5,
        "report_spam forwards chat/sender/message_ids",
    )
    external_media = ok_result(
        client,
        "send_external_media",
        {
            "chat": "100",
            "url": "https://telegram.org/img/t_logo.png",
            "kind": "document",
            "caption": "**hi**",
            "parse_mode": "Markdown",
            "spoiler": True,
            "ttl_seconds": 60,
            "noforwards": True,
            "invert_media": True,
            "send_as": "300",
            "effect": "999",
            "account_index": 5,
        },
    )
    check(
        external_media["echo"] == "send_external_media",
        "send_external_media passthrough",
    )
    external_media_args = state.last_call("send_external_media")
    assert external_media_args is not None
    check(
        external_media_args["chat"] == "100"
        and external_media_args["url"] == "https://telegram.org/img/t_logo.png"
        and external_media_args["kind"] == "document"
        and external_media_args["caption"] == "hi"
        and "parse_mode" not in external_media_args
        and external_media_args["spoiler"] is True
        and external_media_args["ttl_seconds"] == 60
        and external_media_args["noforwards"] is True
        and external_media_args["invert_media"] is True
        and external_media_args["send_as"] == "300"
        and external_media_args["effect"] == "999"
        and external_media_args["account_index"] == 5,
        "send_external_media forwards url/kind, rich caption and send options",
    )
    live_location = ok_result(
        client,
        "send_live_location",
        {
            "chat": "100",
            "latitude": 55.75,
            "longitude": 37.62,
            "period": 3600,
            "heading": 90,
            "proximity_notification_radius": 500,
            "noforwards": True,
            "send_as": "300",
            "effect": "999",
            "account_index": 5,
        },
    )
    check(
        live_location["echo"] == "send_live_location",
        "send_live_location passthrough",
    )
    live_location_args = state.last_call("send_live_location")
    assert live_location_args is not None
    check(
        live_location_args["chat"] == "100"
        and live_location_args["latitude"] == 55.75
        and live_location_args["longitude"] == 37.62
        and live_location_args["period"] == 3600
        and live_location_args["heading"] == 90
        and live_location_args["proximity_notification_radius"] == 500
        and live_location_args["noforwards"] is True
        and live_location_args["send_as"] == "300"
        and live_location_args["effect"] == "999"
        and live_location_args["account_index"] == 5,
        "send_live_location forwards coordinates/options",
    )
    stop_location = ok_result(
        client,
        "stop_live_location",
        {
            "chat": "100",
            "message_id": 77,
            "latitude": 55.75,
            "longitude": 37.62,
            "account_index": 5,
        },
    )
    check(
        stop_location["echo"] == "stop_live_location",
        "stop_live_location passthrough",
    )
    stop_location_args = state.last_call("stop_live_location")
    assert stop_location_args is not None
    check(
        stop_location_args["chat"] == "100"
        and stop_location_args["message_id"] == 77
        and stop_location_args["latitude"] == 55.75
        and stop_location_args["longitude"] == 37.62
        and stop_location_args["account_index"] == 5,
        "stop_live_location forwards chat/message_id/coordinates",
    )
    notify = ok_result(
        client,
        "set_chat_notify_settings",
        {
            "chat": "100",
            "show_previews": False,
            "mute_until": 123,
            "sound": "none",
            "stories_muted": True,
            "account_index": 5,
        },
    )
    check(notify["echo"] == "set_chat_notify_settings", "set_chat_notify_settings passthrough")
    notify_args = state.last_call("set_chat_notify_settings")
    assert notify_args is not None
    check(
        notify_args["chat"] == "100"
        and notify_args["show_previews"] is False
        and notify_args["mute_until"] == 123
        and notify_args["sound"] == "none"
        and notify_args["stories_muted"] is True
        and notify_args["account_index"] == 5,
        "set_chat_notify_settings forwards fields",
    )
    faved = ok_result(client, "get_faved_stickers", {"limit": 10, "offset": 2, "account_index": 5})
    check(faved["echo"] == "get_faved_stickers", "get_faved_stickers passthrough")
    check(
        state.last_call("get_faved_stickers")["limit"] == 10
        and state.last_call("get_faved_stickers")["offset"] == 2,
        "get_faved_stickers forwards limit/offset",
    )
    recent_st = ok_result(client, "get_recent_stickers", {"limit": 20, "attached": True, "account_index": 5})
    check(recent_st["echo"] == "get_recent_stickers", "get_recent_stickers passthrough")
    check(
        state.last_call("get_recent_stickers")["attached"] is True,
        "get_recent_stickers forwards attached",
    )
    fave = ok_result(client, "fave_sticker", {"document_id": "12345", "unfave": True, "account_index": 5})
    check(fave["echo"] == "fave_sticker", "fave_sticker passthrough")
    check(
        state.last_call("fave_sticker")["document_id"] == "12345"
        and state.last_call("fave_sticker")["unfave"] is True,
        "fave_sticker forwards document_id/unfave",
    )
    toggle_set = ok_result(client, "toggle_sticker_set", {"set": "AnimatedEmojis", "archive": True, "account_index": 5})
    check(toggle_set["echo"] == "toggle_sticker_set", "toggle_sticker_set passthrough")
    check(
        state.last_call("toggle_sticker_set")["set"] == "AnimatedEmojis"
        and state.last_call("toggle_sticker_set")["archive"] is True,
        "toggle_sticker_set forwards set/archive",
    )
    save_gif = ok_result(client, "save_gif", {"document_id": "777", "unsave": False, "account_index": 5})
    check(save_gif["echo"] == "save_gif", "save_gif passthrough")
    check(state.last_call("save_gif")["document_id"] == "777", "save_gif forwards document_id")
    inline_results = ok_result(
        client,
        "get_inline_bot_results",
        {"bot": "@gif", "query": "cats", "offset": "next", "chat": "100", "account_index": 5},
    )
    check(inline_results["echo"] == "get_inline_bot_results", "get_inline_bot_results passthrough")
    inline_args = state.last_call("get_inline_bot_results")
    assert inline_args is not None
    check(
        inline_args["bot"] == "@gif"
        and inline_args["query"] == "cats"
        and inline_args["offset"] == "next"
        and inline_args["chat"] == "100",
        "get_inline_bot_results forwards bot/query/offset/chat",
    )
    inline_send = ok_result(
        client,
        "send_inline_bot_result",
        {
            "chat": "100",
            "query_id": "555",
            "result_id": "res-1",
            "hide_via": True,
            "send_as": "300",
            "account_index": 5,
        },
    )
    check(inline_send["echo"] == "send_inline_bot_result", "send_inline_bot_result passthrough")
    inline_send_args = state.last_call("send_inline_bot_result")
    assert inline_send_args is not None
    check(
        inline_send_args["chat"] == "100"
        and inline_send_args["query_id"] == "555"
        and inline_send_args["result_id"] == "res-1"
        and inline_send_args["hide_via"] is True
        and inline_send_args["send_as"] == "300",
        "send_inline_bot_result forwards query_id/result_id/hide_via/send_as",
    )
    left = ok_result(client, "get_left_channels", {"offset": 10, "account_index": 5})
    check(left["echo"] == "get_left_channels", "get_left_channels passthrough")
    check(state.last_call("get_left_channels")["offset"] == 10, "get_left_channels forwards offset")
    statuses = ok_result(client, "get_contact_statuses", {"account_index": 5})
    check(statuses["echo"] == "get_contact_statuses", "get_contact_statuses passthrough")
    top_reactions = ok_result(client, "get_top_reactions", {"limit": 50, "account_index": 5})
    check(top_reactions["echo"] == "get_top_reactions", "get_top_reactions passthrough")
    check(state.last_call("get_top_reactions")["limit"] == 50, "get_top_reactions forwards limit")
    recent_reactions = ok_result(client, "get_recent_reactions", {"limit": 30, "account_index": 5})
    check(recent_reactions["echo"] == "get_recent_reactions", "get_recent_reactions passthrough")
    check(state.last_call("get_recent_reactions")["limit"] == 30, "get_recent_reactions forwards limit")
    default_reaction = ok_result(client, "set_default_reaction", {"emoji": "👍", "account_index": 5})
    check(default_reaction["echo"] == "set_default_reaction", "set_default_reaction passthrough")
    check(state.last_call("set_default_reaction")["emoji"] == "👍", "set_default_reaction forwards emoji")
    cleared = ok_result(client, "clear_recent_reactions", {"account_index": 5})
    check(cleared["echo"] == "clear_recent_reactions", "clear_recent_reactions passthrough")
    reactions_notify = ok_result(client, "get_reactions_notify_settings", {"account_index": 5})
    check(reactions_notify["echo"] == "get_reactions_notify_settings", "get_reactions_notify_settings passthrough")
    set_reactions_notify = ok_result(
        client,
        "set_reactions_notify_settings",
        {
            "messages_notify_from": "all",
            "stories_notify_from": "contacts",
            "poll_votes_notify_from": "none",
            "show_previews": False,
            "sound": "none",
            "account_index": 5,
        },
    )
    check(set_reactions_notify["echo"] == "set_reactions_notify_settings", "set_reactions_notify_settings passthrough")
    set_rn_args = state.last_call("set_reactions_notify_settings")
    assert set_rn_args is not None
    check(
        set_rn_args["messages_notify_from"] == "all"
        and set_rn_args["stories_notify_from"] == "contacts"
        and set_rn_args["poll_votes_notify_from"] == "none"
        and set_rn_args["show_previews"] is False
        and set_rn_args["sound"] == "none",
        "set_reactions_notify_settings forwards fields",
    )
    emoji_status = ok_result(client, "get_emoji_status", {"chat": "100", "account_index": 5})
    check(emoji_status["echo"] == "get_emoji_status", "get_emoji_status passthrough")
    check(state.last_call("get_emoji_status")["chat"] == "100", "get_emoji_status forwards chat")
    set_emoji = ok_result(
        client,
        "set_emoji_status",
        {"chat": "100", "document_id": "888", "until": 999, "account_index": 5},
    )
    check(set_emoji["echo"] == "set_emoji_status", "set_emoji_status passthrough")
    set_emoji_args = state.last_call("set_emoji_status")
    assert set_emoji_args is not None
    check(
        set_emoji_args["chat"] == "100"
        and set_emoji_args["document_id"] == "888"
        and set_emoji_args["until"] == 999,
        "set_emoji_status forwards chat/document_id/until",
    )
    calendar = ok_result(
        client,
        "get_search_results_calendar",
        {"chat": "100", "filter": "photo", "offset_id": 5, "offset_date": 1000, "account_index": 5},
    )
    check(calendar["echo"] == "get_search_results_calendar", "get_search_results_calendar passthrough")
    calendar_args = state.last_call("get_search_results_calendar")
    assert calendar_args is not None
    check(
        calendar_args["chat"] == "100"
        and calendar_args["filter"] == "photo"
        and calendar_args["offset_id"] == 5
        and calendar_args["offset_date"] == 1000,
        "get_search_results_calendar forwards fields",
    )
    positions = ok_result(
        client,
        "get_search_results_positions",
        {"chat": "100", "filter": "photo", "offset_id": 5, "limit": 20, "account_index": 5},
    )
    check(positions["echo"] == "get_search_results_positions", "get_search_results_positions passthrough")
    check(
        state.last_call("get_search_results_positions")["limit"] == 20
        and state.last_call("get_search_results_positions")["filter"] == "photo",
        "get_search_results_positions forwards filter/limit",
    )
    edit_data = ok_result(client, "get_message_edit_data", {"chat": "100", "message_id": 7, "account_index": 5})
    check(edit_data["echo"] == "get_message_edit_data", "get_message_edit_data passthrough")
    outbox = ok_result(client, "get_outbox_read_date", {"chat": "100", "message_id": 8, "account_index": 5})
    check(outbox["echo"] == "get_outbox_read_date", "get_outbox_read_date passthrough")
    admined_bots = ok_result(client, "get_admined_bots", {"account_index": 5})
    check(admined_bots["echo"] == "get_admined_bots", "get_admined_bots passthrough")
    story_chats = ok_result(client, "get_chats_to_send_story", {"account_index": 5})
    check(story_chats["echo"] == "get_chats_to_send_story", "get_chats_to_send_story passthrough")
    report_reaction = ok_result(
        client,
        "report_reaction",
        {"chat": "100", "message_id": 9, "sender": "200", "account_index": 5},
    )
    check(report_reaction["echo"] == "report_reaction", "report_reaction passthrough")
    rr_args = state.last_call("report_reaction")
    assert rr_args is not None
    check(
        rr_args["chat"] == "100"
        and rr_args["message_id"] == 9
        and rr_args["sender"] == "200",
        "report_reaction forwards chat/message_id/sender",
    )
    multi_reaction = ok_result(
        client,
        "send_reaction",
        {"chat": "100", "message_id": 7, "emojis": ["👍", "🔥"], "account_index": 5},
    )
    check(multi_reaction["echo"] == "send_reaction", "send_reaction emojis passthrough")
    multi_args = state.last_call("send_reaction")
    assert multi_args is not None
    check(
        multi_args["emojis"] == ["👍", "🔥"]
        and multi_args["chat"] == "100"
        and multi_args["message_id"] == 7,
        "send_reaction forwards emojis array",
    )
    search_sets = ok_result(
        client,
        "search_sticker_sets",
        {
            "query": "cats",
            "exclude_featured": True,
            "limit": 10,
            "offset": 2,
            "stickers_per_set": 1,
            "account_index": 5,
        },
    )
    check(
        search_sets["echo"] == "search_sticker_sets",
        "search_sticker_sets passthrough",
    )
    search_sets_args = state.last_call("search_sticker_sets")
    assert search_sets_args is not None
    check(
        search_sets_args["query"] == "cats"
        and search_sets_args["exclude_featured"] is True
        and search_sets_args["limit"] == 10
        and search_sets_args["offset"] == 2
        and search_sets_args["stickers_per_set"] == 1,
        "search_sticker_sets forwards query/flags/paging",
    )
    featured = ok_result(
        client,
        "get_featured_stickers",
        {"limit": 20, "offset": 1, "stickers_per_set": 2, "account_index": 5},
    )
    check(featured["echo"] == "get_featured_stickers", "get_featured_stickers passthrough")
    featured_args = state.last_call("get_featured_stickers")
    assert featured_args is not None
    check(
        featured_args["limit"] == 20
        and featured_args["offset"] == 1
        and featured_args["stickers_per_set"] == 2,
        "get_featured_stickers forwards paging",
    )
    recent_sticker = ok_result(
        client,
        "save_recent_sticker",
        {"document_id": "999", "unsave": True, "attached": True, "account_index": 5},
    )
    check(recent_sticker["echo"] == "save_recent_sticker", "save_recent_sticker passthrough")
    recent_sticker_args = state.last_call("save_recent_sticker")
    assert recent_sticker_args is not None
    check(
        recent_sticker_args["document_id"] == "999"
        and recent_sticker_args["unsave"] is True
        and recent_sticker_args["attached"] is True,
        "save_recent_sticker forwards document_id/unsave/attached",
    )
    for tool_name, tool_args in (
        ("get_my_stickers", {"offset_id": "123", "limit": 10, "stickers_per_set": 1, "account_index": 5}),
        ("read_featured_stickers", {"ids": ["1", "2"], "account_index": 5}),
        ("get_featured_emoji_stickers", {"limit": 5, "offset": 1, "stickers_per_set": 1, "account_index": 5}),
        ("search_emoji_sticker_sets", {"query": "smile", "exclude_featured": True, "limit": 5, "account_index": 5}),
        ("get_groups_for_discussion", {"account_index": 5}),
        ("get_pinned_stories", {"chat": "100", "offset_id": 3, "limit": 10, "account_index": 5}),
        ("get_archived_stories", {"chat": "100", "offset_id": 4, "limit": 10, "account_index": 5}),
        ("get_messages_reactions", {"chat": "100", "message_ids": [1, 2], "account_index": 5}),
        ("get_available_reactions", {"hash": 7, "account_index": 5}),
        ("get_default_tag_reactions", {"account_index": 5}),
        ("get_authorization_ttl", {"account_index": 5}),
        ("set_authorization_ttl", {"days": 30, "account_index": 5}),
        ("change_authorization_settings", {"hash": "0", "calls_disabled": True, "confirmed": True, "account_index": 5}),
        ("update_personal_channel", {"chat": "100", "account_index": 5}),
        ("get_contact_sign_up_notification", {"account_index": 5}),
        ("set_contact_sign_up_notification", {"silent": True, "account_index": 5}),
        ("get_saved_ringtones", {"account_index": 5}),
        ("save_ringtone", {"document_id": "999", "unsave": True, "account_index": 5}),
        ("get_saved_dialogs", {"exclude_pinned": True, "limit": 20, "offset_id": 1, "offset_date": 2, "account_index": 5}),
        ("get_pinned_saved_dialogs", {"account_index": 5}),
        ("get_saved_history", {"chat": "100", "limit": 20, "offset_id": 1, "account_index": 5}),
        ("toggle_saved_dialog_pin", {"chat": "100", "pinned": True, "account_index": 5}),
        ("get_quick_replies", {"account_index": 5}),
        ("get_quick_reply_messages", {"shortcut_id": 3, "ids": [1], "limit": 10, "account_index": 5}),
        ("get_attach_menu_bots", {"account_index": 5}),
        ("get_attach_menu_bot", {"bot": "@gif", "account_index": 5}),
        ("toggle_bot_in_attach_menu", {"bot": "@gif", "enabled": True, "write_allowed": True, "account_index": 5}),
        ("get_emoji_keywords", {"lang_code": "zh-hans", "account_index": 5}),
        ("get_emoji_keywords_languages", {"lang_codes": ["en", "zh-hans"], "account_index": 5}),
        ("get_attached_stickers", {"photo_id": "123", "stickers_per_set": 1, "account_index": 5}),
        ("get_suggested_dialog_filters", {"account_index": 5}),
    ):
        echoed = ok_result(client, tool_name, tool_args)
        check(echoed["echo"] == tool_name, f"{tool_name} passthrough")
        forwarded = state.last_call(tool_name)
        assert forwarded is not None
        for key, value in tool_args.items():
            check(forwarded.get(key) == value, f"{tool_name} forwards {key}")
    emoji_scope = ok_result(client, "get_emoji_status", {"scope": "recent", "account_index": 5})
    check(emoji_scope["echo"] == "get_emoji_status", "get_emoji_status scope passthrough")
    check(state.last_call("get_emoji_status")["scope"] == "recent", "get_emoji_status forwards scope")
    state.calls.clear()
    forced_preview = ok_result(
        client,
        "send_message",
        {
            "chat": "100",
            "text": "see https://telegram.org",
            "force_large_media": True,
            "webpage_optional": False,
            "noforwards": True,
            "invert_media": True,
            "send_as": "300",
            "effect": 42,
            "account_index": 5,
        },
    )
    check(forced_preview["sent"] is True, "send_message forced preview passthrough")
    forced_preview_args = state.last_call("send_message")
    assert forced_preview_args is not None
    check(
        forced_preview_args["force_large_media"] is True
        and forced_preview_args["webpage_optional"] is False
        and forced_preview_args["noforwards"] is True
        and forced_preview_args["invert_media"] is True
        and forced_preview_args["send_as"] == "300"
        and forced_preview_args["effect"] == 42,
        "send_message forwards force preview and common send options",
    )
    reply_forced = ok_result(
        client,
        "reply_to_message",
        {
            "chat": "100",
            "message_id": 9,
            "text": "see https://telegram.org",
            "force_small_media": True,
            "noforwards": True,
            "account_index": 5,
        },
    )
    check(reply_forced["sent"] is True, "reply_to_message forced preview passthrough")
    reply_forced_args = state.last_call("send_message")
    assert reply_forced_args is not None
    check(
        reply_forced_args["reply_to_id"] == 9
        and reply_forced_args["force_small_media"] is True
        and reply_forced_args["noforwards"] is True,
        "reply_to_message forwards force_small_media/noforwards",
    )

    state.calls.clear()
    existing_edit = ok_result(
        client,
        "edit_message_media",
        {"chat": "1", "message_id": 10, "photo_id": "555"},
    )
    check(existing_edit["edited"] is True, "edit_message_media by photo_id passthrough")
    existing_args = state.last_call("edit_message_media")
    assert existing_args is not None
    check(existing_args["photo_id"] == "555" and "file_path" not in existing_args, "edit_message_media forwards photo_id")

    # 5. download_media path resolution and validation
    state.calls.clear()
    output = os.path.join(tmp, "nested", "file.bin")
    downloaded = ok_result(
        client,
        "download_media",
        {"chat": "1", "message_id": 5, "output_path": output},
    )
    check(downloaded["size"] == 123, "download_media returns mock result")
    check(os.path.isdir(os.path.dirname(output)), "download_media creates parent directories")
    download_args = state.last_call("download_media")
    assert download_args is not None
    check(download_args["output_path"] == os.path.realpath(output), "download_media resolves absolute path")
    check(download_args["overwrite"] is False, "download_media overwrite defaults to false")
    state.calls.clear()
    ok_result(
        client,
        "download_media",
        {"chat": "1", "message_id": 5, "output_path": output, "overwrite": True},
    )
    download_args = state.last_call("download_media")
    assert download_args is not None
    check(download_args["overwrite"] is True, "download_media forwards overwrite=true")
    error_result(client, "download_media", {"chat": "1", "message_id": 5}, "output_path is required")

    # 5b. download_sticker path resolution, thumb flag and validation
    state.calls.clear()
    sticker_out = os.path.join(tmp, "stickers", "s.tgs")
    sticker_dl = ok_result(
        client,
        "download_sticker",
        {"document_id": "12345", "output_path": sticker_out, "account_index": 5},
    )
    check(
        sticker_dl["size"] == 789 and sticker_dl["format"] == "tgs",
        "download_sticker returns mock result",
    )
    check(os.path.isdir(os.path.dirname(sticker_out)), "download_sticker creates parent directories")
    sticker_args = state.last_call("download_sticker")
    assert sticker_args is not None
    check(sticker_args["document_id"] == "12345", "download_sticker forwards document_id")
    check(
        sticker_args["output_path"] == os.path.realpath(sticker_out),
        "download_sticker resolves absolute path",
    )
    check(
        sticker_args["overwrite"] is False and sticker_args["thumb"] is False,
        "download_sticker defaults overwrite/thumb to false",
    )
    check(sticker_args["account_index"] == 5, "download_sticker forwards account_index")
    state.calls.clear()
    thumb_out = os.path.join(tmp, "stickers", "s.png")
    sticker_thumb = ok_result(
        client,
        "download_sticker",
        {"document_id": 12345, "output_path": thumb_out, "thumb": True, "overwrite": True},
    )
    check(
        sticker_thumb["thumb"] is True and sticker_thumb["width"] == 128,
        "download_sticker thumb returns mock result",
    )
    sticker_args = state.last_call("download_sticker")
    assert sticker_args is not None
    check(sticker_args["document_id"] == 12345, "download_sticker forwards numeric document_id")
    check(
        sticker_args["thumb"] is True and sticker_args["overwrite"] is True,
        "download_sticker forwards thumb/overwrite",
    )
    error_result(client, "download_sticker", {"document_id": "1"}, "output_path is required")
    error_result(
        client,
        "download_sticker",
        {"document_id": "abc", "output_path": thumb_out},
        "document_id",
    )
    error_result(
        client,
        "download_sticker",
        {"document_id": True, "output_path": thumb_out},
        "document_id",
    )
    error_result(
        client,
        "download_sticker",
        {"document_id": "1", "output_path": thumb_out, "thumb": "yes"},
        "thumb must be a boolean",
    )
    error_result(
        client,
        "download_sticker",
        {"document_id": "1", "output_path": thumb_out, "overwrite": 1},
        "overwrite must be a boolean",
    )

    # 5c. archived/old featured stickers, stories by id, story pinning and close friends
    archived_stickers = ok_result(
        client,
        "get_archived_stickers",
        {"offset_id": "9", "limit": 5, "masks": True, "stickers_per_set": 1, "account_index": 5},
    )
    check(archived_stickers["echo"] == "get_archived_stickers", "get_archived_stickers passthrough")
    check(archived_stickers["masks"] is True, "get_archived_stickers returns masks flag")
    archived_stickers_args = state.last_call("get_archived_stickers")
    assert archived_stickers_args is not None
    check(
        archived_stickers_args["offset_id"] == "9"
        and archived_stickers_args["limit"] == 5
        and archived_stickers_args["masks"] is True
        and archived_stickers_args["stickers_per_set"] == 1
        and archived_stickers_args["account_index"] == 5,
        "get_archived_stickers forwards paging/masks",
    )
    old_featured = ok_result(
        client,
        "get_old_featured_stickers",
        {"limit": 5, "offset": 2, "stickers_per_set": 1, "account_index": 5},
    )
    check(old_featured["echo"] == "get_old_featured_stickers", "get_old_featured_stickers passthrough")
    old_featured_args = state.last_call("get_old_featured_stickers")
    assert old_featured_args is not None
    check(
        old_featured_args["limit"] == 5
        and old_featured_args["offset"] == 2
        and old_featured_args["stickers_per_set"] == 1
        and old_featured_args["account_index"] == 5,
        "get_old_featured_stickers forwards paging",
    )
    pinned = ok_result(
        client,
        "toggle_story_pinned",
        {"chat": "100", "story_ids": [1, 2], "pinned": True, "account_index": 5},
    )
    check(pinned["echo"] == "toggle_story_pinned" and pinned["pinned"] is True, "toggle_story_pinned passthrough")
    pinned_args = state.last_call("toggle_story_pinned")
    assert pinned_args is not None
    check(
        pinned_args["chat"] == "100"
        and pinned_args["story_ids"] == [1, 2]
        and pinned_args["pinned"] is True
        and pinned_args["account_index"] == 5,
        "toggle_story_pinned forwards chat/story_ids/pinned",
    )
    ok_result(client, "toggle_story_pinned", {"story_id": 3, "pinned": False})
    pinned_single = state.last_call("toggle_story_pinned")
    assert pinned_single is not None
    check(
        pinned_single["story_id"] == 3 and pinned_single["pinned"] is False,
        "toggle_story_pinned forwards single story_id",
    )
    pinned_top = ok_result(
        client,
        "toggle_story_pinned_to_top",
        {"story_id": 3, "pinned": True, "account_index": 5},
    )
    check(
        pinned_top["echo"] == "toggle_story_pinned_to_top"
        and pinned_top["pinned_to_top"] == [1],
        "toggle_story_pinned_to_top passthrough",
    )
    pinned_top_args = state.last_call("toggle_story_pinned_to_top")
    assert pinned_top_args is not None
    check(
        pinned_top_args["story_id"] == 3
        and pinned_top_args["pinned"] is True
        and pinned_top_args["account_index"] == 5,
        "toggle_story_pinned_to_top forwards story_id/pinned",
    )
    by_id = ok_result(
        client,
        "get_stories_by_id",
        {"chat": "100", "story_ids": [1, 2], "fetch": False, "account_index": 5},
    )
    check(by_id["echo"] == "get_stories_by_id" and by_id["count"] == 1, "get_stories_by_id passthrough")
    by_id_args = state.last_call("get_stories_by_id")
    assert by_id_args is not None
    check(
        by_id_args["chat"] == "100"
        and by_id_args["story_ids"] == [1, 2]
        and by_id_args["fetch"] is False
        and by_id_args["account_index"] == 5,
        "get_stories_by_id forwards chat/story_ids/fetch",
    )
    ok_result(client, "get_stories_by_id", {"chat": "100", "story_id": 4})
    by_id_single = state.last_call("get_stories_by_id")
    assert by_id_single is not None
    check(by_id_single["story_id"] == 4, "get_stories_by_id forwards single story_id")
    error_result(client, "edit_close_friends", {}, "users is required and must be an array.")
    error_result(client, "edit_close_friends", {"users": "bob"}, "users is required and must be an array.")
    error_result(
        client,
        "edit_close_friends",
        {"users": [True]},
        "users[0] must be a user id, @username or numeric string.",
    )
    error_result(
        client,
        "edit_close_friends",
        {"users": [0]},
        "users[0] must be a user id, @username or numeric string.",
    )
    error_result(
        client,
        "edit_close_friends",
        {"users": ["  "]},
        "users[0] must be a user id, @username or numeric string.",
    )
    error_result(
        client,
        "edit_close_friends",
        {"users": ["1"] * 1001},
        "users must contain at most 1000 entries.",
    )
    close_friends = ok_result(
        client,
        "edit_close_friends",
        {"users": [" 123 ", 456, "@bob"], "account_index": 5},
    )
    check(
        close_friends["echo"] == "edit_close_friends" and close_friends["count"] == 3,
        "edit_close_friends passthrough",
    )
    close_friends_args = state.last_call("edit_close_friends")
    assert close_friends_args is not None
    check(
        close_friends_args["users"] == ["123", 456, "@bob"]
        and close_friends_args["account_index"] == 5,
        "edit_close_friends trims strings and forwards users/account_index",
    )
    cleared = ok_result(client, "edit_close_friends", {"users": []})
    check(cleared["count"] == 0, "edit_close_friends accepts an empty list")
    check(state.last_call("edit_close_friends")["users"] == [], "edit_close_friends forwards empty list")

    # 6. new passthrough tools
    vote = ok_result(
        client,
        "vote_poll",
        {"chat": "1", "message_id": 5, "options": [0, "Yes"]},
    )
    check(vote["voted"] is True, "vote_poll passthrough")
    results = ok_result(client, "get_poll_results", {"chat": "1", "message_id": 5, "refresh": False})
    check(results["poll"]["question"] == "Q", "get_poll_results passthrough")
    closed = ok_result(client, "close_poll", {"chat": "1", "message_id": 5})
    check(closed["closed"] is True, "close_poll passthrough")
    translated = ok_result(client, "translate_message", {"text": "Hello", "to_lang": "es"})
    check(translated["text"] == "Hola", "translate_message passthrough")
    forwarded = ok_result(
        client,
        "forward_messages_bulk",
        {"from_chat": "1", "to_chat": "2", "message_ids": [10, 11]},
    )
    check(forwarded["forwarded"] is True, "forward_messages_bulk passthrough")
    state.calls.clear()
    future = int(time.time()) + 3600
    ok_result(
        client,
        "forward_messages_bulk",
        {
            "from_chat": "1",
            "to_chat": "2",
            "message_ids": [10],
            "silent": True,
            "schedule_date": future,
        },
    )
    forward_args = state.last_call("forward_messages_bulk")
    assert forward_args is not None
    check(forward_args["silent"] is True, "forward_messages_bulk forwards silent")
    check(forward_args["schedule_date"] == future, "forward_messages_bulk forwards schedule_date")

    # 6b. read-only additions: archive, folders, stories
    archived = ok_result(client, "list_archived_chats", {"limit": 5, "fetch": True})
    check(archived["chats_loaded"] is True, "list_archived_chats passthrough")
    folders = ok_result(client, "list_folders")
    check(folders["count"] == 2 and folders["folders"][1]["title"] == "Work", "list_folders passthrough")
    folder_chats = ok_result(client, "get_folder_chats", {"folder_id": 2, "fetch": True})
    check(folder_chats["folder_id"] == 2 and folder_chats["title"] == "Work", "get_folder_chats passthrough")
    folder_args = state.last_call("get_folder_chats")
    assert folder_args is not None
    check(folder_args["fetch"] is True, "get_folder_chats forwards fetch=true")
    stories = ok_result(client, "list_stories", {"include_hidden": True})
    check(stories["include_hidden"] is True and stories["known"] is True, "list_stories passthrough")
    story = ok_result(client, "get_story", {"chat": "1", "story_id": 7})
    check(story["story_id"] == 7 and story["media"]["type"] == "photo", "get_story passthrough")
    story_path = os.path.join(tmp, "story", "media.bin")
    story_download = ok_result(
        client,
        "download_story_media",
        {"chat": "1", "story_id": 7, "output_path": story_path},
    )
    check(story_download["size"] == 321, "download_story_media passthrough")
    story_args = state.last_call("download_story_media")
    assert story_args is not None
    check(story_args["output_path"] == os.path.realpath(story_path), "download_story_media resolves path")
    check(story_args["overwrite"] is False and story_args["fetch"] is True, "download_story_media defaults")
    check(os.path.isdir(os.path.dirname(story_path)), "download_story_media creates parent directories")
    error_result(client, "download_story_media", {"chat": "1", "output_path": story_path}, "story_id")
    communities = ok_result(client, "list_communities", {"include_peers": True})
    check(communities["count"] == 1, "list_communities passthrough")
    state.calls.clear()
    filtered = ok_result(client, "list_communities", {"community": "@mock", "refresh": True})
    check(filtered["count"] == 1, "list_communities community filter passthrough")
    community_args = state.last_call("list_communities")
    assert community_args is not None
    check(community_args["community"] == "@mock" and community_args["refresh"] is True, "list_communities forwards community/refresh")
    voters = ok_result(client, "get_poll_voters", {"chat": "1", "message_id": 5, "option": 0})
    check(voters["total"] == 1 and voters["votes"][0]["kind"] == "vote", "get_poll_voters passthrough")
    voters_args = state.last_call("get_poll_voters")
    assert voters_args is not None
    check(voters_args["option"] == 0, "get_poll_voters forwards option filter")
    views = ok_result(client, "get_story_views", {"chat": "1", "story_id": 7, "limit": 10})
    check(views["views_count"] == 1 and views["views"][0]["kind"] == "view", "get_story_views passthrough")
    reactions = ok_result(client, "get_story_reactions", {"chat": "1", "story_id": 7, "offset": "next"})
    check(reactions["reactions"][0]["emoji"] == "❤", "get_story_reactions passthrough")
    reactions_args = state.last_call("get_story_reactions")
    assert reactions_args is not None
    check(reactions_args["offset"] == "next", "get_story_reactions forwards offset")
    state.calls.clear()
    members = ok_result(
        client,
        "get_chat_members",
        {"chat": "1", "filter": "admins", "limit": 10},
    )
    check(members["filter"] == "admins" and members["count"] == 1, "get_chat_members passthrough")
    members_args = state.last_call("get_chat_members")
    assert members_args is not None
    check(members_args["filter"] == "admins" and members_args["limit"] == 10, "get_chat_members forwards filter/limit")
    state.calls.clear()
    channels = ok_result(client, "list_chats", {"type": "channel", "limit": 5})
    check("chats" in channels, "list_chats type filter passthrough")
    list_args = state.last_call("list_chats")
    assert list_args is not None
    check(list_args["type"] == "channel", "list_chats forwards type filter")
    joined = ok_result(client, "join_chat", {"chat": "@mockchannel"})
    check(joined["joined"] is True and joined["type"] == "channel", "join_chat passthrough")
    left = ok_result(client, "leave_chat", {"chat": "99"})
    check(left["left"] is True, "leave_chat passthrough")
    created = ok_result(client, "create_channel", {"title": "Mock Channel", "about": "test"})
    check(created["created"] is True and created["invite_link"].startswith("https://t.me/+"), "create_channel passthrough")
    create_args = state.last_call("create_channel")
    assert create_args is not None
    check(create_args["title"] == "Mock Channel" and create_args["about"] == "test", "create_channel forwards title/about")
    group = ok_result(
        client,
        "create_group",
        {"title": "Mock Group", "members": [42, "@bob"], "ttl_period": 3600},
    )
    check(
        group["created"] is True and group["kind"] == "group" and group["chat_id_bare"] == "5",
        "create_group passthrough",
    )
    group_args = state.last_call("create_group")
    assert group_args is not None
    check(
        group_args["title"] == "Mock Group"
        and group_args["members"] == [42, "@bob"]
        and group_args["ttl_period"] == 3600,
        "create_group forwards title/members/ttl_period",
    )
    added = ok_result(
        client,
        "add_chat_members",
        {"chat": "99", "members": [42, "@bob"], "forward_messages": 50},
    )
    check(added["added"] is True and added["count"] == 1, "add_chat_members passthrough")
    add_args = state.last_call("add_chat_members")
    assert add_args is not None
    check(
        add_args["members"] == [42, "@bob"] and add_args["forward_messages"] == 50,
        "add_chat_members forwards members/forward_messages",
    )
    removed = ok_result(
        client,
        "remove_chat_member",
        {"chat": "99", "user": "42", "revoke_history": True},
    )
    check(removed["removed"] is True and removed["user_id"] == "42", "remove_chat_member passthrough")
    remove_args = state.last_call("remove_chat_member")
    assert remove_args is not None
    check(
        remove_args["user"] == "42" and remove_args["revoke_history"] is True,
        "remove_chat_member forwards user/revoke_history",
    )
    edited = ok_result(
        client,
        "edit_chat_info",
        {"chat": "99", "title": "New Title", "about": "New About"},
    )
    check(edited["edited"] is True and edited["title"] == "New Title", "edit_chat_info passthrough")
    edit_args = state.last_call("edit_chat_info")
    assert edit_args is not None
    check(
        edit_args["title"] == "New Title" and edit_args["about"] == "New About",
        "edit_chat_info forwards title/about",
    )
    exported = ok_result(
        client,
        "export_invite_link",
        {"chat": "99", "title": "Label", "usage_limit": 5, "request_needed": True},
    )
    check(
        exported["exported"] is True and exported["link"].startswith("https://t.me/+"),
        "export_invite_link passthrough",
    )
    export_args = state.last_call("export_invite_link")
    assert export_args is not None
    check(
        export_args["usage_limit"] == 5 and export_args["request_needed"] is True,
        "export_invite_link forwards options",
    )
    settings = ok_result(client, "get_chat_settings", {"chat": "99", "fetch": True})
    check(
        settings["type"] == "group" and settings["default_restrictions"] == ["send_stickers"],
        "get_chat_settings passthrough",
    )
    settings_args = state.last_call("get_chat_settings")
    assert settings_args is not None
    check(settings_args["fetch"] is True, "get_chat_settings forwards fetch")
    requests = ok_result(
        client,
        "get_join_requests",
        {"chat": "99", "limit": 10, "query": "mock"},
    )
    check(
        requests["requested_only"] is True and requests["requests"][0]["user_id"] == "42",
        "get_join_requests passthrough",
    )
    requests_args = state.last_call("get_join_requests")
    assert requests_args is not None
    check(
        requests_args["limit"] == 10 and requests_args["query"] == "mock",
        "get_join_requests forwards limit/query",
    )
    importers = ok_result(
        client,
        "get_invite_importers",
        {"chat": "99", "link": "https://t.me/+abc", "limit": 5},
    )
    check(
        importers["importers"][0]["user_id"] == "42" and importers["count"] == 1,
        "get_invite_importers passthrough",
    )
    importers_args = state.last_call("get_invite_importers")
    assert importers_args is not None
    check(
        importers_args["link"] == "https://t.me/+abc" and importers_args["limit"] == 5,
        "get_invite_importers forwards link/limit",
    )
    by_link = ok_result(
        client,
        "get_message_by_link",
        {"link": "https://t.me/mockchannel/5"},
    )
    check(
        by_link["message_id"] == 5 and by_link["chat_id"] == "99",
        "get_message_by_link passthrough",
    )
    by_link_args = state.last_call("get_message_by_link")
    assert by_link_args is not None
    check(
        by_link_args["link"] == "https://t.me/mockchannel/5",
        "get_message_by_link forwards link",
    )
    sticker_sets = ok_result(
        client,
        "get_sticker_sets",
        {"type": "recent", "limit": 5, "stickers_per_set": 3, "fetch": False},
    )
    check(
        sticker_sets["type"] == "recent"
        and sticker_sets["sets"][0]["short_name"] == "MockPack",
        "get_sticker_sets passthrough",
    )
    sticker_args = state.last_call("get_sticker_sets")
    assert sticker_args is not None
    check(
        sticker_args["type"] == "recent"
        and sticker_args["stickers_per_set"] == 3
        and sticker_args["fetch"] is False,
        "get_sticker_sets forwards type/options",
    )
    searched = ok_result(client, "search_stickers", {"query": "cats", "limit": 5})
    check(
        searched["query"] == "cats" and searched["sets"][0]["short_name"] == "FoundPack",
        "search_stickers passthrough",
    )
    search_args = state.last_call("search_stickers")
    assert search_args is not None
    check(search_args["query"] == "cats" and search_args["limit"] == 5, "search_stickers forwards query/limit")
    sent_sticker = ok_result(
        client,
        "send_sticker",
        {"chat": "99", "set": "MockPack", "index": 1, "silent": True},
    )
    check(
        sent_sticker["sent"] is True and sent_sticker["kind"] == "sticker",
        "send_sticker passthrough",
    )
    sticker_send_args = state.last_call("send_sticker")
    assert sticker_send_args is not None
    check(
        sticker_send_args["set"] == "MockPack"
        and sticker_send_args["index"] == 1
        and sticker_send_args["silent"] is True,
        "send_sticker forwards set/index/silent",
    )
    views = ok_result(
        client,
        "get_message_views",
        {"chat": "99", "message_ids": [5, 6], "increment": False},
    )
    check(views["views"][0]["views"] == 10, "get_message_views passthrough")
    views_args = state.last_call("get_message_views")
    assert views_args is not None
    check(views_args["message_ids"] == [5, 6] and views_args["increment"] is False, "get_message_views forwards ids")
    boost = ok_result(client, "get_chat_boost_status", {"chat": "99"})
    check(boost["level"] == 1 and boost["boosts"] == 2, "get_chat_boost_status passthrough")
    topic_msgs = ok_result(
        client,
        "get_topic_messages",
        {"chat": "99", "message_id": 42, "limit": 10},
    )
    check(topic_msgs["messages"][0]["message_id"] == 1, "get_topic_messages passthrough with message_id")
    topic_args = state.last_call("get_topic_messages")
    assert topic_args is not None
    check(topic_args["message_id"] == 42, "get_topic_messages forwards message_id")
    sticker_set = ok_result(client, "get_sticker_set", {"set": "MockPack", "limit": 10})
    check(
        sticker_set["short_name"] == "MockPack"
        and sticker_set["stickers"][0]["document_id"] == "777",
        "get_sticker_set passthrough",
    )
    sticker_set_args = state.last_call("get_sticker_set")
    assert sticker_set_args is not None
    check(sticker_set_args["limit"] == 10, "get_sticker_set forwards limit")
    saved_gifs = ok_result(client, "get_saved_gifs", {"fetch": True, "limit": 10})
    check(saved_gifs["gifs"][0]["document_id"] == "888", "get_saved_gifs passthrough")
    saved_gifs_args = state.last_call("get_saved_gifs")
    assert saved_gifs_args is not None
    check(saved_gifs_args["limit"] == 10, "get_saved_gifs forwards limit")
    boost_list = ok_result(client, "get_chat_boost_list", {"chat": "99", "gifts": True, "limit": 5})
    check(boost_list["gifts"] is True and boost_list["boosts"][0]["id"] == "b1", "get_chat_boost_list passthrough")
    boost_list_args = state.last_call("get_chat_boost_list")
    assert boost_list_args is not None
    check(boost_list_args["gifts"] is True and boost_list_args["limit"] == 5, "get_chat_boost_list forwards gifts/limit")
    created_topic = ok_result(
        client,
        "create_forum_topic",
        {"chat": "99", "title": "Mock Topic", "icon_color": 3},
    )
    check(
        created_topic["created"] is True and created_topic["topic_id"] == 77,
        "create_forum_topic passthrough",
    )
    created_topic_args = state.last_call("create_forum_topic")
    assert created_topic_args is not None
    check(
        created_topic_args["title"] == "Mock Topic" and created_topic_args["icon_color"] == 3,
        "create_forum_topic forwards title/icon_color",
    )
    edited_topic = ok_result(
        client,
        "edit_forum_topic",
        {"chat": "99", "topic_id": 77, "title": "Renamed", "closed": True},
    )
    check(edited_topic["edited"] is True and edited_topic["title"] == "Renamed", "edit_forum_topic passthrough")
    edited_topic_args = state.last_call("edit_forum_topic")
    assert edited_topic_args is not None
    check(
        edited_topic_args["topic_id"] == 77
        and edited_topic_args["closed"] is True
        and edited_topic_args["title"] == "Renamed",
        "edit_forum_topic forwards fields",
    )
    closed_topic = ok_result(client, "close_forum_topic", {"chat": "99", "topic_id": 77})
    check(closed_topic["closed"] is True, "close_forum_topic passthrough")
    reopened_topic = ok_result(client, "reopen_forum_topic", {"chat": "99", "topic_id": 77})
    check(reopened_topic["closed"] is False, "reopen_forum_topic passthrough")
    pinned_topic = ok_result(client, "pin_forum_topic", {"chat": "99", "topic_id": 77})
    check(pinned_topic["pinned"] is True, "pin_forum_topic passthrough")
    unpinned_topic = ok_result(client, "unpin_forum_topic", {"chat": "99", "topic_id": 77})
    check(unpinned_topic["pinned"] is False, "unpin_forum_topic passthrough")
    profile = ok_result(
        client,
        "update_profile",
        {"first_name": "Mock", "last_name": "User", "about": "bio"},
    )
    check(profile["updated"] is True and profile["first_name"] == "Mock", "update_profile passthrough")
    profile_args = state.last_call("update_profile")
    assert profile_args is not None
    check(
        profile_args["first_name"] == "Mock"
        and profile_args["last_name"] == "User"
        and profile_args["about"] == "bio",
        "update_profile forwards fields",
    )
    username = ok_result(client, "update_username", {"username": "mockuser"})
    check(username["updated"] is True and username["username"] == "mockuser", "update_username passthrough")
    birthday = ok_result(client, "update_birthday", {"day": 1, "month": 2, "year": 2000})
    check(birthday["updated"] is True, "update_birthday passthrough")
    birthday_args = state.last_call("update_birthday")
    assert birthday_args is not None
    check(
        birthday_args["day"] == 1 and birthday_args["month"] == 2 and birthday_args["year"] == 2000,
        "update_birthday forwards day/month/year",
    )
    profile_photo = ok_result(client, "set_profile_photo", {"photo_id": "777"})
    check(
        profile_photo["updated"] is True and profile_photo["photo_id"] == "777",
        "set_profile_photo passthrough",
    )
    photo_args = state.last_call("set_profile_photo")
    assert photo_args is not None
    check(photo_args["photo_id"] == "777", "set_profile_photo forwards photo_id")
    removed_photo = ok_result(client, "remove_profile_photo", {})
    check(removed_photo["removed"] is True, "remove_profile_photo passthrough")
    edited_link = ok_result(
        client,
        "edit_invite_link",
        {"chat": "99", "link": "https://t.me/+abc", "title": "Edited", "usage_limit": 9},
    )
    check(
        edited_link["edited"] is True and edited_link["usage_limit"] == 9,
        "edit_invite_link passthrough",
    )
    edited_link_args = state.last_call("edit_invite_link")
    assert edited_link_args is not None
    check(
        edited_link_args["link"] == "https://t.me/+abc"
        and edited_link_args["title"] == "Edited"
        and edited_link_args["usage_limit"] == 9,
        "edit_invite_link forwards link/title/usage_limit",
    )
    revoked_link = ok_result(
        client,
        "revoke_invite_link",
        {"chat": "99", "link": "https://t.me/+abc"},
    )
    check(revoked_link["revoked"] is True, "revoke_invite_link passthrough")
    set_chat_photo = ok_result(
        client,
        "set_chat_photo",
        {"chat": "99", "photo_id": "777"},
    )
    check(
        set_chat_photo["updated"] is True and set_chat_photo["photo_id"] == "777",
        "set_chat_photo passthrough",
    )
    removed_chat_photo = ok_result(client, "remove_chat_photo", {"chat": "99"})
    check(removed_chat_photo["removed"] is True, "remove_chat_photo passthrough")
    emoji_stickers = ok_result(
        client,
        "search_stickers",
        {"emoticon": "😺", "limit": 5},
    )
    check(
        emoji_stickers["emoticon"] == "😺"
        and emoji_stickers["stickers"][0]["document_id"] == "999",
        "search_stickers emoji mode passthrough",
    )
    deleted_link = ok_result(
        client,
        "delete_invite_link",
        {"chat": "99", "link": "https://t.me/+abc"},
    )
    check(deleted_link["deleted"] is True, "delete_invite_link passthrough")
    deleted_revoked = ok_result(
        client,
        "delete_revoked_invite_links",
        {"chat": "99"},
    )
    check(deleted_revoked["deleted"] is True, "delete_revoked_invite_links passthrough")
    updated_settings = ok_result(
        client,
        "update_chat_settings",
        {"chat": "99", "slow_mode_seconds": 30, "forum": True},
    )
    check(
        updated_settings["updated"] is True and updated_settings["forum"] is True,
        "update_chat_settings passthrough",
    )
    settings_update_args = state.last_call("update_chat_settings")
    assert settings_update_args is not None
    check(
        settings_update_args["slow_mode_seconds"] == 30
        and settings_update_args["forum"] is True,
        "update_chat_settings forwards fields",
    )
    reactions = ok_result(
        client,
        "get_chat_available_reactions",
        {"chat": "99", "fetch": True},
    )
    check(
        reactions["mode"] == "some" and reactions["reactions"][0]["emoji"] == "❤",
        "get_chat_available_reactions passthrough",
    )
    reactions_args = state.last_call("get_chat_available_reactions")
    assert reactions_args is not None
    check(reactions_args["fetch"] is True, "get_chat_available_reactions forwards fetch")
    topics_by_id = ok_result(
        client,
        "get_forum_topics_by_id",
        {"chat": "99", "topic_ids": [7, 8]},
    )
    check(
        topics_by_id["topics"][0]["topic_id"] == 7,
        "get_forum_topics_by_id passthrough",
    )
    topics_args = state.last_call("get_forum_topics_by_id")
    assert topics_args is not None
    check(topics_args["topic_ids"] == [7, 8], "get_forum_topics_by_id forwards topic_ids")
    approved_req = ok_result(
        client,
        "approve_join_request",
        {"chat": "99", "user": "42"},
    )
    check(
        approved_req["approved"] is True and approved_req["declined"] is False,
        "approve_join_request passthrough",
    )
    declined_req = ok_result(
        client,
        "decline_join_request",
        {"chat": "99", "user": "42"},
    )
    check(
        declined_req["declined"] is True and declined_req["approved"] is False,
        "decline_join_request passthrough",
    )
    set_reactions = ok_result(
        client,
        "set_chat_available_reactions",
        {"chat": "99", "mode": "some", "reactions": ["❤", "🔥"], "reactions_limit": 2},
    )
    check(
        set_reactions["updated"] is True
        and set_reactions["mode"] == "some"
        and set_reactions["count"] == 2,
        "set_chat_available_reactions passthrough",
    )
    set_reactions_args = state.last_call("set_chat_available_reactions")
    assert set_reactions_args is not None
    check(
        set_reactions_args["reactions"] == ["❤", "🔥"]
        and set_reactions_args["reactions_limit"] == 2,
        "set_chat_available_reactions forwards mode/reactions",
    )
    deleted_topic = ok_result(
        client,
        "delete_forum_topic",
        {"chat": "99", "topic_id": 7},
    )
    check(deleted_topic["deleted"] is True, "delete_forum_topic passthrough")
    reordered = ok_result(
        client,
        "reorder_pinned_forum_topics",
        {"chat": "99", "topic_ids": [7, 8], "force": True},
    )
    check(
        reordered["updated"] is True and reordered["topic_ids"] == [7, 8],
        "reorder_pinned_forum_topics passthrough",
    )
    qr_start = ok_result(client, "qr_login_start")
    check(
        qr_start["status"] == "pending"
        and qr_start["qr_link"] == "tg://login?token=bW9ja3Rva2Vu",
        "qr_login_start passthrough",
    )
    qr_poll = ok_result(client, "qr_login_poll")
    check(qr_poll["status"] == "pending", "qr_login_poll passthrough")
    qr_password = ok_result(
        client,
        "qr_login_submit_password",
        {"password": "hunter2"},
    )
    check(
        qr_password["status"] == "success" and qr_password["user_id"] == "42",
        "qr_login_submit_password passthrough",
    )
    qr_password_args = state.last_call("qr_login_submit_password")
    assert qr_password_args is not None
    check(
        qr_password_args["password"] == "hunter2",
        "qr_login_submit_password forwards password",
    )
    qr_cancel = ok_result(client, "qr_login_cancel")
    check(qr_cancel["cancelled"] is True, "qr_login_cancel passthrough")
    qr_accept = ok_result(
        client,
        "qr_login_accept",
        {"token": "tg://login?token=bW9ja3Rva2Vu", "account_index": 2},
    )
    check(
        qr_accept["accepted"] is True
        and qr_accept["authorization"]["device_model"] == "Mock Device",
        "qr_login_accept passthrough",
    )
    qr_accept_args = state.last_call("qr_login_accept")
    assert qr_accept_args is not None
    check(
        qr_accept_args["token"] == "tg://login?token=bW9ja3Rva2Vu"
        and qr_accept_args["account_index"] == 2,
        "qr_login_accept forwards token/account_index",
    )
    imported = ok_result(
        client,
        "import_tdata_account",
        {
            "path": "C:/mock/tdata",
            "passcode": "1234",
            "account_indexes": [0],
            "verify": False,
        },
    )
    check(
        imported["imported_count"] == 1
        and imported["imported"][0]["user_id"] == "42",
        "import_tdata_account passthrough",
    )
    import_args = state.last_call("import_tdata_account")
    assert import_args is not None
    check(
        import_args["path"] == "C:/mock/tdata"
        and import_args["passcode"] == "1234"
        and import_args["account_indexes"] == [0]
        and import_args["verify"] is False,
        "import_tdata_account forwards path/passcode/account_indexes/verify",
    )
    phone_started = ok_result(
        client,
        "phone_login_start",
        {"phone": "+905551234567"},
    )
    check(
        phone_started["status"] == "code_sent"
        and phone_started["code_type"] == "app"
        and phone_started["code_length"] == 5,
        "phone_login_start passthrough",
    )
    phone_start_args = state.last_call("phone_login_start")
    assert phone_start_args is not None
    check(
        phone_start_args["phone"] == "+905551234567",
        "phone_login_start forwards phone",
    )
    phone_code = ok_result(
        client,
        "phone_login_submit_code",
        {"code": "12345"},
    )
    check(
        phone_code["status"] == "password_needed"
        and phone_code["has_password"] is True,
        "phone_login_submit_code passthrough",
    )
    phone_code_args = state.last_call("phone_login_submit_code")
    assert phone_code_args is not None
    check(
        phone_code_args["code"] == "12345",
        "phone_login_submit_code forwards code",
    )
    phone_resend = ok_result(client, "phone_login_resend_code")
    check(
        phone_resend["status"] == "code_sent",
        "phone_login_resend_code passthrough",
    )
    phone_password = ok_result(
        client,
        "phone_login_submit_password",
        {"password": "secret"},
    )
    check(
        phone_password["status"] == "success"
        and phone_password["user_id"] == "42",
        "phone_login_submit_password passthrough",
    )
    phone_password_args = state.last_call("phone_login_submit_password")
    assert phone_password_args is not None
    check(
        phone_password_args["password"] == "secret",
        "phone_login_submit_password forwards password",
    )
    phone_cancel = ok_result(client, "phone_login_cancel")
    check(
        phone_cancel["cancelled"] is True,
        "phone_login_cancel passthrough",
    )
    passkey_started = ok_result(
        client,
        "passkey_login_start",
        {"platform": False},
    )
    check(
        passkey_started["status"] == "options_ready"
        and passkey_started["rp_id"] == "telegram.org"
        and passkey_started["challenge"] == "Y2hhbGxlbmdl",
        "passkey_login_start passthrough",
    )
    passkey_start_args = state.last_call("passkey_login_start")
    assert passkey_start_args is not None
    check(
        passkey_start_args["platform"] is False,
        "passkey_login_start forwards platform",
    )
    passkey_poll = ok_result(client, "passkey_login_poll")
    check(
        passkey_poll["status"] == "waiting_for_authenticator",
        "passkey_login_poll passthrough",
    )
    passkey_assertion = ok_result(
        client,
        "passkey_login_submit_assertion",
        {
            "client_data_json": "{\"type\":\"webauthn.get\"}",
            "credential_id": "Y3JlZGVudGlhbA",
            "authenticator_data": "YXV0aGRhdGE",
            "signature": "c2ln",
            "user_handle": "2:42",
        },
    )
    check(
        passkey_assertion["status"] == "success"
        and passkey_assertion["method"] == "passkey",
        "passkey_login_submit_assertion passthrough",
    )
    passkey_assertion_args = state.last_call("passkey_login_submit_assertion")
    assert passkey_assertion_args is not None
    check(
        passkey_assertion_args["credential_id"] == "Y3JlZGVudGlhbA"
        and passkey_assertion_args["signature"] == "c2ln"
        and passkey_assertion_args["user_handle"] == "2:42",
        "passkey_login_submit_assertion forwards assertion fields",
    )
    passkey_password = ok_result(
        client,
        "passkey_login_submit_password",
        {"password": "secret"},
    )
    check(
        passkey_password["status"] == "success",
        "passkey_login_submit_password passthrough",
    )
    passkey_cancel = ok_result(client, "passkey_login_cancel")
    check(
        passkey_cancel["cancelled"] is True,
        "passkey_login_cancel passthrough",
    )
    reg_started = ok_result(client, "passkey_register_start", {"account_index": 0})
    check(
        reg_started["status"] == "options_ready"
        and reg_started["method"] == "passkey_register"
        and reg_started["rp_id"] == "telegram.org"
        and reg_started["user_handle"] == "2:42",
        "passkey_register_start passthrough",
    )
    reg_start_args = state.last_call("passkey_register_start")
    assert reg_start_args is not None
    check(
        reg_start_args["account_index"] == 0,
        "passkey_register_start forwards account_index",
    )
    reg_submitted = ok_result(
        client,
        "passkey_register_submit",
        {
            "credential_id": "Y3JlZGVudGlhbA",
            "client_data_json": "{\"type\":\"webauthn.create\"}",
            "attestation_object": "YXR0ZXN0",
            "account_index": 0,
        },
    )
    check(
        reg_submitted["registered"] is True
        and reg_submitted["id"] == "Y3JlZGVudGlhbA",
        "passkey_register_submit passthrough",
    )
    reg_submit_args = state.last_call("passkey_register_submit")
    assert reg_submit_args is not None
    check(
        reg_submit_args["credential_id"] == "Y3JlZGVudGlhbA"
        and reg_submit_args["attestation_object"] == "YXR0ZXN0",
        "passkey_register_submit forwards credential fields",
    )
    listed = ok_result(client, "passkey_list", {"account_index": 0})
    check(
        listed["count"] == 1 and listed["passkeys"][0]["id"] == "Y3JlZGVudGlhbA",
        "passkey_list passthrough",
    )
    deleted = ok_result(client, "passkey_delete", {"id": "Y3JlZGVudGlhbA"})
    check(
        deleted["deleted"] is True and deleted["id"] == "Y3JlZGVudGlhbA",
        "passkey_delete passthrough",
    )
    admin_log = ok_result(
        client,
        "get_channel_admin_log",
        {"chat": "99", "query": "join", "admins": [1, "@admin"], "limit": 10},
    )
    check(admin_log["count"] == 1 and admin_log["events"][0]["action"]["type"] == "change_title", "get_channel_admin_log passthrough")
    log_args = state.last_call("get_channel_admin_log")
    assert log_args is not None
    check(log_args["query"] == "join" and log_args["admins"] == [1, "@admin"], "get_channel_admin_log forwards filters")
    comments = ok_result(client, "get_post_comments", {"chat": "99", "message_id": 5, "before_id": 10})
    check(comments["count"] == 1 and comments["messages"][0]["text"] == "comment", "get_post_comments passthrough")
    comments_args = state.last_call("get_post_comments")
    assert comments_args is not None
    check(comments_args["before_id"] == 10, "get_post_comments forwards before_id")

    # 6c. edit_caption rich text and empty caption
    state.calls.clear()
    edited = ok_result(
        client,
        "edit_caption",
        {
            "chat": "1",
            "message_id": 5,
            "caption": "**new** caption",
            "parse_mode": "Markdown",
        },
    )
    check(edited["edited"] is True, "edit_caption result passthrough")
    caption_args = state.last_call("edit_caption")
    assert caption_args is not None
    check(caption_args["caption"] == "new caption", "edit_caption converts markdown to plain text")
    check(
        [e["type"] for e in caption_args.get("entities", [])] == ["bold"],
        "edit_caption produces entities",
    )
    state.calls.clear()
    ok_result(client, "edit_caption", {"chat": "1", "message_id": 5, "caption": ""})
    caption_args = state.last_call("edit_caption")
    assert caption_args is not None
    check(caption_args["caption"] == "", "edit_caption allows clearing the caption")
    check("entities" not in caption_args, "empty caption sends no entities")
    error_result(client, "edit_caption", {"chat": "1", "message_id": 5}, "caption is required")

    # 7. unknown tool and invalid arguments
    error_result(client, "no_such_tool", {}, "Unknown tool")
    error_result(client, "download_media", {"chat": "1", "message_id": True, "output_path": output}, "message_id")

    # 8. contact aliases (isolated to tmp via TDESKTOP_CONTROL_PORT_FILE)
    state.calls.clear()
    ok_result(client, "set_contact_alias", {"alias": "bob", "chat": "1"})
    check(state.last_call("get_chat_info") is not None, "set_contact_alias validates chat via get_chat_info")
    state.calls.clear()
    ok_result(client, "get_messages", {"chat": "bob", "limit": 1, "fetch": False})
    messages_args = state.last_call("get_messages")
    assert messages_args is not None
    check(messages_args["chat"] == "1", "chat alias resolved to chat_id")
    aliases = ok_result(client, "list_contact_aliases")
    check(aliases["count"] == 1 and aliases["aliases"][0]["alias"] == "bob", "list_contact_aliases returns alias")
    ok_result(client, "delete_contact_alias", {"alias": "bob"})
    aliases = ok_result(client, "list_contact_aliases")
    check(aliases["count"] == 0, "delete_contact_alias removes alias")

    # 8b. sidecar composite tools (get_chat_summary, mark_chats_read)
    check(
        "get_chat_summary" in names and "mark_chats_read" in names,
        "tools/list includes composite tools",
    )
    check(
        by_name["get_chat_summary"]["annotations"]["readOnlyHint"] is True,
        "get_chat_summary is read-only",
    )
    check(
        by_name["mark_chats_read"]["annotations"]["readOnlyHint"] is False,
        "mark_chats_read is a write tool",
    )
    check(
        by_name["mark_chats_read"]["inputSchema"]["properties"]["chats"]["type"] == "array",
        "mark_chats_read accepts a chats array",
    )
    state.calls.clear()
    summary = ok_result(client, "get_chat_summary", {"chat": "1", "limit": 5, "fetch": False})
    check(
        summary["chat_id"] == "1" and summary["title"] == "Mock Chat",
        "get_chat_summary merges chat info",
    )
    check(
        summary["type"] == "user" and summary["count"] == 0 and summary["messages"] == [],
        "get_chat_summary returns messages list",
    )
    check(summary["info"]["chat_id"] == "1", "get_chat_summary keeps full chat info")
    info_args = state.last_call("get_chat_info")
    msg_args = state.last_call("get_messages")
    check(
        info_args is not None and info_args.get("fetch") is False,
        "get_chat_summary passes fetch to get_chat_info",
    )
    check(
        msg_args is not None and msg_args.get("limit") == 5 and msg_args.get("fetch") is False,
        "get_chat_summary passes limit/fetch to get_messages",
    )
    error_result(client, "get_chat_summary", {"chat": "1", "limit": 0}, "limit must be an integer in range 1..50")
    error_result(client, "get_chat_summary", {"chat": ""}, "chat is required")
    error_result(client, "get_chat_summary", {"chat": "1", "fetch": "yes"}, "fetch must be a boolean")

    state.calls.clear()
    marked = ok_result(client, "mark_chats_read", {"chats": ["1", "2"]})
    check(
        marked["count"] == 2 and marked["marked_count"] == 2 and marked["failed_count"] == 0,
        "mark_chats_read reports counts",
    )
    check([r["chat"] for r in marked["results"]] == ["1", "2"], "mark_chats_read keeps order")
    check(all(r["ok"] for r in marked["results"]), "mark_chats_read results ok")
    mark_calls = [args for name, args in state.calls if name == "mark_chat_read"]
    check(
        len(mark_calls) == 2 and mark_calls[0]["chat"] == "1" and mark_calls[1]["chat"] == "2",
        "mark_chats_read loops mark_chat_read",
    )
    error_result(client, "mark_chats_read", {"chats": []}, "chats is required")
    error_result(client, "mark_chats_read", {"chats": ["1", ""]}, "chats[1]")
    error_result(client, "mark_chats_read", {"chats": "1"}, "chats is required")

    # 9. resources and templates
    templates = client.request("resources/templates/list", {})
    uris = [t["uriTemplate"] for t in templates["result"]["resourceTemplates"]]
    check("telegram://chats/{account_index}" in uris, "chats resource template exists")
    check("telegram://unread/{account_index}" in uris, "unread resource template exists")
    check("telegram://events/{since_id}" in uris, "events resource template exists")
    resource = client.request("resources/read", {"uri": "telegram://accounts"})
    check("contents" in resource["result"], "resources/read returns contents")


def run_rate_limit_tests(port: int, tmp: str) -> None:
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_RATE_LIMIT"] = "2"
    client = McpClient()
    try:
        initialize(client)
        ok_result(client, "get_status")
        ok_result(client, "get_status")
        result = call(client, "get_status")
        check(result.get("isError") is True, "global rate limit rejects third call")
        check("Rate limit exceeded" in result["content"][0]["text"], "global rate limit message")
    finally:
        client.close()

    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_WRITE_RATE_LIMIT"] = "1"
    client = McpClient()
    try:
        initialize(client)
        ok_result(client, "get_status")
        ok_result(client, "send_message", {"chat": "1", "text": "one"})
        result = call(client, "send_message", {"chat": "1", "text": "two"})
        check(result.get("isError") is True, "write rate limit rejects second write")
        check("write tools" in result["content"][0]["text"], "write rate limit message")
        ok_result(client, "get_status")
    finally:
        client.close()


def run_tool_access_tests(port: int, tmp: str) -> None:
    def list_names(client: McpClient) -> list[str]:
        response = client.request("tools/list", {})
        assert "result" in response, response
        return [tool["name"] for tool in response["result"]["tools"]]

    # read-only mode: only readOnlyHint tools are exposed, writes are rejected
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_READ_ONLY"] = "1"
    client = McpClient()
    try:
        initialize(client)
        response = client.request("tools/list", {})
        tools = response["result"]["tools"]
        names = [tool["name"] for tool in tools]
        check(len(tools) == 138, f"read-only mode exposes 138 tools (got {len(tools)})")
        check(all(tool["annotations"]["readOnlyHint"] is True for tool in tools), "read-only mode hides every non-read-only tool")
        check("send_message" not in names and "delete_account" not in names, "read-only mode hides write tools")
        check("get_status" in names and "list_chats" in names, "read-only mode keeps read tools")
        result = call(client, "send_message", {"chat": "1", "text": "x"})
        check(result.get("isError") is True, "read-only mode rejects send_message")
        check("disabled in read-only mode (TDESKTOP_MCP_READ_ONLY)" in result["content"][0]["text"], "read-only rejection message")
        result = call(client, "delete_account", {})
        check(result.get("isError") is True and "read-only mode" in result["content"][0]["text"], "read-only mode rejects delete_account")
        ok_result(client, "get_status")
    finally:
        client.close()

    # explicit disable list
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_DISABLE_TOOLS"] = "delete_account, get_status ,nosuchtool"
    client = McpClient()
    try:
        initialize(client)
        names = list_names(client)
        check(len(names) == 334, f"disable list hides 2 tools (got {len(names)})")
        check("delete_account" not in names and "get_status" not in names, "disable list hides listed tools")
        result = call(client, "get_status")
        check(result.get("isError") is True, "disable list rejects hidden tool")
        check("disabled by TDESKTOP_MCP_DISABLE_TOOLS" in result["content"][0]["text"], "disable list rejection message")
        check("nosuchtool" not in " ".join(names), "unknown disable name is ignored")
    finally:
        client.close()

    # explicit enable allowlist
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_ENABLE_TOOLS"] = "get_status,list_chats"
    client = McpClient()
    try:
        initialize(client)
        names = list_names(client)
        check(names == ["get_status", "list_chats"] or sorted(names) == ["get_status", "list_chats"], f"enable list exposes only listed tools (got {names})")
        result = call(client, "list_accounts")
        check(result.get("isError") is True, "enable list rejects unlisted tool")
        check("not enabled (not listed in TDESKTOP_MCP_ENABLE_TOOLS)" in result["content"][0]["text"], "enable list rejection message")
        ok_result(client, "get_status")
    finally:
        client.close()

    # unknown-only enable list exposes nothing (typo fails closed)
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_ENABLE_TOOLS"] = "nosuchtool"
    client = McpClient()
    try:
        initialize(client)
        names = list_names(client)
        check(names == [], f"unknown-only enable list exposes no tools (got {len(names)})")
        result = call(client, "get_status")
        check(result.get("isError") is True and "not enabled" in result["content"][0]["text"], "unknown-only enable list rejects every tool")
    finally:
        client.close()

    # enable list + read-only intersection: writes stay blocked with read-only message
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_ENABLE_TOOLS"] = "get_status,send_message"
    os.environ["TDESKTOP_MCP_READ_ONLY"] = "true"
    client = McpClient()
    try:
        initialize(client)
        names = list_names(client)
        check(names == ["get_status"], f"enable list and read-only intersect (got {names})")
        result = call(client, "send_message", {"chat": "1", "text": "x"})
        check(result.get("isError") is True and "read-only mode" in result["content"][0]["text"], "intersection rejects write with read-only message")
    finally:
        client.close()

    # profile=readonly matches the READ_ONLY filter
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_PROFILE"] = "readonly"
    client = McpClient()
    try:
        initialize(client)
        tools = client.request("tools/list", {})["result"]["tools"]
        names = [tool["name"] for tool in tools]
        check(len(tools) == 138, f"profile=readonly exposes 138 tools (got {len(tools)})")
        check(all(tool["annotations"]["readOnlyHint"] is True for tool in tools), "profile=readonly hides every non-read-only tool")
        result = call(client, "send_message", {"chat": "1", "text": "x"})
        check(result.get("isError") is True, "profile=readonly rejects send_message")
        check("profile 'readonly' (TDESKTOP_MCP_PROFILE)" in result["content"][0]["text"], "profile=readonly rejection message")
        ok_result(client, "get_status")
    finally:
        client.close()

    # profile=chat: read tools + chat writes, no admin/account tools
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_PROFILE"] = "chat"
    client = McpClient()
    try:
        initialize(client)
        names = list_names(client)
        check(len(names) == 227, f"profile=chat exposes 227 tools (got {len(names)})")
        check("get_status" in names and "send_message" in names and "send_story" in names and "mark_chats_read" in names, "profile=chat keeps read and chat write tools")
        check("delete_account" not in names and "create_channel" not in names and "qr_login_start" not in names, "profile=chat hides account and admin tools")
        result = call(client, "create_channel", {"title": "x"})
        check(result.get("isError") is True and "profile 'chat'" in result["content"][0]["text"], "profile=chat rejects create_channel")
        ok_result(client, "get_status")
        ok_result(client, "send_message", {"chat": "1", "text": "hi"})
    finally:
        client.close()

    # profile=admin: hides account/security tools only
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_PROFILE"] = "admin"
    client = McpClient()
    try:
        initialize(client)
        names = list_names(client)
        check(len(names) == 296, f"profile=admin exposes 296 tools (got {len(names)})")
        check("create_channel" in names and "send_message" in names, "profile=admin keeps admin and chat tools")
        check("update_profile" not in names and "qr_login_start" not in names and "set_privacy_setting" not in names and "delete_account" not in names, "profile=admin hides account/security tools")
        result = call(client, "update_profile", {"first_name": "X"})
        check(result.get("isError") is True and "profile 'admin'" in result["content"][0]["text"], "profile=admin rejects update_profile")
    finally:
        client.close()

    # unknown profile falls back to full
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_PROFILE"] = "bogus"
    client = McpClient()
    try:
        initialize(client)
        names = list_names(client)
        check(len(names) == 336, f"unknown profile falls back to full (got {len(names)})")
    finally:
        client.close()

    # profile + ENABLE + DISABLE combine (profile filter first)
    set_base_env(port, tmp)
    os.environ["TDESKTOP_MCP_PROFILE"] = "chat"
    os.environ["TDESKTOP_MCP_ENABLE_TOOLS"] = "get_status,create_channel,send_message"
    os.environ["TDESKTOP_MCP_DISABLE_TOOLS"] = "send_message"
    client = McpClient()
    try:
        initialize(client)
        names = list_names(client)
        check(names == ["get_status"], f"profile/ENABLE/DISABLE combine (got {names})")
        result = call(client, "create_channel", {"title": "x"})
        check(result.get("isError") is True and "profile 'chat'" in result["content"][0]["text"], "profile blocks before enable/disable")
        result = call(client, "send_message", {"chat": "1", "text": "x"})
        check(result.get("isError") is True and "TDESKTOP_MCP_DISABLE_TOOLS" in result["content"][0]["text"], "disable list still applies within profile")
    finally:
        client.close()


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    state = MockState()
    server = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
    server.mock_state = state  # type: ignore[attr-defined]
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    tmp = tempfile.mkdtemp(prefix="tdmcp-mock-")
    try:
        set_base_env(port, tmp)
        client = McpClient()
        try:
            initialize(client)
            run_tests(client, state, tmp)
        finally:
            client.close()
        run_rate_limit_tests(port, tmp)
        run_tool_access_tests(port, tmp)
    finally:
        server.shutdown()
        server.server_close()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nAll {PASSED} mock checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
