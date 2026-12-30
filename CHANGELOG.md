# Changelog

All notable changes to this project are documented here. The full per-tool
reference lives in [public/MCP.en.md](public/MCP.en.md) (English) and
[public/MCP.md](public/MCP.md) (Chinese).

## v7.6 — 2026-12-30

- Rebased the Telegram Desktop fork onto upstream `dev` `9c7a5c6e29`
  ("Version 7.6.", 2026-12-29); patch series regenerated against that base.
- Dropped the fork's local `cmake` submodule pointer change so builds (including
  the GitHub Actions release workflow) use upstream `desktop-app/cmake_helpers`.
- Sidecar unchanged (v0.60.0, 336 tools).

## v7.5.4 — 2026-12-23

- Rebased the Telegram Desktop fork onto upstream `dev` `be80088b69`
  ("Version 7.5.4.", 2026-12-22); patch series regenerated against that base.
- Sidecar unchanged (v0.60.0, 336 tools).

## v0.60.0 — 2026-12-23

- Sidecar: added `TDESKTOP_MCP_PROFILE` (`full` / `readonly` / `chat` / `admin`,
  exposing 336 / 138 / 227 / 296 tools; unknown values fall back to `full`).
- Sidecar: added composite tools `get_chat_summary` (`get_chat_info` +
  `get_messages`) and `mark_chats_read` (loops `mark_chat_read`).
- Tool surface frozen at 336 tools (318 backend commands + 18 composite tools),
  138 read-only.
- Attempted poll stories (`send_story_poll`): implemented and live-tested, but
  Telegram's server rejected `stories.sendStory` with `inputMediaPoll` for every
  variant (`MEDIA_FILE_INVALID`), so the feature was reverted and removed.
- Regression: `test_mock.py` 1577 checks; live sections `default` 399,
  `tier12` 134, `join_request` 9.
- Live assertions added: real pinned-story flow in `tier12`
  (`send_story pinned=true` → `get_pinned_stories` → `toggle_story_pinned` →
  `toggle_story_pinned_to_top` → `delete_story`) and non-empty
  `get_invite_importers` after join-request approval in `join_request`.

## v0.59.0 — 2026-12-23

- Added `get_archived_stickers`, `get_old_featured_stickers`,
  `get_stories_by_id`, `toggle_story_pinned`, `toggle_story_pinned_to_top`,
  `edit_close_friends` (334 tools).
- Added GitHub Actions workflow running offline mock tests on
  ubuntu-latest / windows-latest with Python 3.11 and 3.12.

## v0.58.0 — 2026-12-22

- Sidecar access controls: `TDESKTOP_MCP_READ_ONLY`,
  `TDESKTOP_MCP_ENABLE_TOOLS`, `TDESKTOP_MCP_DISABLE_TOOLS`.

## Earlier (v0.1.0 – v0.57.0)

- Embedded loopback HTTP control channel in the Telegram Desktop fork
  (`POST /control`, `GET /health`, bearer token, `control_server.json`,
  `control_audit.jsonl`).
- "Import from tdata" account import UI in Telegram Desktop.
- Incremental tool batches covering messages, media, polls, stories, stickers,
  folders, communities, group/channel administration, privacy, sessions,
  QR/phone/passkey login, events/webhooks and more (see
  `public/MCP.en.md` for the complete reference).
