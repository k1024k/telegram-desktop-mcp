# Telegram Desktop MCP Documentation (sidecar architecture)

[中文 (Chinese)](MCP.md) | **English**

This exposes the capabilities of the currently logged-in Telegram Desktop instance to AI clients (CodeBuddy Code, etc.) using a two-layer structure: **a thin control channel built into tdesktop + a standalone MCP sidecar process**:

- Telegram Desktop keeps only a localhost-only HTTP control channel (`POST /control`), responsible for accessing the client's internal data.
- The MCP protocol layer, tool schemas, tool descriptions and validation all live in a standalone Python sidecar process that talks to the client over stdio.
- Changing tool descriptions, schemas or MCP protocol details only requires editing Python files — **no tdesktop rebuild needed**; only new capabilities that access client-internal data require rebuilding tdesktop.

Paths and status:

- tdesktop source: `<repo>\tdesktop` (upstream `dev` + local changes)
- MCP sidecar: `<repo>\sidecar\telegram_mcp_server.py` (Python standard library only)
- Client config: `<repo>\.mcp.json`
- Current status: 336 MCP tools in total (318 backend commands + 18 sidecar composite tools), covering folder write operations (create/update/delete/reorder/add-remove chats), blocking users (block/unblock/blocked list), Communities write operations (create/edit/delete/link chats/request approval/ban/participant chats), story music/albums/media areas/media replacement, story album management (list/album stories/create/update/delete/reorder), channel discussion group link/unlink, active session list/termination, account logout/deletion, cloud password/2FA management (`get_password_state`/`set_cloud_password`/`remove_cloud_password`/`set_cloud_password_email`/`confirm_cloud_password_email`/`send_login_email_code`/`verify_login_email`), generic message replies (`get_message_replies`), username resolve (`resolve_username`), phone resolve (`resolve_phone`), peer settings (`get_peer_settings`), username availability check (`check_username`), web page preview (`get_web_page_preview`), bot info (`get_bot_info`), channel recommendations (`get_channel_recommendations`), available message effects (`get_available_effects`), sending stories into chats (`send_story_to_chat`), voice transcription (`transcribe_voice`), admined public channels (`get_admined_public_channels`), reporting messages/spam (`report_messages`/`report_spam`), remote URL media (`send_external_media`), live location (`send_live_location`/`stop_live_location`), notify settings writes (`set_chat_notify_settings`), sticker/GIF management (`get_faved_stickers`/`get_recent_stickers`/`fave_sticker`/`toggle_sticker_set`/`save_gif`/`search_sticker_sets`/`get_featured_stickers`/`save_recent_sticker`/`get_my_stickers`/`read_featured_stickers`/`get_featured_emoji_stickers`/`search_emoji_sticker_sets`/`get_attached_stickers`/`download_sticker`/`get_archived_stickers`/`get_old_featured_stickers`/`get_stories_by_id`/`toggle_story_pinned`/`toggle_story_pinned_to_top`/`edit_close_friends`, `get_chat_summary`/`mark_chats_read`), discussion group candidates (`get_groups_for_discussion`), pinned/archived stories (`get_pinned_stories`/`get_archived_stories`), batch message reactions (`get_messages_reactions`), available/default tag reactions (`get_available_reactions`/`get_default_tag_reactions`), session TTL (`get_authorization_ttl`/`set_authorization_ttl`/`change_authorization_settings`), personal channel/contact signup notification/ringtones (`update_personal_channel`/`get_contact_sign_up_notification`/`set_contact_sign_up_notification`/`get_saved_ringtones`/`save_ringtone`), saved dialogs/history (`get_saved_dialogs`/`get_pinned_saved_dialogs`/`get_saved_history`/`toggle_saved_dialog_pin`), quick replies (`get_quick_replies`/`get_quick_reply_messages`), attach menu bots (`get_attach_menu_bots`/`get_attach_menu_bot`/`toggle_bot_in_attach_menu`), emoji keywords (`get_emoji_keywords`/`get_emoji_keywords_languages`), suggested dialog filters (`get_suggested_dialog_filters`), inline bots (`get_inline_bot_results`/`send_inline_bot_result`), reaction settings (`get_top_reactions`/`get_recent_reactions`/`set_default_reaction`/`clear_recent_reactions`/`get_reactions_notify_settings`/`set_reactions_notify_settings`), emoji status (`get_emoji_status`/`set_emoji_status`), search calendar/positions (`get_search_results_calendar`/`get_search_results_positions`), message edit data/read date (`get_message_edit_data`/`get_outbox_read_date`), admined bots/story chats (`get_admined_bots`/`get_chats_to_send_story`), left channels (`get_left_channels`), contact statuses (`get_contact_statuses`), reaction reports (`report_reaction`), multi-emoji reactions (`send_reaction` `emojis`), common send options (`noforwards`/`invert_media`/`send_as`/`effect` on all send_* tools), forced web page preview (`force_large_media`/`force_small_media`/`webpage_url`/`webpage_optional` on `send_message`/`reply_to_message`), automatic one-shot fetch of uncached messages before cache-dependent commands (edit/delete/forward/reactions/pins/polls/media/translate/click_bot_button), invite link preview (`get_chat_invite_info`), story reactions (`send_story_reaction`), per-chat notification settings (`get_chat_notify_settings`), bot menu button lookup, bot inline/reply keyboard button serialization and click, mark unread, vote retraction, todo item toggle, Bot command read/set/reset, media metadata/reuse media/local upload/media download, poll create/vote/results/close/voters list, bulk forward, album send, message translation, media caption edit, archived chats/folders/stories read-only, story details and media download, story viewers/reactions list, Communities read-only and details by community, channel/group filtered reading and channel details, group/channel settings and editing, available reactions read/set, join requests list and approve/decline, invite link importers, read messages by link, sticker sets/sticker search (set/emoji)/send sticker/sticker set details/saved GIFs, message views, Boost status and list, forum topic read/write and query by id/delete/pin reorder, profile editing (name/bio/username/birthday/photo set and remove), create basic group/channel, add/remove group members, edit group/channel title and about, export/edit/revoke/delete invite links, set/remove chat photo, join/leave channel and group, channel admin log, channel post comments, QR login (start/poll/submit 2FA password/cancel/accept token), phone login (send code/submit code/resend/2FA password/cancel), Passkey login (init WebAuthn options/platform authenticator/submit assertion/2FA password/poll/cancel), Passkey registration (start/submit/list/delete; registration and login can be completed with a local private-key software authenticator), tdata account import (detect tdata folder and import logged-in accounts), switch active account (`switch_account`), send status tracking, real-time events and webhook, offline event compensation, message stats, user photos (`get_user_photos`/`get_peer_photo`/`download_user_photo`), scheduled message management, FullPeer refresh, search filters, reaction users list, local video/animation/audio/round video upload, media spoiler, venue, add/delete contact, bulk contact import/delete, poll with photo/video/document, publish/edit/delete/view stories (supporting privacy exception users `allow_users`/`exclude_users`), edit message media (local file or reuse existing media), plus location/dice/Todo/custom emoji, etc.; personal privacy settings read/modify (`get_privacy_settings`/`set_privacy_setting`, supporting profile photo/phone number/last seen/calls/forwards/voice messages/bio/birthday/gift auto-save privacy keys and exception users); group admin adds admin promote/demote/rights, member restrict/unban, admin rank, single member details, public username, clear history, delete group, migrate basic group to supergroup, admin log event filter and export, plus bulk kick/add/restrict/approve composite tools; when the control channel port conflicts it automatically advances, writes `control_server.json` and records `control_audit.jsonl` audit logs; the sidecar supports port file discovery, thread-pool concurrency, MCP resources (including resource templates)/prompts/progress notifications, structuredContent/outputSchema, optional rate limiting, webhook push and read-only mode / tool allow-deny lists (`TDESKTOP_MCP_READ_ONLY`/`TDESKTOP_MCP_ENABLE_TOOLS`/`TDESKTOP_MCP_DISABLE_TOOLS`/`TDESKTOP_MCP_PROFILE`); the tdesktop source (including the new folder/block/Communities/Bot commands and story editing changes) has been recompiled (0 warnings) and verified on the 46-account test instance (`test_mock.py` 1577 checks pass; the sidecar v0.60.0 tool profiles, composite tools and `get_chat_summary`/`mark_chats_read` have been verified on the test instance; poll stories (`send_story_poll`) were compiled and live-tested, but the server returned `MEDIA_FILE_INVALID` for every `stories.sendStory`+`inputMediaPoll` variant, so the feature was reverted and removed as unsupported server-side).

---

## 1. Architecture

```
┌───────────────────────────┐  MCP stdio (newline-delimited JSON-RPC)  ┌──────────────────────────────┐
│ CodeBuddy / MCP client    │ ◀──────────────────────────────────────▶ │ python telegram_mcp_server.py │
└───────────────────────────┘                                          │  tools/list / tools/call     │
                                                                       └──────────────┬───────────────┘
                                                                                      │ HTTP POST /control
                                                                                      │ Authorization: Bearer ...
                                                                                      ▼
                                                        ┌──────────────────────────────────────────┐
                                                        │ Telegram Desktop main process            │
                                                        │ Control::Server (QTcpServer, 127.0.0.1)  │
                                                        │   └─ Control::Execute -> Main/Data/ApiWrap│
                                                        └──────────────────────────────────────────┘
```

Why split this way:

- Reuses the client's already logged-in `tdata`, chat list and message cache directly; no Bot Token and no TDLib re-login needed.
- MCP protocol and tool definitions iterate frequently; keeping them in a Python process makes changes take effect within seconds.
- The tdesktop side only does thin "JSON args → internal API → JSON result" wrapping, so the change surface is small and rebuild impact is manageable.

### Source files

| File | Purpose |
|---|---|
| `tdesktop/Telegram/SourceFiles/control/control_server.h/.cpp` | `Control::Server`: env var configuration, HTTP parsing, Host/Bearer checks, command dispatch and timeouts |
| `tdesktop/Telegram/SourceFiles/control/control_api.h/.cpp` | `Control::Execute`: implementation of 311 low-level commands (status/accounts/chats/archived chats/folders/folder chats/story list/story details/story media download/story viewers/story reactions/story album list/album stories/create story album/update story album/delete story album/reorder story albums/channel discussion group link/unlink/active sessions/terminate session/terminate other sessions/account logout/account deletion/cloud password state/set cloud password/remove cloud password/set cloud password recovery email/confirm cloud password recovery email/send login email code/verify login email/message replies/resolve username/resolve phone/get peer settings/check username/web page preview/get bot info/channel recommendations/available effects/send story to chat/voice transcription/admined public channels/report messages/report spam/external URL media/send live location/stop live location/set chat notify settings/faved stickers/recent stickers/fave sticker/toggle sticker set/save gif/search sticker sets/featured stickers/save recent sticker/my stickers/read featured stickers/featured emoji stickers/search emoji sticker sets/groups for discussion/pinned stories/archived stories/batch messages reactions/available reactions/default tag reactions/authorization TTL get/set authorization TTL/change authorization settings/personal channel/contact sign up notification get/set/saved ringtones/save ringtone/saved dialogs/pinned saved dialogs/saved history/toggle saved dialog pin/quick replies/quick reply messages/attach menu bots/attach menu bot/toggle bot in attach menu/emoji keywords/emoji keyword languages/attached stickers/suggested dialog filters/inline bot results/send inline bot result/left channels/contact statuses/top reactions/recent reactions/default reaction/clear recent reactions/reactions notify settings get/reactions notify settings set/emoji status get/set emoji status/search results calendar/search results positions/message edit data/outbox read date/admined bots/chats to send story/report reaction/chat invite info/send story reaction/chat notify settings/bot menu button/bot button click/mark unread/retract vote/toggle todo item/communities list/messages/send/edit/edit caption/forward/bulk forward/reactions/pin/contacts/forum topic read/forum topic create/edit/close/reopen/pin/unpin/delete topic/pin topic reorder/forum topic by id/global search/group members/group settings/group settings edit/available reactions read/set available reactions/join requests/approve join request/decline join request/invite link importers/read messages by link/sticker sets/search stickers/send sticker/sticker set details/saved GIFs/message views/Boost status/Boost list/profile/username/birthday edit/set photo/remove photo/edit invite link/revoke invite link/delete invite link/delete revoked invite links/set chat photo/remove chat photo/invite links/common chats/create basic group/create channel/add members/remove member/edit chat info/export invite link/join chat/leave chat/admin log/post comments/QR login start/poll/submit password/cancel/accept token/phone login/Passkey login/Passkey register (start/submit/list/delete)/tdata account import/draft/read receipts/call history/channel stats/location/dice/poll create/vote/results/close/voters list/Todo/scheduled messages/real-time events/offline event compensation/send status/message stats/user photos/media info/media download/reuse media/local upload (photo/document/voice/video/animation/audio/round video)/send album/add contact/delete contact/bulk import contacts/bulk delete contacts/poll with photo/video/document/publish story/view/edit/delete story/edit message media/translate message/reaction users/FullPeer refresh, etc.), calling `Main::Domain` / `Data::Session` / `ApiWrap` / MTProto requests; built-in `Control::EventHub` (subscribes to each account's `newItemAdded`/`messageUpdates(Edited)`/`itemRemoved`/`itemDataChanges`/`historyUpdates(OutboxRead)`/`pollUpdates`/`peerUpdates(Name, Members)`/`chatAdminChanges`/`chatMemberRankChanges`, persisted to `control_events.jsonl`) and `SendTracker` (send status tracking) |
| `tdesktop/Telegram/SourceFiles/core/application.cpp` | Holds `Control::Server` in `Application::Private`: started after `startDomain()` in `run()`, shut down at the start of the destructor |
| `tdesktop/Telegram/CMakeLists.txt` | Registers `control/control_api.*`, `control/control_server.*` |
| `sidecar/telegram_mcp_server.py` | Standalone MCP stdio server (Python 3 standard library): `initialize`, `tools/list`, `tools/call`, `ping`, `resources/list|read|subscribe|unsubscribe`, `prompts/list|get`, supports progress notifications, thread-pool concurrency and a webhook background thread; forwards to the control channel |
| `.mcp.json` | CodeBuddy project-level MCP config (`type: "stdio"` pointing to the sidecar) |

> By design tdesktop only modified `core/application.cpp` (4 lines) + `CMakeLists.txt` (4 lines), not heavily-included headers such as `core/application.h`, to avoid large-scale rebuilds.

---

## 2. Enabling

### 2.1 Starting Telegram Desktop (with the control channel enabled)

Controlled by environment variables; if `TDESKTOP_MCP_PORT` is not set, nothing starts and no port is listened on.

| Environment variable | Description |
|---|---|
| `TDESKTOP_MCP_PORT` | Control channel listen port (`127.0.0.1` only). Empty or invalid values disable it. If the port is occupied it automatically tries the next 20 ports (+1..+20), logs `Port X is busy, using 127.0.0.1:Y instead`, and writes the actual port to `control_server.json` (`{port, requested_port, pid}`) in the working directory. |
| `TDESKTOP_MCP_TOKEN` | Optional Bearer Token. When set, every `/control` request must carry `Authorization: Bearer <token>`; when empty any local process can call it (logged as a warning). |

PowerShell example:

```powershell
$env:TDESKTOP_MCP_PORT  = "8797"
$env:TDESKTOP_MCP_TOKEN = "change-me-to-a-long-random-string"
& "<repo>\tdesktop\out\Debug\Telegram.exe"
```

After startup the log shows:

```
Control Server Info: Listening on 127.0.0.1:8797, auth: bearer token
```

Multiple instances: use different `-workdir` (independent tdata copies) to run several instances at once; port conflicts are auto-advanced and the actual port can be read from each working directory's `control_server.json`.

### 2.2 Sidecar environment variables

The sidecar is launched by CodeBuddy from `.mcp.json`, and can also be run manually:

| Environment variable | Default | Description |
|---|---|---|
| `TDESKTOP_CONTROL_URL` | empty | Explicit control channel URL (e.g. `http://127.0.0.1:8797/control`); takes precedence over the port file |
| `TDESKTOP_CONTROL_PORT_FILE` | unset | When `TDESKTOP_CONTROL_URL` is not set, reads `port` from this JSON file (the Telegram working directory's `control_server.json`) and builds `http://127.0.0.1:<port>/control`; on connection failure it re-reads and retries once (handles port auto-advance/restart). When set, the contact alias file also moves to `contact_aliases.json` in the same directory as the port file for per-instance alias isolation; otherwise `sidecar/contact_aliases.json` is used |
| `TDESKTOP_MCP_TOKEN` | empty | Must match the Token set when starting Telegram |
| `TDESKTOP_MCP_DEBUG` | unset | Any non-empty value writes debug logs to stderr (stderr is not part of the MCP protocol) |
| `TDESKTOP_MCP_WEBHOOK_URL` | unset | When set, starts a background thread that long-polls `get_events` and POSTs events to this URL (JSON `{events, count, filtered_out, next_event_id, epoch, dropped_count}`; on `epoch_changed` sends `{type: "epoch_changed", epoch, previous_epoch, next_event_id}`) |
| `TDESKTOP_MCP_WEBHOOK_TOKEN` | empty | Optional; webhook POSTs carry an `Authorization: Bearer <token>` header |
| `TDESKTOP_MCP_WEBHOOK_SECRET` | empty | Optional; when set computes HMAC-SHA256 over the request body and sends `X-Telegram-Signature: sha256=<hex>` |
| `TDESKTOP_MCP_WEBHOOK_EVENTS` | empty (all) | Optional; comma-separated event type allowlist (e.g. `new_message,offline_message,message_edited`); non-matching events are skipped but the cursor still advances |
| `TDESKTOP_MCP_RATE_LIMIT` | 0 (off) | Optional; global `tools/call` rate limit: max calls per 60-second sliding window; exceeding returns `isError: true` and `Rate limit exceeded (...); retry in Xs.` |
| `TDESKTOP_MCP_WRITE_RATE_LIMIT` | 0 (off) | Optional; 60-second window limit that applies only to non-read-only tools (`readOnlyHint != true`), protecting send/modify Telegram requests; read tools are unaffected |
| `TDESKTOP_MCP_READ_ONLY` | unset | When set to `1`/`true`/`yes`/`on`, enables read-only mode: `tools/list` exposes only tools with `annotations.readOnlyHint == true` (currently 138; send/write/download/login/account-management tools are all hidden), and `tools/call` on a hidden tool returns `isError: true` with `Tool '<name>' is disabled in read-only mode (TDESKTOP_MCP_READ_ONLY).` |
| `TDESKTOP_MCP_PROFILE` | `full` | Optional; tool profile preset: `full` (all 336 tools), `readonly` (read-only tools only, 138, same as `TDESKTOP_MCP_READ_ONLY`), `chat` (read-only + chat write tools, 227) or `admin` (all except the 40 account/login/security tools, 296); unknown values are logged and fall back to `full`. Filter order: profile first, then `ENABLE_TOOLS`, `READ_ONLY`, `DISABLE_TOOLS`; calling a tool hidden by the profile returns `Tool '<name>' is not available in profile '<profile>' (TDESKTOP_MCP_PROFILE).` |
| `TDESKTOP_MCP_ENABLE_TOOLS` | empty (all) | Optional; comma- (or semicolon-) separated tool-name allowlist: only listed tools are exposed and callable, unlisted tools are hidden from `tools/list` and calls return `Tool '<name>' is not enabled (not listed in TDESKTOP_MCP_ENABLE_TOOLS).`; if every listed name is unknown no tools are exposed (fail-closed); unknown names are logged when `TDESKTOP_MCP_DEBUG` is set |
| `TDESKTOP_MCP_DISABLE_TOOLS` | empty | Optional; comma- (or semicolon-) separated tool-name denylist: listed tools are hidden and rejected with `Tool '<name>' is disabled by TDESKTOP_MCP_DISABLE_TOOLS.`; unknown names are ignored. Order: `ENABLE_TOOLS` allowlist first, then `READ_ONLY` drops non-read-only tools, then `DISABLE_TOOLS` is excluded |

---

## 3. Client integration

`<repo>\.mcp.json` (already created):

```jsonc
{
  "mcpServers": {
    "telegram": {
      "type": "stdio",
      "command": "<repo>/ThirdParty/python/Scripts/python.exe",
      "args": ["<repo>/sidecar/telegram_mcp_server.py"],
      "env": {
        "TDESKTOP_CONTROL_URL": "http://127.0.0.1:8797/control",
        "TDESKTOP_MCP_TOKEN": "${TDESKTOP_MCP_TOKEN}"
      }
    }
  }
}
```

- CodeBuddy launches the sidecar process on demand and exchanges newline-delimited JSON-RPC 2.0 messages over stdin/stdout.
- `${TDESKTOP_MCP_TOKEN}` is expanded from the environment on the client side; it must match the value used to start Telegram (you can also put the token directly in `env`, but never commit it to a public repository).
- In CodeBuddy use `/mcp` to view connection status; tool names appear as `mcp__telegram__<tool>`.
- Keep manual confirmation for write operations:

```jsonc
{
  "permissions": {
    "ask": ["mcp__telegram__send_message"]
  }
}
```

---

## 4. Protocol implementation

### 4.1 sidecar: MCP over stdio

- Transport: stdin/stdout, one JSON-RPC 2.0 message per line, UTF-8, compact JSON; stdout carries protocol messages only, logs go to stderr only.
- Concurrency: the stdin reader thread submits each message to a `ThreadPoolExecutor` (16 workers); responses are matched by JSON-RPC `id` and may return out of order; stdout writes are lock-protected. So waiting tools such as `wait_for_events` / `wait_for_new_message` do not block other tool calls. Contact alias file reads/writes are also lock-protected.
- Progress notifications: `tools/call` supports `params._meta.progressToken`; long operations such as `wait_for_events`, `wait_for_new_message`, `get_history`/`export_*` send `notifications/progress` (`{progressToken, progress, total?, message?}`).
- Structured output: every tool in `tools/list` has an `outputSchema` (object type, `additionalProperties: true`); `tools/call` results include both `content` text and `structuredContent` (the result JSON object on success, `{"error": "..."}` on failure).
- Rate limiting: optional env vars `TDESKTOP_MCP_RATE_LIMIT` (global) and `TDESKTOP_MCP_WRITE_RATE_LIMIT` (write tools only) limit `tools/call` calls over a 60-second sliding window; off by default; exceeding returns `isError: true` with remaining retry seconds.
- Resources: exposes four read-only JSON resources `telegram://accounts`, `telegram://chats`, `telegram://unread`, `telegram://events`, plus resource templates `telegram://chats/{account_index}`, `telegram://unread/{account_index}`, `telegram://events/{since_id}`; `resources/subscribe` supports `telegram://events` (and `chats`/`unread`), sending `notifications/resources/updated` when events arrive.
- Prompts: three built-in prompt templates `summarize_unread`, `draft_reply`, `export_chat`.
- Webhook: setting `TDESKTOP_MCP_WEBHOOK_URL` starts an extra daemon thread that independently long-polls events and POSTs them to that URL (at-least-once: failed POSTs retry 5 times with 1s/2s/4s/8s backoff, then wait 5 seconds and retry with the same cursor without advancing it); supports event type filtering and HMAC signing, and does not interfere with MCP tool consumption.
- Tool annotations: every tool in `tools/list` includes all four hints `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`.
- Supported methods:

| Method | Description |
|---|---|
| `initialize` | Returns `protocolVersion`, `capabilities: {tools: {listChanged: false}, resources: {subscribe: true, listChanged: false}, prompts: {listChanged: false}}`, `serverInfo: {name: "telegram-mcp", version: "0.38.0"}`, `instructions`. Supported versions: `2025-06-18`, `2025-03-26`, `2024-11-05`; echoes a supported version, otherwise falls back to `2025-03-26`. |
| `notifications/initialized` and other `notifications/*` | Notifications without `id` get no response. |
| `ping` | Returns `{}`. |
| `tools/list` | Returns `name` / `description` / `inputSchema` / `outputSchema` / `annotations` of 336 tools. |
| `tools/call` | `params: { name, arguments, _meta? }`; forwards to the control channel and wraps the result as an MCP tool result (with `content`, `structuredContent`, `isError`). |
| `resources/list` / `resources/templates/list` | Lists 4 static resources and 3 resource templates. |
| `resources/read` | Reads a static resource or instantiates a template (e.g. `telegram://chats/0`, `telegram://events/0`), returning `contents: [{uri, mimeType: "application/json", text}]`; unknown resources or invalid template arguments return `-32002`. |
| `resources/subscribe` / `resources/unsubscribe` | Subscribe/unsubscribe to resource update notifications (only `telegram://events`, `telegram://chats`, `telegram://unread`). |
| `prompts/list` / `prompts/get` | List/render prompt templates; missing required arguments return `-32602`. |

- Error handling:
  - JSON parse failure: `-32700`; not `"2.0"` or missing `method`: `-32600`; unknown method: `-32601`.
  - A single request supports a batch array (processed item by item, returned as an array).
  - Tool execution failures are returned inside `result`: `{ "content": [{ "type": "text", "text": "<error message>" }], "isError": true }`; on success `text` is the compact JSON string of the result object with `isError: false`.

### 4.2 Control channel: `POST /control`

Request (with `Content-Type: application/json`):

```json
{
  "command": "list_chats",
  "args": { "limit": 10 }
}
```

Success response (HTTP 200):

```json
{ "ok": true, "result": { "chats": [], "total": 0, "has_more": false, "chats_loaded": true } }
```

Failure response (HTTP 200 or 4xx):

```json
{ "ok": false, "error": "Active account is not logged in yet." }
```

HTTP endpoints and constraints:

| Method and path | Behavior |
|---|---|
| `POST /control` | Execute a command, returns `application/json` |
| `GET /health` | Returns `{"ok":true,"service":"tdesktop-control","version":"<AppVersionStr>"}` (does not check Token, still checks Host) |
| `GET /control` | `405`, `Allow: POST` |
| `DELETE /control` | `204` |
| `OPTIONS /control` | `204` |

- Only accepts `Content-Type: application/json` (charset allowed), otherwise `415`.
- Requires `Content-Length` (no `Transfer-Encoding: chunked`), otherwise `411` / `400`.
- Request body limit 1 MB (over → `413`); request headers limit 64 KB (over → `431`).
- `Host` must be `127.0.0.1[:port]` / `localhost[:port]`, otherwise `403` (anti DNS rebinding).
- With Token enabled, validates `Authorization: Bearer <token>`; failure returns `401` + `WWW-Authenticate: Bearer`.
- Every response has `Connection: close`; no keep-alive, no CORS, no session ID.
- Overall command timeout 60 seconds (internal: history fetch 8 seconds, send message wait 12 seconds, media download 45 seconds, other live requests 12 seconds).
- Audit log: every finished `/control` command (success, failure or timeout) records one JSON line: `{"ts": <Unix seconds>, "command": "<name>", "ok": <bool>, "duration_ms": <elapsed>}`; only command name, duration and success status are recorded — never arguments, message text or Token. Records first go into an in-memory buffer and are appended in batches to `control_audit.jsonl` in the working directory when 64 KB accumulates or about once per second (forced flush on `aboutToQuit` and when the control server stops), avoiding per-request file opens blocking the UI thread; on flush, if the file exceeds 5 MB it is rotated to `control_audit.jsonl.1`.
- Threading model: `ControlWorker` in `control/control_server.cpp` runs on a dedicated `QThread`, handling `QTcpServer`/`QTcpSocket`, HTTP parsing, JSON serialization, audit log writes and command timeout timers; only `Control::Execute` goes back to the UI main thread via `QMetaObject::invokeMethod(qApp, ..., Qt::QueuedConnection)`, and the completion callback is queued back to the worker thread to call `finishCommand` and write the response; `Server::Private::stop()` blocks on `stopOnThread` to flush the audit log and exit the thread.
- Sidecar request timeout to the control channel is 25 seconds.

---

## 5. Tool reference

Tools are defined in `sidecar/telegram_mcp_server.py` (currently 336 in total: 318 backend commands + 18 sidecar composite tools); except for composite tools, the control channel command name equals the tool name. General conventions:

- Telegram IDs in returned fields are strings (`chat_id`, `from_id`, `user_id`) to avoid JavaScript precision loss; the `chat` request parameter accepts those strings directly.
- `account_index`: the `index` from `list_accounts`; defaults to the currently active account.
- When reading messages, text longer than 4096 characters is truncated and marked `text_truncated: true`; write tools (`send_message`, `reply_to_message`, `edit_message`, `edit_scheduled_message`, `set_draft` and media/file send `caption`) validate the 4096-character limit in both sidecar and backend and reject overlong text.
- Send tools (`send_message`, `reply_to_message`, `send_contact`, `send_location`, `send_dice`, `send_poll`, `send_todo_list`, `send_existing_media`, `send_photo`, `send_document`, `send_voice`, `send_album`, `send_video`, `send_animation`, `send_audio`, `send_video_note`, `send_sticker`, `forward_message`) support optional `silent` (boolean, send silently) and `schedule_date` (Unix seconds timestamp, must be in the future, or `2147483646` meaning "send when online"); scheduled sends return `scheduled: true` and `schedule_date` on success. `schedule_date` must be in the future, otherwise an error is returned directly.
- Send status tracking: the send tools above (except `reply_to_message`, which passes through `send_message`'s result) include `send_id` on success or when queued, and `message_id` (local/server message id) when available after confirmation; use `get_send_status` with `send_id` to refresh status (`pending` / `confirmed` / `failed`).
- Search filters: `search_messages` / `search_global_messages` support `filter` (`all`/`photo`/`video`/`photo_video`/`document`/`url`/`gif`/`voice`/`music`/`chat_photos`/`phone_calls`/`round_voice`/`round_video`/`mentions`/`geo`/`contacts`/`pinned`/`poll`), `min_date` / `max_date` (Unix seconds); `search_messages` also supports `from` (filter by sender in groups/channels/Saved Messages). With a non-`all` filter `query` may be empty.
- Scheduled message `message_id`: `get_scheduled_messages` returns server-side scheduled message ids (not local message ids), used by `delete_scheduled_message`, `send_scheduled_now`, `edit_scheduled_message`.
- Real-time events: `get_event_cursor` returns `head_event_id` / `epoch` / `dropped_count`; `get_events` and `wait_for_events` consume events with `since_id`, detect Telegram Desktop restarts with `epoch`, and support `types` filtering plus `has_more`/`next_event_id` pagination (up to 100 per call; call repeatedly when more remain). Event types: `new_message`, `offline_message`, `message_edited`, `message_deleted`, `reaction`, `read_outbox`, `poll_updated`, `pinned_changed`, `member_changed`, `chat_title_changed`, `admin_changed`; the event buffer is persisted in `control_events.jsonl` in the Telegram working directory (up to 2000 entries), appends also use an in-memory buffer (flush at 256 KB or about once per second, forced on exit), and `event_id` keeps increasing across restarts.
- Media and files: `get_media_info` reads cached message media metadata; `download_media` downloads a message's photo/document to local disk (50 MB limit); `send_existing_media` reuses existing Telegram photo/document (no upload; supports `message_id`, `document_id` or `photo_id`); `send_photo` / `send_document` / `send_voice` / `send_video` / `send_animation` / `send_audio` / `send_video_note` upload local files (via `ApiWrap::sendFiles` → `FileLoadTask`); `send_album` sends 2–10 local files as an album (all photos/videos, or all documents). Photo/document/video/animation/album support `spoiler: true` to hide media until tapped.
- MCP resources: `telegram://accounts`, `telegram://chats`, `telegram://unread`, `telegram://events`; prompt templates: `summarize_unread`, `draft_reply`, `export_chat`.

### 5.1 `get_status`

Get client status; no account parameter needed and does not error when not logged in.

- Parameters: none
- Example response:

```json
{
  "app": "Telegram Desktop",
  "version": "7.5.3",
  "passcode_locked": false,
  "started": true,
  "accounts_count": 1,
  "active_account_index": 0,
  "active_account": {
    "user_id": "123456789",
    "name": "Example User",
    "username": "example"
  }
}
```

### 5.2 `list_accounts`

List all account slots in `Main::Domain`.

- Parameters: none
- Example response:

```json
{
  "started": true,
  "accounts": [
    {
      "index": 0,
      "active": true,
      "logged_in": true,
      "user_id": "123456789",
      "name": "Example User",
      "username": "example"
    },
    { "index": 1, "active": false, "logged_in": false }
  ]
}
```

### 5.3 `list_chats`

Iterate the main chat list (`Data::Session::chatsList()->indexed()->all()`), sorted by most recent activity.

- Parameters:

| Field | Type | Default | Description |
|---|---|---|---|
| `account_index` | integer | active account | Account index |
| `limit` | integer | 20 | 1–100 |
| `offset` | integer | 0 | Skip the first N matching results |
| `type` | string | `all` | Optional type filter: `all`, `user`, `bot`, `group` (basic group/supergroup), `channel` (broadcast channel) |
| `query` | string | none | Case-insensitive substring filter on title or username |

- Example response:

```json
{
  "chats": [
    {
      "chat_id": "123456789",
      "type": "user",
      "title": "Example User",
      "username": "example",
      "unread": 0,
      "last_message": {
        "date": 1766100000,
        "out": false,
        "from": "Example User",
        "text": "hello",
        "has_media": false
      }
    }
  ],
  "total": 1,
  "has_more": false,
  "chats_loaded": true
}
```

- `type` values: `user`, `bot`, `group` (basic group and supergroup), `channel`, `unknown`.
- Main-list chats only; archived chats and forum topics are not covered by this tool.

### 5.4 `get_messages`

Read messages of a chat, returned newest to oldest by `message_id`.

- Parameters:

| Field | Type | Default | Description |
|---|---|---|---|
| `chat` | string | required | `chat_id` from `list_chats` or `@username` |
| `limit` | integer | 20 | 1–100 |
| `before_id` | integer | 0 | Only return messages with `message_id < before_id` |
| `fetch` | boolean | true | Whether to request one page of history from the server when local cache is insufficient |
| `account_index` | integer | active account | Account index |

- How it works:
  1. First scan locally loaded messages in decreasing `message_id` order (at most 1000 id positions per scan).
  2. If not enough and `fetch=true`, call `ApiWrap::requestHistory` (`LoadDirection::Before`, 50 per page), wait up to 8 seconds, then rescan.
  3. If timed out or still short, mark `incomplete: true`.
- When a message has a bot keyboard (inline `replyInlineMarkup` or reply keyboard `replyKeyboardMarkup`), the message object additionally returns `reply_markup: {inline: bool, rows: [[{text, type, data?, url?, button_id?, forward_text?}]]}`: `type` is the lowercase `HistoryMessageMarkupButton::Type` name (`default`/`url`/`callback`/`callback_with_password`/`request_phone`/`request_location`/`request_poll`/`request_peer`/`switch_inline`/`switch_inline_same`/`game`/`buy`/`auth`/`user_profile`/`web_view`/`simple_web_view`/`copy_text`/`disabled`/`suggest_decline`/`suggest_accept`/`suggest_change`/`create_bot`/`other`); `callback`/`callback_with_password` `data` is base64, and `url`/`web_view`/`simple_web_view`/`auth`/`user_profile` return `url` (UTF-8); `inline=false` means a bot reply keyboard (`ReplyMarkupFlag::Inline` is not set). With `fetch=true`, fetched history also updates `reply_markup` on already cached messages (fixing missing keyboards in the local cache).
- Example response:

```json
{
  "chat_id": "123456789",
  "title": "Example User",
  "messages": [
    {
      "message_id": 1234,
      "date": 1766100000,
      "out": false,
      "from_id": "123456789",
      "from_name": "Example User",
      "from_username": "example",
      "is_service": false,
      "has_media": false,
      "text": "hello"
    }
  ],
  "count": 1,
  "incomplete": false
}
```

### 5.5 `send_message`

Send a message as the currently logged-in user (real send, not a draft); supports plain text and rich text (`parse_mode` or `entities`), silent send and scheduled send.

- Parameters:

| Field | Type | Default | Description |
|---|---|---|---|
| `chat` | string | required | `chat_id` or `@username` |
| `text` | string | required | Non-empty text; with `parse_mode`, the markup source text |
| `parse_mode` | string | none | `Markdown` / `MarkdownV2` / `HTML`; the sidecar parses it into plain text + `entities` before sending to the backend |
| `entities` | array | none | Explicit entity array: `{type, offset, length}` (UTF-16 offsets); `type` supports `bold`, `italic`, `underline`, `strike`, `spoiler`, `code`, `pre` (optional `language`), `blockquote`, `text_link` (requires `url`), `url`, `custom_emoji` (requires `custom_emoji_id`). Cannot be used together with `parse_mode` |
| `reply_to_id` | integer | 0 | `message_id` to reply to |
| `silent` | boolean | none | Optional; `true` sends silently, `false` explicitly disables silent, omitted keeps the client default |
| `schedule_date` | integer | 0 | Optional; Unix seconds timestamp (must be in the future; `2147483646` means "send when online"); when set the message goes to the scheduled list instead of sending immediately |
| `disable_web_page_preview` | boolean | false | Optional; `true` sets the `no_webpage` flag, no link preview |
| `web_page_preview` | boolean | true | Optional; `false` equals `disable_web_page_preview=true` |
| `force_large_media` | boolean | false | Optional; force a large link preview via `inputMediaWebPage` (sent through `messages.sendMedia`); cannot be combined with `force_small_media` |
| `force_small_media` | boolean | false | Optional; force a small link preview via `inputMediaWebPage`; cannot be combined with `force_large_media` |
| `webpage_url` | string | auto | Optional URL for `inputMediaWebPage`; when forcing and omitted, the first `http(s)://` link in the text is extracted |
| `webpage_optional` | boolean | true | Optional TL `optional` flag of `inputMediaWebPage` (backend also accepts `optional` as an alias) |
| `noforwards` | boolean | false | Optional; disable forwarding/saving of the message (TL `noforwards`) |
| `invert_media` | boolean | false | Optional; move media above the caption (TL `invert_media`) |
| `send_as` | string | none | Optional; user/channel chat id or `@username` to send as (must be in the loaded chat list; basic groups rejected) |
| `effect` | integer/string | none | Optional; message effect id from `get_available_effects` |
| `account_index` | integer | active account | Account index |

- Common send options: `noforwards`, `invert_media`, `send_as` and `effect` are also accepted by all `send_*` tools (media uploads, album, existing media, sticker, contact, location, dice, poll, todo and `send_story_to_chat`); they are written into `Api::SendOptions` and passed to `MTPmessages_SendMessage` / `SendMedia` / `SendMultiMedia` (core `SendOptions.noForwards` added, propagated in `api_sending.cpp` and `apiwrap.cpp`). `send_as` is resolved from the loaded chat list and must be a user or channel.

- Rich text parsing: `Markdown`/`MarkdownV2` support `*bold*` or `**bold**`, `_italic_`, `__underline__` or `^^underline^^`, `~strike~` or `~~strike~~`, `||spoiler||`, `` `code` ``, ```` ```lang\npre``` ````, `[text](url)`, line-start `> quote`; `HTML` supports `<b>/<strong>`, `<i>/<em>`, `<u>/<ins>`, `<s>/<strike>/<del>`, `<code>`, `<pre>`, `<a href>`, `<blockquote>`, `<tg-spoiler>`, `<span class="tg-spoiler">`; `\` escapes Markdown markers. If the parsed `text` is empty an error is returned.
- The backend also accepts `tags` directly (`[{offset, length, id}]`, where `id` is a tdesktop input-box tag such as `**`, `__`, `~~`, `` ` ``, ```` ```lang ````, `||`, `^^`, `>` or a link URL; overlaps are not allowed).
- `custom_emoji` entity: put a placeholder character at the matching position in `text` (usually UTF-16 length 2, e.g. `😀`), and `custom_emoji_id` is the Telegram custom emoji document id (numeric string or positive integer); `ConvertEntitiesToTextTags` converts it to a `CustomEmojiLink` tag, then `Api::EntitiesToMTP` sends it; whether the account can use custom emoji is validated by the Telegram server.
- Implementation: the backend converts `entities` to `TextWithTags::Tags` via `TextUtilities::ConvertEntitiesToTextTags`, builds `TextWithTags{ .text, .tags }`; uses `Api::SendAction(history)` + `Api::MessageToSend`, writing `silent`/`schedule_date` into `action.options.silent` / `action.options.scheduled`. A single dice emoji still goes through `Api::SendDice`; plain text is processed by `TextUtilities::PrepareForSending` and sent through `MTPmessages_SendMessage` + `Data::Histories::sendPreparedMessage` (with entities, draft clearing, reply, silent, scheduled flags), waiting for the server response for up to 12 seconds.
- Success response: `{ "chat_id": "123456789", "sent": true, "send_id": "1", "message_id"?: <local/server message id> }`; scheduled sends additionally return `"scheduled": true, "schedule_date": <timestamp>`. Use `get_send_status` with `send_id` to query later status.
- Rejected by Telegram: `isError: true` with error text `Send failed: <error type>` (e.g. `CHAT_WRITE_FORBIDDEN`, `PEER_FLOOD`, `SLOWMODE_WAIT_...`, `PREMIUM_ACCOUNT_REQUIRED`), instead of only a generic message; chats that cannot receive text return `You cannot send messages to this chat.` before sending.
- Not confirmed within 12 seconds: still returns a success result, but `{ "chat_id": "...", "sent": false, "queued": true, "confirmed": false, "send_id": "1" }` (scheduled sends also carry `scheduled`/`schedule_date`).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.6 `get_chat_info`

Get detailed information about a chat/user.

- Parameters: `chat` (required), `fetch` (optional boolean, default false: first call `ApiWrap::requestFullPeer` and wait up to 8 seconds for FullPeer info before returning; on timeout returns the current cached values), `account_index` (optional)
- Return fields: `chat_id`, `type`, `title`, `username`, `photo_id?` (photo id of the chat/user avatar, omitted when there is no photo), `about`, `verified`, `premium`, `bot`, `is_self`, `broadcast`, `megagroup`, `forum`; channels/supergroups also include `members_count_known`, `members_count`, `admins_count`, `restricted_count`, `kicked_count`, `pending_requests_count`, `am_in` (whether the current account has joined), `am_creator`, `has_admin_rights`, `can_post_messages`, `slowmode_seconds`, `adds_signature`, `signature_profiles`, `is_public`, `invite_link?`, `usernames`, `discussion_link_known`, `discussion_chat_id?`, `discussion_title?`, `linked_community_id?`; plus `unread`, `unread_mentions`, `unread_reactions`, `muted`, `last_message`.

### 5.7 `search_messages`

Search messages within a single chat (directly builds `messages.search` requests; supports text, content filters, date range and sender filter).

- Parameters:
  - `chat` (required)
  - `query` (string; required non-empty when `filter` is `all` or omitted; may be empty with other filters)
  - `filter` (optional, default `all`): `all`, `photo`, `video`, `photo_video`, `document`, `url`, `gif`, `voice`, `music`, `chat_photos`, `phone_calls`, `round_voice`, `round_video`, `mentions`, `geo`, `contacts`, `pinned`, `poll`
  - `min_date` / `max_date` (optional, Unix seconds, 0 = unlimited; a past `max_date` can bound history; `min_date` greater than `max_date` errors)
  - `from` (optional, user id or `@username`; only supported in groups, channels and Saved Messages; errors for private chats)
  - `limit` (1–50, default 20), `account_index` (optional)
- Returns: `chat_id`, `query`, `pinned` (`filter == "pinned"`), `filter`, `min_date`, `max_date`, `messages` (same message structure as `get_messages`), `count`, `total` (server-side total matches)
- Timeout of 10 seconds returns `isError: true`; unsupported `filter` returns `Unsupported filter: ...`.
- Note: the Telegram server may ignore a `min_date` in the future (observed: results were not bounded when `min_date` was set beyond now); prefer `max_date` when bounding history.

### 5.8 `get_pinned_messages`

Get pinned messages of a chat.

- Parameters: `chat` (required), `limit` (1–50, default 20), `account_index` (optional)
- Returns: `chat_id`, `query: ""`, `pinned: true`, `messages`, `count`, `total`; timeout of 10 seconds returns an error.

### 5.9 `list_unread_chats`

List chats with unread messages (sidecar composite tool: calls `list_chats` for the latest 100 chats and filters by `unread > 0`; needs no new tdesktop command).

- Parameters: `limit` (1–100, default 20), `account_index` (optional)
- Returns: `chats`, `total` (number of unread chats among the latest 100), `has_more`, `scanned_chats`, `note`.

### 5.10 `mark_chat_read`

Mark a chat as read (`Data::Histories::readInbox`).

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `chat_id`, `marked_read: true`, `unread_before`. Actual read sync may complete asynchronously.

### 5.11 `mute_chat`

Mute or unmute a chat (`NotifySettings::update`).

- Parameters: `chat` (required), `muted` (required boolean), `seconds` (optional integer, default 0: when `muted=true`, 0 means forever and >0 means mute for that many seconds; ignored when `muted=false`), `account_index` (optional)
- Returns: `chat_id`, `muted` (actual updated state), `seconds`.

### 5.12 `edit_message`

Edit a text message sent by the current user (`Api::EditTextMessage`); supports plain text and rich text (`parse_mode` or `entities`, same as `send_message`).

- Parameters: `chat` (required), `message_id` (required, positive integer), `text` (required, non-empty, max 4096 characters), `parse_mode` / `entities` (optional, same as `send_message`), `account_index` (optional)
- Constraints: the message must be in the local cache (use `get_messages` / `search_messages` to get `message_id`); `text` over 4096 characters errors immediately.
- Returns: `chat_id`, `message_id`, `edited: true`; server failure returns `Edit failed: <error>`, 12-second timeout returns an error.

### 5.13 `delete_message`

Delete a single message (`Data::Histories::deleteMessages`).

- Parameters: `chat` (required), `message_id` (required), `revoke` (optional boolean, default true: delete for everyone; false: local only), `account_index` (optional)
- Constraints: the message must be in the local cache.
- Returns: `chat_id`, `message_id`, `deleted: true`, `revoked`.

### 5.14 `forward_message`

Forward one message to another chat, keeping the original sender info (`ApiWrap::forwardMessages`).

- Parameters: `from_chat` (required), `message_id` (required), `to_chat` (required), `silent` (optional boolean, forward silently), `schedule_date` (optional Unix seconds timestamp, must be in the future), `account_index` (optional)
- Returns: on success `{from_chat_id, to_chat_id, source_message_id, message_ids: [...], forwarded: true}` (scheduled forwards carry `scheduled: true`, `schedule_date`); if not confirmed in 12 seconds `{..., forwarded: false, queued: true, confirmed: false, local_message_id?, scheduled?, schedule_date?}`.
- Constraints: the source message must be in the local cache; this is a real send.

### 5.15 `unmute_chat`

Thin wrapper around `mute_chat` (`muted=false`).

- Parameters: `chat` (required), `account_index` (optional)
- Returns the same as `mute_chat`: `chat_id`, `muted: false`, `seconds: 0`.

### 5.16 `reply_to_message`

Thin wrapper around `send_message`, replying to a message with `reply_to_id=message_id`.

- Parameters: `chat`, `message_id`, `text` (required), `parse_mode` / `entities` (optional, same as `send_message`), `silent` / `schedule_date` (optional, same as `send_message`), `disable_web_page_preview` / `web_page_preview` (optional, same as `send_message`), `account_index` (optional)
- Really sends a message; returns the same as `send_message`.

### 5.17 `delete_messages_bulk`

Sidecar loops over `delete_message` to delete in bulk (up to 100 ids); single failures do not stop the rest.

- Parameters: `chat` (required), `message_ids` (required, 1–100 positive integers), `revoke` (default true), `account_index` (optional)
- Returns: `chat`, `requested`, `deleted` (array of successful ids), `deleted_count`, `failed` (array of `{message_id, error}`), `failed_count`, `revoked`.

### 5.18 `export_chat_history`

Pages through `get_messages` and exports recent messages of one chat to a local JSON file (oldest to newest).

- Parameters: `chat`, `output_path` (required), `limit` (1–1000, default 100), `fetch` (default true), `account_index` (optional)
- File contents: `exported_at`, `chat_id`, `title`, `order: "oldest_first"`, `message_count`, `incomplete`, `messages`.
- Returns: `path`, `chat_id`, `title`, `message_count`, `incomplete`, `pages_fetched`, `order`.

### 5.19 `export_unread_messages`

Reads the latest 100 chats, selects unread chats, and exports each via `get_messages` to JSON. The `unread` boundary is approximate: takes the latest `min(limit_per_chat, unread)` messages of that chat.

- Parameters: `output_path` (required), `limit_per_chat` (1–100, default 20), `max_chats` (1–100, default 20), `fetch` (default true), `account_index` (optional)
- Returns: `path`, `chat_count`, `message_count`, `chats: [{chat_id, title, unread, count, error}]`.

### 5.20 `wait_for_new_message`

Sidecar polling implementation: uses the latest message id (or `since_message_id`) as baseline, calls `get_messages(fetch=false)` every 1.5 seconds, returns immediately when a message with `message_id > baseline` is detected, or on timeout.

- Parameters: `chat` (required), `timeout_seconds` (1–120, default 30), `since_message_id` (optional), `account_index` (optional)
- Returns: `chat_id`, `title`, `since_message_id`, `new_messages` (ascending by id), `count`, `timed_out`.
- Constraint: other calls on this sidecar process are blocked while waiting; only reads tdesktop local cache, no real event push.

### 5.21 `set_contact_alias`

Remember a local alias for a chat; afterwards every tool accepting `chat`/`from_chat`/`to_chat` automatically resolves the alias to that chat's `chat_id`. Validates the chat exists via `get_chat_info`, then writes to a local JSON file.

- Parameters: `alias` (required, max 100 characters, case-insensitive), `chat` (required), `account_index` (optional)
- Returns: `alias`, `chat_id`, `title`, `username`, `saved: true`.

### 5.22 `list_contact_aliases`

List saved contact aliases with their `chat_id`, `title`, `username`. Parameters: none.

### 5.23 `delete_contact_alias`

Delete a contact alias (case-insensitive exact match).

- Parameters: `alias` (required)
- Returns: `alias`, `chat_id`, `deleted: true`; returns `isError: true` when not found.

### 5.24 `get_message_link`

Build a message link: returns `https://t.me/<username>/<message_id>` when there is a public username; private channels/supergroups return `https://t.me/c/<channel_id>/<message_id>`; private chats without username return an error.

- Parameters: `chat`, `message_id` (required), `account_index` (optional)
- Returns: `chat_id`, `message_id`, `link`, `is_public`.

### 5.25 `get_messages_by_ids`

Fetch messages from the local cache by the given server message ids, preserving request order; uncached ids go into `missing_ids`.

- Parameters: `chat`, `message_ids` (1–100 positive integers, required), `account_index` (optional)
- Returns: `chat_id`, `title`, `messages`, `count`, `missing_ids`.

### 5.26 `get_message_context`

Get the target message and surrounding context. Scans the local cache first; when missing and `fetch=true`, calls `requestHistory(Around)` and waits up to 8 seconds.

- Parameters: `chat`, `message_id` (required), `before` (0–20, default 5), `after` (0–20, default 5), `fetch` (default true), `account_index` (optional)
- Returns: `chat_id`, `title`, `target_message_id`, `target_found`, `before_count`, `after_count`, `count`, `incomplete`, `messages` (oldest to newest).

### 5.27 `get_history`

Pages through `get_messages` to get chat history (oldest to newest, up to 500 messages).

- Parameters: `chat` (required), `limit` (1–500, default 100), `fetch` (default true), `account_index` (optional)
- Returns: `chat_id`, `title`, `order: "oldest_first"`, `count`, `incomplete`, `pages_fetched`, `messages`.

### 5.28 `send_typing`

Show a "typing…" status in the current chat (`SendProgressManager`; TDESKTOP cancels it automatically).

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `chat_id`, `typing: true`.

### 5.29 `pin_message` / 5.30 `unpin_message`

Pin/unpin a message (`messages.updatePinnedMessage`). `pin_message` requires the message in the local cache and pinnable.

- Parameters: `chat`, `message_id` (required), `account_index` (optional)
- Returns: `chat_id`, `message_id`, `pinned`.

### 5.31 `unpin_all_messages`

Unpin all pinned messages in a chat (`messages.unpinAllMessages`).

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `chat_id`, `unpinned_all: true`.

### 5.32 `send_reaction` / 5.33 `remove_reaction`

Add/remove emoji reactions on a message (via `HistoryItem::toggleReaction`; `send_reaction` does not toggle again if already present). Multiple reactions are supported: `emojis` adds/removes several at once with duplicates removed; internally each is toggled and `messages.sendReaction` is triggered (the final request includes all chosen reactions).

- Parameters: `chat`, `message_id`, `emoji` (optional, e.g. `👍`), `emojis` (optional array of 1-100 strings), `account_index` (optional); provide at least one of `emoji` or `emojis`
- Returns: `chat_id`, `message_id`, `emoji` (first), `emojis` (all), `reacted`, `changed`, `added`/`removed`, `skipped`. Paid reactions are not supported.
- Errors: `emoji must be a string.`, `emojis must be an array of non-empty strings.`, `emoji or emojis is required and must be non-empty.`, `Paid reactions are not supported by this tool.`, `Message cannot be reacted to.`, `Message not found in local cache: <id>` (uncached messages are auto-fetched once).

### 5.34 `get_message_reactions`

Get the reaction list of a message.

- Parameters: `chat`, `message_id` (required), `account_index` (optional)
- Returns: `chat_id`, `message_id`, `count`, `reactions: [{emoji?, custom_emoji_id?, count, my}]`.
- To see which users reacted, use `get_reaction_users` (5.78).

### 5.35 `archive_chat` / 5.36 `unarchive_chat`

Archive/unarchive a chat (`ApiWrap::toggleHistoryArchived`), 12-second timeout.

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `chat_id`, `archived`.

### 5.37 `get_me`

Get the currently logged-in user's profile (`user_id`, `name`, `username`, `phone`, `about`, `is_contact`, `bot`, `verified`, `premium`, `is_self`, `online`, `status`, `online_till?`). Parameters: none.

### 5.38 `get_full_user`

Get a user's profile by user id or `@username`; fields are the same as `get_me`.

- Parameters: `user` (required), `fetch` (optional boolean, default false: first call `ApiWrap::requestFullPeer` and wait up to 8 seconds for FullPeer info before returning; on timeout returns the current cached values), `account_index` (optional)
- Returns: user profile object; errors if not a user.

### 5.39 `get_user_status`

Get a user's online/last-seen status (`LastseenStatus`).

- Parameters: `user` (required), `account_index` (optional)
- Returns: `user_id`, `name`, `online`, `status` (`online`/`recently`/`within_week`/`within_month`/`long_ago`/`hidden`/`unknown`), `hidden`, `online_till?`.

### 5.40 `list_contacts`

List contacts (`isContact()`), sorted by name.

- Parameters: `limit` (1–200, default 50), `offset` (default 0), `account_index` (optional)
- Returns: `contacts`, `total`, `count`, `offset`, `limit`.

### 5.41 `search_contacts`

Search contacts by name, username or phone substring (case-insensitive).

- Parameters: `query` (required), `limit` (1–100, default 20), `account_index` (optional)
- Returns: `query`, `contacts`, `total`, `count`.
- For adding/deleting contacts see 5.168 `add_contact` / 5.169 `delete_contact`.

### 5.42 `list_forum_topic_icons`

List tdesktop's built-in forum topic icon colors and names. Parameters: none.

- Returns: `icons: [{color_id, color, name}]`, `count`.

### 5.43 `send_contact`

Send a contact card to a chat as the currently logged-in user (`MTP_inputMediaContact` + `MTPmessages_SendMedia`, real send).

- Parameters:

| Field | Type | Default | Description |
|---|---|---|---|
| `chat` | string | required | Target chat `chat_id` or `@username` |
| `user` | string | one of `user`/`phone` | Contact to share (`chat_id` or `@username`); the contact must have a phone number in your address book (backend uses `Data::Session::findContactPhone`) |
| `phone` | string | one of `user`/`phone` | Arbitrary phone number for the card |
| `first_name` | string | required with `phone` | Card first name |
| `last_name` | string | optional | Card last name |
| `reply_to_id` | integer | 0 | Optional, `message_id` to reply to |
| `silent` | boolean | none | Optional, send silently (same as `send_message`) |
| `schedule_date` | integer | 0 | Optional, Unix seconds scheduled send (same as `send_message`) |
| `account_index` | integer | active account | Account index |

- `user` and `phone` cannot both be provided.
- Implementation: after `Api::SendAction(history)`, sends `MTP_inputMediaContact` via `Api::PrepareSendMedia` + `Data::Histories::sendPreparedMessage<MTPmessages_SendMedia>`, waiting up to 12 seconds for the server response.
- Success response: `{ "chat_id": "123456789", "sent": true, "kind": "contact", "send_id": "2", "message_id"?: <id> }`; scheduled sends also return `scheduled: true, schedule_date`; not confirmed within 12 seconds returns `sent: false, queued: true, confirmed: false, kind: "contact", send_id`; rejected by Telegram returns `isError: true` with `Send failed: <error type>`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.44 `search_global_messages`

Global cross-chat message search (`messages.searchGlobal` + `Api::ParseGlobalMediaResult`).

- Parameters:
  - `query` (string; required non-empty when `filter` is `all` or omitted; may be empty with other filters)
  - `filter` (optional, default `all`, same values as `search_messages`)
  - `scope` (optional, default `all`): `all`, `channels` (broadcast channels only), `groups` (groups only), `users` (users only)
  - `min_date` / `max_date` (optional, Unix seconds, 0 = unlimited)
  - `limit` (1–50, default 20)
  - `offset_rate`, `offset_id`, `offset_peer` (optional pagination params from the previous `next_rate`, `next_offset_id`, `next_offset_peer`)
  - `account_index` (optional)
- Returns: `query`, `filter`, `scope`, `min_date`, `max_date`, `messages` (each message extends the `get_messages` structure with `chat_id`, `chat_title`, `chat_type`, `chat_username`), `count`, `total`, `next_rate`; when there is a next page also `next_offset_peer`, `next_offset_id`.
- Timeout of 10 seconds returns an error; unsupported `filter` / `scope` return an explicit error.

### 5.45 `get_chat_members`

List group members/admins (supergroups/channels use `channels.getParticipants` + `Api::ChatParticipants::Parse/ParseRecent`; basic groups use `messages.getFullChat`).

- Parameters:
  - `chat` (required)
  - `filter` (`recent` default / `admins` / `banned` / `kicked` / `bots` / `search`; basic groups only support `recent`, `admins`)
  - `query` (optional search text for `banned` / `kicked` / `search`; required when `filter=search`)
  - `limit` (1–200, default 50), `offset` (default 0), `account_index` (optional)
- Returns: `chat_id`, `filter`, `members: [{user_id, peer_id, type, name?, username?, rank?, since?, by_id?, subscription_until_date?, admin_rights?, restrictions?, until_date?}]`, `count`, `total`, `offset`, `limit`, `has_more`; basic groups also include `available` (whether the member list is visible).
- `type` values: `creator`, `admin`, `member`, `restricted`, `left`, `banned`.
- Observed (10-account test data): basic groups succeed for `recent`/`admins`, and `search`/`bots` return supergroup/channel-only errors; supergroups succeed for `recent`/`admins`/`search`/`bots`, and non-admin `banned` returns `CHAT_ADMIN_REQUIRED`; non-admin calls on broadcast channels (TeleHub) return `CHAT_ADMIN_REQUIRED` (Telegram only lets admins read channel members). `test_write.py` automatically discovers basic groups, supergroups and channels to cover these cases.

### 5.46 `get_invite_links`

List invite links exported by group/channel admins (`messages.getExportedChatInvites`).

- Parameters: `chat` (required), `admin` (optional, admin `user_id` or `@username`, defaults to the current account), `limit` (1–100, default 50), `revoked` (default false; true lists revoked links), `offset_date` / `offset_link` (optional pagination), `account_index` (optional)
- Returns: `chat_id`, `invites: [{link, admin_id, date, start_date?, expire_date?, usage_limit?, usage?, requested?, subscription_expired?, title?, request_needed, permanent, revoked}]`, `count`, `total`, `revoked`.

### 5.47 `get_common_chats`

List common groups/channels between the current account and a user (`messages.getCommonChats`).

- Parameters: `user` (required, user id or `@username`), `limit` (1–100, default 50), `max_id` (optional pagination cursor from the previous `next_max_id`), `account_index` (optional)
- Returns: `chats: [{chat_id, type, title, username, members_count?}]`, `count`, `next_max_id` (last chat id when the returned count reaches `limit`, otherwise 0).

### 5.48 `list_forum_topics`

List topics of a forum supergroup (`messages.getForumTopics`).

- Parameters: `chat` (required, must be a forum group), `query` (optional title search), `closed` (optional boolean filter), `limit` (1–100, default 20), `offset_date` / `offset_id` / `offset_topic` (optional pagination), `account_index` (optional)
- Returns: `chat_id`, `topics: [{topic_id, title, date, icon_color, icon_emoji_id?, top_message_id, read_inbox_max_id, read_outbox_max_id, unread_count, unread_mentions, unread_reactions, closed, pinned, hidden, my, creator_id}]`, `count`, `total`, `next_offsets: {offset_date, offset_id, offset_topic}` (present when there are results).

### 5.49 `get_topic_messages`

Read messages inside a forum topic (`messages.getReplies` + `Api::ParseSearchResult`), supporting locating a topic and context by `message_id`.

- Parameters: `chat` (required, forum supergroup), `topic_id` (optional, topic root message id; at least one of `topic_id`/`message_id` required), `message_id` (optional, a message id inside the topic; when `topic_id` is omitted the topic is resolved from the message, fetching it with `channels.getMessages` if uncached; by default returns one page of context up to that message, internally using `before_id = message_id + 1`, overridable with `before_id`), `limit` (1–100, default 20), `before_id` (optional, read older messages), `account_index` (optional)
- Returns: `chat_id`, `topic_id`, `message_id` (when passed), `messages` (same structure as `get_messages`), `count`, `total`.
- Errors: `Either topic_id or message_id is required.`, `Topic messages are only available for forum supergroups.`, `Message not found: <id>`, `Failed to resolve message topic: <ERROR_TYPE>`, `Failed to load topic messages: <ERROR_TYPE>`; timeout 12 seconds.

### 5.50 `pin_chat` / 5.51 `unpin_chat`

Pin/unpin a chat (`Data::Session::setChatPinned` + `messages.toggleDialogPin`).

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `chat_id`, `pinned` (true for `pin_chat`, false for `unpin_chat`); failure or 12-second timeout returns an error.

### 5.52 `get_draft`

Read the saved draft of a chat (`History::cloudDraft` first, then `History::localDraft`).

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `chat_id`, `title`, `has_draft`; when a draft exists includes `draft: {chat_id, source: "cloud"|"local", text, entities, entity_count, date, reply_to_id?}`.

### 5.53 `set_draft`

Save a chat draft to Telegram cloud (`ApiWrap::saveDraftToCloud` / `messages.saveDraft`) and also write it to the local draft on success.

- Parameters: `chat` (required), `text` (required, non-empty, max 4096 characters), `parse_mode` / `entities` (optional, same as `send_message`), `reply_to_id` (optional, message id the draft replies to), `account_index` (optional)
- Returns: `chat_id`, `saved: true`, `text`, `reply_to_id?`; failure or 12-second timeout returns an error.

### 5.54 `clear_draft`

Clear the chat draft (clears local/cloud draft and sends an empty draft via `messages.saveDraft`).

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `chat_id`, `cleared: true`; failure or 12-second timeout returns an error.

### 5.55 `get_message_reads`

Query message read receipts: private chats call `messages.getOutboxReadDate` for the read time; groups/channels call `messages.getMessageReadParticipants` for the reader list.

- Parameters: `chat` (required), `message_id` (required), `account_index` (optional)
- Private chat returns: `chat_id`, `message_id`, `kind: "private"`, `available`, `read`, `read_date?`, `error?`, `reason?` (`user_hidden` / `self_hidden` / `too_old`).
- Group returns: `chat_id`, `message_id`, `kind: "group"`, `available`, `readers: [{user_id, date, name?, username?}]`, `count`, `error?`.

### 5.56 `get_call_history`

List call history (`messages.search` + `inputMessagesFilterPhoneCalls`).

- Parameters: `limit` (1–100, default 50), `before_id` (optional pagination), `missed_only` (default false, missed calls only), `account_index` (optional)
- Returns: `calls: [{message_id, chat_id, chat_title, date, out, from_id, from_name, duration, video, state, conference_id?, participants?}]`, `count`, `total`, `missed_only`, `next_before_id?`.
- `state` values: `missed`, `busy`, `disconnected`, `hangup`, `migrate_conference_call`, `invitation`, `active`.

### 5.57 `get_channel_stats`

Get channel/supergroup statistics (`stats.getBroadcastStats` / `stats.getMegagroupStats`).

- Parameters: `chat` (required, channel or supergroup), `account_index` (optional)
- Channel returns: `chat_id`, `kind: "broadcast"`, `period: {min_date, max_date}`, `followers`, `views_per_post`, `shares_per_post`, `reactions_per_post`, `views_per_story`, `shares_per_story`, `reactions_per_story` (each `{current, previous}`), `enabled_notifications: {part, total, percent}`.
- Supergroup returns: `chat_id`, `kind: "megagroup"`, `period`, `members`, `messages`, `viewers`, `posters` (each `{current, previous}`), `top_posters: [{user_id, name?, username?, messages, avg_chars}]`, `top_admins: [{user_id, name?, username?, deleted, kicked, banned}]`, `top_inviters: [{user_id, name?, username?, invitations}]`.

### 5.58 `send_location`

Send a location message (`MTP_inputMediaGeoPoint`) or venue message (`MTP_inputMediaVenue`) as the currently logged-in user (real send).

- Parameters:
  - `chat` (required)
  - `latitude` (required, number, -90..90)
  - `longitude` (required, number, -180..180)
  - `title` / `address` (optional; providing venue name and address switches to `MTP_inputMediaVenue`, both must be non-empty together)
  - `provider` (optional, venue data provider, default `telegram`), `venue_id` (optional, default empty), `venue_type` (optional, default `other`)
  - `reply_to_id` (optional, integer, 0..0x7FFFFFFF)
  - `silent` (optional, boolean, send silently)
  - `schedule_date` (optional, integer, Unix seconds timestamp, must be in the future)
  - `account_index` (optional)
- Implementation: after `Api::SendAction(history)` sets `replyTo`, `options.silent`, `options.scheduled`, sends `MTP_inputMediaGeoPoint(...)` or `MTP_inputMediaVenue(...)` via `Api::PrepareSendMedia` + `Data::Histories::sendPreparedMessage<MTPmessages_SendMedia>`, up to 12 seconds. Providing any of `title`/`address`/`provider`/`venue_id`/`venue_type` enters venue mode; missing `title` or `address` returns `title and address are required for a venue.`.
- Success response: `{ "chat_id": "...", "sent": true, "kind": "location", "send_id": "3", "message_id"?: <id> }`; venue messages add `venue: true`; scheduled sends add `scheduled: true, schedule_date`; not confirmed within 12 seconds returns queued + `send_id`; failure returns `Send failed: <error type>`.
- Failure returns `isError: true` with the server error type in the message (e.g. `CHAT_WRITE_FORBIDDEN`); not confirmed within 12 seconds returns `{sent: false, queued: true, confirmed: false, kind: "location"}`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.59 `send_dice`

Send a dice/random animation emoji message (`Api::SendDice` + `MTP_inputMediaDice`, real send).

- Parameters:
  - `chat` (required)
  - `emoji` (optional, string, default `🎲`; supports `🎲` dice, `🎯` dart, `🎰` slot machine, `⚽` football, `🏀` basketball)
  - `reply_to_id` (optional, integer)
  - `silent` (optional, boolean)
  - `schedule_date` (optional, integer)
  - `account_index` (optional)
- Implementation: builds `Api::MessageToSend` and calls `Api::SendDice(message)`; that function creates a local echo message and sends `inputMediaDice`. The backend then checks the local message state (`isSending()` / `hasFailed()`) every 150 ms until confirmed, failed, or a 12-second timeout.
- Success returns: `{ "chat_id": "...", "sent": true, "kind": "dice", "emoji": "🎲", "send_id": "4", "message_id"?: <id> }` (scheduled sends include `scheduled: true, schedule_date`); local send failure returns `isError: true` and `Send failed: ...`; not confirmed within 12 seconds returns `{sent: false, queued: true, confirmed: false, kind: "dice", emoji, send_id}`.
- Unsupported emoji returns `Unsupported dice emoji: ...`. Note: passing a single dice emoji to `send_message` also goes through `Api::SendDice`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.60 `send_poll`

Send a native poll or quiz (`Api::Polls::create` + `PollDataToInputMedia`, real send).

- Parameters:

| Field | Type | Default | Description |
|---|---|---|---|
| `chat` | string | required | Target chat |
| `question` | string | required | Poll question (non-empty, plain text) |
| `options` | array | required | 2–32 non-empty option strings (max 100 characters each, plain text) |
| `quiz` | boolean | false | Send as a quiz (one correct answer) |
| `correct_option` | integer | none | Required for quizzes, 0-based index of the correct answer |
| `multiple_choice` | boolean | false | Allow multiple answers; cannot be true together with `quiz` |
| `public_votes` | boolean | false | Show who voted for which option; false means anonymous poll |
| `shuffle_answers` | boolean | false | Shuffle the order of options |
| `revoting_disabled` | boolean | false | Disallow changing the vote |
| `open_answers` | boolean | false | Allow others to add options |
| `hide_results_until_close` | boolean | false | Hide results until closed; requires `close_period > 0` |
| `close_period` | integer | 0 | Auto-close period in seconds; 0 means no auto-close |
| `description` | string | empty | Optional poll description/explanation text |
| `solution` | string | empty | Quiz answer explanation; only allowed when `quiz=true` |
| `photo` | string | none | Optional, local image path; forces photo upload and attaches it to the poll (mutually exclusive with `media`) |
| `media` | string | none | Optional, local media path; auto-selects photo/video/document upload by real MIME type and attaches it to the poll (mutually exclusive with `photo`) |
| `solution_media` | string | none | Optional, local media path (image/video/document auto-detected); attached to the quiz answer explanation (stored in `PollData.solutionMedia`), only allowed when `quiz=true`, can be used together with `photo`/`media` |
| `reply_to_id` | integer | 0 | `message_id` of the message to reply to |
| `silent` | boolean | none | Send silently |
| `schedule_date` | integer | 0 | Scheduled send as Unix timestamp in seconds |
| `account_index` | integer | active account | Account index |

- Implementation: the backend builds `PollData` (random `PollId`, option `option` bytes `'0'..'?'`, sets `Quiz`/`MultiChoice`/`PublicVotes`/`ShuffleAnswers`/`RevotingDisabled`/`OpenAnswers`/`HideResultsUntilClose` flags, `closePeriod`, `solution`), calls `session->api().polls().create(poll, description, action, done, fail)`, and waits for server confirmation for up to 12 seconds. Both `photo`/`media` and `solution_media` are uploaded via `PollMediaUploader` (`startPhotoUpload`/`startVideoUpload`/`startDocumentUpload`): attached media first, then solution media (up to 30 seconds each); on completion they are stored in `PollData.attachedMedia` / `PollData.solutionMedia`; `PollDataToInputMedia` automatically includes the `attached_media` / `solution_media` flags.
- Success returns: `{ "chat_id": "...", "sent": true, "kind": "poll", "quiz": false, "send_id": "5", "message_id"?: <id>, "attached_media"?: true, "solution_media"?: true }`; scheduled sends additionally include `scheduled: true, schedule_date`; failure returns `Send failed: <error type>`. The `poll` returned by `get_poll_results` now also includes the `solution` text and `attached_media`/`solution_media` (`{type: "photo", photo_id}` or `{type: "document", document_id}`).
- Failure returns `isError: true` containing the server error type (such as `PREMIUM_ACCOUNT_REQUIRED`, `POLL_OPTIONS_TOO_MANY`, etc.); not confirmed within 12 seconds returns `{sent: false, queued: true, confirmed: false, kind: "poll", quiz}`.
- Errors: `solution_media must be a non-empty string.`, `File not found: ...`, `solution_media is a directory, not a file: ...`, `File is empty: ...`, `solution_media is only valid when quiz is true.`, `Poll media upload failed...`, `Poll media upload timed out.`, `Photo file must be an image.`
- Limitations: supports `photo`/`media` attached media and `solution_media` explanation media; does not support rich text in polls/todos; question length and option count limits are finally validated by the Telegram server.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.61 `send_todo_list`

Send a native todo list message (`Api::TodoLists::create` + `TodoListDataToInputMedia`, real send).

- Parameters:
  - `chat` (required)
  - `title` (required, non-empty string)
  - `items` (required, 1–32 non-empty strings; task ids are 1..N in order)
  - `others_can_append` (optional, boolean, default false: allow other members to add tasks)
  - `others_can_complete` (optional, boolean, default false: allow other members to check off tasks)
  - `reply_to_id` (optional, integer)
  - `silent` (optional, boolean)
  - `schedule_date` (optional, integer)
  - `account_index` (optional)
- Implementation: the backend builds `TodoListData` (title, list of `TodoListItem`, `OthersCanAppend`/`OthersCanComplete` flags), calls `session->api().todoLists().create(todo, action, done, fail)`, and waits for server confirmation for up to 12 seconds.
- Success returns: `{ "chat_id": "...", "sent": true, "kind": "todo", "item_count": 2, "send_id": "6", "message_id"?: <id> }`; scheduled sends additionally include `scheduled: true, schedule_date`; failure returns `Send failed: <error type>`.
- Failure returns `isError: true` containing the server error (such as `PREMIUM_ACCOUNT_REQUIRED`, etc.); not confirmed within 12 seconds returns `{sent: false, queued: true, confirmed: false, kind: "todo", item_count}`.
- Note: todo lists may require Telegram Premium, validated by the server; title/item length limits are validated by the server; rich text is not supported.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.62 `get_scheduled_messages`

List scheduled messages of a chat (requests `messages.getScheduledHistory` directly).

- Parameters: `chat` (required), `limit` (1–100, default 20), `account_index` (optional)
- Implementation: sends `MTPmessages_GetScheduledHistory(peer->input(), 0)` directly to Telegram and parses `message_id` (server-side scheduled message id), `date` (scheduled send time), `out`, `from_id`/`from_name`/`from_username`, `is_service`, `has_media`, `text` from the response `MTPMessage`; empty lists return immediately instead of always waiting 1.5 seconds. Also triggers `scheduledMessages().updates(history)` once to warm up the component for later editing/deleting/sending now. Timeout up to 12 seconds.
- Returns: `{chat_id, title, messages: [...], count, total}`; message fields are the same as `get_messages` (`message_id` is the scheduled message id, usable with `edit_scheduled_message` / `send_scheduled_now` / `delete_scheduled_message`).
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.63 `delete_scheduled_message`

Delete a scheduled message that has not been sent yet (`messages.deleteScheduledMessages`).

- Parameters: `chat` (required), `message_id` (required, the `message_id` from `get_scheduled_messages`), `account_index` (optional)
- Implementation: locates the scheduled message via `WithScheduledItem` (if the component is not loaded it triggers `updates(history)` and waits up to 1.5 seconds), then sends `MTPmessages_DeleteScheduledMessages(peer->input(), [message_id])` directly, applies updates on success and returns, up to 12 seconds.
- Success returns: `{chat_id, message_id, deleted: true}`; not found returns `Scheduled message not found: <id>`; server failure returns `Delete failed: <error type>`; timeout returns an error.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.64 `get_event_cursor`

Get the current cursor of real-time message events (no account parameter needed).

- Parameters: none
- Returns: `head_event_id` (current latest event id, 0 when no events yet), `oldest_event_id` (oldest event id in the buffer, 0 when empty), `buffered_count` (number of buffered events), `dropped_count` (cumulative number of old events dropped because of the 2000-entry limit), `epoch` (random hex string generated at process start, used to detect a Telegram Desktop restart).
- Implementation: the first time `Control::EventHub` is accessed it iterates `Core::App().domain().accounts()` and subscribes each logged-in session to `newItemAdded`, `messageUpdates(Edited)`, `itemRemoved`, `itemDataChanges` (reactions/pins), `historyUpdates(OutboxRead)`, `pollUpdates`, `peerUpdates(Name, Members)`, `chatAdminChanges`, `chatMemberRankChanges`; each event carries a monotonically increasing `event_id`, is kept in an in-memory ring buffer (up to 2000 events), and is appended to `control_events.jsonl` in the working directory (compacted to the latest 2000 lines when exceeding 4000 lines). On startup the buffer is restored from that file and `event_id` continues from the previous maximum.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.65 `get_events`

Read/long-poll events (`Control::EventHub`).

- Parameters:

| Field | Type | Default | Description |
|---|---|---|---|
| `since_id` | integer | none | Return events with `event_id > since_id`; when omitted uses the current `head_event_id` (only waits for new events after it); pass `0` to read all buffered events |
| `timeout_ms` | integer | 0 | Long-poll timeout (0–10000 ms); 0 returns immediately, >0 blocks until a matching event arrives or timeout |
| `limit` | integer | 20 | Maximum number of events to return (1–100) |
| `account_index` | integer | none | Return only events of the specified account |
| `chat` | string | none | Return only events of the specified chat (`chat_id`, `@username` or alias) |
| `incoming_only` | boolean | true | When true, skips events sent by your own account (`out: true`) |
| `types` | array/string | none | Optional event type filter: string array (e.g. `["new_message","reaction"]`) or comma-separated string (e.g. `"new_message,reaction"`); omitted/empty means all types; array max 32 items |
| `epoch` | string | none | Optional; if it differs from the current epoch, returns immediately with `epoch_changed: true`, `events: []`, and `next_event_id` set to the new `head_event_id` |

- Common event fields: `{event_id, type, epoch, account_index, chat_id, chat_type, chat_title, chat_username, out}`; type-specific fields:
  - `new_message`: `message` (same message structure as `get_messages`)
  - `offline_message`: `message`, `offline: true` (generated by `sync_offline_events`)
  - `message_edited`: `message` (the edited message)
  - `message_deleted`: `message` (snapshot before deletion)
  - `reaction`: `message_id`, `reactions: [{emoji? | custom_emoji_id?, count, my}]`, `message`
  - `read_outbox`: `read_till` (message id the other party has read up to; `out` is always false and is not filtered by `incoming_only`)
  - `poll_updated`: `message_id`, `poll: {question, quiz, closed, public_votes, multiple_choice, total_voters, options: [{text, votes, chosen, correct}]}`, `message` (only records a baseline the first time a poll is seen; events are produced only when results change afterwards)
  - `pinned_changed`: `message_id`, `has_pinned`, `message` (produced when a single message is pinned/unpinned)
  - `member_changed`: `kind: "members"`, `members_count_known`, `members_count?`, `admins_count?` (only records a baseline on first load; events are produced when counts change; control-channel `add_chat_members`/`remove_chat_member`/`approve_join_request` also push it explicitly after success according to the member delta)
  - `chat_title_changed`: `title`, `username`
  - `admin_changed`: `user_id`, `user_name`, `rank`, `kind: "rights" | "rank"` (pushed explicitly by control-channel `promote_chat_member`/`demote_chat_member`/`set_chat_member_rank` after success)
- Returns: `{events: [...], count, next_event_id, head_event_id, oldest_event_id, epoch, dropped_count, has_more, timed_out}`; `timed_out: false` when there are events, `timed_out: true` when there are none (including non-blocking calls); `next_event_id` is the id of the last returned event (`since_id` when none), pass it as `since_id` on the next call to keep consuming. Each call returns at most `limit` events (max 100); `has_more: true` means more matching events exist, continue paging with `next_event_id`. When events exceed 2000 the oldest are dropped and `dropped_count` is incremented; use `oldest_event_id` / `dropped_count` to detect loss.
- Coverage: `new_message` only includes messages received in real time after subscribing (`newItemAdded` only fires when a message is added to history with `unread=true`), loading history produces no events; edits, deletions, reactions, read receipts, polls, pins, and member/title/admin changes are produced by the corresponding `Data::Session`/`Data::Changes` signals. Events are persisted in `control_events.jsonl`; after a restart `epoch` changes but `event_id` keeps increasing; a consumer calling with an old `epoch` first receives `epoch_changed: true`, then may call without `epoch` (or with the new `epoch`) and use the old `since_id` to catch up on persisted events; messages received while offline do not produce events automatically — use `sync_offline_events` (5.77) to scan unread chats and fill the gap.
- Live test (2026-12-22, account 10 supergroup): `add_chat_members` → `member_changed` (`members_count: 2`), `remove_chat_member` → `member_changed` (`members_count: 1`), `promote_chat_member` → `admin_changed` (`kind: "rights"`), `set_chat_member_rank` → `admin_changed` (`kind: "rank"`, `rank: "MCP Rank"`), `demote_chat_member` → `admin_changed` (`kind: "rights"`), `edit_chat_info` rename → `chat_title_changed` (event 54 in the first run); `admin_changed` previously never fired after control-channel admin operations (tdesktop only triggers `chatAdminChanges` from UI code), now `EventHub::notifyAdminChanged` pushes it in the success callbacks of `promote_chat_member`/`demote_chat_member`/`set_chat_member_rank`; `EventHub::notifyMemberChanged` updates the local count and pushes `member_changed` for control-channel member add/remove/approve when the count is known and was not already changed by server updates; when account 0 joins a new group via invite link the first observation only records a baseline and produces no `member_changed` (later count changes do).
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.66 `wait_for_events`

Wait for new events across chats and accounts (sidecar composite tool; loops the backend `get_events` long-poll, up to 10 seconds per call, total timeout 1–120 seconds).

- Parameters: `timeout_seconds` (1–120, default 30), `since_id` (optional, same as `get_events`), `limit` (1–100, default 20), `types` (optional, same as `get_events`), `account_index` (optional), `chat` (optional), `incoming_only` (default true), `epoch` (optional)
- Behavior: returns immediately once a matching event arrives; on timeout returns `events: []`, `count: 0`, `timed_out: true`, with `next_event_id` unchanged; when `epoch` mismatches it returns immediately with `epoch_changed: true`, the new `epoch` and `next_event_id`.
- Returns: `{events, count, next_event_id, epoch, dropped_count, has_more, timed_out}` (includes `epoch_changed: true` when applicable).
- Concurrency: the sidecar handles requests concurrently with a thread pool, so other tools (such as `get_status`, `send_message`) can be called and return normally while `wait_for_events` is waiting.
- Progress: when `tools/call` carries `_meta.progressToken`, `notifications/progress` is sent during the wait based on elapsed seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.67 `get_message_stats`

Get statistics for a single message in a channel/supergroup (`stats.getMessageStats` + `channels.getMessages` + `stats.getMessagePublicForwards`).

- Parameters: `chat` (required, channel or supergroup), `message_id` (required), `limit` (1–100, default 20, number of public forwards to list), `offset` (optional, public forwards pagination token, use the previous `next_offset`), `account_index` (optional)
- Returns: `chat_id`, `message_id`, `views_graph`, `reactions_graph` (`{json?, zoom_token?}` or `{pending: true, token}` or `{error}`, where `json` is the stats graph JSON object returned by Telegram), `views`, `forwards`, `reactions` (from `channels.getMessages`; on failure returns `counts_error` and omits these three fields), `public_forwards_count`, `public_forwards: [{type: "message", chat_id, chat_title?, chat_username?, message} | {type: "story"}]`, `next_offset` (on failure returns `public_forwards_error`).
- Errors: when `stats.getMessageStats` fails (e.g. non-admin `CHAT_ADMIN_REQUIRED`, unsupported chat type), the whole call returns `isError: true` with `Failed to load message statistics: <error type>`; timeout 12 seconds.
- Limitations: message statistics mainly apply to broadcast channel posts; supergroup messages may be rejected by the server; channel admin rights are required.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.68 `get_user_photos`

List a user's avatar/album photos (`photos.getUserPhotos`).

- Parameters: `user` (required, user id or `@username`), `limit` (1–100, default 20), `after_id` (optional, photo id as string or integer, use the previous `next_after_id` to page), `account_index` (optional)
- Returns: `user_id`, `name`, `photos: [{photo_id, date, dc_id, sizes: [{type, width?, height?, size?}]}]`, `count`, `total`, `next_after_id?` (returned when more photos exist, to use as the next `after_id`).
- Notes: `photo_id` and `next_after_id` are returned as strings to avoid JavaScript precision loss; timeout 12 seconds; failure returns `Failed to load user photos: <error type>`. Each returned photo is also written into the local `PhotoData` cache via `Session::processPhoto` so `download_user_photo` can download it directly when `user` is omitted.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.69 `send_scheduled_now`

Send a scheduled message that has not been sent yet immediately (`messages.sendScheduledMessages`, real send).

- Parameters: `chat` (required), `message_id` (required, the `message_id` from `get_scheduled_messages`), `account_index` (optional)
- Implementation: locates the scheduled message via `WithScheduledItem` (if the component is not loaded it triggers `updates(history)` and waits up to 1.5 seconds), checks `allowsSendNow()`, sends `MTPmessages_SendScheduledMessages(peer->input(), [message_id])`, applies updates on success and returns, up to 12 seconds.
- Success returns: `{chat_id, message_id, sent: true}`; not found returns `Scheduled message not found: <id>`; server failure returns `Send failed: <error type>`; timeout returns an error.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.70 `edit_scheduled_message`

Edit a scheduled text message that has not been sent yet (`Api::EditTextMessage`, supports rich text).

- Parameters: `chat` (required), `message_id` (required, from `get_scheduled_messages`), `text` (required, non-empty, max 4096 characters), `parse_mode` / `entities` (optional, same as `edit_message`), `account_index` (optional)
- Implementation: after locating the scheduled message by server-side scheduled message id via `WithScheduledItem`, calls `Api::EditTextMessage` (`SendOptions.scheduled` is set to the message's scheduled send time `item->date()`, with `scheduleRepeatPeriod`/`shortcutId`, matching the desktop client's behavior when editing scheduled messages; internally `EditMessageRequestId` uses `scheduledMessages().lookupId(item)` as the id for `messages.editMessage` on scheduled messages), waits for confirmation, up to 12 seconds.
- Success returns: `{chat_id, message_id, edited: true}`; not found returns `Scheduled message not found: <id>`; failure returns `Edit failed: <error type>`; timeout returns `Edit request timed out.`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.71 `get_media_info`

Read media metadata of a locally cached message (without downloading media files).

- Parameters: `chat` (required), `message_id` (required, must be in the local cache), `account_index` (optional)
- Returns: `{chat_id, message_id, has_media, media?}`; `has_media: false` when there is no media. `media` fields:
  - Document types (`document`/`sticker`/`voice`/`video_note`/`animation`/`video`/`audio`): `type`, `document_id` (string), `file_name`, `size`, `mime`, `width?`, `height?`, `duration_ms?`
  - Photo: `type: "photo"`, `photo_id` (string), `width?`, `height?`
  - Poll: `type: "poll"`, `question`, `quiz`, `options_count`, `closed`, `total_voters`
  - Webpage: `type: "webpage"`, `url`, `title`, `site_name`
  - Contact: `type: "contact"`, `first_name`, `last_name`, `phone`, `user_id?`
  - Call: `type: "call"`, `duration`, `video`, `state`
  - Checklist: `type: "todo"`, `title`, `items_count`
  - Other: `type: "location"` / `"story"` / `"other"`; includes `ttl_seconds` when there is a TTL
- Notes: if the message is not in the local cache returns `Message not found in local cache: <id>`.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.72 `send_existing_media`

Resend existing photos/documents already on Telegram (files, videos, stickers, GIFs, voice, audio) without uploading (`Api::SendExistingDocument` / `Api::SendExistingPhoto`, real send).

- Parameters:

| Field | Type | Default | Description |
|---|---|---|---|
| `chat` | string | required | Target chat |
| `message_id` | integer | one of three | Source message id (must be in the local cache and contain document or photo media) |
| `from_chat` | string | `chat` | Source chat where `message_id` lives |
| `document_id` | string / integer | one of three | Telegram document id already cached by the client |
| `photo_id` | string / integer | one of three | Telegram photo id already cached by the client |
| `caption` | string | empty | Optional caption; can be combined with `parse_mode` / `entities` |
| `parse_mode` / `entities` | - | none | Same as `send_message` (applies to `caption`) |
| `reply_to_id` | integer | 0 | Optional, `message_id` of the message to reply to |
| `silent` / `schedule_date` | - | - | Same as `send_message` |
| `account_index` | integer | active account | Account index |

- Implementation: obtains the media through the source message's `media->document()` / `media->photo()`, `Data::Session::document(DocumentId)` or `Data::Session::photo(PhotoId)` (if missing from cache returns `Document not found in local cache: <id>` / `Photo not found in local cache: <id>`); only one of `document_id`/`photo_id`/`message_id` may be given; calls `Api::SendExistingDocument` / `Api::SendExistingPhoto`; the local echo is captured via `newItemAdded` and tracked through `itemIdChanged`, checking `isSending()`/`hasFailed()` every 150 ms until confirmed, failed, or a 12-second timeout.
- Returns: success `{chat_id, sent: true, kind: "document" | "photo", send_id, message_id?}` (scheduled sends include `scheduled`/`schedule_date`); not confirmed within 12 seconds `{sent: false, queued: true, confirmed: false, kind, send_id, message_id?}` (use `get_send_status` to query later status); local failure returns `isError: true` (`Send failed: ...`).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.73 `send_photo`

Upload a local image file and send it as a photo (if it cannot be sent as a photo, tdesktop falls back to a document).

- Parameters: `chat` (required), `file_path` (required, local file path; missing file/directory/empty file fails immediately), `caption` (optional, can use `parse_mode`/`entities`), `spoiler` (optional, boolean, media spoiler), `reply_to_id`, `silent`, `schedule_date`, `account_index`
- Implementation: after validating the path the backend builds `Ui::PreparedFile` (`type=Photo`, `sendLargePhotos=true`, `spoiler`) and calls `ApiWrap::sendFiles(..., SendMediaType::Photo, nullptr, action)` (the `FileLoadTask` upload pipeline); the local echo is captured via `newItemAdded` and its status polled, up to 12 seconds.
- Returns: success `{chat_id, sent: true, kind: "photo", send_id, message_id?}` (scheduled includes `scheduled`/`schedule_date`); timeout `{sent: false, queued: true, confirmed: false, kind: "photo", send_id, message_id?}` (refresh with `get_send_status`); failure `isError: true` (e.g. `Send failed: File not found`, `File is empty`, `Telegram Desktop did not start sending the message.`).
- Note: the backend waits up to 12 seconds for local echo confirmation; uploading large files may return queued or hit the control channel timeout (control channel command timeout is 60 seconds); small files usually finish quickly.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.74 `send_document`

Upload a local file and send it as a document (`FileLoadTask` + `ApiWrap::sendFiles(..., SendMediaType::File, ...)`).

- Parameters: `chat` (required), `file_path` (required), `caption` (optional, can use `parse_mode`/`entities`), `spoiler` (optional, boolean, media spoiler), `reply_to_id`, `silent`, `schedule_date`, `account_index`
- Returns: success `{chat_id, sent: true, kind: "document", send_id, message_id?}` (scheduled includes `scheduled`/`schedule_date`); timeout returns queued (with `send_id`); failure returns `isError: true`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.75 `send_voice`

Upload a local OGG/OPUS audio file and send it as a voice message.

- Parameters: `chat` (required), `file_path` (required, must be OGG/OPUS audio, e.g. `.ogg`/`.opus`/`.oga`), `caption` (optional, can use `parse_mode`/`entities`), `reply_to_id`, `silent`, `schedule_date`, `account_index`
- Implementation: the backend uses `FileLoadTask::ReadMediaInformation` to check `Song::isOggOpus` (otherwise reports `Voice file must be an OGG/OPUS audio file.`), builds `Ui::PreparedFile` (`type=Music`, `sendAsVoice=true`, `caption`) and calls `ApiWrap::sendFiles(..., SendMediaType::Audio, ...)`; duration and waveform are computed by `FileLoadTask`.
- Returns: success `{chat_id, sent: true, kind: "voice", send_id, message_id?}` (scheduled includes `scheduled`/`schedule_date`); timeout returns queued (with `send_id`); failure returns `isError: true`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.76 `get_send_status`

Query send task status (`SendTracker`), used to refresh `queued`/`pending` send results.

- Parameters: `send_id` (optional, string or integer; when omitted lists the most recent 50 send records)
- Returns (with `send_id`): `{send_id, chat_id, kind, status: "pending" | "confirmed" | "failed", pending, confirmed, failed, queued?, error?, message_id?, scheduled?, schedule_date?, created_at, updated_at}`; without `send_id` returns `{sends: [...], count}`.
- Notes: `send_message`, `send_contact`, `send_location`, `send_dice`, `send_poll`, `send_todo_list`, `send_existing_media`, `send_photo`, `send_document`, `send_voice` create records and return `send_id`; the most recent 500 records are kept (in memory, cleared on restart). If a local message id was captured, querying checks the message state (`isSending()` / `hasFailed()`), and `message_id` is updated automatically when the server id changes; records without a captured message id rely only on send callbacks (stay `pending` when `queued`). Unknown id returns `Send not found: <id>`.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.77 `sync_offline_events`

Scan unread chats and generate `offline_message` events, to fill in messages received while offline or before the event buffer was established.

- Parameters: `account_index` (optional), `chat` (optional, `chat_id` / `@username` / alias; scan only that chat), `limit_per_chat` (1–100, default 20), `max_chats` (1–100, default 50, maximum unread chats to scan), `incoming_only` (default true, skip messages sent by yourself)
- Behavior: iterates the main chat list, only processing chats with `unread > 0`; scans up to 1000 id positions backwards from the last message, taking the most recent `limit_per_chat` messages matching the filter; for each message checks whether a `new_message`/`offline_message` event with the same `(account_index, chat_id, message_id)` already exists (scans the most recent 2000 buffered events) and skips it if so; otherwise generates an `offline_message` event (writes to buffer, persists, notifies waiters/webhooks) and returns them in chronological order. Repeated calls in the same process skip already synced messages (records the maximum synced message id per chat).
- Returns: `{events: [...], count, scanned_chats, unread_chats_scanned, matched_chats, head_event_id, epoch}`; at most 500 events per call.
- Note: only processes unread chats currently loaded in the main chat list; the event buffer limit is still 2000, and older events are dropped with `dropped_count` incremented when exceeded.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: true }`.

### 5.78 `get_reaction_users`

List users who reacted to a message (`messages.getMessageReactionsList`), optionally filtered by emoji or custom emoji.

- Parameters: `chat` (required), `message_id` (required), `emoji` (optional, e.g. `👍`; when omitted returns users of all reactions), `custom_emoji_id` (optional, string or integer, mutually exclusive with `emoji`), `limit` (1–100, default 50), `offset` (optional, pagination token, use the previous `next_offset`), `account_index` (optional)
- Returns: `chat_id`, `message_id`, `emoji?` / `custom_emoji_id?` (filter), `users: [{peer_id, type, name, username, date, my, emoji? | custom_emoji_id?}]`, `count`, `total` (total for this message/this reaction), `next_offset?` (when there is another page).
- Errors: when rejected by the server returns `Failed to load reaction users: <ERROR_TYPE>` (e.g. unknown message `MSG_ID_INVALID`, no permission); timeout 12 seconds.
- Limitations: calling in Saved Messages may return `MSG_ID_INVALID` from the server; works normally in regular private chats, groups and channels; `emoji` and `custom_emoji_id` cannot be provided together; paid reactions are not supported.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.79 `vote_poll`

Vote in a poll/quiz (`messages.sendVote`).

- Parameters: `chat` (required), `message_id` (required), `options` (required, non-empty array; elements are 0-based option index integers, or exact option text/option byte strings; duplicates are removed automatically), `account_index` (optional)
- Returns: `{chat_id, message_id, voted: true, poll: {question, quiz, closed, public_votes, multiple_choice, voted, shuffle_answers, revoting_disabled, open_answers, hide_results_until_close, close_period?, close_date?, total_voters, options: [{text, option, votes, chosen, correct}]}}` (returns the updated poll state immediately after voting)
- Errors: `Message has no poll.`, `Poll is already closed.`, `This poll allows only one answer.` (submitting multiple options to a single-choice poll), `options[i] index is out of range (0..N)`, `options[i] does not match any poll option: ...`, `Vote failed: <ERROR_TYPE>` (e.g. `REVOTE_NOT_ALLOWED`, `POLL_VOTE_REQUIRED`, etc. returned by the server); timeout 12 seconds.
- Notes: voting is a real account action; your own vote triggers a `poll_updated` event (`get_events` defaults to `incoming_only=true`, which filters out events of your own messages; pass `incoming_only=false` when verifying).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.80 `get_poll_results`

Read the current results of a poll/quiz (`messages.getPollResults`).

- Parameters: `chat` (required), `message_id` (required), `refresh` (boolean, default `true`; `false` returns the local cached state directly), `account_index` (optional)
- Returns: `{chat_id, message_id, poll: {...}}`, with `poll` fields the same as `vote_poll` (including per-option `votes`/`chosen`/`correct`, `total_voters`, `closed`, etc.).
- Errors: `Message has no poll.`, `Failed to get poll results: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.81 `close_poll`

Close a poll/quiz (`messages.editMessage` with poll media `close=true`); no more votes are accepted after closing.

- Parameters: `chat` (required), `message_id` (required), `account_index` (optional)
- Returns: `{chat_id, message_id, closed: true, poll: {...}}`; an already closed poll returns `{closed: true, already_closed: true, poll: {...}}` directly (idempotent).
- Errors: `Message has no poll.`, `Close poll failed: <ERROR_TYPE>`; timeout 12 seconds. A successful close triggers a `poll_updated` event.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true }`.

### 5.82 `download_media`

Download the photo or document attached to a message to a local file (limit 50 MB).

- Parameters: `chat` (required), `message_id` (required), `output_path` (required, destination file path; relative paths are resolved to absolute by the sidecar and parent directories are created automatically), `overwrite` (boolean, default `false`; errors if the destination exists, when `true` deletes the old file before downloading), `account_index` (optional)
- Returns: `{chat_id, message_id, path, size, media_type: "photo" | "document", file_name, document_id? | photo_id?, mime?, width?, height?}`
- Implementation: documents are downloaded via `DocumentData::save(origin, path, LoadFromCloudOrLocal, true)` while listening to `documentLoadProgress`; photos are downloaded via `PhotoData::createMediaView()` + `view->wanted(Large, origin)` while listening to `photoLoadProgress`, then written as JPEG with `PhotoMedia::saveToFile`; backend timeout 45 seconds, sidecar uses a 55-second HTTP timeout for `download_media` (overall control channel timeout 60 seconds).
- Errors: `Message has no downloadable document or photo.`, `File already exists: <path>`, `Output directory does not exist: <dir>`, `Media is too large to download (...)`, `Failed to download photo.`, `Media download timed out.`; on failure the incomplete output file is deleted.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.83 `forward_messages_bulk`

Bulk forward 1–100 messages from a source chat to a target chat (`ApiWrap::forwardMessages`, preserving original sender info).

- Parameters: `from_chat` (required), `to_chat` (required), `message_ids` (required, 1–100 integers, source messages must be in the local cache), `silent` (optional, forward silently), `schedule_date` (optional, Unix timestamp in seconds, must be later than now), `account_index` (optional)
- Returns: success `{from_chat_id, to_chat_id, source_message_ids, message_ids, count, forwarded: true}` (scheduled forwards include `scheduled: true`, `schedule_date`); not confirmed within 12 seconds `{from_chat_id, to_chat_id, source_message_ids, forwarded: false, queued: true, confirmed: false, local_message_id?, scheduled?, schedule_date?}`.
- Notes: all source messages are sent in the same `messages.forwardMessages` request; if all messages of an album are included, Telegram preserves the album grouping.
- Errors: `message_ids must contain between 1 and 100 message ids.`, `Message not found in local cache: <id>`, `Source chat not found...` / `Target chat not found...`, `Forward was not confirmed by Telegram Desktop.`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.84 `send_album`

Upload 2–10 local files and send them as one album (grouped media) (`ApiWrap::sendFiles` + `SendingAlbum`).

- Parameters: `chat` (required), `file_paths` (required, 2–10 local file paths; must be all photos/videos or all documents/audio), `caption` (optional, applies to the first item of the album, can use `parse_mode`/`entities`), `spoiler` (optional, boolean, applied to each album item), `reply_to_id`, `silent`, `schedule_date`, `account_index` (optional)
- Type detection: by extension — photos (jpg/jpeg/png/webp/bmp/tif/tiff/heic, sent compressed as photos), videos (mp4/mov/mkv/webm/avi/m4v/3gp/mpg/mpeg/ts), audio (mp3/ogg/oga/opus/flac/wav/m4a/aac) and other documents; photos/videos and documents/audio cannot be mixed in the same album.
- Returns: success `{chat_id, sent: true, kind: "album", send_id, message_ids: [...], count, message_id?}` (`message_id` is the first one); not confirmed within 12 seconds `{chat_id, sent: false, queued: true, confirmed: false, kind: "album", send_id, message_ids: [...], count, message_id?}`; local failure returns `isError: true` (`Send failed: ...`). `get_send_status` can query `send_id`.
- Errors: `file_paths must contain between 2 and 10 local file paths.`, `Album files must be either all photos/videos or all documents.`, `File not found: <path>`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.85 `translate_message`

Translate a message or arbitrary text (`messages.translateText`).

- Parameters: `to_lang` (required, target language code such as `en`, `ru`, `zh-Hans`), `chat` + `message_id` (message mode, choose one) or `text` (text mode, choose one; cannot be provided together with chat/message_id), `account_index` (optional)
- Returns: `{to_lang, translations: [...], text, count}`; message mode additionally returns `chat_id`, `message_id`.
- Errors: `Either chat + message_id or text is required.`, `Provide either chat + message_id or text, not both.`, `Translation failed: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.86 `list_archived_chats`

List archived chats (`FolderId = 1`, `Data::Folder::chatsList()`), with the same fields as `list_chats`.

- Parameters: `limit` (1–100, default 20), `offset` (default 0), `type` (optional, `all`/`user`/`bot`/`group`/`channel`), `query` (optional, filter by title/username), `fetch` (boolean, default `false`; when `true` and the archive is not loaded, calls `ApiWrap::requestDialogs(folder)` and waits up to 8 seconds for `chatsListLoadedEvents`), `account_index` (optional)
- Returns: `{chats: [...], count, total, has_more, chats_loaded}`; when not loaded and `fetch=false` returns an empty list with `chats_loaded: false`.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.87 `list_folders`

List chat folders/filters (`Data::Session::chatsFilters().list()`).

- Parameters: `account_index` (optional)
- Returns: `{folders: [{folder_id, title, icon_emoji, color_index?, is_default, chatlist, has_my_links, chosen_chats_only, static_title, rules: [contacts|non_contacts|groups|channels|bots|no_muted|no_read|no_archived], pinned_count, always_count, never_count}], count, loaded}`; `folder_id: 0` is the default "All chats".
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.88 `get_folder_chats`

List the chats in a folder (`folder_id: 0` returns the main chat list; other ids use `ChatFilters::chatsList(folderId)`).

- Parameters: `folder_id` (required, non-negative integer, from `list_folders`), `limit` (1–100, default 20), `offset` (default 0), `type` (optional, `all`/`user`/`bot`/`group`/`channel`), `query` (optional), `fetch` (boolean, default `false`; if the main chat list is not loaded, calls `ApiWrap::requestDialogs()` first and waits up to 8 seconds), `account_index` (optional)
- Returns: `{folder_id, title, chats: [...], count, total, has_more, chats_loaded}`; unknown id returns `Folder not found: <id>`.
- Notes: only reads the locally loaded folder chat list (membership is maintained by tdesktop from loaded chats and filter rules); `fetch=true` waits for the main list to finish loading before building the result when the chat list is not loaded yet.
- Live test (2026-12-22, account 10): `rules` (contacts/non_contacts/groups/channels/bots/no_muted/no_read/no_archived), `pinned_chats` and `exclude_chats` success paths all passed (45 checks); `get_folder_chats` matched the rules/included/pinned/excluded chats; test folders were deleted.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.89 `list_stories`

List story sources (`Data::Stories::sources(NotHidden/Hidden)`) with their story ids, times and expiry.

- Parameters: `include_hidden` (boolean, default `false`, also include hidden sources), `fetch` (boolean, default `true`; calls `Stories::loadMore` when sources are not loaded and waits up to 8 seconds), `limit` (number of sources 1–100, default 50), `limit_stories` (max stories per source 1–100, default 20, newest first), `account_index` (optional)
- Returns: `{sources: [{chat_id, type, title, username, last_date, count, unread_count, premium, has_video_stream, hidden, read_till?, stories: [{story_id, date, expires, video_stream}], stories_count?}], count, known, include_hidden}`.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.90 `edit_caption`

Edit the caption of a media message (photo, document, video, voice, GIF, etc.) or an album item (`Api::EditCaption`).

- Parameters: `chat` (required), `message_id` (required), `caption` (required, string; empty string removes the caption), `parse_mode` / `entities` (optional, same as `edit_message`), `account_index` (optional)
- Returns: `{chat_id, message_id, edited: true, caption}` (`caption` is plain text).
- Errors: `Message has no editable media caption.` (plain text messages or messages with non-editable media), `Edit failed: <ERROR_TYPE>` (e.g. no permission, message too old); timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.91 `get_story`

Get details of a single story (`Data::Stories::lookup` + `Stories::resolve`).

- Parameters: `chat` (required, id or @username of the user/channel owning the story), `story_id` (required, from `list_stories`), `fetch` (boolean, default `true`; when unknown locally calls `Stories::resolve` to resolve from Telegram, waits up to 8 seconds), `account_index` (optional)
- Returns: `{chat_id, story_id, peer_type, title, username, date, expires, expired, mine, out, in_profile, pinned_to_top, forbids_forward, edited, privacy (public|close_friends|contacts|selected_contacts|other), caption, views, forwards, reactions, repost?: {modified, source_chat_id?, source_title?, source_name?, source_story_id?}, album_ids: [...], media: {type, photo_id? | document_id?, file_name?, size?, mime?, width?, height?, duration_ms?}}`
- Errors: `Story not found in local cache: <id>` (`fetch=false` and not cached), `Story not found or deleted: <id>`, `Story not found: <id>` (resolve timed out or no result from server); resolving waits up to 8 seconds.
- Live test (2026-12-22, account 10 non-Premium own story): `privacy` input `everyone` is returned as `public`, `selected` is returned as `selected_contacts`; `caption`, `media` (photo), `edited`, `forbids_forward` and other fields are returned normally.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.92 `download_story_media`

Download a story's photo or document to a local file (limit 50 MB, shares the download implementation with `download_media`).

- Parameters: `chat` (required), `story_id` (required), `output_path` (required, relative paths are resolved by the sidecar and parent directories created), `overwrite` (boolean, default `false`), `fetch` (boolean, default `true`; resolve unknown stories first), `account_index` (optional)
- Returns: `{chat_id, story_id, path, size, media_type: "photo" | "document", file_name, document_id? | photo_id?, mime?, width?, height?}`
- Errors: `Story not found in local cache: <id>`, `Story not found or deleted: <id>`, `Story has no downloadable document or photo.`, `File already exists: <path>`, etc.; backend timeout 45 seconds, sidecar timeout 55 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.93 `list_communities`

List joined communities (`communities.getJoinedCommunities`).

- Parameters: `community` (optional, community chat id or @username, returns only that community's details; if not joined/not found returns `Community not found: <value>`), `include_peers` (boolean, default `true`, returns each community's `linked_peers` array), `refresh` (boolean, default `false`; when `true` calls `requestFullPeer` for each community to refresh the description and linked chats, waits up to 8 seconds), `account_index` (optional)
- Returns: `{communities: [{chat_id, title, username, about, collapsed_in_dialogs, linked_peers: [{chat_id, type, title, username, visible?, can_view_history, joined}], linked_peers_count}], count}`
- Errors: `Failed to load communities: <ERROR_TYPE>`, `Community not found: <value>`; timeout 12 seconds. Returns an empty list when the test account has no joined communities.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.94 `get_poll_voters`

List voters of a poll/quiz (`messages.getPollVotes`; public polls allow seeing individual voters).

- Parameters: `chat` (required), `message_id` (required, must be in the local cache and be a poll message), `option` (optional, 0-based option index, exact option text or option bytes, used to filter by option), `offset` (optional, pagination token, use the previous `next_offset`), `limit` (1–100, default 50), `account_index` (optional)
- Returns: `{chat_id, message_id, option?, votes: [{kind: "vote" | "input_option" | "multiple", peer_id, type, name, username, date, option?, option_index?, option_text?, options?: [{option, option_index?, option_text?}]}], count, total, next_offset?}`; when filtering by `option` the server returns `input_option` entries, which are filled in with the filtered option's `option`/`option_index`/`option_text`.
- Errors: `Message has no poll.`, `option does not match any poll option: ...`, `option index is out of range (0..N)`, `Failed to load poll voters: <ERROR_TYPE>` (anonymous poll or server rejection); timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.95 `get_story_views`

List story viewers (`stories.getStoryViewsList`).

- Parameters: `chat` (required, user/channel owning the story), `story_id` (required), `offset` (optional, `next_offset` pagination), `limit` (1–100, default 50), `account_index` (optional)
- Returns: `{chat_id, story_id, views_count, forwards_count, reactions_count, total, views: [{kind: "view" | "repost" | "forward", peer_id?, type?, name?, username?, date?, blocked?, blocked_my_stories_from?, emoji? | custom_emoji_id?}], count, next_offset?}`
- Errors: `Failed to load story views: <ERROR_TYPE>` (e.g. `STORIES_NEVER_CREATED`, `PEER_ID_INVALID`); timeout 12 seconds.
- Live test (2026-12-22, account 10 own story): returned `views_count`/`forwards_count`/`reactions_count`/`total` all 0 and `views: []`; channel stories could not be tested because sending to a channel returns `BOOSTS_REQUIRED` (non-Premium/unboosted channel).
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.96 `get_story_reactions`

List story reactions, forwards and reposts (`stories.getStoryReactionsList`).

- Parameters: `chat` (required), `story_id` (required), `offset` (optional, `next_offset` pagination), `limit` (1–100, default 50), `account_index` (optional)
- Returns: `{chat_id, story_id, reactions: [{kind: "reaction" | "repost" | "forward", peer_id?, type?, name?, username?, date?, emoji? | custom_emoji_id?}], count, total, next_offset?}`
- Errors: `Failed to load story reactions: <ERROR_TYPE>`; timeout 12 seconds.
- Implementation: calls `stories.getStoryReactionsList` for channel/other users' stories; for the current account's own story (`inputPeerSelf` is rejected by `stories.getStoryReactionsList` with `PEER_ID_INVALID`) it falls back to `stories.getStoryViewsList(reactions_first=true)` and filters `StoryView` entries carrying a `reaction` (keeping repost/forward entries too), with `total = reactions_count + forwards_count`.
- Live test (2026-12-22, account 10 own story): after the fix returned `{count: 0, total: 0, reactions: []}`; channel stories could not be tested due to `BOOSTS_REQUIRED`.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.97 `join_chat`

Join a public channel/group, or join via an invite link (`channels.joinChannel` / `messages.importChatInvite`).

- Parameters: `chat` (required, supports `@username`, `t.me/username` links, numeric chat id, or invite links `t.me/+hash`, `t.me/joinchat/hash`, `tg://join?invite=hash`), `account_index` (optional)
- Returns: success `{joined: true, chat_id, title, type, username}`; already joined returns `{joined: true, already_member: true, ...}`; groups/channels requiring approval return `{joined: false, request_sent: true, ...}`; joining via invite link additionally returns `invite_hash`.
- Implementation: first detects invite links and uses `messages.importChatInvite`; otherwise `FindPeer` looks up loaded chats, and if not found resolves the username via `contacts.resolveUsername` + `processChats`, then calls `channels.joinChannel` for channels/supergroups; `chatInviteJoinResultWebView` (requires completing a bot web view) returns an error, `INVITE_REQUEST_SENT` is treated as `request_sent: true`.
- Errors: `Chat not found: ... Use @username, a t.me link, or an invite link.`, `Failed to resolve username: <ERROR_TYPE>` (e.g. `USERNAME_NOT_OCCUPIED`), `Only channels and groups can be joined: ...`, `Join failed: <ERROR_TYPE>` (e.g. `CHANNELS_TOO_MUCH`, `CHANNEL_PRIVATE`, `USER_BANNED_IN_CHANNEL`, `USERS_TOO_MUCH`); resolve/join timeouts 12 seconds each, sidecar 35 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.98 `leave_chat`

Leave a channel, supergroup or basic group (channels/supergroups use `channels.leaveChannel`, basic groups use `messages.deleteChatUser`).

- Parameters: `chat` (required, chat id, `@username` or `t.me/username` link; if not loaded resolves via `contacts.resolveUsername` first), `account_index` (optional)
- Returns: success `{left: true, chat_id, title, type, username}`; a channel/supergroup not joined returns `{left: true, already_left: true, ...}`.
- Errors: `Chat not found in the loaded chat list: ...`, `Failed to resolve username: <ERROR_TYPE>`, `Only channels and groups can be left.`, `Leave failed: <ERROR_TYPE>`; timeout 12 seconds, sidecar 35 seconds.
- Live test: account 0 joined public channel `@telegram` (Telegram News) → appeared in `list_chats(type=channel)` → joining again returned `already_member` → leave → removed from the list; joining the already-joined TeleHub returned `already_member: true`; an invalid username returned `Failed to resolve username: USERNAME_NOT_OCCUPIED`. Leaving a basic group (`messages.deleteChatUser`) is implemented but was not verified on a live instance (to avoid irreversibly leaving test groups).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.99 `create_channel`

Create a broadcast channel, supergroup or forum (`channels.createChannel`).

- Parameters: `title` (required, non-empty title), `about` (optional description), `type` (`broadcast` default / `megagroup` / `forum`), `ttl_period` (optional auto-delete seconds, `megagroup` only), `account_index` (optional)
- Returns: `{created: true, chat_id, title, kind, about, username?, invite_link?}`; after creation waits for FullPeer (up to 8 seconds), and if there is no invite link calls `InviteLinks::create` to create a permanent invite link and returns `invite_link` when possible.
- Errors: `Create channel failed: <ERROR_TYPE>` (all test accounts returned `USER_RESTRICTED`), `ttl_period is only supported for megagroup.`, `type must be one of: broadcast, megagroup, forum.`; timeout 12 seconds (sidecar 35 seconds).
- Live test: accounts 0–9 returned `Create channel failed: USER_RESTRICTED` (the accounts are restricted by Telegram and cannot create channels); the QR-logged-in unrestricted regular account (index 10) successfully created broadcast channels and supergroups (megagroups) with `chat_id`/`kind`/`invite_link` in the response, and verified joining via invite link (account 0 joined via invite link with `join_chat`), supergroup admin member list, admin log and admin operation success paths; that test case in `test_write.py` is controlled by the `TDESKTOP_TEST_CREATE_CHANNEL=1` switch.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.100 `get_channel_admin_log`

Read the admin action log of a channel/supergroup (`channels.getAdminLog`, requires admin rights).

- Parameters: `chat` (required), `limit` (1–100, default 50), `query` (optional search text), `admins` (optional array, admin user ids or @usernames), `events_filter` (optional array of event type names: `join`/`leave`/`invite`/`ban`/`unban`/`kick`/`unkick`/`promote`/`demote`/`info`/`settings`/`pinned`/`edit`/`delete`/`group_call`/`invites`/`send`/`forums`/`sub_extend`/`edit_rank`), `max_id` (optional pagination cursor, use the previous `next_max_id`), `min_id` (optional minimum event id), `account_index` (optional)
- Returns: `{chat_id, events: [{event_id, date, user_id, user_name?, user_username?, action: {type, prev_value?/new_value?, prev_message_id?/new_message_id?, message_id?, message_date?, topic_id?, topic_title?, prev_rank?/new_rank?, user_id?}}], count, limit, query?, events_filter?, next_max_id?}`; `action.type` covers 50+ event types (such as `change_title`, `change_about`, `change_username`, `toggle_invites`, `toggle_slow_mode`, `update_pinned`, `edit_message`, `delete_message`, `participant_join`, `participant_leave`, `participant_toggle_admin`, `change_linked_chat`, `toggle_forum`, `create_topic`, `exported_invite_*`, `participant_edit_rank`, etc.), unknown types return `unknown`.
- Errors: `Admin log is only available for channels and supergroups.`, `Admin not found: <text>`, `Unknown admin log event type: <name>`, `Failed to load admin log: <ERROR_TYPE>` (non-admin live test returned `CHAT_ADMIN_REQUIRED`); timeout 12 seconds.
- Live test: a non-admin account calling TeleHub returned `Failed to load admin log: CHAT_ADMIN_REQUIRED`; a non-channel chat returned `Admin log is only available for channels and supergroups.`; account 10 successfully got events (`exported_invite_delete`, `change_about`, `participant_*`, etc., `count: 10`) on a supergroup it created.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.101 `get_post_comments`

Read comments on a channel post: first calls `messages.getDiscussionMessage(channel, message_id)` to resolve the linked discussion group and discussion root message, then calls `messages.getReplies(discussion_peer, root_id, before_id, ...)` on the discussion group.

- Parameters: `chat` (required, channel), `message_id` (required, channel post id), `limit` (1–100, default 20), `before_id` (optional pagination cursor, oldest comment id of the previous page), `account_index` (optional)
- Returns: `{chat_id, message_id, discussion_chat_id, discussion_root_id, messages: [...], count, total, limit}`; when there is no discussion group/no comments returns `messages: []` or a server error.
- Errors: `Post comments are only available for channels.`, `Failed to load post comments: <ERROR_TYPE>` (live test on TeleHub and @telegram posts without a discussion group returned `MSG_ID_INVALID`); timeout 12 seconds.
- Live test: `get_messages` reading a broadcast channel post succeeded (fixed the issue where the local cache scan start was wrong when the channel's `lastMessage()` is a local client message id, now using `lastServerMessage()` / `IsServerMsgId`); a broadcast channel post without a linked discussion group returned `Failed to load post comments: MSG_ID_INVALID`; for account 10 in a supergroup: a message without replies returned success with `count: 0, total: 0, messages: []` (`discussion_chat_id` is the supergroup, `discussion_root_id` is the root message id), and after replying to the root message via `reply_to_id` it returned `count: 1, total: 1` listing the reply; the success path for a broadcast channel with a linked discussion group was not verified live (there is no MCP tool to link a discussion group).
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.102 `create_group`

Create a basic/small group (`messages.createChat`, different from the supergroup/channel of `create_channel`).

- Parameters: `title` (required, non-empty title), `members` (required array, 1–200 user ids or `@username`/`t.me` links, at least one user other than the current account; the current account joins automatically, duplicate users and yourself are ignored), `ttl_period` (optional auto-delete seconds), `account_index` (optional)
- Returns: `{created: true, chat_id, chat_id_bare, title, kind: "group", members_count, requested_member_ids, ttl_period?, missing_invitees?: [{user_id, premium_would_allow_invite?, premium_required_for_pm?}]}`; `chat_id` is the peer id string (same as `list_chats`), `chat_id_bare` is the bare chat id, `missing_invitees` are users who could not be added due to privacy settings.
- Implementation: resolves members one by one (numeric ids via `userLoaded`/`peerLoaded`, usernames via `peerByUsername` then `contacts.resolveUsername`), filters out yourself and deduplicates, then calls `messages.createChat`, processes the returned `updates` via `applyUpdates` and extracts the new `chat`; overall timeout 12 seconds (sidecar 35 seconds).
- Errors: `members is required and must be an array of user ids or @usernames.`, `members must contain at least one user.`, `At least one member other than the current account is required.`, `User not found in local cache: <id>`, `Member is not a user: <text>`, `Failed to resolve username: <ERROR_TYPE>`, `Create group failed: <ERROR_TYPE>`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.103 `add_chat_members`

Add members to a group, supergroup or channel.

- Parameters: `chat` (required, group or channel), `members` (required array, 1–200 user ids or `@username`/`t.me` links; yourself is skipped), `forward_messages` (optional 0–100, basic groups only, the `fwd_limit` of `messages.addChatUser`, default 0), `account_index` (optional)
- Returns: `{added: true, chat_id, title, type, requested_user_ids: [...], count, self_skipped?, missing_invitees?: [{user_id, premium_would_allow_invite?, premium_required_for_pm?}]}`
- Implementation: member resolution reuses `ResolveUsersList` (numeric ids look up the local cache, usernames try `peerByUsername` then `contacts.resolveUsername`, duplicates are removed automatically). Basic groups call `messages.addChatUser` once per user; supergroups/channels call `channels.inviteToChannel` in batches of 100, applying updates and collecting `missing_invitees` from each response.
- Errors: `chat must be a group or channel.`, `At least one member other than the current account is required.`, `Add member failed: <ERROR_TYPE>` (basic groups), `Add members failed: <ERROR_TYPE>` (supergroups/channels), `User not found in local cache: <id>`, `Member is not a user: <text>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.104 `remove_chat_member`

Remove a member from a group, supergroup or channel.

- Parameters: `chat` (required, group or channel), `user` (required, user id or `@username`), `revoke_history` (optional boolean, default `false`, basic groups only, the `revoke_history` of `messages.deleteChatUser`), `account_index` (optional)
- Returns: `{removed: true, chat_id, title, type, user_id, user_name, user_username?}`
- Implementation: basic groups call `messages.deleteChatUser(chat->inputChat(), user->inputUser())`; supergroups/channels call `channels.editBanned(channel, user, RestrictionsToMTP(ChannelData::KickedRestrictedRights(user)))` (kick rather than permanent ban), then apply updates on success. Removing yourself is not allowed and returns `Use leave_chat to leave a chat as the current account.`.
- Errors: `chat must be a group or channel.`, `Use leave_chat to leave a chat as the current account.`, `Remove member failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.105 `edit_chat_info`

Change the title and/or description of a group, supergroup or channel.

- Parameters: `chat` (required, group or channel), `title` (optional, non-empty string), `about` (optional string, empty string clears it; at least one of `title` or `about` must be provided), `account_index` (optional)
- Returns: `{edited: true, chat_id, title, about, title_updated?, about_updated?}`
- Implementation: basic group titles use `messages.editChatTitle`, supergroup/channel titles use `channels.editTitle`; descriptions always use `messages.editChatAbout(peer->input(), about)` (returns `Bool`, updates local `setAbout` on success). Title is changed before description; `CHAT_NOT_MODIFIED`/`CHAT_TITLE_NOT_MODIFIED`/`CHAT_ABOUT_NOT_MODIFIED` are treated as success and update the local cache.
- Errors: `title must be a non-empty string.`, `about must be a string.`, `Provide at least one of title or about.`, `edit_chat_info is only available for groups and channels.`, `Edit chat title failed: <ERROR_TYPE>`, `Edit chat about failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.106 `export_invite_link`

Create/export an invite link for a group, supergroup or channel (`messages.exportChatInvite`).

- Parameters: `chat` (required, group or channel), `title` (optional label, Telegram limit 32 characters), `expire_date` (optional expiry Unix timestamp, 0 means never expires), `usage_limit` (optional max uses, 0 means unlimited), `request_needed` (optional boolean, default `false`, admin approval required to join), `account_index` (optional)
- Returns: `{exported: true, chat_id, link, admin_id, date, start_date?, expire_date?, usage_limit?, usage?, requested?, title?, request_needed, permanent, revoked}`
- Implementation: calls `MTPmessages_ExportChatInvite` directly (bypassing `Api::InviteLinks::create` to capture errors and parse `chatInviteExported`).
- Errors: `chat must be a group or channel.`, `Telegram did not return an invite link.`, `Export invite link failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.107 `get_chat_settings`

Read group/supergroup/channel settings (read-only).

- Parameters: `chat` (required, group or channel), `fetch` (optional boolean, default `false`; when `true` requests FullPeer to refresh first, waits up to 8 seconds), `account_index` (optional)
- Returns: common fields `{chat_id, type, title, username, is_forum, is_broadcast, is_megagroup, allows_forwarding, ttl_period}`; basic groups additionally include `is_public: false`, `am_in`, `am_creator`, `has_admin_rights`, `slowmode_seconds: 0`, `has_welcome_messages`, `members_count`, `invite_link`, `default_restrictions`, `admin_rights`, `can_add_members`, `anyone_can_add_members`, `can_edit_information`, `can_edit_permissions`, `can_edit_prehistory_hidden`, `history_visible: true`, `join_to_write: false`, `request_to_join: false`; channels/supergroups additionally include `is_public`, `am_in`, `am_creator`, `has_admin_rights`, `slowmode_seconds`, `has_welcome_messages`, `invite_link`, `default_restrictions`, `admin_rights`, `can_add_members`, `anyone_can_add_members`, `can_edit_information`, `can_edit_permissions`, `can_edit_prehistory_hidden`, `history_visible` (`!hiddenPreHistory()`), `join_to_write`, `request_to_join`, `pending_requests_count`, `can_post_messages`, `adds_signature`, `signature_profiles`, `anti_spam`, `can_view_members`, `can_view_admins`, `can_view_banned`, `members_count_known`/`members_count`, `admins_count`, `restricted_count`, `kicked_count`, `discussion_link_known`/`discussion_chat_id`/`discussion_title`, `usernames`, `my_restrictions`, `restricted_until`.
- Notes: `default_restrictions` is an array of restriction names (such as `send_stickers`, `send_photos`, `add_participants`, `pin_messages`, `send_reactions`, etc.); `admin_rights` is an array of admin right names of the current account in this group/channel (such as `change_info`, `delete_messages`, `ban_users`, `invite_by_link_or_add`, `pin_messages`, `process_join_requests`, etc.).
- Errors: `get_chat_settings is only available for groups and channels.`, `Chat not found in the loaded chat list: ...`.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.108 `get_join_requests`

Read pending join requests of a group/channel (`messages.getChatInviteImporters` with the `requested` flag, requires admin rights).

- Parameters: `chat` (required), `limit` (1–100, default 20), `query` (optional search), `link` (optional, filter requests by invite link, e.g. `https://t.me/+hash`), `offset_date` (optional pagination date, use the previous `next_offset_date`), `offset_user` (optional pagination user id or `@username`, use `next_offset_user`), `account_index` (optional)
- Returns: `{chat_id, title, requested_only: true, query?, link?, requests: [{user_id, name?, username?, date, requested, via_filter_link, about?, approved_by?}], count, total, limit, has_more, next_offset_date?, next_offset_user?}`
- Implementation: shares `RequestInviteImporters` with `get_invite_importers`; `offset_user` is resolved to a cached user via `FindPeer`.
- Errors: `Join requests are only available for groups and channels.`, `Offset user not found in the loaded chat list: ...`, `offset_user must be a user.`, `Failed to load join requests: <ERROR_TYPE>` (non-admins usually get `CHAT_ADMIN_REQUIRED`); timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.109 `get_invite_importers`

List users who joined a group/channel via an invite link (`messages.getChatInviteImporters`, requires admin rights).

- Parameters: `chat` (required), `link` (required, the invite link, e.g. `https://t.me/+hash`, obtainable via `get_invite_links` or `export_invite_link`; live test showed Telegram returns `INVITE_HASH_EXPIRED` when `link` is omitted), `query` (optional search), `limit` (1–100, default 20), `offset_date` (optional), `offset_user` (optional user id or `@username`), `account_index` (optional)
- Returns: `{chat_id, title, requested_only: false, link, query?, importers: [{user_id, name?, username?, date, requested, via_filter_link, about?, approved_by?}], count, total, limit, has_more, next_offset_date?, next_offset_user?}`
- Errors: `link is required and must be a non-empty string.`, `Invite importers are only available for groups and channels.`, `Offset user not found in the loaded chat list: ...`, `offset_user must be a user.`, `Failed to load invite importers: <ERROR_TYPE>`; timeout 12 seconds.
- Live test: an admin account (account 2) calling with `link` in an admin supergroup succeeded and returned the importer list (may be empty); omitting `link` returned `INVITE_HASH_EXPIRED`, so it was made required.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.110 `get_message_by_link`

Read a message by its Telegram message link (read-only).

- Parameters: `link` (required, supports `t.me/<username>/<post_id>`, `t.me/c/<channel_id>/<post_id>`, `t.me/<username>/<topic>/<post_id>`, `tg://resolve?domain=...&post=...`, `tg://privatepost?channel=...&post=...`), `account_index` (optional)
- Returns: `{link, chat_id, title, type, username, message_id, message: {...}}` (`message` is the same serialized structure as `get_messages`)
- Implementation: reuses `Api::SingleMessageSearch` (internally uses `Core::TryConvertUrlToLocal` to convert t.me links to `tg://resolve`/`tg://privatepost`, resolves by username or loads the channel by id, then calls `channels.getMessages` to fetch the message and write it into the cache).
- Errors: `Unsupported message link: ...` (not a Telegram link), `Message not found by link: ...` (resolve failed, no permission or message does not exist), `Looking up message link timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.111 `get_sticker_sets`

List installed sticker sets, masks, custom emoji sticker sets, recent stickers or favorite stickers.

- Parameters: `type` (optional: `stickers` default / `masks` / `emoji` / `recent` / `faved` / `all`), `fetch` (optional boolean, default `true`; when `true` calls `messages.getAllStickers` / `getMaskStickers` / `getEmojiStickers` / `getRecentStickers` / `getFavedStickers` to refresh and waits for set contents to load, up to 8 seconds), `limit` (1–100, default 20), `offset` (default 0), `stickers_per_set` (0–200, default 20, 0 means do not return the sticker list), `account_index` (optional)
- Returns: `{type, sets: [{set_id, access_hash, title, short_name, count, installed, archived, official, masks, emoji, creator, special, not_loaded, install_date?, stickers_loaded, stickers?: [{index, document_id, emoji?, format: "webp"|"tgs"|"webm", width?, height?}]}], count, total, offset, limit, stickers_per_set, timed_out?, errors?}`
- Implementation: reads from the `Data::Stickers` cache; when `fetch=true` requests via `RequestStickerSource` and feeds `Stickers::setsReceived`/`masksReceived`/`emojiReceived`/`specialSetReceived`, listening to `stickers.updated()` until the sticker sets of the current page are loaded or an 8-second timeout (`timed_out: true`).
- Errors: `type must be one of: stickers, masks, emoji, recent, faved, all.`; failures of individual source requests are recorded in the `errors` array while cached data is still returned.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.112 `search_stickers`

Search sticker sets by keyword (`messages.searchStickerSets`), or search stickers by emoji (`messages.searchStickers`).

- Parameters: `query` (optional; required in sticker set mode, non-empty keyword), `emoticon` (optional, search stickers by emoji, e.g. `😺`, enables sticker mode), `emojis` (optional boolean, search custom emoji stickers, enables sticker mode), `limit` (1–100, default 20), `offset` (default 0; local slicing in sticker set mode, passed to the API in sticker mode), `stickers_per_set` (0–200, default 0, sticker set mode only), `account_index` (optional)
- Returns (sticker set mode): `{query, sets: [...], count, total, offset, limit, stickers_per_set}`; `sets` fields are the same as `get_sticker_sets`.
- Returns (sticker mode): `{query, emoticon, emojis, stickers: [{index, document_id, emoji?, format, width?, height?}], count, offset, limit, next_offset?}`.
- Errors: `query is required and must be a non-empty string.` (not sticker mode and query empty), `Search stickers failed: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.113 `send_sticker`

Send a sticker: by a cached `document_id` or by sticker set `set` + `index`.

- Parameters: `chat` (required), `document_id` (optional, cached sticker document id, one of `document_id` or `set`), `set` (optional, sticker set `short_name` or numeric `set_id`), `index` (optional 0-based index, default 0, used with `set`), `reply_to_id` (optional), `silent`, `schedule_date`, `account_index` (optional)
- Returns: same as `send_existing_media`: `{chat_id, sent, kind: "sticker", send_id?, message_id?, queued?, scheduled?, schedule_date?}`.
- Implementation: `document_id` goes through `Data::Session::document` and checks `DocumentData::sticker()`; `set` first checks the `Data::Stickers` cache, otherwise calls `messages.getStickerSet` and caches via `Stickers::feedSetFull`, then takes `stickers[index]`; sending reuses `SendExistingMediaItem` (`Api::SendExistingDocument` + local echo tracking).
- Errors: `Either document_id or set is required.`, `Provide either document_id or set, not both.`, `Document not found in local cache: <id>`, `Document is not a sticker: <id>`, `Sticker index is out of range (0..N).`, `Failed to load sticker set: <ERROR_TYPE>`; timeout 12 seconds (sidecar 25 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.114 `get_message_views`

Read views, forwards and replies of channel/supergroup messages (`messages.getMessagesViews`).

- Parameters: `chat` (required, channel or supergroup), `message_id` (optional single id), `message_ids` (optional array, 1–100; merged and deduplicated with `message_id`), `increment` (optional boolean, default `false`; `true` marks the messages as viewed and increments the counter), `account_index` (optional)
- Returns: `{chat_id, title, increment, views: [{message_id, views, forwards, replies?, comments?}], count}`
- Errors: `Either message_id or message_ids is required.`, `Message views are only available for channels and supergroups.`, `Failed to load message views: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.115 `get_chat_boost_status`

Read the boost status and level of a channel/supergroup (`premium.getBoostsStatus`).

- Parameters: `chat` (required, channel or supergroup), `account_index` (optional)
- Returns: `{chat_id, title, level, current_level_boosts, boosts, gift_boosts?, next_level_boosts?, boost_url, my_boost, my_boost_slots?, premium_audience?: {part, total}, prepaid_giveaways_count?}`
- Errors: `Boost status is only available for channels and supergroups.`, `Failed to load boost status: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.116 `get_sticker_set`

Get a full sticker set by `short_name` or numeric `set_id` (`messages.getStickerSet`).

- Parameters: `set` (required, `short_name` or numeric `set_id`), `limit` (0–1000, default 100; 0 means return all stickers), `account_index` (optional)
- Returns: same structure as a single set in `get_sticker_sets` (`set_id`, `access_hash`, `title`, `short_name`, `count`, flags, `install_date?`, `stickers_loaded`, `stickers`)
- Errors: `set is required and must be a non-empty string.`, `Sticker set not found: <set>`, `Failed to load sticker set: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.117 `get_saved_gifs`

List saved GIFs (`messages.getSavedGifs`).

- Parameters: `fetch` (optional boolean, default `true`, refresh from Telegram first), `limit` (1–200, default 50), `offset` (default 0), `account_index` (optional)
- Returns: `{gifs: [{document_id, mime_type, width?, height?, size, duration_ms?}], count, total, offset, limit}`
- Errors: `Failed to load saved GIFs: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.118 `get_chat_boost_list`

List boosts of a channel/supergroup (`premium.getBoostsList`).

- Parameters: `chat` (required, channel or supergroup), `gifts` (optional boolean, default `false`, list gift boosts), `limit` (1–100, default 20), `offset` (optional pagination token, use the previous `next_offset`), `account_index` (optional)
- Returns: `{chat_id, title, gifts, boosts: [{id, user_id?, name?, username?, date, expires, multiplier?, stars?, giveaway_msg_id?, used_gift_slug?, gift, giveaway, unclaimed}], count, total, has_more, next_offset?}`
- Errors: `Boost list is only available for channels and supergroups.`, `Failed to load boost list: <ERROR_TYPE>` (live test on a non-admin channel returned `CHAT_ADMIN_REQUIRED`); timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.119 `create_forum_topic`

Create a topic in a forum supergroup (`messages.createForumTopic`).

- Parameters: `chat` (required, forum supergroup), `title` (required, non-empty title), `icon_color` (optional integer, defaults to the first color of `Data::ForumTopicColorIds()`), `icon_emoji_id` (optional custom emoji id), `account_index` (optional)
- Returns: `{created: true, chat_id, topic_id, title, icon_color, icon_emoji_id?}`
- Implementation: after sending `random_id`, extracts `topic_id` from `updates` via `updateMessageID` (matching `random_id`) or the `messageActionTopicCreate` service message in `updateNewMessage`/`updateNewChannelMessage`, then `applyUpdates`.
- Errors: `Chat is not a forum.`, `title is required and must be a non-empty string.`, `Create forum topic failed: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.120 `edit_forum_topic`

Edit a forum topic (`messages.editForumTopic`): title, icon emoji, close/hide.

- Parameters: `chat` (required, forum supergroup), `topic_id` (required, topic root message id), `title` (optional, non-empty), `icon_emoji_id` (optional, 0 clears it), `closed` (optional boolean), `hidden` (optional boolean); at least one must be provided
- Returns: `{edited: true, chat_id, topic_id, title?, icon_emoji_id?, closed?, hidden?, not_modified?}`; `TOPIC_NOT_MODIFIED` is treated as success and returns `not_modified: true`.
- Errors: `Chat is not a forum.`, `Provide at least one of title, icon_emoji_id, closed or hidden.`, `Failed to edit forum topic: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.121 `close_forum_topic` / 5.122 `reopen_forum_topic`

Close/reopen a forum topic (`messages.editForumTopic` with the `closed` flag).

- Parameters: `chat` (required, forum supergroup), `topic_id` (required), `account_index` (optional)
- Returns: `{updated: true, chat_id, topic_id, closed: true|false, not_modified?}`
- Errors: `Chat is not a forum.`, `Failed to close forum topic: <ERROR_TYPE>` / `Failed to reopen forum topic: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.123 `pin_forum_topic` / 5.124 `unpin_forum_topic`

Pin/unpin a forum topic (`messages.updatePinnedForumTopic`).

- Parameters: `chat` (required, forum supergroup), `topic_id` (required), `account_index` (optional)
- Returns: `{updated: true, chat_id, topic_id, pinned: true|false}`
- Errors: `Chat is not a forum.`, `Failed to update pinned forum topic: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.125 `update_profile`

Update the current account's profile (`account.updateProfile`).

- Parameters: `first_name` (optional, non-empty), `last_name` (optional, empty string clears it), `about` (optional, empty string clears the bio); at least one must be provided; `account_index` (optional)
- Returns: `{updated: true, user_id, first_name, last_name, name, username, about, birthday?: {day, month, year?}, not_modified?}`
- Notes: `NAME_NOT_MODIFIED`/`ABOUT_NOT_MODIFIED` are treated as success; on success calls `processUser` and updates `about` locally.
- Errors: `Provide at least one of first_name, last_name or about.`, `first_name must be a non-empty string.`, `Update profile failed: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.126 `update_username`

Update the current account's username (`account.updateUsername`).

- Parameters: `username` (required string, a leading `@` is stripped automatically; empty string removes the username), `account_index` (optional)
- Returns: the current profile structure same as `update_profile` (with `updated: true`)
- Errors: `username is required and must be a string.`, `Update username failed: <ERROR_TYPE>` (e.g. `USERNAME_OCCUPIED`, `USERNAME_INVALID`); timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.127 `update_birthday`

Set or clear the current account's birthday (`account.updateBirthday`).

- Parameters: `day` (1–31), `month` (1–12), `year` (optional 0–2100, 0 means do not show the year), `clear` (optional boolean, clear the birthday), `account_index` (optional)
- Returns: the current profile structure same as `update_profile` (with `updated: true`, and `cleared: true` when clearing)
- Errors: `Invalid birthday: provide day (1-31) and month (1-12), with optional year.`, `Update birthday failed: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.128 `set_profile_photo`

Set the current account's avatar: reuse a cached photo or upload a local image.

- Parameters: `photo_id` (optional, cached Telegram photo id, from `get_user_photos` or message media) or `file_path` (optional, local image path PNG/JPG/WebP), choose one; `account_index` (optional)
- Returns: `{updated: true, photo_id?, user_id}` (upload mode calls `photos.getUserPhotos` after completion to take the latest photo id as `photo_id`)
- Implementation: `photo_id` goes through `photos.updateProfilePhoto` (`PhotoData::mtpInput()`), then `processPhoto` + `processUsers` on success; `file_path` is loaded with `QImage` then uploaded via `Api::PeerPhoto::upload` (`PreparePeerPhoto` + `Storage::Uploader`), listening for completion/failure via `subscribeToUpload`, timeout 45 seconds (sidecar 60 seconds).
- Errors: `Either photo_id or file_path is required.`, `Provide either photo_id or file_path, not both.`, `Photo not found in local cache: <id>`, `File not found: <path>`, `Failed to load image: <path>`, `Set profile photo failed: <ERROR_TYPE>`, `Set profile photo failed (upload failed).`; timeout 45 seconds/12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.129 `remove_profile_photo`

Remove the current account's avatar (`photos.updateProfilePhoto` + `MTP_inputPhotoEmpty()`).

- Parameters: `account_index` (optional)
- Returns: `{removed: true, user_id}`
- Implementation: on success `processPhoto` + `processUsers` and sets `setPhoto(MTP_userProfilePhotoEmpty())` locally.
- Errors: `Remove profile photo failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 25 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.130 `edit_invite_link`

Edit an exported invite link (`messages.editExportedChatInvite`).

- Parameters: `chat` (required, group or channel), `link` (required, invite link), `title` (optional, empty string clears the label), `expire_date` (optional, 0 means never expires), `usage_limit` (optional, 0 means unlimited), `request_needed` (optional boolean); at least one must be provided; `account_index` (optional)
- Returns: `{edited: true, chat_id, link, admin_id, date, start_date?, expire_date?, usage_limit?, usage?, requested?, title?, request_needed, permanent, revoked}`
- Implementation: sets `f_title`/`f_expire_date`/`f_usage_limit`/`f_request_needed` flags according to the given parameters, parses `vinvite()` of `messages.exportedChatInvite` / `exportedChatInviteReplaced`.
- Errors: `link is required and must be a non-empty string.`, `Provide at least one of title, expire_date, usage_limit or request_needed.`, `chat must be a group or channel.`, `Edit invite link failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.131 `revoke_invite_link`

Revoke an exported invite link (`messages.editExportedChatInvite` with the `revoked` flag).

- Parameters: `chat` (required, group or channel), `link` (required, invite link), `account_index` (optional)
- Returns: `{revoked: true, chat_id, link, admin_id, date, ..., revoked: true}` (invite fields same as `edit_invite_link`)
- Errors: `link is required and must be a non-empty string.`, `chat must be a group or channel.`, `Revoke invite link failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.132 `set_chat_photo`

Set a group, supergroup or channel avatar: reuse a cached photo or upload a local image.

- Parameters: `chat` (required, group or channel), `photo_id` (optional, cached photo id) or `file_path` (optional, local image path PNG/JPG/WebP), choose one; `account_index` (optional)
- Returns: `{updated: true, chat_id, title, type, photo_id?}`
- Implementation: `photo_id` goes through `messages.editChatPhoto` (basic groups) or `channels.editPhoto` (supergroups/channels) with `MTP_inputChatPhoto(photo->mtpInput())`; `file_path` is loaded with `QImage` then calls `Api::PeerPhoto::upload(peer, ...)` (internally using the uploaded photo branch of `editChatPhoto`/`channels.editPhoto` for groups/channels), listening for completion/failure via `subscribeToUpload`, timeout 45 seconds (sidecar 60 seconds). Requires admin rights.
- Errors: `Either photo_id or file_path is required.`, `Provide either photo_id or file_path, not both.`, `set_chat_photo is only available for groups and channels.`, `Photo not found in local cache: <id>`, `Failed to load image: <path>`, `Set chat photo failed: <ERROR_TYPE>`, `Set chat photo failed (upload failed).`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.133 `remove_chat_photo`

Remove a group, supergroup or channel avatar (`messages.editChatPhoto` / `channels.editPhoto` + `MTP_inputChatPhotoEmpty()`).

- Parameters: `chat` (required, group or channel), `account_index` (optional)
- Returns: `{removed: true, chat_id, title, type}`
- Errors: `remove_chat_photo is only available for groups and channels.`, `Remove chat photo failed: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.134 `delete_invite_link`

Permanently delete an exported invite link (first revoke with `messages.editExportedChatInvite`, then `messages.deleteExportedChatInvite`; Telegram only allows deleting revoked links, deleting an active link directly returns `INVITE_REVOKED_MISSING`).

- Parameters: `chat` (required, group or channel), `link` (required, invite link), `account_index` (optional)
- Returns: `{deleted: true, chat_id, link}`
- Errors: `link is required and must be a non-empty string.`, `chat must be a group or channel.`, `Delete invite link failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.135 `delete_revoked_invite_links`

Delete all revoked invite links under an admin (`messages.deleteRevokedExportedChatInvites`).

- Parameters: `chat` (required, group or channel), `admin` (optional, admin user id or `@username`, defaults to the current account), `account_index` (optional)
- Returns: `{deleted: true, chat_id, admin_id}`
- Errors: `Admin not found in the loaded chat list: ...`, `admin must be a user.`, `chat must be a group or channel.`, `Delete revoked invite links failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.136 `update_chat_settings`

Change group/channel settings (admin write operation; multiple fields may be passed at once and are executed in a fixed order).

- Parameters: `chat` (required, group or channel), `slow_mode_seconds` (0–86400, supergroups/channels only), `history_visible` (boolean, supergroups/channels only, `togglePreHistoryHidden(!value)`), `join_to_send` (boolean, supergroups/channels only), `request_to_join` (boolean, supergroups/channels only), `signatures` (boolean, supergroups/channels only, keeps the existing `signature_profiles`), `allows_forwarding` (boolean, groups and channels), `forum` (boolean, supergroups/channels only, `channels.toggleForum`, can be used to convert an existing supergroup into a forum or disable forum mode), `ttl_period` (0–2147483647, `messages.setHistoryTTL`), `default_restrictions` (string array, `messages.editChatDefaultBannedRights`, restriction names same as `default_restrictions` of `get_chat_settings`); at least one must be provided; `account_index` (optional)
- Returns: `{updated: true, chat_id, title, type, <original value of each requested field>}`; `CHAT_NOT_MODIFIED` is treated as success.
- Implementation: `RunChatSettingsUpdate` uses shared state to send `channels.toggleSlowMode` / `togglePreHistoryHidden` / `toggleJoinToSend` / `toggleJoinRequest` / `toggleSignatures` / `messages.toggleNoForwards` / `channels.toggleForum` / `messages.setHistoryTTL` / `messages.editChatDefaultBannedRights` in order, applies updates after each success, returns `Update chat settings (<field>) failed: <ERROR_TYPE>` on any failure; overall timeout 12 seconds (sidecar 35 seconds).
- Server limitations: `signatures` is only available for broadcast channels (supergroups return `CHAT_ID_INVALID`); `join_to_send` requires the group to have a linked discussion group (otherwise returns `DISCUSSION_CHAT_REQUIRED`); valid `ttl_period` values start at 86400 (1 day), smaller values return `TTL_PERIOD_INVALID`, and `messages.setHistoryTTL` is rate-limited by Telegram (changing it again within a short time triggers `FLOOD_WAIT`, appearing as a 12-second timeout, and Telegram Desktop retries automatically after the wait).
- Errors: `Provide at least one setting to update.`, `Unknown restriction name: <name>`, `<field> is only supported for supergroups and channels.`, `update_chat_settings is only available for groups and channels.`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.137 `get_chat_available_reactions`

Read the available reactions configuration of a group/channel (`PeerData::allowedReactions()`).

- Parameters: `chat` (required, group or channel), `fetch` (optional boolean, default `false`, when `true` refreshes FullPeer first), `account_index` (optional)
- Returns: `{chat_id, title, type, mode: "all"|"default"|"some"|"none", max_count, paid_enabled, reactions: [{emoji?, custom_emoji_id?}], count}`
- Errors: `get_chat_available_reactions is only available for groups and channels.`, `Chat not found in the loaded chat list: ...`.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.138 `get_forum_topics_by_id`

Read forum topics in bulk by topic id (`messages.getForumTopicsByID`).

- Parameters: `chat` (required, forum supergroup), `topic_ids` (required array, 1–100 positive integers), `account_index` (optional)
- Returns: `{chat_id, topics: [...], count, total}`; topic fields same as `list_forum_topics` (`topic_id`, `title`, `date`, `icon_color`, `icon_emoji_id?`, `top_message_id`, `read_inbox_max_id`, `read_outbox_max_id`, `unread_count`, `unread_mentions`, `unread_reactions`, `closed`, `pinned`, `hidden`, `my`, `creator_id`).
- Errors: `topic_ids is required and must be an array of positive integers.`, `topic_ids must contain between 1 and 100 ids.`, `Chat is not a forum.`, `Failed to load forum topics: <ERROR_TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.139 `approve_join_request`

Approve a pending join request of a group/channel (`messages.hideChatJoinRequest` with `approved=true`); requires admin rights and adds the applicant to the chat.

- Parameters: `chat` (required, group or channel), `user` (required, applicant's user id or `@username`), `account_index` (optional)
- Returns: `{approved: true, declined: false, chat_id, title, type, user_id, user_name, user_username?}`
- Errors: `chat is required and must be a non-empty string.`, `user is required and must be a user id or @username.`, `Chat not found in the loaded chat list: ...`, `chat must be a group or channel.`, `User not found.`, `Approve join request failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.140 `decline_join_request`

Decline a pending join request of a group/channel (`messages.hideChatJoinRequest` without `approved`); requires admin rights.

- Parameters: `chat` (required, group or channel), `user` (required, applicant's user id or `@username`), `account_index` (optional)
- Returns: `{approved: false, declined: true, chat_id, title, type, user_id, user_name, user_username?}`
- Errors: same as `approve_join_request`, with failure message `Decline join request failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.141 `set_chat_available_reactions`

Set the available reactions of a group/channel (`messages.setChatAvailableReactions`), and update the local `allowedReactions` on success.

- Parameters: `chat` (required, group or channel), `mode` (required, `all` all including custom / `default` default set / `some` specific list / `none` disabled), `reactions` (optional, required only when `mode=some` and forbidden in other modes; elements are emoji strings or custom emoji numeric ids), `reactions_limit` (optional, 0–2147483647, 0 means not sent), `paid_enabled` (optional boolean, broadcast channels only), `account_index` (optional)
- Returns: `{updated: true, chat_id, title, type, mode, reactions_limit, paid_enabled, reactions, count}`
- Errors: `mode is required and must be one of: all, default, some, none.`, `reactions is required when mode is some.`, `reactions is only allowed when mode is some.`, `reactions must be an array of emoji strings or custom emoji ids.`, `paid_enabled is only supported for broadcast channels.`, `set_chat_available_reactions is only available for groups and channels.`, `Set chat available reactions failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.142 `delete_forum_topic`

Delete a forum topic and its history messages (`messages.deleteTopicHistory` + `applyAffectedHistory`); requires forum supergroup admin rights.

- Parameters: `chat` (required, forum supergroup), `topic_id` (required, topic root message id), `account_index` (optional)
- Returns: `{deleted: true, chat_id, topic_id}`
- Errors: `topic_id is required and must be an integer between 1 and 2147483647.`, `Chat is not a forum.`, `Delete forum topic failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.143 `reorder_pinned_forum_topics`

Reorder pinned forum topics (`messages.reorderPinnedForumTopics`); requires forum supergroup admin rights.

- Parameters: `chat` (required, forum supergroup), `topic_ids` (required array, 1–100 positive integers, in target order), `force` (optional boolean, default `true`), `account_index` (optional)
- Returns: `{updated: true, chat_id, topic_ids, count, force}`
- Errors: `topic_ids is required and must be an array of positive integers.`, `topic_ids must contain between 1 and 100 ids.`, `topic_ids must contain positive integers.`, `Chat is not a forum.`, `Reorder pinned forum topics failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.144 `qr_login_start`

Start the QR code login flow to add an account (`auth.exportLoginToken`): temporarily adds a session-less account in `Main::Domain` and requests a login token with its `MTP::Instance`.

- Parameters: none
- Returns (awaiting scan): `{status: "pending", account_index, token, qr_link, expires_at, expires_in}`, where `token` is the base64url-encoded raw token and `qr_link` is `tg://login?token=<token>`, which can be rendered as a QR code; `account_index` is the temporary account slot.
- Returns (two-step verification needed): `{status: "password_needed", account_index, has_password, hint?}` (may include `password_state_error` if reading the cloud password state failed); then `qr_login_submit_password` should be called.
- Flow: `qr_login_start` → a logged-in Telegram client scans the code and calls `qr_login_accept` (on the other device/account side) → this side repeatedly calls `qr_login_poll` until `status` is `success` or `password_needed`. `token`/`qr_link` can directly log in to the account and are sensitive credentials — do not leak or log them.
- Errors: `Telegram Desktop has not started.`, `Too many accounts; cannot add a temporary account for QR login.`, `Failed to create a temporary account for QR login.`, `Starting QR login timed out.`, `QR login failed: <ERROR_TYPE>`, `QR login import failed: <ERROR_TYPE>`, `QR login DC migration loop detected.`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.145 `qr_login_poll`

Poll the QR login status (calls `auth.exportLoginToken` again).

- Parameters: none
- Returns:
  - `{status: "pending", account_index, token, qr_link, expires_at, expires_in}`: not accepted yet;
  - `{status: "password_needed", account_index, hint?}`: two-step verification password needed (returned directly once detected by `qr_login_start` or the previous `qr_login_poll`, no further request sent);
  - `{status: "success", user_id, user_name, user_username?, user: {user_id, first_name, last_name, name, username}, duplicate, account_index}`: login complete. When `duplicate=false` a new session has been created and persisted via `Main::Account::createSession` (`writeMtpData`/`writeAccounts`/`Local::sync`); `duplicate=true` means the account already exists at `account_index` (also returns `existing_account_index`, `logged_in_account_index`), and the backend calls `auth.logOut` on the temporary session and removes the temporary account.
- Errors: `No QR login in progress. Call qr_login_start first.`, `The pending QR login account is no longer available.`, `Polling QR login timed out.`, `QR login was cancelled.`, `QR login requires signing up, which is not supported.`, `QR login did not return a valid self user.`, `QR login failed: <ERROR_TYPE>`, `QR login import failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.146 `qr_login_submit_password`

Submit the two-step verification cloud password for QR login (`account.getPassword` to get SRP parameters, `Core::ComputeCloudPasswordHash`/`ComputeCloudPasswordCheck` to compute, then `auth.checkPassword`).

- Parameters: `password` (required non-empty string, only used for SRP verification, not stored and not logged)
- Returns: same `success` structure as `qr_login_poll` (`status: "success"`, `user_id`, `user_name`, `user_username?`, `user`, `duplicate`, `account_index`).
- Errors: `password is required and must be a non-empty string.`, `No QR login in progress. Call qr_login_start first.`, `No QR login is waiting for a password. Call qr_login_poll first.`, `The pending QR login account is no longer available.`, `Cloud password is not set for this account.`, `Unsupported cloud password algorithm.`, `Failed to compute the cloud password check.`, `Submitting QR login password timed out.`, `Failed to load cloud password state: <ERROR_TYPE>`, `QR login password check failed: <ERROR_TYPE>`; timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.147 `qr_login_cancel`

Cancel a pending QR login and clean up the temporary account (removed asynchronously via `Domain::removeRedundantAccounts`).

- Parameters: none
- Returns: `{cancelled: true, account_index}` or `{cancelled: false}` (no pending login currently).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.148 `qr_login_accept`

A logged-in account accepts another device's QR login token (`auth.acceptLoginToken`), letting the other device log in as the current account.

- Parameters: `token` (required, a `tg://login?token=...` link or the raw base64url token returned by `qr_login_start`/`qr_login_poll`), `account_index` (optional, the logged-in account accepting the token, defaults to the active account)
- Returns: `{accepted: true, authorization: {current, official_app, device_model, platform, system_version, api_id, app_name, app_version, date_created, date_active, ip, country}}`
- Errors: `token is required and must be a tg://login?token=... link or base64url token.`, `tg://login link has no token parameter.`, `Unsupported login token link; expected tg://login?token=...`, `Login token is empty.`, `Login token is not valid base64url.`, `Login token could not be decoded.`, `Login token is too long.`, `Accepting login token timed out.`, `Accept login token failed: <ERROR_TYPE>` (e.g. `AUTH_TOKEN_INVALID`, `AUTH_TOKEN_EXPIRED`, `AUTH_TOKEN_ALREADY_ACCEPTED`); timeout 12 seconds (sidecar 35 seconds).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }` (authorizes a new device to log in to the current account; requires user confirmation before calling).

### 5.149 `import_tdata_account`

Import a logged-in account from another Telegram Desktop `tdata` folder (added as an account of this client).

- Parameters:
  - `path` (required non-empty string): path to the `tdata` folder, or a working directory containing `tdata` (auto-detected via the `key_data` file);
  - `passcode` (optional string): local passcode of the source `tdata` (required when the source `tdata` has a local passcode);
  - `account_indexes` (optional integer array): import only the specified source account indexes (default imports all accounts in the `tdata`);
  - `verify` (optional boolean, default `true`): after importing, verify authorization with `users.getFullUser(inputUserSelf)`.
- Returns: `{tdata_path, data_name, accounts_found, imported: [{source_index, account_index, user_id, main_dc_id, keys, environment, verified, verification?}], skipped: [{source_index, reason: "duplicate", existing_account_index, user_id}], failed: [{source_index, error}], imported_count}`
- Behavior: reads the source `tdata`'s `key_data*` (parses the open/passcode wrap and decrypts account info) and each account's MTP authorization file (the `dbiMtpAuthorization` block in `<md5(dataName)>s`: `user_id`, `main_dc_id`, auth keys); creates a new account in the current instance via `Main::Account` + `Storage::Domain::startAdded` (taking the smallest free index, copying the test/production environment from the source account's `configs`), injects authorization with `setMtpAuthorization`, then creates a session and writes to the current `tdata` (`writeMtpData`/`writeAccounts`). Only the MTP authorization is imported; the source account's local cache (dialogs, settings, etc.) is not copied, and is synced from the server after the session is established. New accounts trigger `Main::Domain::accountsChanges` (fired in `accountAddedInStorage`), so UI such as the tray account menu and the account list in settings refreshes immediately. UI entry points (all next to/below "Add Account"): bottom of the main menu account list, Settings → information account list (both share `AccountsList`'s `setupImportTdata`), the Settings top-right "⋮" menu (alongside "Add Account"), and the logout options page (`ShowLogoutOptions`). The "Import from tdata" row (full UI): choose a tdata folder (or a working directory containing tdata) → if the source tdata has a local passcode, a passcode prompt appears (on error a message is shown and the passcode prompt stays) → lists accounts in the tdata with checkboxes (duplicate/unreadable accounts are listed as text and cannot be selected) → imports one by one showing progress and each account's result (imported/skipped/failure reason) → summary `Imported / Skipped / Failed` then click Done. UI and MCP share the parsing/import/verification logic of `Main::TdataImport` (`main/tdata_import.h/.cpp`). UI live test: "Import from tdata" appears below "Add Account" in the main menu → folder picker titled "Choose tdata folder" → selecting an already-imported tdata shows `Found 1 account in this tdata folder:`, `Account 1 — already logged in (account 45)` and `No accounts can be imported from this tdata folder.`; selecting a non-tdata directory shows the error box `Not a tdata folder (key_data file not found): ...`. The full flow with a local passcode was verified on a live instance (2026-12-21): copied the tdata of account `905000000001` from `D:\path\to\tdata` to a temporary directory `setpass`, set a local passcode `000000` in that instance's UI (Settings → ⋮ → Log out → Set a Passcode; key_data grew from 408 to 468 bytes); started another temporary instance `instanceA` (account `905000000002`, 1 account), chose `passcode-test/setpass` from main menu "Import from tdata" → "tdata Passcode" prompt appeared → entering a wrong passcode showed `Incorrect passcode for tdata.` and stayed in the prompt → entering `000000` opened the selection box `Found 1 account in this tdata folder:` / `Account 1 — user 1000000003` (checked by default; the Import button is disabled when unchecked) → rechecked and clicked Import → progress box `Importing 1 of 1...` (Done disabled) → result box `Processed 1 of 1 accounts.` / `Imported: 1. Skipped: 0. Failed: 0.` / `Imported: user 1000000003 (account 2)` → after clicking Done the main menu account list immediately showed two accounts (Test User 2, Test User 3), and after switching `get_status` showed `accounts_count: 2`, active account `Test User 3` (`1000000003`), and `get_me` returned phone number `905000000001`. The same passcode-protected tdata verified via MCP `import_tdata_account`: without `passcode` returns `tdata is protected by a local passcode; pass passcode to import.`, with a wrong `passcode` returns `Incorrect passcode for tdata.`. Multi-account UI import and corrupted authorization edge cases were verified (2026-12-21 evening): using `baseAB` (1 account imported first, then a 2nd via MCP, 2 accounts total) as source tdata, `targetC` (initially 1 account) chose `baseAB` from main menu "Import from tdata" → selection box showed 2 accounts (`Found 2 accounts`) → Import progress `Importing 1 of 2...` → result `Processed 2 of 2 accounts. Imported: 2. Skipped: 0. Failed: 0.` / `Imported: user 1000000003 (account 2)`, `Imported: user 1000000041 (account 3)`, and `get_status` showed `accounts_count: 3`; after corrupting bytes of `corrupt_auth/tdata/D877F783D5D3EF8Cs`, importing via MCP returned `No accounts imported from tdata: account 0: mtp authorization file is missing or unreadable` and the account count stayed at 3. Multi-account + local passcode + MCP correct `passcode` successful import (2026-12-22): copied `D:\path\to\tdata-10\tdata` (a modern open-wrap tdata with 10 accounts) and generated a sample protected by passcode `000000` in the tdesktop modern passcode wrap format (scrypt kind=2, N=131072, r=8, p=1, generation=1, committed=1; dropped the open wrap while keeping the original `infoEncrypted` and account authorization files). On a fresh temporary instance, `import_tdata_account` returned `tdata is protected by a local passcode; pass passcode to import.` without `passcode`, `Incorrect passcode for tdata.` with a wrong `passcode`, and with the correct `passcode` + `verify=false` imported all 10 accounts at once (`accounts_found: 10, imported_count: 10, failed: []`, accounts 1–10 `logged_in: true`); after resetting the temporary instance, the correct `passcode` + `account_indexes: [0]` + `verify=true` returned `imported_count: 1, verified: true`, and `get_me(account_index=1)` returned `user_id: 1000000001` and phone number `15555550101`. The temporary instance and sample were cleaned up.
- Behavior when authorization fails:
  - Read/decrypt stage failure (path does not exist, not a `tdata` folder, `key_data` corrupted, source `tdata` has a local passcode but none provided or wrong `passcode`, account authorization file missing/corrupted/no auth key): the current instance is not modified and an error is returned; if a single account's authorization file is corrupted, only that account is recorded in `failed` and other accounts continue importing; if no account imports successfully and `failed` is non-empty, an error is returned summarizing the failure reasons.
  - Duplicate account (same `user_id` in the same environment already logged in on the current instance): recorded in `skipped` (`reason: "duplicate"`, `existing_account_index`), no new account added.
  - Runtime authorization failure (`verify=true` and the verification request returns 401, such as `AUTH_KEY_UNREGISTERED`, `AUTH_KEY_INVALID`, `SESSION_REVOKED`, `USER_DEACTIVATED`, etc.): immediately rolls back that account (`forcedLogOut` + `removeRedundantAccounts`, cleans local data and removes it from the account list), records it in `failed` (`error: "Authorization failed: <ERROR_TYPE>"`), other accounts are unaffected; if all fail, an error is returned. Verified (2026-12-21 evening): decrypted and re-encrypted a tdata with `sidecar/tdata_tamper.py` (`key_data` stays valid, only the first byte of the first auth key in `dbiMtpAuthorization` is flipped); calling `import_tdata_account(verify=true)` on a brand-new empty instance returned `No accounts imported from tdata: account 0: Authorization failed: AUTH_KEY_UNREGISTERED` (about 6.9 seconds), and `list_accounts` still showed only 1 logged-out placeholder account (no new account added, rollback succeeded); the unmodified round-trip copy from the same script imported successfully with `verified=true` (account_index 1), proving the file format was valid before tampering.
  - Verification timeout (no response within 12 seconds): keeps the account and marks `verified: false, verification: "timed out"`; if the authorization is actually invalid, tdesktop's global 401 handling logs out and removes the account automatically (`Account::logOut` → `removeRedundantAccounts`), and `list_accounts` no longer shows it afterwards; if the account has been automatically logged out after the timeout it is recorded in `failed`.
  - `verify=false`: imports without verification (`verified: false, verification: "skipped"`).
  - Returns an error when a QR login is in progress (`qr_login_start` not cancelled); call `qr_login_cancel` first.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.150 `phone_login_start`

Log in a new account by phone number (`auth.sendCode`). Creates a temporary session-less account and sends the verification code; the code is usually delivered to the Telegram client already logged in to that account (`code_type: app`) or via SMS/call.

- Parameters: `phone` (required non-empty string, with country code, e.g. `+905551234567`, at least 5 digits; internally extracts digits and adds `+` when sending)
- Returns: `{status: "code_sent", method: "phone", account_index, phone, code_type, code_length, next_type?, timeout?, email_pattern?, fragment_url?}`; `code_type` is `app`/`sms`/`call`/`flash_call`/`missed_call`/`email_code`/`fragment_sms`/`firebase_sms`/`sms_word`/`sms_phrase`, etc.; if the server directly returns `auth.sentCodeSuccess`, login completes immediately and returns the same `success` structure as `phone_login_submit_code`.
- Errors: `phone is required and must be a non-empty string.`, `phone must contain at least 5 digits.`, `A QR login is in progress; cancel it first.`, `Too many accounts; cannot add a temporary account for phone login.`, `Phone login failed: <TYPE>` (e.g. `PHONE_NUMBER_INVALID`/`PHONE_NUMBER_BANNED`), `Starting phone login timed out.` (appears as a 12-second timeout on `FLOOD_WAIT`); the `set_up_email_required` type returns `Phone login requires setting up a login email, which is not supported.`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.151 `phone_login_submit_code`

Submit the phone login verification code (`auth.signIn` with the `phone_code` flag; the `email_code` type uses the `email_verification` flag and `emailVerificationCode`).

- Parameters: `code` (required non-empty string)
- Returns: `{status: "success", method: "phone", user_id, user_name, user_username?, user: {user_id, first_name, last_name, name, username}, duplicate, account_index}` (when `duplicate=true` the temporary account is logged out and cleaned up, and `account_index` is the existing account); or `{status: "password_needed", method: "phone", account_index, has_password, hint?, password_state_error?}`
- Errors: `code is required and must be a non-empty string.`, `No phone login in progress. Call phone_login_start first.`, `No phone code has been sent yet. Call phone_login_start first.`, `Phone login is waiting for a password. Call phone_login_submit_password.`, `Phone code check failed: <TYPE>` (e.g. `PHONE_CODE_INVALID`/`PHONE_CODE_EXPIRED`; the pending state is kept so you can retry or resend), `Submitting phone code timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.152 `phone_login_resend_code`

Resend the phone login verification code (`auth.resendCode`).

- Parameters: none
- Returns: same `code_sent` structure as `phone_login_start` (refreshes `code_type`/`code_length`/`next_type`/`timeout`)
- Errors: `No phone login in progress. Call phone_login_start first.`, `No phone code has been sent yet. Call phone_login_start first.`, `Resending phone code failed: <TYPE>`, `Resending phone code timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.153 `phone_login_submit_password`

Submit the two-step verification cloud password for phone login (`account.getPassword` + SRP `auth.checkPassword`). The password is only used for SRP verification, not stored and not logged.

- Parameters: `password` (required non-empty string)
- Returns: same `success` structure as `phone_login_submit_code`
- Errors: `password is required and must be a non-empty string.`, `No phone login in progress. Call phone_login_start first.`, `No phone login is waiting for a password. Call phone_login_submit_code first.`, `Phone login password check failed: <TYPE>` (e.g. `PASSWORD_HASH_INVALID`, retryable), `Submitting phone login password timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.154 `phone_login_cancel`

Cancel a pending phone login and clean up the temporary account (sends `auth.cancelCode` if a code was sent).

- Parameters: none
- Returns: `{cancelled: true, account_index}` or `{cancelled: false}`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.155 `passkey_login_start`

Log in a new account using a passkey (`auth.initPasskeyLogin`). Creates a temporary session-less account and obtains WebAuthn request options.

- Parameters: `platform` (optional boolean, default `false`): when `false` returns only the options for an external authenticator to generate an assertion; when `true` triggers the system WebAuthn prompt on this desktop (Windows Hello / security key / hybrid QR, `Platform::WebAuthn::Login`)
- Returns:
  - `platform=false`: `{status: "options_ready", method: "passkey", account_index, challenge, rp_id, timeout, user_verification, allow_credentials: [{id, type}]}` (`challenge`/`id` are base64url); then call `passkey_login_submit_assertion`
  - `platform=true`: the native platform authenticator blocks until the user completes the system prompt, then directly runs `auth.finishPasskeyLogin` and returns `success`/`password_needed` (sidecar timeout 120 seconds); asynchronous paths such as hybrid QR return `{status: "waiting_for_authenticator", method: "passkey", account_index}`, then use `passkey_login_poll` to get the result
- Errors: `A QR login is in progress; cancel it first.`, `Too many accounts; cannot add a temporary account for passkey login.`, `Failed to parse passkey login options.`, `Passkey login failed: <TYPE>`, `Starting passkey login timed out.`, `Finishing passkey login timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.156 `passkey_login_poll`

Poll a pending passkey login.

- Parameters: none
- Returns: `{status: "waiting_for_authenticator", method: "passkey", account_index}` (platform prompt in progress); `{status: "options_ready", ...}` (options for external authenticator mode); `{status: "password_needed", method: "passkey", account_index, hint?}`; or the final `success` / error (after the asynchronous platform authenticator completes)
- Errors: `No passkey login in progress. Call passkey_login_start first.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.157 `passkey_login_submit_assertion`

Complete passkey login with a WebAuthn assertion generated by an external authenticator (`auth.finishPasskeyLogin`).

- Parameters: `client_data_json` (required, raw JSON string), `credential_id` (required, base64url), `authenticator_data` (required, base64url), `signature` (required, base64url), `user_handle` (required string, e.g. `2:123456789`, format `<dc>:<user_id>`)
- Returns: `{status: "success", method: "passkey", ...}` (same as `phone_login_submit_code`) or `{status: "password_needed", method: "passkey", ...}`
- Errors: parameter validation errors (`client_data_json is required...`, `credential_id is required and must be a non-empty base64url string.`, etc.), `No passkey login in progress. Call passkey_login_start first.`, `Passkey login options are not ready. Call passkey_login_start first.`, `Passkey login is waiting for a password. Call passkey_login_submit_password.`, `Passkey login failed: <TYPE>` (e.g. `PASSKEY_HANDLE_INVALID`), `Finishing passkey login timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.158 `passkey_login_submit_password`

Submit the two-step verification cloud password for passkey login (SRP `auth.checkPassword`).

- Parameters: `password` (required non-empty string)
- Returns: same as `passkey_login_submit_assertion`
- Errors: `password is required and must be a non-empty string.`, `No passkey login in progress. Call passkey_login_start first.`, `No passkey login is waiting for a password. Call passkey_login_submit_assertion first.`, `Passkey login password check failed: <TYPE>`, `Submitting passkey login password timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.159 `passkey_login_cancel`

Cancel a pending passkey login and clean up the temporary account.

- Parameters: none
- Returns: `{cancelled: true, account_index}` or `{cancelled: false}`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.160 `passkey_register_start`

Start registering a new passkey for the current account (`account.initPasskeyRegistration`). Returns WebAuthn creation options for an authenticator (or a software authenticator for testing) to generate credentials.

- Parameters: `account_index` (optional, defaults to the current account)
- Returns: `{status: "options_ready", method: "passkey_register", account_index, challenge, rp_id, rp_name, user_handle, user_id, user_name, user_display_name, timeout, pub_key_cred_params: [{type, alg}], options_json}` (`challenge`/`user_id` are base64url; `user_handle` is the decoded `user.id` string, e.g. `2:123456789`; `options_json` is the raw server JSON)
- Errors: `Telegram Desktop is locked by passcode.`, `No account with index <n>.`, `Starting passkey registration failed: <TYPE>`, `Failed to parse passkey registration options.`, `Starting passkey registration timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.161 `passkey_register_submit`

Submit the passkey registration result (`account.registerPasskey`).

- Parameters: `credential_id` (required base64url), `client_data_json` (required raw JSON string), `attestation_object` (required base64url), `account_index` (optional)
- Returns: `{registered: true, id, name, date, software_emoji_id?, last_usage_date?, account_index}`
- Implementation: `MTP_inputPasskeyCredentialPublicKey(id, raw_id, MTP_inputPasskeyResponseRegister(client_data, attestation_data))`, where both `id`/`raw_id` are the base64url (unpadded) of `credential_id`. The server parses the public key from `attestation_object` (WebAuthn attestation, `fmt: "none"` is fine) and stores the credential; tdesktop's native Windows registration also uses `attestationConveyancePreference = NONE`.
- Errors: `credential_id is required and must be a non-empty base64url string.`, `attestation_object is required and must be a non-empty base64url string.`, `client_data_json is required and must be a non-empty string.`, `Register passkey failed: <TYPE>` (e.g. `PASSKEY_...`), `Registering passkey timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.162 `passkey_list`

List passkeys registered for the current account (`account.getPasskeys`).

- Parameters: `account_index` (optional)
- Returns: `{account_index, count, passkeys: [{id, name, date, software_emoji_id?, last_usage_date?}]}`
- Errors: `Loading passkeys failed: <TYPE>`, `Loading passkeys timed out.`
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.163 `passkey_delete`

Delete a passkey of the current account (`account.deletePasskey`), used to clean up test credentials.

- Parameters: `id` (required non-empty string, from `passkey_list`/`passkey_register_submit`), `account_index` (optional)
- Returns: `{deleted: true, id, account_index}`
- Errors: `id is required and must be a non-empty string.`, `Delete passkey failed: <TYPE>`, `Deleting passkey timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.164 `send_video`

Upload a local video file and send it as a native video message (`FileLoadTask` + `ApiWrap::sendFiles`, uploaded with `SendMediaType::Photo` but `PreparedFile::Type::Video`).

- Parameters: `chat` (required), `file_path` (required, local video path; supports mp4/mov/m4v/webm, other formats may be transcoded), `caption` (optional, can use `parse_mode`/`entities`), `spoiler` (optional, boolean), `reply_to_id`, `silent`, `schedule_date`, `account_index`
- Implementation: reads video metadata (duration, dimensions, thumbnail) with `FileLoadTask::ReadMediaInformation`, builds `Ui::PreparedFile` (`type=Video`) and calls `SendLocalFile` (`ApiWrap::sendFiles` → `FileLoadTask`); non-video files return `Video file must be a supported video format (mp4, mov, m4v, webm).`.
- Returns: success `{chat_id, sent: true, kind: "video", send_id, message_id?}` (scheduled includes `scheduled`/`schedule_date`); timeout returns queued (with `send_id`); failure returns `isError: true` (`Send failed: ...`).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.165 `send_animation`

Upload a local animated GIF or video file and send it as an animation (GIF) message.

- Parameters: `chat` (required), `file_path` (required, local animated GIF or video file), `caption` (optional, can use `parse_mode`/`entities`), `spoiler` (optional, boolean), `reply_to_id`, `silent`, `schedule_date`, `account_index`
- Implementation: GIFs (`PreparedFileInformation::Image` with `animated=true`) are uploaded directly with `SendMediaType::Photo` and get `documentAttributeAnimated`; videos set `video->modifications.gif = true`, `isGifv = true` before sending (mp4 is sent directly, other containers may be transcoded to mp4); non-animation files return `Animation file must be an animated GIF or a video file.`.
- Returns: success `{chat_id, sent: true, kind: "animation", send_id, message_id?}` (scheduled includes `scheduled`/`schedule_date`); timeout returns queued (with `send_id`); failure returns `isError: true`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.166 `send_audio`

Upload a local audio file and send it as a music/audio message (`documentAttributeAudio`, not voice).

- Parameters: `chat` (required), `file_path` (required, supports mp3/m4a/aac/ogg/oga/opus/flac), `caption` (optional, can use `parse_mode`/`entities`), `title` (optional, overrides the audio title metadata), `performer` (optional, overrides the performer metadata), `reply_to_id`, `silent`, `schedule_date`, `account_index`
- Implementation: parses `Song` (title/performer/duration/cover) with `FileLoadTask::ReadMediaInformation`, overrides `title`/`performer` as needed, builds `Ui::PreparedFile` (`type=Music`, without `sendAsVoice`) and uploads with `SendMediaType::File`; unsupported files return `Audio file must be a supported audio format (mp3, m4a, aac, ogg, opus, flac).`.
- Returns: success `{chat_id, sent: true, kind: "audio", send_id, message_id?}` (scheduled includes `scheduled`/`schedule_date`); timeout returns queued (with `send_id`); failure returns `isError: true`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.167 `send_video_note`

Upload a local short video file and send it as a round video message (`SendMediaType::Round`).

- Parameters: `chat` (required), `file_path` (required, supports mp4/mov/m4v/webm), `reply_to_id`, `silent`, `schedule_date`, `account_index`
- Implementation: after reading video metadata, reads the local file bytes (limit 100 MB) and calls `ApiWrap::sendVoiceMessage(bytes, {}, duration, true, nullptr, action)` (the `FileLoadTask` `VoiceArgs` → `SendMediaType::Round` path used by tdesktop for recording round videos), and `FileLoadTask` adds the `round_message` video attribute; unsupported files return `Video note file must be a supported video format (mp4, mov, m4v, webm).`, over-limit returns `Video note file is too large (maximum is 100 MB).`. Round videos do not support captions; square short videos (e.g. 240x240/320x320) are recommended.
- Returns: success `{chat_id, sent: true, kind: "video_note", send_id, message_id?}` (scheduled includes `scheduled`/`schedule_date`); timeout returns queued (with `send_id`); failure returns `isError: true`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.168 `add_contact`

Add a Telegram user as a contact, supporting two modes:

- `user` mode: `contacts.addContact` (`MTPcontacts_AddContact`), suitable when the user id/@username is known; `phone` can override, by default the cached user phone number and then `Data::Session::findContactPhone` are used; `first_name`/`last_name` default to the user's current names; `share_phone=true` sets `add_phone_privacy_exception`.
- `phone` mode: `contacts.importContacts` (`MTPcontacts_ImportContacts` + `MTP_inputPhoneContact`), requires `phone` + `first_name` (optional `last_name`); the returned imported users are written into the local cache via `Data::Session::processUsers`.

Parameters: `user` (optional, user id or `@username`), `phone` (optional, override in `user` mode / required in `phone` mode), `first_name` (required in `phone` mode), `last_name` (optional), `share_phone` (optional, boolean, default false), `account_index` (optional). At least one of `user` and `phone` must be provided; when only `phone` is provided import mode is used; when only `user` is provided the phone number must be obtainable from the cache/contacts, otherwise returns `phone is required when the user has no cached phone number.`.

- Returns: `{added: true, mode: "user" | "phone", was_contact?, share_phone?, user_id?, user_name?, user_username?, phone?, imported_count?}`
- Errors: `Either user or phone (+ first_name) is required.`, `first_name is required when phone is provided.`, `share_phone must be a boolean`, `Add contact failed: <ERROR_TYPE>`, `Adding contact timed out.`, `User not found...`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.169 `delete_contact`

Remove a user from contacts (`contacts.deleteContacts`, `MTPcontacts_DeleteContacts` + `applyUpdates`).

- Parameters: `user` (optional, user id or `@username`, resolved via `ResolveUsersList`), `phone` (optional, matches local contact phone numbers by digit suffix or full number), `account_index` (optional); exactly one of `user` and `phone` must be provided.
- Returns: `{deleted: true, was_contact, user_id, user_name, user_username?}`
- Errors: `Either user or phone is required.`, `Provide either user or phone, not both.`, `phone must contain digits.`, `Contact not found with phone: <phone>`, `User not found...`, `Delete contact failed: <ERROR_TYPE>`, `Deleting contact timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.170 `import_contacts`

Bulk import phone contacts (`contacts.importContacts`, `MTPcontacts_ImportContacts`).

- Parameters: `contacts` (required, array of 1–100 objects, each `{phone, first_name, last_name?}`), `account_index` (optional)
- Implementation: generates a random `client_id` for each contact to build `MTP_inputPhoneContact`, importing in one request; on success `Data::Session::processUsers` processes the returned users, and `imported` entries are matched and returned by `client_id`.
- Returns: `{total, imported_count, imported: [{index, phone, first_name, last_name, user_id?, user_name?, user_username?}], retry_contacts: [client_id...], not_imported: [{index, phone, reason: "retry" | "not_found"}]}`
- Errors: `contacts is required and must be an array of objects.`, `contacts must contain between 1 and 100 entries.`, `contacts[i]: phone is required...`, `contacts[i]: first_name is required...`, `Import contacts failed: <ERROR_TYPE>`, `Importing contacts timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.171 `delete_contacts`

Bulk delete contacts (`contacts.deleteContacts`, `MTPcontacts_DeleteContacts` + `applyUpdates`).

- Parameters: `users` (optional, array of 1–100 user ids or `@username` strings, resolved via `ResolveUsersList`) or `phones` (optional, array of 1–100 phone number strings, matching local contacts by full number/suffix); exactly one of the two must be provided; `account_index` (optional)
- Returns: `{deleted_count, deleted: [{user_id, user_name, user_username?}], not_found?: [phone...]}` (`phones` mode puts unmatched numbers into `not_found`, and matched contacts are deduplicated and deleted in one request)
- Errors: `Either users or phones is required.`, `Provide either users or phones, not both.`, `users must contain between 1 and 100 entries.`, `users[i] must be a non-empty string.`, `phones[i] must contain digits.`, `No contacts found for provided phones.`, `User not found...`, `Delete contacts failed: <ERROR_TYPE>`, `Deleting contacts timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.172 `send_story`

Post a photo or video story (`Api::Stories::send` → `stories.sendStory`).

- Parameters: `file_path` (required, local photo ≤10 MB or video ≤30 MB and ≤60 seconds), `caption` (optional, can use `parse_mode`/`entities`), `privacy` (optional: `everyone` default / `contacts` / `close_friends` / `selected`), `allow_users` (optional, array of user ids or `@username`; only usable with `privacy=selected`, meaning only these users can view), `exclude_users` (optional, array of user ids or `@username`; for `everyone`/`contacts`, meaning exclude these users; not supported with `selected` and `close_friends`), `period` (optional, seconds, default 86400; Telegram only accepts 21600/43200/86400/172800, other values return `STORY_PERIOD_INVALID`), `pinned` (optional, default true), `no_forwards` (optional, default false), `music` (optional, local audio file path, uploaded as story music; works for both photo and video stories), `albums` (optional, array of story album ids, at most 20), `media_areas` (optional, array of media areas, at most 30; each item has `type`: `url`/`location`/`weather`/`reaction`/`channel_post`, coordinates `x`/`y`/`w`/`h` as canvas percentages, `rotation`, `radius`, plus type-specific fields: `url`; `latitude`/`longitude` and optional `title`/`address`/`provider`/`venue_id`/`venue_type`/`country_iso2`/`city`; `emoji`/`temperature_c`/`color`; `emoji` or `custom_emoji_id` and optional `flipped`/`dark`; `chat`/`message_id`), `chat` (optional, channel id/@username; when omitted posts to the current account's own story), `account_index` (optional)
- Implementation: `FileLoadTask::ReadMediaInformation` identifies photo/video by real MIME type; photos use `SendStoryPhoto{path}` (`PrepareStoryTask` + upload + `inputMediaUploadedPhoto`), videos use `SendStoryVideo{path, hasAudio}` (`inputMediaUploadedDocument`, with `nosound_video` when silent); privacy rules use `Api::UserPrivacy::Rule` (`selected` maps to `Option::Nobody` + `always.peers`, `exclude_users` fills `never.peers`), user lists are resolved asynchronously via `ResolveUsersList` then `Api::Stories::send` is called; `music` is uploaded first as a document via `messages.uploadMedia` (`StoryToSend::music` → `registerMusic`) before sending the media; `albums` and `media_areas` are parsed and written into `StoryToSend`; upload errors are polled by upload id and failed uploads cleaned up, the command waits up to 55 seconds.
- Returns: success `{sent: true, kind: "story", story_id, expires_at, media: "photo" | "video", pinned, no_forwards, period}`; failure `isError: true` (`Send story failed: <ERROR_TYPE>`); timeout `Sending story timed out (the upload may still complete).`
- Errors: `allow_users requires privacy=selected.`, `exclude_users is not supported with privacy=selected.`, `exclude_users is not supported with privacy=close_friends.`, `allow_users must be an array of strings.`, `allow_users[i] must be a non-empty string.`, `Music file not found: <path>`, `Resolving story privacy users timed out.`, `User not found...`
- Limitations: does not support GIF images (need conversion to video) or sticker stories; supports `music` (both photo and video stories upload the music via `StoryToSend::music` before sending), `albums` and `media_areas` (url/location/weather/reaction/channel_post); the `privacy=selected` allow list may be empty (equivalent to visible to nobody); actual posting permission is validated by the Telegram server (may require Premium or channel admin rights).
- Live test (2026-12-22, account 10 non-Premium): a story with `music` (mp3 generated by ffmpeg) + a `channel_post` `media_areas` item sent successfully; `reaction`/`weather`/`location` areas also sent successfully; a `url` area returns `PREMIUM_ACCOUNT_REQUIRED`; non-Premium accounts can have at most 1 active story at a time (sending another while one is active returns `STORIES_TOO_MUCH`, and sending works again after deleting it); sending to a broadcast channel (`chat=`) returns `BOOSTS_REQUIRED`; `albums` is live-tested with the story album tools (see 5.224-5.229).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.173 `edit_message_media`

Replace the media of a sent message (upload a local file or reuse existing Telegram media, `messages.editMessage` with `media`).

- Parameters: `chat` (required), `message_id` (required, target message in the local cache; may be a regular media message or a single message of an album), `file_path` (local replacement media: image→photo, video→video/animation, audio→music, other→document), `photo_id` (cached photo id), `document_id` (cached document id), `media_message_id` + optional `media_chat` (reuse the photo/document media of a source message); exactly one of these four media sources must be provided; `caption` (optional, can use `parse_mode`/`entities`; when omitted the original caption and entities are kept), `spoiler` (optional, only effective in `file_path` upload mode), `account_index` (optional)
- Album single-item editing: each message in an album (`grouped_id`) can be used as `message_id` to edit its media individually; album grouping stays unchanged after editing, only that message's media is replaced and other album items are unaffected; `caption` applies only to the edited message (when omitted the message keeps its original caption and other album captions are unaffected). Live tests confirmed both local file replacement and `photo_id` reuse work.
- Implementation (local file): reads media metadata (real MIME), builds `Ui::PreparedFile` and `Ui::PreparedList`, sets `action.replaceMediaOf = message_id` then calls `ApiWrap::editMedia`; polls the target message's `isEditingMedia()` and media signature (document/photo id) to determine the result, waits up to 45 seconds.
- Implementation (reuse existing media): resolves `PhotoData`/`DocumentData` from the local cache or the source message media, builds `MTP_inputMediaPhoto` / `MTP_inputMediaDocument` and calls `Api::EditAlbumMedia` (`messages.editMessage` with `media`, with done/fail callbacks), waits up to 12 seconds.
- Returns: `{edited: true, kind: "media", media_type: "photo"|"video"|"animation"|"audio"|"document"|"video_note"|"sticker", chat_id, message_id}`
- Errors: `message_id is required.`, `Message not found in local cache: <id>`, `Message has no editable media.`, `Either file_path, photo_id, document_id or media_message_id is required.`, `Provide only one of file_path, photo_id, document_id or media_message_id.`, `Photo not found in local cache: <id>`, `Document not found in local cache: <id>`, `Source message has no photo or document media.`, `Edit media failed: <ERROR_TYPE>`, `Edit media failed (media was not changed; see Telegram Desktop for details).`, `Edit media did not start (the file may be invalid or too large).`, `Edit media timed out.`; whether the server allows the edit (time limits, type, permissions) is decided by Telegram, and on failure the message media reverts to its original state.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.174 `list_my_stories`

View active stories of the current account (or a specified channel) from the local `Data::Stories` cache.

- Parameters: `chat` (optional, channel id/@username; omitted means the current account's own stories), `fetch` (optional, boolean, default true; triggers `loadMore` when local story sources are not loaded and waits up to `kFetchTimeoutMs`), `account_index` (optional)
- Returns: `{chat_id, title, stories: [...], count, sources_known}`; entries whose `Data::Story` is found in the cache use the full `SerializeStory` fields (`story_id, date, expires, expired, mine, out, in_profile, pinned_to_top, forbids_forward, edited, privacy, caption, views, forwards, reactions, repost?, album_ids, media{...}`, etc.; `privacy` values are `public`/`contacts`/`close_friends`/`selected_contacts`/`other`), entries without details return the basic `{chat_id, story_id, date, expires, video_stream}`.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.175 `delete_story`

Delete one or more stories (`stories.deleteStories` + local `Data::Stories::applyDeleted`).

- Parameters: `chat` (optional, channel id/@username; omitted means the current account's own stories), `story_id` (single story id) or `story_ids` (1–100 ids), choose one; `account_index` (optional)
- Returns: `{deleted: true, chat_id, story_ids: [...], count}` (returns the list of ids the server confirmed as deleted)
- Errors: `story_id or story_ids is required.`, `story_ids must contain between 1 and 100 ids.`, `story_ids[i] must be an integer in range 1..2147483647.`, `Chat not found...`, `Delete story failed: <ERROR_TYPE>`, `Deleting story timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.176 `edit_story`

Edit the caption, privacy, media, music or media areas of an existing story (`stories.editStory`).

- Parameters: `chat` (optional, channel id/@username; omitted means the current account's own stories), `story_id` (required), `caption` (optional, can use `parse_mode`/`entities`), `privacy` (optional: `everyone` / `contacts` / `close_friends` / `selected`), `allow_users` (optional, array of user ids or `@username`; only usable with `privacy=selected`, meaning only these users can view), `exclude_users` (optional, array of user ids or `@username`; for `everyone`/`contacts`, not supported with `selected` and `close_friends`), `file_path` (optional, local photo ≤10 MB or video ≤30 MB and ≤60 seconds, replaces the story media), `music` (optional, local audio file path, sets the story music), `remove_music` (optional boolean, default false, removes the story music; cannot be used together with `music`), `media_areas` (optional, replaces the story media areas; an empty array clears them; fields same as `send_story`), `account_index` (optional); at least one of `caption`, `privacy`, `allow_users`, `exclude_users`, `file_path`, `music`, `remove_music`, `media_areas` must be provided (passing only `exclude_users` is equivalent to `privacy=everyone` + excluded users)
- Implementation: sends `stories.editStory` via `Api::Stories::send(StoryToSend{editId, ...})` (setting `f_media` / `f_media_areas` / `f_caption` / `f_privacy_rules` / `f_music` as needed), privacy rules generated by `Api::StoryPrivacyToInput` (`selected` maps to `Option::Nobody` + `always.peers`, `exclude_users` fills `never.peers`), user lists resolved asynchronously via `ResolveUsersList` (numeric ids via local cache, `@username` via `ResolvePeerByUsername`); media replacement reuses the photo/video upload and transcoding flow, music is first uploaded as a document via `messages.uploadMedia` and then sent with the edit request; the success callback returns the edit result and refreshes the story cache, the command waits up to 46 seconds.
- Returns: `{edited: true, chat_id, story_id, caption?, privacy?, allow_users?, exclude_users?, media?, music?, music_removed?, media_areas_count?}` (`privacy` is the normalized setting name; the arrays are echoed when exception users were passed)
- Errors: `story_id is required.`, `Provide at least one of caption, privacy, file_path, music, remove_music or media_areas.`, `privacy must be one of: everyone, contacts, close_friends, selected.`, `allow_users requires privacy=selected.`, `exclude_users is not supported with privacy=selected.`, `exclude_users is not supported with privacy=close_friends.`, `allow_users must be an array of strings.`, `allow_users[i] must be a non-empty string.`, `music and remove_music cannot be used together.`, `Music file not found: <path>`, `Story file must be a photo or video file.`, `Resolving story privacy users timed out.`, `User not found...`, `Chat not found...`, `Edit story failed: <ERROR_TYPE>`, `Editing story timed out.`
- Limitations: `media_areas` supports at most 30 items, `albums` is only supported by `send_story`; `channel_post` media areas require a locally cached channel; actual permission is validated by Telegram (editing stories on non-Premium accounts returns `PREMIUM_ACCOUNT_REQUIRED`).
- Live test (2026-12-22, account 10 non-Premium own story): `caption`, `privacy` (`contacts`/`close_friends`/`selected`+`allow_users`/`everyone`), `file_path` media replacement, `media_areas` replacement and clearing with an empty array, `music` setting and `remove_music` all succeeded; the response contains `edited/chat_id/story_id/caption?/privacy?/allow_users?/exclude_users?/media?/music?/music_removed?/media_areas_count?`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.177 `switch_account`

Switch the current active account of Telegram Desktop (local UI state, `Main::Domain::activate`).

- Parameters: `account_index` (required, the `index` from `list_accounts`; the account must be logged in)
- Implementation: after checking `domain.started()`, looks up the target account by `index` in `domain.accounts()`; an empty `target->maybeSession()` is treated as not logged in; if the target is already the active account `activate` is not called and `already_active: true` is returned.
- Returns: `{switched, already_active, active_account_index, user_id, name, username}` (`switched` true means a switch happened this time; the `active` flag in `list_accounts` is updated accordingly)
- Errors: `Telegram is not started yet.`, `account_index is required.`, `account_index must be an integer.`, `account_index must be an integer in range 0..100000.`, `Account index <n> not found.`, `Account index <n> is not logged in.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.


### 5.178 `promote_chat_member`

Promote a member to admin (supergroups/channels: `channels.editAdmin`; basic groups: `messages.editChatAdmin`).

- Parameters: `chat` (required), `user` (required, user id or `@username`, resolved via `ResolveUsersList`), `rights` (optional, array of admin right names: `change_info`/`post_messages`/`edit_messages`/`delete_messages`/`ban_users`/`invite_by_link_or_add`/`invite_users`/`pin_messages`/`add_admins`/`anonymous`/`manage_call`/`other`/`manage_topics`/`post_stories`/`edit_stories`/`delete_stories`/`manage_direct`/`manage_ranks`/`process_join_requests`/`manage_linked_peers`/`manage_welcome_messages`; when omitted uses the default set `change_info, delete_messages, ban_users, invite_by_link_or_add, pin_messages, manage_call, other`), `rank` (optional, max 16 characters), `account_index` (optional)
- Implementation: supergroups/channels call `MTPchannels_EditAdmin` (`f_rank` flag, `AdminRightsToMTP`, `ApplyUpdatesDeferred`); basic groups only support `messages.editChatAdmin(is_admin=true)` and return an error if `rights` or `rank` is passed, then call `chat->applyEditAdmin(user, true)` on success.
- Returns: `{promoted: true, admin: true, chat_id, title, type, user_id, user_name, user_username?, admin_rights?, rank?}`
- Errors: `user is required and must be a user id or @username.`, `rights must contain at least one admin right name.`, `Unknown admin right name: <name>`, `rank must be a string.`, `rank must be at most 16 characters.`, `rights and rank are only supported for supergroups and channels.`, `User not found...`, `Promote member failed: <ERROR_TYPE>`, `Promoting member timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.179 `demote_chat_member`

Remove a member's admin status (supergroups/channels: `channels.editAdmin` with empty rights; basic groups: `messages.editChatAdmin(is_admin=false)`).

- Parameters: `chat` (required), `user` (required), `account_index` (optional)
- Returns: `{demoted: true, admin: false, chat_id, title, type, user_id, user_name, user_username?}`
- Errors: `Demote member failed: <ERROR_TYPE>`, `Demoting member timed out.` and common errors
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.180 `set_chat_member_rank`

Set or clear the admin title of an existing admin in a supergroup/channel (first `channels.getParticipant` for current rights, then `channels.editAdmin` with `f_rank`).

- Parameters: `chat` (required, supergroups/channels only), `user` (required), `rank` (required string, max 16 characters; empty string clears the title), `account_index` (optional)
- Returns: `{updated: true, chat_id, title, type, user_id, user_name, user_username?, rank}`
- Errors: `set_chat_member_rank is only supported for supergroups and channels.`, `rank is required and must be a string.`, `rank must be at most 16 characters.`, `Cannot change the rank of the chat creator.`, `User is not an admin of this chat.`, `Failed to load chat member: <ERROR_TYPE>`, `Set rank failed: <ERROR_TYPE>`, `Setting rank timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.181 `restrict_chat_member`

Restrict a supergroup/channel member (`channels.editBanned` + restriction rights + `until_date`).

- Parameters: `chat` (required, supergroups/channels only), `user` (required), `restrictions` (required, non-empty array of restriction names: `view_messages`/`send_stickers`/`send_gifs`/`send_games`/`send_inline`/`send_polls`/`send_photos`/`send_videos`/`send_video_messages`/`send_music`/`send_voice_messages`/`send_files`/`send_other`/`embed_links`/`change_info`/`add_participants`/`pin_messages`/`create_topics`/`edit_rank`/`send_reactions`/`manage_linked_peers`), `until_date` (optional, Unix seconds, 0=forever, non-zero must be later than now), `account_index` (optional)
- Returns: `{restricted: true, chat_id, title, type, user_id, user_name, user_username?, restrictions: [...], until_date}`
- Errors: `restrict_chat_member is only supported for supergroups and channels.`, `restrictions is required and must contain at least one restriction name.`, `restrictions must be an array of restriction names.`, `Unknown restriction name: <name>`, `until_date must be 0 (forever) or a future Unix timestamp.`, `Restrict member failed: <ERROR_TYPE>`, `Restricting member timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.182 `unban_chat_member`

Lift a ban or all restrictions on a supergroup/channel member (`channels.editBanned` with empty `banned_rights`).

- Parameters: `chat` (required, supergroups/channels only), `user` (required), `account_index` (optional)
- Returns: `{unbanned: true, chat_id, title, type, user_id, user_name, user_username?}`
- Errors: `unban_chat_member is only supported for supergroups and channels.`, `Unban member failed: <ERROR_TYPE>`, `Unbanning member timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.183 `get_chat_member`

Query the status and rights of a single member in a group/channel (supergroups/channels: `channels.getParticipant`; basic groups: `messages.getFullChat`).

- Parameters: `chat` (required), `user` (required, user id (must be in the local cache) or `@username`), `account_index` (optional)
- Returns: `{chat_id, title, type, found, member: {user_id, peer_id, type, name?, username?, rank?, since?, by_id?, subscription_until_date?, admin_rights?, restrictions?, until_date?, admin?}}`; `member.type` is `creator`/`admin`/`member`/`restricted`/`banned`/`left`; when `found=false`, `member` is `{user_id, type: "left"}` (both for `channelParticipantLeft` and when the server returns `USER_NOT_PARTICIPANT`). Member entries returned by `get_chat_members` also now include `admin_rights`, `restrictions`, `until_date`.
- Errors: `Failed to load chat member: <ERROR_TYPE>`, `Loading chat member timed out.` and common errors
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.184 `set_chat_username`

Set or remove the public username of a supergroup/channel (`channels.updateUsername`).

- Parameters: `chat` (required, supergroups/channels only), `username` (required string; empty string removes the public username; a leading `@` is stripped; non-empty must be 4–32 letters/digits/underscores), `account_index` (optional)
- Implementation: on success calls `channel->setName(name, username)` to update the local cache; `USERNAME_NOT_MODIFIED` is treated as success; returns failure when `MTPBool` is false.
- Returns: `{updated: true, chat_id, title, type, username, is_public}`
- Errors: `set_chat_username is only supported for supergroups and channels.`, `username is required and must be a string.`, `username must be 4-32 characters (or empty to remove it).`, `username may contain only letters, digits and underscores.`, `Set username failed: <ERROR_TYPE>`, `Setting username timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.185 `clear_chat_history`

Clear chat history (basic groups: `messages.deleteHistory` + `just_clear`, looping `applyAffectedHistory` until offset is 0; supergroups/channels: `channels.deleteHistory`), then calls `History::clear(ClearType::ClearHistory)` locally.

- Parameters: `chat` (required), `for_everyone` (optional, default false; true also deletes for other members, requires admin/creator rights; false clears only the current account), `account_index` (optional)
- Returns: `{cleared: true, chat_id, title, type, for_everyone}`
- Errors: `Clear history failed: <ERROR_TYPE>`, `Clear history did not finish.`, `Clearing chat history timed out.` (50 seconds)
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.186 `delete_chat`

Delete a group or channel (supergroups/channels: `channels.deleteChannel`, requires creator; basic groups: `messages.deleteChat`, requires creator), then `deleteConversationLocally` locally on success.

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `{deleted: true, chat_id, title, type}`
- Errors: `Delete chat failed: <ERROR_TYPE>`, `Delete chat failed.`, `Deleting chat timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.187 `migrate_chat_to_supergroup`

Upgrade a basic group to a supergroup (`ApiWrap::migrateChat` → `messages.migrateChat`, requires the current account to be the creator).

- Parameters: `chat` (required, basic groups only), `account_index` (optional)
- Returns: `{migrated: true, chat_id, title, new_chat_id, new_title, new_type}`
- Errors: `migrate_chat_to_supergroup is only supported for basic groups.`, `Migrate chat failed: <ERROR>`, `Migrating chat timed out.` (30 seconds)
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.188 `bulk_remove_members`

Bulk remove (kick) members (sidecar composite tool; calls `remove_chat_member` per user).

- Parameters: `chat` (required), target selection (choose one): `users` (explicit user array), `filter` (`recent`/`admins`/`banned`/`kicked`/`bots`/`search`) + optional `query`, `invite_link` (importers by invite link via `get_invite_importers`); `exclude_users` (optional protection list), `exclude_admins` (optional, default: true for filter/invite_link, false for explicit users; obtains the admin set via `get_chat_members(filter=admins)`), `revoke_history` (optional, delete their messages in basic groups), `limit` (1–1000, default 100), `dry_run` (default false), `delay_ms` (0–60000, default 1000), `account_index` (optional)
- Behavior: automatically skips the current account, admins (per setting) and `exclude_users`; `dry_run=true` only returns the selected targets; on `FLOOD_WAIT_N` it stops immediately and returns `paused: true, flood_wait_seconds, remaining` (does not wait automatically).
- Returns: `{chat, dry_run, selected, processed, succeeded, failed, results: [{user, user_id?, name?, username?, ok, error?, dry_run?, removed?}], skipped: [{user, user_id?, reason: "self"|"admin"|"excluded"}], paused?, flood_wait_seconds?, remaining?}`
- Errors: `Provide users, filter or invite_link.`, `Provide only one of users, filter or invite_link.`, `limit must be an integer in range 1..1000.`, `delay_ms must be an integer in range 0..60000.` and other parameter errors; control errors are recorded in each result.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.189 `bulk_add_members`

Bulk add members (sidecar composite tool; calls `add_chat_members` per user).

- Parameters: `chat` (required), `members` (required, array of user ids or `@username`), `forward_messages` (0–100, default 0), `limit` (1–1000, default 100), `dry_run`, `delay_ms` (default 1000), `account_index` (optional)
- Returns: same summary structure as `bulk_remove_members` (`skipped: []`)
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.190 `bulk_restrict_members`

Bulk restrict members (sidecar composite tool; calls `restrict_chat_member` per user).

- Parameters: `chat` (required), target selection same as `bulk_remove_members` (`users` / `filter`+`query` / `invite_link`), `restrictions` (required non-empty array), `until_date` (optional), `exclude_users`, `exclude_admins`, `limit`, `dry_run`, `delay_ms`, `account_index` (optional)
- Returns: same bulk summary structure, plus `restrictions`, `until_date`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.191 `bulk_approve_join_requests`

Bulk approve pending join requests (sidecar composite tool; calls `approve_join_request` per user).

- Parameters: `chat` (required), `users` (optional explicit list) or select from the pending request list (optional `query`, `link` invite link filter, paging via `get_join_requests`), `limit` (1–1000, default 100), `dry_run`, `delay_ms`, `account_index` (optional)
- Returns: same bulk summary structure (`skipped: []`)
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.192 `export_channel_admin_log`

Export a channel/supergroup admin log page by page to a local JSON file (sidecar composite tool; loops `get_channel_admin_log` using `next_max_id` as the next page's `max_id`).

- Parameters: `chat` (required), `output_path` (required, local JSON file path), `query`, `admins`, `events_filter`, `min_id`, `page_size` (1–100, default 100), `limit` (1–10000, default 1000, max events to export), `account_index` (optional)
- Returns: `{path, chat_id, event_count, pages_fetched}`; file content is `{exported_at, chat_id, event_count, events, query?, admins?, events_filter?, min_id?}`
- Tool annotations: `annotations: { readOnlyHint: true }`.


### 5.193 `get_privacy_settings`

Read the current account's personal privacy settings (`account.getPrivacy`).

- Parameters: `key` (optional, privacy key name: `phone_number`, `added_by_phone`, `last_seen`, `calls`, `invites`, `calls_p2p`, `forwards`, `profile_photo`, `voices`, `about`, `birthday`, `gifts_auto_save`, `no_paid_messages`, `saved_music`; when omitted reads all 14 keys), `account_index` (optional)
- Implementation: calls `MTPaccount_GetPrivacy` for each key (parallel requests, timeout 12 seconds), then `processUsers`/`processChats` and parses into rules via `Api::PrivacyRulesFromTL`.
- Returns: `{settings: {<key>: {option: "everyone"|"contacts"|"close_friends"|"nobody", allow_users?: [{user_id, name, username?}], exclude_users?: [{user_id, name, username?}], allow_premiums?, allow_miniapps?, exclude_miniapps?}}, count, key?}` (includes `key` when only a single key was requested).
- Errors: `key must be a string.`, `Unknown privacy key: <text>`, `Failed to load privacy settings: <ERROR_TYPE>`, `Loading privacy settings timed out.`
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.194 `set_privacy_setting`

Change one personal privacy setting of the current account (`account.setPrivacy`).

- Parameters: `key` (required, privacy key name, same as `get_privacy_settings`), `option` (required: `everyone` / `contacts` / `close_friends` / `nobody`), `allow_users` (optional, array of user ids or `@username`, always-allowed exception users, resolved via `ResolveUsersList`), `exclude_users` (optional, array of always-excluded exception users), `allow_premiums` (optional boolean, allow Premium users when option is not everyone), `allow_miniapps` (optional boolean, allow Mini Apps/bots when option is not everyone), `exclude_miniapps` (optional boolean, exclude Mini Apps/bots), `account_index` (optional)
- Implementation: builds `MTPInputPrivacyRule` in the same order as `Api::UserPrivacy::RulesToTL` (AllowUsers / AllowPremium / AllowBots / DisallowUsers / DisallowBots / base option), calls `MTPaccount_SetPrivacy`; on success updates the local cache of `Api::UserPrivacy::apply` with the returned rules.
- Returns: `{updated: true, key, setting: {option, allow_users?, exclude_users?, allow_premiums?, allow_miniapps?, exclude_miniapps?}}` (`setting` is the actual rule returned and parsed from the server)
- Errors: `key is required and must be a string.`, `Unknown privacy key: <text>`, `option is required and must be one of: everyone, contacts, close_friends, nobody.`, `option must be one of: everyone, contacts, close_friends, nobody.`, `allow_users must be an array of strings.`, `allow_users[i] must be a non-empty string.`, `allow_premiums must be a boolean.`, `User not found...`, `Set privacy failed: <ERROR_TYPE>`, `Saving privacy settings timed out.`
- Notes: replaces the whole rule for that privacy key, so omitted `allow_users`/`exclude_users` are cleared; server restrictions such as `PREMIUM_ACCOUNT_REQUIRED` are returned as-is.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.


### 5.195 `delete_dialog`

Remove a chat from the current account's chat list (deletes only the current account's chat/local history; does not dissolve the group or affect other members).

- Parameters: `chat` (required, chat id or `@username`), `account_index` (optional)
- Implementation: basic groups/private chats/bots use `messages.deleteHistory(just_clear=false, revoke=false)` looping `applyAffectedHistory` until offset is 0, then `deleteConversationLocally`; joined channels use `channels.leaveChannel` then delete the local chat; unjoined channels only delete the local chat. `USER_NOT_PARTICIPANT` is treated as success.
- Returns: `{deleted: true, chat_id, title, type, left?: true}` (includes `left: true` when leaving a channel)
- Errors: `chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Delete dialog failed: <ERROR_TYPE>`, `Deleting dialog timed out.` (30 seconds)
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.


### 5.196 `get_peer_photo`

Load a user/group/channel avatar through the Telegram network and save it to a local file (control channel command `get_peer_photo`, downloads the 160×160 avatar via `peer->createUserpicView()`).

- Parameters: `chat` (required, chat_id or `@username`), `output_path` (required, destination file path; the sidecar resolves relative paths to absolute and creates parent directories automatically), `overwrite` (optional boolean, default false; when the file exists and this is false returns `File already exists: ...`), `account_index` (optional)
- Returns: `{chat_id, title, photo_id?, path, size, width, height}` (`photo_id` is returned when known; `.png` extension saves PNG, other extensions save JPEG quality 92)
- Errors: `Chat has no photo.`, `Chat photo download timed out.` (12 seconds), `Failed to download chat photo.`, `Failed to save chat photo.`, `File already exists: <path>`, `Output directory does not exist: <dir>` (parent directory must exist when calling the control channel directly; created automatically via sidecar), `Chat not found in the loaded chat list: ...`, `chat is required and must be a non-empty string.`, `output_path is required and must be a non-empty string.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Notes: the avatar download goes over the network (not the local cached thumbnail); chats without a photo return `Chat has no photo.`; the result can be combined with `get_chat_info`'s `photo_id` to detect whether the avatar changed.

### 5.197 `create_folder`

Create a chat folder (`messages.updateDialogFilter`, local `ChatFilters::set` + saving the order).

- Parameters: `title` (required), `icon_emoji` (optional), `color_index` (optional, 0–255), `rules` (optional, array: `contacts`/`non_contacts`/`groups`/`channels`/`bots`/`no_muted`/`no_read`/`no_archived`), `chats` (optional, included chats), `pinned_chats` (optional, included and pinned), `exclude_chats` (optional, excluded), `account_index` (optional)
- Returns: `{created: true, folder_id, title, icon_emoji, color_index?, is_default, chatlist, has_my_links, chosen_chats_only, static_title, rules, pinned_count, always_count, never_count}`
- Errors: `title is required and must be a non-empty string.`, `Unknown folder rule: <rule>`, `Chat not found in the loaded chat list: ...`, `Create folder failed: <ERROR_TYPE>`, `Creating folder timed out.`; on failure the local folder is rolled back.
- Live test (2026-12-22): Telegram limits folder titles to 12 characters; longer titles (e.g. 13/17 characters) return `Create folder failed: MESSAGE_TOO_LONG`; `pinned_chats` are not counted in `always_count` (observed `pinned_count: 1, always_count: 1`); `exclude_chats` entries that are already in `pinned_chats`/`chats` are ignored (no error, `never_count` is not incremented), while chats matched by rules can be excluded (contacts rule + excluded contact gave `never_count: 1`, back to 0 after removal).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.198 `update_folder`

Modify a chat folder (`messages.updateDialogFilter` with `filter`).

- Parameters: `folder_id` (required, ≥1), `title`, `icon_emoji` (empty string clears), `color_index` (-1 clears, 0–255 sets), `rules`, `chats`, `pinned_chats`, `exclude_chats` (the latter four replace the corresponding lists entirely when passed), `account_index` (optional)
- Returns: `{updated: true, ...folder fields}`; unknown id returns `Folder not found: <id>`; on failure the original folder is restored.
- Live test (2026-12-22): replacing `rules`/`chats`/`pinned_chats`/`exclude_chats`, clearing/setting `icon_emoji`/`color_index`, and the 12-character title limit match `create_folder`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.199 `delete_folder`

Delete a chat folder (`messages.updateDialogFilter` without filter).

- Parameters: `folder_id` (required, ≥1), `account_index` (optional)
- Returns: `{deleted: true, folder_id}`; on failure the local folder is restored; timeout `Deleting folder timed out.`
- Live test (2026-12-22): after deletion `list_folders` no longer includes the folder.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.200 `reorder_folders`

Reorder folders (`messages.updateDialogFiltersOrder`, `ChatFilters::saveOrder`).

- Parameters: `folder_ids` (required, must contain exactly all ids from `list_folders` without duplicates, may include 0 for All chats), `account_index` (optional)
- Returns: `{reordered: true, folder_ids: [...]}`; missing id/duplicate/unknown id returns the corresponding error.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.201 `add_chat_to_folder`

Add a chat to a folder (`messages.updateDialogFilter`, rules follow `ChangedFilter`).

- Parameters: `folder_id` (required, ≥1), `chat` (required), `pinned` (optional, default false, also pins it), `account_index` (optional)
- Returns: `{updated: true, added: true, chat_id, title, folder: {...}}`; on failure the original folder is restored.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.202 `remove_chat_from_folder`

Remove a chat from a folder (if still included by rules, it is added to the `never` exclude list).

- Parameters: `folder_id` (required, ≥1), `chat` (required), `account_index` (optional)
- Returns: `{updated: true, removed: true, chat_id, title, folder: {...}}`; on failure the original folder is restored.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.203 `block_user`

Block a user (`contacts.block`).

- Parameters: `user` (required, user id or `@username`, must be a user account), `account_index` (optional)
- Returns: `{blocked: true, user_id, name, username}`; also updates local `PeerData::isBlocked` and fires the `IsBlocked` peer update.
- Errors: `user must be a user account.`, `User not found in the loaded chat list: ...`, `Block user failed: <ERROR_TYPE>`, `Blocking user timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.204 `unblock_user`

Unblock a user (`contacts.unblock`).

- Parameters: `user` (required), `account_index` (optional)
- Returns: `{unblocked: true, user_id, name, username}`; also updates local `isBlocked=false`.
- Errors: `Unblock user failed: <ERROR_TYPE>`, `Unblocking user timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.205 `list_blocked`

List the blocked peers (`contacts.getBlocked`).

- Parameters: `offset` (optional, default 0), `limit` (optional, 1–100, default 50), `account_index` (optional)
- Returns: `{blocked: [{chat_id, user_id?, type, title, username, date}], count, total, offset}`
- Errors: `List blocked failed: <ERROR_TYPE>`, `Loading blocked peers timed out.`
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.206 `create_community`

Create a community and link the initial chat (`Api::Communities::create` → `communities.create`).

- Parameters: `title` (required), `chat` (required, group/channel to link), `about` (optional), `hidden` (optional, default false), `account_index` (optional)
- Returns: `{created: true, chat_id, title, username, about}`
- Errors: `Create community failed: <ERROR_TYPE>`, `Creating community timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.207 `edit_community`

Edit the community title/about (`channels.editTitle` / `messages.editChatAbout`).

- Parameters: `community` (required, community chat id or `@username`), `title` (optional), `about` (optional); at least one must be provided; `account_index` (optional)
- Returns: `{edited: true, chat_id, title, about, title_updated?, about_updated?}`
- Errors: `Community not found: <value>`, `Provide at least one of title or about.`, `Edit community title failed: <ERROR_TYPE>`, `Edit community about failed: <ERROR_TYPE>`, `Editing community timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.208 `delete_community`

Delete a community (`channels.deleteChannel`).

- Parameters: `community` (required), `account_index` (optional)
- Returns: `{deleted: true, chat_id, title}`; also removes it from the local chat list; errors `Delete community failed: <ERROR_TYPE>`, `Deleting community timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.209 `add_community_chat`

Link a chat to a community (`Api::Communities::addPeerLink` → `communities.togglePeerLink`).

- Parameters: `community` (required), `chat` (required), `visible` (optional, default true), `account_index` (optional)
- Returns: `{updated: true, added: true, community_id, chat_id, title, request_created?}`; when the server returns `COMMUNITY_REQUEST_CREATED`, it is treated as an approval request created and `request_created: true` is returned.
- Live test (2026-12-22, account 10): first-time linking (`visible=true`) and first-time hidden linking (`visible=false`, `visible: false` in `linked_peers`) both succeeded; calling it again for an already linked chat returns `Community peer link failed: PEER_LINK_NOT_MODIFIED` (the server did not modify the link).
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.210 `remove_community_chat`

Remove the link between a chat and a community (`communities.togglePeerLink` deleted).

- Parameters: `community` (required), `chat` (required), `account_index` (optional)
- Returns: `{updated: true, removed: true, community_id, chat_id, title}`
- Live test (2026-12-22, account 10): unlinking succeeded; an immediate `list_communities` may still list the old chat, and after about 1 second `list_communities(refresh=true)` no longer lists it.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.211 `set_community_collapsed`

Collapse/expand a community (`communities.toggleCommunityCollapsedInDialogs`).

- Parameters: `community` (required), `collapsed` (required boolean), `account_index` (optional)
- Returns: `{updated: true, chat_id, collapsed}`; applies the local collapsed state immediately, and `Api::Communities` rolls it back on failure.
- Live test (2026-12-22, account 10): `collapsed: true`/`false` both succeeded and `list_communities` reflected it in `collapsed_in_dialogs`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.212 `get_community_peer_link_requests`

List pending chat link requests of a community (`communities.getPeerLinkRequests`).

- Parameters: `community` (required), `offset` (optional string, pass the previous `next_offset`), `limit` (optional, 1–100, default 50), `account_index` (optional)
- Returns: `{requests: [{chat_id, type, title, username, visible, date, requested_by?: {user_id, name, username}}], count, total_count, next_offset}`
- Live test (2026-12-22, account 10): returned an empty list when there were no pending requests.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.213 `approve_community_request`

Approve a community chat link request (`communities.togglePeerLinkRequestApproval`).

- Parameters: `community` (required), `chat` (required, the chat requesting to link), `account_index` (optional)
- Returns: `{updated: true, approved: true, community_id, chat_id, title}`
- Live test (2026-12-22, account 10): succeeded with `updated: true` on an empty request list; a non-empty approval request was not tested.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.214 `decline_community_request`

Decline a community chat link request (`communities.togglePeerLinkRequestApproval` reject).

- Parameters: `community` (required), `chat` (required), `account_index` (optional)
- Returns: `{updated: true, declined: true, community_id, chat_id, title}`
- Live test (2026-12-22, account 10): succeeded with `updated: true` on an empty request list; a non-empty approval request was not tested.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.215 `approve_all_community_requests`

Approve all community chat link requests (`communities.toggleAllPeerLinkRequestApproval`).

- Parameters: `community` (required), `account_index` (optional)
- Returns: `{updated: true, approved_all: true, community_id, title}`
- Live test (2026-12-22, account 10): succeeded with `updated: true` on an empty request list.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.216 `decline_all_community_requests`

Decline all community chat link requests (`communities.toggleAllPeerLinkRequestApproval` reject).

- Parameters: `community` (required), `account_index` (optional)
- Returns: `{updated: true, declined_all: true, community_id, title}`
- Live test (2026-12-22, account 10): succeeded with `updated: true` on an empty request list.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.217 `ban_community_participant`

Ban a community participant (`communities.toggleParticipantBanned`).

- Parameters: `community` (required), `user` (required, resolved via `ResolveUsersList`), `account_index` (optional)
- Returns: `{updated: true, banned: true, community_id, user_id, name}`
- Live test (2026-12-22, account 10): banning succeeded.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.218 `unban_community_participant`

Unban a community participant (`communities.toggleParticipantBanned` unban).

- Parameters: `community` (required), `user` (required), `account_index` (optional)
- Returns: `{updated: true, unbanned: true, community_id, user_id, name}`
- Live test (2026-12-22, account 10): unbanning succeeded.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.219 `get_community_participant_chats`

View the chats a community participant created/joined in the community (`communities.getParticipantJoinedChats`).

- Parameters: `community` (required), `user` (required), `account_index` (optional)
- Returns: `{community_id, user_id, creator_chats: [{chat_id, type, title, username}], joined_chats: [...]}`
- Live test (2026-12-22, account 10): querying the account itself returned the linked `creator_chats`; querying another user returned an empty list.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.220 `get_bot_commands`

Read bot commands (`bots.getBotCommands`, for bot accounts).

- Parameters: `scope` (optional: `default`/`users`/`chats`/`chat_admins`/`peer`/`peer_admins`/`peer_user`, default `default`; `peer`/`peer_admins` require `chat`, `peer_user` requires `chat` and `user`), `lang_code` (optional), `chat`, `user`, `account_index` (optional)
- Returns: `{scope, lang_code, commands: [{command, description, ephemeral?}], count}`
- Errors: `Get bot commands failed: <ERROR_TYPE>`, `Bot commands request timed out.`, `chat is required for scope=...`, `user is required for scope=peer_user.`
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.221 `set_bot_commands`

Set bot commands (`bots.setBotCommands`, for bot accounts).

- Parameters: `commands` (required, array, at most 100 entries; each item `{command, description, ephemeral?}`, `command` may omit the leading `/`), `scope`/`lang_code`/`chat`/`user` (same as `get_bot_commands`), `account_index` (optional)
- Returns: `{updated: true, scope, lang_code, count}`
- Errors: `commands is required and must be an array of objects.`, `commands must contain at most 100 entries.`, `commands[i].command must be a non-empty string.`, `commands[i].description must be a string.`, `Set bot commands failed: <ERROR_TYPE>`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.222 `reset_bot_commands`

Reset/clear bot commands (`bots.resetBotCommands`, for bot accounts).

- Parameters: `scope`/`lang_code`/`chat`/`user` (same as `get_bot_commands`), `account_index` (optional)
- Returns: `{reset: true, scope, lang_code}`
- Errors: `Reset bot commands failed: <ERROR_TYPE>`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.223 `download_user_photo`

Download one photo from a user's profile photo album and save it to a local file (control channel command `download_user_photo`, based on `DownloadMediaData` downloading the largest `PhotoSize::Large` original).

- Parameters: `photo_id` (required, photo id from `get_user_photos`, string or positive integer), `user` (optional, user id or `@username`; when passed, `photos.getUserPhotos` is re-requested to locate the photo and refresh its file reference; when omitted, the photo must already be loaded into the local cache by `get_user_photos`), `output_path` (required, destination file path; the sidecar resolves relative paths to absolute paths and creates parent directories automatically), `overwrite` (optional boolean, default false; an existing file with false returns `File already exists: ...`), `account_index` (optional)
- Returns: `{photo_id, user_id?, path, size, media_type: "photo", file_name, width?, height?}` (`user_id` is returned when `user` is given)
- Notes: `get_user_photos` now stores the returned photos in the local `PhotoData` cache; when `user` is given, `photos.getUserPhotos` is paged (at most 100 photos per page) to find `photo_id`, and `FileOriginUserPhoto(userId, photoId)` is used as the file origin (allowing automatic refresh of expired file references); download timeout 45 seconds, lookup timeout 12 seconds; downloaded file size limit 50 MB.
- Errors: `photo_id is required and must be a positive integer.`, `photo_id must be an integer in range 1..9223372036854775807.`, `output_path is required and must be a non-empty string.`, `output_path must be an absolute path.`, `Output directory does not exist: <dir>` (parent directory must exist when calling the control channel directly; the sidecar creates it automatically), `File already exists: <path>`, `Photo not found in local cache: <id>. Call get_user_photos first or pass user.`, `User photo not found: <id>`, `Failed to load user photos: <error type>`, `Loading user photos timed out.`, `Failed to download photo.`, `Media download timed out.`, `User not found in the loaded chat list: ...`, `user must be a user.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.224 `get_story_albums`

List story albums of the current account's own stories (`stories.getAlbums`).

- Parameters: `account_index` (optional)
- Returns: `{albums: [{album_id, title, icon_photo_id?, icon_video_id?}], count, not_modified?}`
- Notes: only the current account's own stories are supported (albums do not apply to channel stories); `icon_photo_id`/`icon_video_id` are the album cover media ids (the server sets a cover automatically when the album contains stories); each request uses `hash=0` for the full list and returns `not_modified: true` when the server answers `albumsNotModified`.
- Errors: `Failed to load story albums: <error type>`, `Loading story albums timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.225 `get_story_album_stories`

List story ids in one story album in album order (`stories.getAlbumStories`).

- Parameters: `album_id` (required, positive integer), `offset` (optional, default 0), `limit` (1–100, default 50), `account_index` (optional)
- Returns: `{album_id, story_ids: [int], count, total, next_offset?}` (`story_ids` in album order; `next_offset` is returned when `total > offset + count`)
- Errors: `Failed to load story album stories: <error type>`, `Loading story album stories timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.

### 5.226 `create_story_album`

Create a story album for the current account's own stories (`stories.createAlbum`).

- Parameters: `title` (required, 1–12 characters), `story_ids` (optional, up to 100 existing own story ids to include on creation), `account_index` (optional)
- Returns: `{created: true, album_id, title, icon_photo_id?, icon_video_id?}` (cover fields are returned by the server when the album contains stories)
- Notes: titles longer than 12 characters return `title must be at most 12 characters.` (matching tdesktop UI `kAlbumNameLimit = 12`); on success `album_id` is added to the local `album_ids` of cached stories.
- Errors: `title is required and must be a non-empty string.`, `title must be at most 12 characters.`, `story_ids must be an array of story ids.`, `story_ids must contain at most 100 ids.`, `story_ids[i] must be an integer in range 1..2147483647.`, `Create story album failed: <error type>` (e.g. `ALBUMS_TOO_MANY`), `Creating story album timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.227 `update_story_album`

Update a story album (`stories.updateAlbum`): rename, add/remove stories, set story order inside the album.

- Parameters: `album_id` (required, positive integer), `title` (optional, 1–12 characters), `add_story_ids` (optional, 1–100 ids), `delete_story_ids` (optional, 1–100 ids), `order` (optional, 1–100 ids, full story order in the album), `account_index` (optional); at least one of `title`/`add_story_ids`/`delete_story_ids`/`order` is required
- Returns: `{updated: true, album_id, title, icon_photo_id?, icon_video_id?}`
- Notes: after successful `add_story_ids`/`delete_story_ids`, the local cached stories' `album_ids` are updated; `order` must contain the full story order in the album (a single-story album can pass `[story_id]`).
- Errors: `Provide at least one of title, add_story_ids, delete_story_ids or order.`, `title must be a non-empty string.`, `title must be at most 12 characters.`, `add_story_ids must contain between 1 and 100 ids.` (same for `delete_story_ids`/`order`), `Update story album failed: <error type>`, `Updating story album timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.228 `delete_story_album`

Delete a story album (`stories.deleteAlbum`); the stories inside are not deleted.

- Parameters: `album_id` (required, positive integer), `account_index` (optional)
- Returns: `{deleted: true, album_id}`
- Notes: on success the album id is removed from the local cached stories' `album_ids`.
- Errors: `Delete story album failed: <error type>`, `Deleting story album timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.229 `reorder_story_albums`

Reorder the current account's story albums (`stories.reorderAlbums`).

- Parameters: `order` (required, 1–100 album ids in the desired order), `account_index` (optional)
- Returns: `{reordered: true, order: [album_id, ...]}`
- Errors: `order is required and must be an array of story ids.`, `order must contain between 1 and 100 ids.`, `Reorder story albums failed: <error type>`, `Reordering story albums timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 7 single-story flow): create album → `send_story(albums=[album_id])` (`get_story.album_ids` includes the album) → `get_story_album_stories` returns `[story_id]` → rename → create a second album (`story_ids=[story_id]`, the same story can be in two albums) → `reorder_story_albums([B, A])` makes `get_story_albums` return `[B, A]` → `update_story_album(delete_story_ids=[s1])` empties the album and removes A from `get_story.album_ids` → adding it back makes `album_ids` `[A, B]` → `order=[s1]` succeeds → deleting A leaves `album_ids` `[B]` → deleting B leaves an empty list; a 13-character title and an empty update both return expected errors. Non-Premium accounts can only have 1 active story at a time (sending a 2nd returns `STORIES_TOO_MUCH`), so multi-story ordering inside an album has not been live-tested yet (needs a Premium account or archived stories).

### 5.230 `set_chat_discussion`

Link a supergroup as the discussion group of a broadcast channel (`channels.setDiscussionGroup`).

- Parameters: `chat` (required, broadcast channel id or `@username`), `group` (required, megagroup id or `@username`), `account_index` (optional)
- Returns: `{updated: true, chat_id, discussion_chat_id, discussion_title, history_visibility_enabled?}`
- Notes: `chat` must be a broadcast channel and `group` must be a non-forum megagroup (basic groups must be upgraded with `migrate_chat_to_supergroup` first); if the group hides its pre-history (`hiddenPreHistory()`), `channels.togglePreHistoryHidden(false)` is called automatically before linking (`history_visibility_enabled: true`; `CHAT_NOT_MODIFIED` continues linking); on success the local channel `discussionLink` is updated.
- Errors: `chat must be a broadcast channel.`, `group must be a supergroup (megagroup).`, `Forum supergroups cannot be used as a discussion group.`, `Failed to show discussion group history: <error type>`, `Set discussion group failed: <error type>`, `Setting discussion group timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.231 `unlink_chat_discussion`

Unlink the discussion group from a broadcast channel (`channels.setDiscussionGroup` with `inputChannelEmpty` as second argument).

- Parameters: `chat` (required, broadcast channel id or `@username`), `account_index` (optional)
- Returns: `{updated: true, chat_id, unlinked: true}`
- Errors: `chat must be a broadcast channel.`, `Unlink discussion group failed: <error type>`, `Unlinking discussion group timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.232 `get_active_sessions`

List active login sessions of the current account (`account.getAuthorizations`).

- Parameters: `account_index` (optional)
- Returns: `{sessions: [{hash, current, device_model, platform, system_version, api_id, app_name, app_version, date_created, date_active, ip, country, region, official_app?, password_pending?, calls_disabled?, encrypted_requests_disabled?}], count, authorization_ttl_days}` (`hash` is an unsigned 64-bit decimal string, possibly greater than 2^63-1; the current device is `"0"`)
- Errors: `Failed to load active sessions: <error type>`, `Loading active sessions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned 2 sessions (current Telegram Desktop `hash: "0"`, `current: true`; another iPhone 11 iOS session with `current: false`); after `change_authorization_settings(hash="0", encrypted_requests_disabled=true)` the current session showed `encrypted_requests_disabled: true`, and after restoring `false` the field disappeared.

### 5.233 `terminate_session`

Terminate one active session by its hash (`account.resetAuthorization`).

- Parameters: `hash` (required, session hash from `get_active_sessions`: unsigned 64-bit decimal string in range `0..18446744073709551615`, e.g. `"13686323059202991765"`; JSON integers up to 2^53-1 are also accepted; `0` is the current device and cannot be terminated), `account_index` (optional)
- Returns: `{terminated: true, hash}` (`hash` is returned as a decimal string)
- Notes: logs that device out; confirm before calling. The hash is parsed as uint64 (`QString::toULongLong` or a JSON integer within the safe range), 0 is rejected, then `MTPaccount_ResetAuthorization(MTP_long(hash))` is sent. Live test with a nonexistent hash (`"1"`) still returned success (`terminated: true`) without affecting the current session. Previously the hash was parsed as signed int64, so hashes greater than 2^63-1 (e.g. `"13686323059202991765"`) were rejected with `hash must be an integer in range 0..9223372036854775807.`; this is fixed.
- Errors: `hash is required and must be a session hash from get_active_sessions.`, `hash must be a positive session hash from get_active_sessions.`, `Terminate session failed: <error type>`, `Terminating session timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.234 `terminate_other_sessions`

Terminate all other sessions of the current account except this one (`auth.resetAuthorizations`).

- Parameters: `account_index` (optional)
- Returns: `{terminated: true, others: true}`
- Notes: logs other devices out; confirm before calling. Live test (2026-12-22, account 10) returned `Terminate other sessions failed: FRESH_RESET_AUTHORISATION_FORBIDDEN` (Telegram security restriction for fresh sessions; other sessions were not terminated).
- Errors: `Terminate other sessions failed: <error type>`, `Terminating other sessions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.235 `mark_chat_unread`

Mark a chat as unread (`messages.markDialogUnread` with `unread=true`), the counterpart of `mark_chat_read`.

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `{chat_id, marked_unread: true, unread_mark: true}`
- Notes: calls `Histories::changeDialogUnreadMark(history, true)` to update the local unread mark immediately and send the request asynchronously; live test (2026-12-22, account 0 Saved Messages) succeeded and was restored with `mark_chat_read`.
- Errors: `chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.236 `retract_vote`

Retract the current account's vote in a poll (`messages.sendVote` with an empty option list).

- Parameters: `chat` (required), `message_id` (required, cached poll message id), `account_index` (optional)
- Returns: updated poll fields (same `poll` etc. as `vote_poll`/`get_poll_results`) plus `retracted: true`
- Errors: `Message not found in local cache: <id>`, `Message has no poll.`, `Retract vote failed: <error type>`, `Retracting vote timed out.`; timeout 12 seconds.
- Live test (2026-12-22, account 0 Saved Messages test poll): after voting, `retract_vote` returned option votes 0, `chosen: false`, `total_voters: 0`, `retracted: true`; the test poll message was deleted.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.237 `toggle_todo_item`

Mark todo-list items completed or incomplete (`messages.toggleTodoCompleted`).

- Parameters: `chat` (required), `message_id` (required, cached todo message id), `completed` (optional, 1–100 todo item ids to mark completed), `incompleted` (optional, 1–100 todo item ids to mark incomplete; at least one id is required), `account_index` (optional)
- Returns: `{updated: true, chat_id, message_id, completed: [...], incompleted: [...], todo: {title, version, others_can_append, others_can_complete, items: [{id, text, completed, completed_by?, completed_by_name?, completion_date?}], count}}`
- Notes: todo item ids start at 1 (`send_todo_list` creates 1..N); unknown ids return `Unknown todo item id: <id>`; the server may require Premium (non-Premium accounts get `PREMIUM_ACCOUNT_REQUIRED` from `send_todo_list`, so this command was only covered by mock/error paths on the test instance, not a real toggle).
- Errors: `Message not found in local cache: <id>`, `Message has no todo list.`, `completed must be an array of todo item ids.`, `Provide at least one todo item id in completed or incompleted.`, `Toggle todo item failed: <error type>`, `Toggling todo item timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.238 `logout_account`

Log out the selected account and clear its local session (`Main::Account::logOut`).

- Parameters: `account_index` (optional, default active account)
- Returns: `{logged_out: true, account_index, user_id, user_name}`
- Notes: calls `account->logOut()` (sends `auth.logOut`) and waits until the account's `sessionChanges` becomes null (up to 12 seconds); Telegram Desktop then removes the account slot and local data automatically. Returns `Account is already logging out.` if already in progress, and `Logout timed out (the logout may still complete).` on timeout.
- Errors: `Telegram Desktop is locked by passcode.`, `Active account is not logged in yet.`, `Account index <n> is not logged in yet.`, `No account with index <n>.`, `Account is no longer available.`, `Logout timed out (the logout may still complete).`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Note: implemented only; no live logout test was run per user request.

### 5.239 `delete_account`

Permanently delete the selected Telegram account (`account.deleteAccount`); high-risk and irreversible.

- Parameters: `password` (optional, cloud/2FA password; required when the account has a cloud password), `reason` (optional, default `MCP delete_account`), `account_index` (optional, default active account)
- Returns: `{deleted: true, account_index, user_id, user_name}`
- Notes: first requests `account.getPassword` to check whether a cloud password is set; if so `password` is required and the SRP check is computed locally with `Core::ParseCloudPasswordState` + `ComputeCloudPasswordHash/Check` before sending `account.deleteAccount(flags=password)`; without a cloud password it sends `account.deleteAccount(flags=0)`; on success `Account::forcedLogOut()` clears the local session. Missing password returns `Cloud password is required to delete this account. Pass password to delete_account.`; unsupported algorithm returns `Unsupported cloud password algorithm.`; failed check computation returns `Failed to compute the cloud password check.`.
- Errors: `password must be a string.`, `reason must be a string.`, `Cloud password is required to delete this account. Pass password to delete_account.`, `Failed to load cloud password state: <error type>`, `Unsupported cloud password algorithm.`, `Failed to compute the cloud password check.`, `Delete account failed: <error type>`, `Deleting account timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Note: implemented only; no live deletion test was run per user request (irreversible; never call casually on real accounts).

### 5.240 `click_bot_button`

Click a bot inline callback button on a message (`messages.getBotCallbackAnswer`).

- Parameters: `chat` (required, resolved like `get_messages`), `message_id` (required integer, cached message id), `row` (required, 0-based index into `reply_markup.rows`), `column` (required, 0-based), `password` (optional string; required for `callback_with_password` buttons and ignored for regular callback buttons), `account_index` (optional)
- Returns: `{clicked: true, chat_id, message_id, row, column, with_password?, button: {text, type, data}, answer: {text?, url?, alert, cache_time}}` (`with_password: true` is included when a password was used; `button.data` is base64; `answer.text`/`answer.url` are returned only when non-empty; `alert` is bool, `cache_time` is int)
- Notes: supports `type: "callback"` and `type: "callback_with_password"` inline buttons; for `callback_with_password` pass `password`, the SRP check is computed locally from `account.getPassword` (`f_password` flag + `inputCheckPasswordSRP`), and a wrong password returns `Current password is incorrect.` (mapped from `PASSWORD_HASH_INVALID`); other types (e.g. `url`/`web_view`/`copy_text`/reply keyboard `default`) return `Button type "<type>" cannot be clicked with click_bot_button (only callback buttons are supported).`; reply keyboard messages (`inline=false`) are still row/column validated and then rejected as non-callback; messages without a keyboard return `Message has no inline buttons.`; out-of-range row/column returns `Button row/column is out of range...`.
- Errors: `chat is required and must be a non-empty string.`, `row is required and must be a non-negative integer.`, `column is required and must be a non-negative integer.`, `password must be a string.`, `password is required for callback_with_password buttons.`, `Message not found in local cache: <id>`, `Message has no inline buttons.`, `Button row is out of range: <row> (rows: <n>).`, `Button column is out of range: <col> (columns in row <row>: <n>).`, `Button type "<type>" ...`, `Current password is incorrect.`, `No cloud password is set for this account.`, `Unsupported cloud password algorithm.`, `Failed to compute the cloud password check.`, `Click bot button failed: <error type>` (e.g. `FLOOD_WAIT`), `Clicking bot button timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 5 @SpamBot message_id=33): `reply_markup` returned `{inline: false, rows: [[{text: "OK", type: "default"}], [{text: "What is spam?", type: "default"}], [{text: "I was wrong, please release me", type: "default"}], [{text: "This is a mistake", type: "default"}]]}` (this message is a reply keyboard, not an inline keyboard); per request no @SpamBot button was clicked; only safe error paths were verified: row 0/column 0 returns `Button type "default" cannot be clicked...`, row 99 returns row out of range, column 9 returns column out of range, message 32 without keyboard returns `Message has no inline buttons.`; with password support: `password: 123` returns `password must be a string.`, and the cached reply keyboard with `password: "x"` still returns `Button type "default" cannot be clicked...`; a real callback or callback_with_password click was not live-tested.

### 5.241 `get_bot_menu_button`

Get the menu button and command list of a bot private chat (`bots.getBotMenuButton` + `botInfo` commands; regular user accounts get `USER_BOT_REQUIRED` from `bots.getBotMenuButton`, in which case it automatically falls back to `users.getFullUser`'s `bot_info.menu_button`/`commands`).

- Parameters: `chat` (required, bot private chat id or `@username`, resolved like `get_messages`), `account_index` (optional)
- Returns: `{chat_id, title, username, type: "default"|"commands"|"web_app", text, url, commands: [{command, description, ephemeral?}], count, refresh_error?}`
- Notes: `type` mapping: `botMenuButtonDefault` → `default`; `botMenuButtonCommands` → `commands`; `botMenuButton{text,url}` with non-empty `url` → `web_app`; `botMenuButton{text,url}` with empty `url` but non-empty `text` → `commands` (custom `text` preserved); both empty → `default`. Empty `text` means the client's default "Menu" label; non-empty `url` means clicking opens a Web App/link; `command` in `commands` has no leading `/` (same as `get_bot_commands`, e.g. `"start"`); `ephemeral` is returned only when true. Commands come from local `botInfo->commands`; when empty/not initialized, `users.getFullUser` refreshes bot info, and on refresh failure local cache is used with `refresh_error` returned. Non-`USER_BOT_REQUIRED`/`BOT_METHOD_INVALID` errors from `bots.getBotMenuButton` (such as `FLOOD_WAIT`) are propagated.
- Errors: `chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Chat is not a bot: <chat>`, `Get bot menu button failed: <error type>`, `Loading bot menu button timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 5 @SpamBot `chat=178220800`): returned `{chat_id: "178220800", title: "Spam Info Bot", username: "SpamBot", type: "default", text: "", url: "", commands: [{command: "start", description: "check your account’s status"}], count: 1}`; a non-bot user returned `Chat is not a bot: <id>`.

### 5.242 `get_password_state`

Read the selected account's cloud password (2FA) state (`account.getPassword`); read-only.

- Parameters: `account_index` (optional, default active account)
- Returns: `{account_index, has_password, hint, has_recovery, has_secure_values, login_email_pattern, unconfirmed_pattern, pending_reset_date, outdated_client}` (`pending_reset_date` is a unix time, 0 when none)
- Notes: calls `account.getPassword`, adds `secure_random` to the local RNG and parses the result with `Core::ParseCloudPasswordState`; `has_secure_values` maps to `notEmptyPassport` (Passport secure values exist); does not require the cloud password.
- Errors: `Failed to load cloud password state: <error type>`, `Loading cloud password state timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live read-only test (2026-12-22, test instance accounts 10/0/5/1): all returned `has_password: true`, `has_secure_values: false`, `outdated_client: false`, `pending_reset_date: 0`; account 10 also returned `has_recovery: true`; accounts 5/1 returned masked `login_email_pattern` (`ex****************0@example.com` / `ex****************6@example.com`); `account_index=999` returned `No account with index 999.`.

### 5.243 `set_cloud_password`

Enable or change the cloud password (2FA) (`account.updatePasswordSettings` with a local SRP check).

- Parameters: `password` (required non-empty new cloud password), `current_password` (optional string; required when a cloud password is already set), `hint` (optional string, default empty), `account_index` (optional)
- Returns: `{updated: true, account_index, has_password: true, hint, has_recovery, has_secure_values, login_email_pattern, unconfirmed_pattern, pending_reset_date, outdated_client}`; when the server answers `EMAIL_UNCONFIRMED_<n>` the response also has `email_code_length: n`; if the final state refresh fails, `state_refresh_error` is added to the success response.
- Notes: calls `account.getPassword` first. When no cloud password is set, it sends `inputCheckPasswordEmpty` with `f_new_algo|f_new_password_hash|f_hint`. When a password is already set, `current_password` is required; it verifies it via `account.getPasswordSettings` (wrong password returns `PASSWORD_HASH_INVALID`, mapped to `Current password is incorrect.`), decrypts and re-encrypts an existing Passport secure secret (`f_new_secure_settings`) when present, reloads `account.getPassword` for a fresh SRP challenge, then sends `account.updatePasswordSettings(check, settings)`. The new digest is computed with `Core::ComputeCloudPasswordDigest` on `new_algo` from `account.getPassword`.
- Errors: `password is required and must be a non-empty string.`, `current_password must be a string.`, `hint must be a string.`, `current_password is required when a cloud password is already set.`, `Current password is incorrect.`, `Unsupported cloud password algorithm.`, `Failed to compute the cloud password check.`, `Failed to compute the new cloud password digest.`, `Failed to decrypt the existing secure secret; password was not changed.`, `Set cloud password failed: <error type>`, `Failed to load cloud password state: <error type>`, `Setting cloud password timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10): missing `password` returned `password is required and must be a non-empty string.`; `current_password="wrong-password-check"` returned `Current password is incorrect.` without changing the password; the successful enable/update path was not live-tested to avoid mutating test-account 2FA state.

### 5.244 `remove_cloud_password`

Disable the cloud password (2FA) (`account.updatePasswordSettings` with an SRP check; new algo/hash empty and hint cleared).

- Parameters: `current_password` (required non-empty string), `account_index` (optional)
- Returns: `{removed: true, account_index, has_password: false, hint: "", ...refreshed password state fields}`; if the final state refresh fails, `state_refresh_error` is added.
- Notes: calls `account.getPassword`; if no cloud password is set returns `No cloud password is set for this account.`; computes the SRP check locally from `current_password` and sends `account.updatePasswordSettings(check, settings)` with `f_new_algo|f_new_password_hash|f_hint`, `passwordKdfAlgoUnknown`, empty `new_password_hash` and empty `hint`.
- Errors: `current_password is required and must be a non-empty string.`, `No cloud password is set for this account.`, `Current password is incorrect.`, `Unsupported cloud password algorithm.`, `Failed to compute the cloud password check.`, `Remove cloud password failed: <error type>`, `Failed to load cloud password state: <error type>`, `Removing cloud password timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10): missing `current_password` returned `current_password is required and must be a non-empty string.`; wrong password returned `Current password is incorrect.` and the password state stayed unchanged; the successful removal path was not live-tested.

### 5.245 `set_cloud_password_email`

Set or change the cloud password recovery email (`account.updatePasswordSettings` with only `f_email`).

- Parameters: `email` (required non-empty string), `current_password` (optional string; required when a cloud password is already set), `account_index` (optional)
- Returns: `{updated: true, account_index, email, email_code_length, ...refreshed password state fields}` (`email_code_length` is 0 when no confirmation is needed, otherwise the `<n>` parsed from `EMAIL_UNCONFIRMED_<n>`; `state_refresh_error` is added if the final state refresh fails).
- Notes: calls `account.getPassword`; when a password is set, `current_password` is required and the SRP check is computed locally, otherwise `inputCheckPasswordEmpty` is sent; sends `account.updatePasswordSettings` with `f_email`, `passwordKdfAlgoUnknown`, empty hash/hint and the new email. The server may return `EMAIL_UNCONFIRMED_<n>` after sending the confirmation code; the call still returns `updated: true` with `email_code_length: n` and the refreshed state (use `confirm_cloud_password_email` with the received code).
- Errors: `email is required and must be a non-empty string.`, `current_password must be a string.`, `current_password is required when a cloud password is already set.`, `Current password is incorrect.`, `Unsupported cloud password algorithm.`, `Failed to compute the cloud password check.`, `Set cloud password email failed: <error type>`, `Failed to load cloud password state: <error type>`, `Setting cloud password email timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10): missing `email` returned `email is required and must be a non-empty string.`; wrong `current_password` returned `Current password is incorrect.` without changing state; the success/confirmation flow was not live-tested (needs mailbox access).

### 5.246 `confirm_cloud_password_email`

Confirm the cloud password recovery email with the code sent by Telegram (`account.confirmPasswordEmail`).

- Parameters: `code` (required non-empty string), `account_index` (optional)
- Returns: `{confirmed: true, account_index, ...refreshed password state fields}`; if the final state refresh fails, `state_refresh_error` is added.
- Notes: calls `account.confirmPasswordEmail(code)` and then reloads `account.getPassword`; `CODE_INVALID` is mapped to `Email confirmation code is incorrect.`.
- Errors: `code is required and must be a non-empty string.`, `Email confirmation code is incorrect.`, `Confirm cloud password email failed: <error type>`, `Confirming cloud password email timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10): missing `code` returned `code is required and must be a non-empty string.`; the confirmation flow was not live-tested.

### 5.247 `send_login_email_code`

Send a verification code to a new login email address (`account.sendVerifyEmailCode` with `emailVerifyPurposeLoginChange`); does not require the cloud password.

- Parameters: `email` (required non-empty string, trimmed), `account_index` (optional)
- Returns: `{sent: true, account_index, email, length, email_pattern}` (`length` is the verification code digit count, `email_pattern` comes from `account.sentEmailCode`)
- Notes: calls `account.sendVerifyEmailCode(MTP_emailVerifyPurposeLoginChange(), MTP_string(email))`; the code is sent to the new address and confirmed with `verify_login_email`; the login email does not change until verification succeeds.
- Errors: `email is required and must be a non-empty string.`, `Send login email code failed: <error type>` (server error types are preserved, e.g. `EMAIL_INVALID`, `EMAIL_NOT_ALLOWED`, `EMAIL_HASH_EXPIRED`, `FLOOD_WAIT_<n>`), `Sending login email code timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.248 `verify_login_email`

Confirm a new login email address with the code sent by `send_login_email_code` (`account.verifyEmail` with `emailVerifyPurposeLoginChange`); does not require the cloud password.

- Parameters: `code` (required non-empty string, trimmed), `account_index` (optional)
- Returns: `{verified: true, account_index, relogin_required, email?, email_pattern?, code_length?, ...refreshed password state fields}` (the refreshed state includes `login_email_pattern`; `relogin_required` is `false` for `account.emailVerified` and `true` for `account.emailVerifiedLogin`, in which case `email_pattern`/`code_length` are extracted from its `sent_code` when it is `auth.sentCodeTypeEmailCode`; if the final state refresh fails, `state_refresh_error` is added)
- Notes: calls `account.verifyEmail(MTP_emailVerifyPurposeLoginChange(), MTP_emailVerificationCode(MTP_string(code)))`, then reloads `account.getPassword` and returns the password state; `account.emailVerifiedLogin` is also treated as success with `relogin_required: true`.
- Errors: `code is required and must be a non-empty string.`, `Email confirmation code is incorrect.` (mapped from `CODE_INVALID`), `Verify login email failed: <error type>` (e.g. `EMAIL_HASH_EXPIRED`, `FLOOD_WAIT_<n>`), `Verifying login email timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.

### 5.249 `get_message_replies`

Read replies to a message (`messages.getReplies`) in any chat.

- Parameters: `chat` (required), `message_id` (required), `limit` (optional, 1–100, default 20), `before_id` (optional pagination cursor, default 0), `account_index` (optional)
- Returns: `{chat_id, message_id, channel_post, messages, count, total, limit}`; for broadcast channel posts also `discussion_chat_id` and `discussion_root_id`.
- Notes: for broadcast channel posts it first calls `messages.getDiscussionMessage` and then reads replies in the linked discussion group; for users, basic groups, supergroups and non-broadcast channels it calls `messages.getReplies` directly on the peer. Returned messages are processed into the local cache and serialized like `get_messages` (including `reply_markup` sync).
- Errors: `chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Failed to load replies: <error type>`, `Discussion message was not found.`, `Discussion peer was not found.`, `Loading replies timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): channel post `500000000000001` message 2 returned `{channel_post: true, discussion_chat_id: "500000000000002", discussion_root_id: 2, count: 1, total: 1, messages: [{message_id: 4, text: "MCP comment from account 0", ...}]}`; the discussion group message 2 returned `channel_post: false` with the same 1 reply; an unknown chat returned `Chat not found in the loaded chat list: 999999999`.

### 5.250 `resolve_username`

Resolve a public `@username` or `t.me` link to a chat/user (`contacts.resolveUsername`); read-only.

- Parameters: `username` (required; `@name`, raw username or t.me/telegram.me/telegram.dog link; the backend also accepts `chat` as an alias), `account_index` (optional)
- Returns: `{resolved: true, query, peer_id, chat_id, type, title, name, username, about, verified, premium, bot, is_self, ...}`; for users also `user_id`, `is_contact`, `phone`; for channels/supergroups also `broadcast`, `megagroup`, `forum`, `is_public`, `am_in`, `am_creator`, `members_count_known`, `members_count?`, `usernames`.
- Notes: calls `contacts.resolveUsername` and processes returned users/chats into the local cache, so later chat-based tools can find the peer without it being in the chat list before.
- Errors: `username is required and must be a non-empty string.`, `Invalid username: <input>`, `Failed to resolve username: <error type>` (e.g. `USERNAME_NOT_OCCUPIED`), `Resolving username timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 5 `@SpamBot` returned bot user `178220800` "Spam Info Bot" (`verified: true`); account 0 `https://t.me/telegram` returned channel `500000000000003` "Telegram News" (`broadcast: true`, `is_public: true`, `usernames: ["telegram"]`); a nonexistent username returned `Failed to resolve username: USERNAME_NOT_OCCUPIED`; `!!!` returned `Invalid username: !!!`.

### 5.251 `get_chat_invite_info`

Preview a chat invite link or hash (`messages.checkChatInvite`) without joining; read-only.

- Parameters: `link` (required; `t.me/+hash`, `t.me/joinchat/hash`, `tg://join?invite=hash` or a raw hash), `account_index` (optional)
- Returns: `{checked: true, hash, already_member, ...}`; when not a member: `title, about, type (channel|group), channel, broadcast, megagroup, public, request_needed, verified, scam, fake, participants_count, subscription_required?, photo_id?, participants?`; when already a member/peek: `chat_id, type, title, username, members_count?, about, verified, premium, bot, is_self, broadcast, megagroup, forum, is_public, am_in, am_creator` (peek also `peek: true, expires`).
- Errors: `link is required and must be a non-empty string.`, `Invalid invite link or hash: <input>`, `Check invite link failed: <error type>` (e.g. `INVITE_HASH_EXPIRED`, `INVITE_HASH_INVALID`), `Checking invite link timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): exported a temporary link on account 10 channel `500000000000001` (then deleted it); account 0 preview returned `{title: "Test Discussion Channel 10", type: "channel", broadcast: true, channel: true, participants_count: 1, already_member: false}`; account 10 returned `{already_member: true, chat_id: "500000000000001", am_creator: true, members_count: 1}`; a raw hash and `+hash` link also worked; `https://t.me/+invalidhash123456` returned `Check invite link failed: INVITE_HASH_EXPIRED`; `@telegram` returned `Invalid invite link or hash: @telegram`.

### 5.252 `send_story_reaction`

React to a story (`stories.sendReaction`).

- Parameters: `chat` (required, story owner), `story_id` (required), `emoji` or `custom_emoji_id` (provide exactly one), `add_to_recent` (optional bool, default false), `account_index` (optional)
- Returns: `{chat_id, story_id, reacted: true, add_to_recent, emoji?|custom_emoji_id?}`
- Notes: calls `stories.sendReaction`, applies the returned updates and updates the local story's sent reaction when the story is cached; paid reactions are rejected.
- Errors: `chat is required and must be a non-empty string.`, `story_id` range errors, `emoji or custom_emoji_id is required.`, `Provide either emoji or custom_emoji_id, not both.`, `emoji must be a non-empty string.`, `custom_emoji_id must be a positive integer or numeric string.`, `Paid reactions are not supported.`, `Chat not found in the loaded chat list: ...`, `Send story reaction failed: <error type>` (e.g. `STORIES_NEVER_CREATED`), `Sending story reaction timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): validation errors verified (missing reaction, both emoji and custom_emoji_id, invalid custom_emoji_id); a nonexistent story on channel `500000000000001` returned `Send story reaction failed: STORIES_NEVER_CREATED`; the success path was not live-tested (no active story / weekly story quota exhausted).

### 5.253 `get_chat_notify_settings`

Read per-chat notification settings (`account.getNotifySettings`).

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `{chat_id, muted, mute_until, muted_forever, show_previews, silent, sound: {type: default|none|local|ringtone, title?/data?/id?}, stories_muted, stories_hide_sender, stories_sound?}`
- Notes: requests `account.getNotifySettings(inputNotifyPeer(peer))` and applies the result to the local `NotifySettings` cache; `muted` is `mute_until > now`; `mute_until` is returned as 0 when not muted; `muted_forever` is true when muted with `mute_until >= 2147483647`; default `sound` is `{type: "default"}` when the server omits it.
- Errors: `chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Failed to load notification settings: <error type>`, `Loading notification settings timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 10 channel `500000000000001` and group `500000000000002`, and account 5 @SpamBot all returned `{muted: false, mute_until: 0, muted_forever: false, show_previews: true, silent: false, sound: {type: "default"}, stories_muted: false, stories_hide_sender: false}`.

### 5.254 `resolve_phone`

Resolve a phone number to a Telegram user (`contacts.resolvePhone`); read-only.

- Parameters: `phone` (required; international format with or without `+`, spaces, dashes and parentheses are stripped; the backend also accepts `query` as an alias), `account_index` (optional)
- Returns: `{resolved: true, query, normalized_phone, peer_id, chat_id, type, title, name, username, about, verified, premium, bot, is_self, user_id, is_contact, phone}` (same peer fields as `resolve_username`; `normalized_phone` is the digit string sent to Telegram)
- Notes: strips all characters except digits, spaces, `-`, `(`, `)` and `+`, then sends the digits to `contacts.resolvePhone`; returned users/chats are processed into the local cache.
- Errors: `phone is required and must be a non-empty string.`, `Invalid phone number: <input>`, `Failed to resolve phone: <error type>` (e.g. `PHONE_NOT_OCCUPIED`, `PHONE_NUMBER_INVALID`), `Phone number not found: <input>`, `Resolving phone timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 5 `+1 555-0100` and account 0 `15555550100` resolved account 10 user `1000000010` "Test User 10" (`normalized_phone: "15555550100"`; `phone` was empty due to the user's phone privacy); `abc`/`+` returned `Invalid phone number: ...`; `19999999999` returned `Failed to resolve phone: PHONE_NOT_OCCUPIED`; missing `phone` returned the required error.

### 5.255 `get_peer_settings`

Read action/bar settings for a chat (`messages.getPeerSettings`); read-only.

- Parameters: `chat` (required), `account_index` (optional)
- Returns: `{chat_id, report_spam, add_contact, block_contact, share_contact, need_contacts_exception, report_geo, autoarchived, invite_members, request_chat_broadcast, business_bot_paused, business_bot_can_reply, spam, ...optional fields}`; optional fields returned when present: `geo_distance`, `request_chat_title`, `request_chat_date`, `business_bot_id`, `business_bot_manage_url`, `charge_paid_message_stars`, `phone_country`, `registration_month`, `name_change_date`, `photo_change_date`, `bot_inviter_id`, `bot_owner_id`.
- Errors: `chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Failed to load peer settings: <error type>`, `Loading peer settings timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 5 @SpamBot returned `need_contacts_exception: true` with other flags false; account 10 channel `500000000000001` returned all flags false; unknown chat / missing chat errors verified.

### 5.256 `check_username`

Check whether a username is available (`account.checkUsername`, or `channels.checkUsername` when `chat` is provided); read-only.

- Parameters: `username` (required; `@name`, raw username or `t.me/name` link), `chat` (optional channel/supergroup; omit to check the current account's username), `account_index` (optional)
- Returns: `{checked: true, available, username, target: "account"|"channel", chat_id?}`
- Notes: calls `channels.checkUsername` for a channel/supergroup or `account.checkUsername` for the current account; `available` is the server boolean (true means free). Server-side invalid/reserved names (e.g. `USERNAME_INVALID`) are returned as errors; occupied normal usernames return `available: false`.
- Errors: `username is required and must be a non-empty string.`, `Invalid username: <input>`, `chat must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `chat must be a channel or supergroup.`, `Check username failed: <error type>` (e.g. `USERNAME_INVALID`, `CHAT_ADMIN_REQUIRED`), `Checking username timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 5 `test_channel_username` returned `{available: true, target: "account"}`; `durov`/`spambot` returned `available: false`; `telegram`/`ab` returned `Check username failed: USERNAME_INVALID`; channel `500000000000001` (account 10) with `test_channel_username` returned `{available: true, target: "channel", chat_id: "500000000000001"}`; @SpamBot chat returned `chat must be a channel or supergroup.`; `!!!` returned `Invalid username: !!!`.

### 5.257 `get_web_page_preview`

Preview a URL or text containing links (`messages.getWebPagePreview`); read-only.

- Parameters: `url` (required; URL or message text containing a link; the backend also accepts `text` as an alias), `account_index` (optional)
- Returns: `{url, found, ...}`; when found: `id, page_url, display_url, type?, site_name?, title?, description?, author?, duration?, has_large_media?, embed_url?, embed_type?, photo_id?/photo_width?/photo_height?, document_id?/file_name?/size?/mime?`; `pending: true` + `date` for `webPagePending`; `empty: true` for `webPageEmpty`; `not_modified: true` for `webPageNotModified`.
- Errors: `url is required and must be a non-empty string.`, `Get web page preview failed: <error type>`, `Loading web page preview timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 5 `https://telegram.org` returned `{found: true, title: "Telegram – a new era of messaging", site_name: "Telegram", description: "Fast. Secure. Powerful.", display_url: "telegram.org", type: "article", photo_id: "5829059142767808698", photo_width: 256, photo_height: 256}`; account 0 `https://example.com` returned `{found: false, empty: true, page_url: "https://example.com/"}`; `no link here` returned `{found: false}`; missing `url` returned the required error.

### 5.258 `get_bot_info`

Get information about a bot user (`bots.getBotInfo` + `users.getFullUser` fallback); read-only.

- Parameters: `chat` (required bot private chat id or `@username`), `lang_code` (optional string, default empty), `account_index` (optional)
- Returns: `{chat_id, user_id, title, name, username, verified, premium, bot: true, about, description, commands: [{command, description, ephemeral?}], count, menu_button: {type, text, url}, privacy_policy_url, has_preview_medias, description_photo_id?, description_document_id?, lang_code, bots_info_error?}`
- Notes: first requests `users.getFullUser` and applies `bot_info` to the local user; then requests `bots.getBotInfo` with `f_bot` and `lang_code`; regular user accounts get `BOT_INVALID` from `bots.getBotInfo`, in which case the response falls back to the full-user bot info (`about` from the user, `description`, `commands`, `menu_button`, `privacy_policy_url`, media ids) and includes `bots_info_error`.
- Errors: `chat is required and must be a non-empty string.`, `lang_code must be a string.`, `Chat not found in the loaded chat list: ...`, `Chat is not a bot: <chat>`, `Get bot info failed: <error type>`, `Loading bot info timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 5 @SpamBot returned description "Hello! I’m Telegram’s official Spam Info Bot...", commands `[{command: "start", description: "check your account’s status"}]`, menu_button `{type: "default", text: "", url: ""}`, `bots_info_error: "BOT_INVALID"`; `lang_code: "zh-hans"` also returned the fallback info; chat `777000` returned `Chat is not a bot: 777000`; unknown/missing chat errors verified.

### 5.259 `get_channel_recommendations`

Get recommended/similar channels (`channels.getChannelRecommendations`); read-only.

- Parameters: `chat` (optional channel/supergroup; omit for global recommendations), `account_index` (optional)
- Returns: `{chat_id?, recommendations: [{chat_id, type, title, username, members_count?, about, verified, premium, broadcast, megagroup, forum, is_public, am_in, am_creator}], count, total}`
- Errors: `chat must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `chat must be a channel or supergroup.`, `Get channel recommendations failed: <error type>` (e.g. `PREMIUM_ACCOUNT_REQUIRED`), `Loading channel recommendations timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 10 channel `500000000000001` and account 0 global both returned `{count: 0, total: 0, recommendations: []}` (no Premium error on non-Premium accounts); @SpamBot returned `chat must be a channel or supergroup.`; non-string `chat` and unknown chat errors verified; non-empty recommendations were not live-tested.

### 5.260 `get_available_effects`

List available message effects (`messages.getAvailableEffects`); read-only.

- Parameters: `hash` (optional integer, default 0, cache hash), `account_index` (optional)
- Returns: `{hash, effects: [{id, emoticon, premium_required, effect_sticker_id, static_icon_id?, effect_animation_id?}], count, not_modified?}`
- Notes: requests `messages.getAvailableEffects(hash)`, processes returned effect documents into the local cache; `id` is the value accepted by the `effect` parameter of send tools; `not_modified: true` is returned for `messages.availableEffectsNotModified`.
- Errors: `Get available effects failed: <error type>`, `Loading available effects timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): accounts 5 and 10 both returned `count: 697` effects; first item `{id: "5107584321108051014", emoticon: "👍", premium_required: false, effect_sticker_id: "5181593617004757506", static_icon_id: "4988077362902991652", effect_animation_id: "5107584321108051014"}`; `hash: "abc"` returned `hash must be an integer`.

### 5.261 `send_story_to_chat`

Send a story as media into a chat (`messages.sendMedia` with `inputMediaStory`); story mention/reply.

- Parameters: `chat` (required target chat), `story_chat` (required story owner chat id or `@username`), `story_id` (required), `caption` (optional; with `parse_mode`/`entities`), `reply_to_id`, `silent`, `schedule_date`, `noforwards`, `invert_media`, `send_as`, `effect`, `account_index`
- Returns: `{chat_id, sent: true, kind: "story", story_chat_id, story_id, send_id?, message_id?, scheduled?, schedule_date?}`; when the server response is not confirmed within 12 seconds: `{chat_id, sent: false, queued: true, confirmed: false, kind: "story", story_chat_id, story_id, ...}`.
- Notes: resolves both chats from the loaded chat list, builds `Api::SendAction` + `Api::PrepareSendMedia` with `MTP_inputMediaStory(storyPeer->input(), story_id)`, supports rich caption entities and all common send options; uses `SendTracker` (`kind: "story"`).
- Errors: `chat is required and must be a non-empty string.`, `story_chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Story chat not found in the loaded chat list: ...`, `caption must be a string.`, `caption is too long ...`, `Send failed: <error type>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, accounts 9/10): missing `story_chat` returned `story_chat is required and must be a non-empty string.`; `story_id=0` returned `story_id must be an integer in range 1..2147483647`; unknown story returned `Send failed: STORIES_NEVER_CREATED` (channel story) / `Send failed: STORY_ID_INVALID` (user story); unknown `story_chat` returned `Story chat not found in the loaded chat list: 999999999`; calling with a temporary contacts-only story from account 9 (`story_id=3`) returned `Send failed: STORY_PUBLIC_MISSING` (contacts-only stories cannot be sent as story media), and the temporary story was deleted; the public-story success path was not live-tested because account 9 then exhausted its weekly story quota.

### 5.262 `transcribe_voice`

Transcribe a voice message or video note to text (`messages.transcribeAudio`).

- Parameters: `chat` (required), `message_id` (required, voice/video note message id), `account_index` (optional)
- Returns: `{chat_id, message_id, pending, transcription_id, text, trial_remains_num?, trial_remains_until_date?}`
- Notes: `pending: true` means the server is still transcribing; call again later to check the result. `transcription_id` is a decimal string; `trial_remains_num` / `trial_remains_until_date` are included only when returned by the server.
- Errors: `chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Transcribe voice failed: <error type>` (e.g. `MSG_VOICE_TOO_LONG`), `Transcribing voice message timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): after sending a 2-second OGG voice message in the test group (message_id 19), calling returned `Transcribe voice failed: PREMIUM_ACCOUNT_REQUIRED` (all test accounts are non-Premium, so the successful transcription path was not live-tested); a nonexistent message returned `Transcribe voice failed: MSG_ID_INVALID`; missing `message_id` returned `message_id must be an integer in range 1..2147483647`.

### 5.263 `get_admined_public_channels`

List public channels/supergroups owned or administered by the current account (`channels.getAdminedPublicChannels`); read-only.

- Parameters: `by_location` (optional bool, default false, TL `by_location`), `check_limit` (optional bool, default false, TL `check_limit`), `account_index` (optional)
- Returns: `{channels: [{chat_id, type, title, username, members_count?, about, verified, premium, broadcast, megagroup, forum, is_public, am_in, am_creator, usernames}], count, total}`
- Errors: `by_location must be a boolean`, `check_limit must be a boolean`, `Get admined public channels failed: <error type>`, `Loading admined public channels timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): accounts 0/5/10 with no public channels returned `{channels: [], count: 0, total: 0}`; after creating a temporary public channel and setting username `test_channel_username` it returned `{channels: [{chat_id: "500000000000004", title: "Test Public Channel 10", username: "test_channel_username", usernames: ["test_channel_username"], members_count: 1, broadcast: true, megagroup: false, is_public: true, am_in: true, am_creator: true, ...}], count: 1, total: 1}`, and the temporary channel was deleted; `by_location: true, check_limit: true` returned an empty list in the live test (server behavior); `by_location: "yes"` returned `by_location must be a boolean`.

### 5.264 `report_messages`

Report one or more messages to Telegram moderators (`messages.report`); write operation.

- Parameters: `chat` (required), `message_ids` (required, 1-100 positive integers), `option` (optional base64 string; omit on the first call to fetch the option list, then pass back the `option` from `choose_option`), `comment` (optional string), `account_index` (optional)
- Returns: `{chat_id, message_ids, result, ...}`: for `result: "choose_option"` includes `title` and `options: [{option (base64), text}]`; for `result: "add_comment"` includes `optional` and `option (base64)`; for `result: "reported"` includes `reported: true`.
- Errors: `chat is required and must be a non-empty string.`, `message_ids is required and must be an array of positive integers.`, `message_ids must contain between 1 and 100 ids.`, `message_ids must contain positive integers.`, `option must be a string.`, `comment must be a string.`, `comment is too long ...`, `Chat not found in the loaded chat list: ...`, `Report failed: <error type>`, `Reporting messages timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22): no report-related live calls were made per user request; only mock tests and the build were verified.

### 5.265 `report_spam`

Report a chat/user or channel messages as spam. Without `message_ids` calls `messages.reportSpam(peer)`; with `message_ids` requires a channel/supergroup `chat` and `sender` and calls `channels.reportSpam(channel, sender, ids)`.

- Parameters: `chat` (required), `sender` (optional user id or `@username`; required with `message_ids`), `message_ids` (optional 1-100 positive integers for channel spam reporting), `account_index` (optional)
- Returns: `{chat_id, mode, reported}` (`mode: "messages"` or `"channel"`); channel mode also includes `sender_id` and `message_ids`.
- Errors: `chat is required and must be a non-empty string.`, `chat must be a channel or supergroup when message_ids are provided.`, `sender is required when message_ids are provided.`, `Sender chat not found in the loaded chat list: ...`, `sender must be a user.`, `Chat not found in the loaded chat list: ...`, `Report spam failed: <error type>`, `Reporting spam timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22): no report-related live calls were made per user request; only mock tests and the build were verified.

### 5.266 `send_external_media`

Send a photo or document by remote URL (`messages.sendMedia` with `inputMediaPhotoExternal` / `inputMediaDocumentExternal`).

- Parameters: `chat` (required), `url` (required, http:// or https://), `kind` (optional, `photo` default / `document`), `caption` (optional; with `parse_mode`/`entities`), `spoiler`, `ttl_seconds`, `reply_to_id`, `silent`, `schedule_date`, `noforwards`, `invert_media`, `send_as`, `effect`, `account_index`
- Returns: `{chat_id, sent: true, kind, send_id?, message_id?, scheduled?, schedule_date?}`; when not confirmed within 12 seconds returns `{chat_id, sent: false, queued: true, confirmed: false, kind, ...}`.
- Notes: uses `SendTracker` (kind `photo` / `document`); `ttl_seconds > 0` sets the TL `ttl_seconds` flag; `spoiler` is written to the media flags.
- Errors: `chat is required and must be a non-empty string.`, `url is required and must be a non-empty string.`, `url must start with http:// or https://.`, `kind must be "photo" or "document".`, `caption must be a string.`, `caption is too long ...`, `Chat not found in the loaded chat list: ...`, `Send failed: <error type>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10 test group): `https://telegram.org/img/t_logo.png` as `kind: "photo"` (caption "MCP external photo") and `kind: "document"` (caption "MCP external doc" + `spoiler` + `noforwards`) both returned `{sent: true, kind: ...}` and the messages landed (message_id 14/15, `has_media: true`); missing `url`, `ftp://` URL and invalid `kind` (`video`/number) returned the matching validation errors; test messages were deleted.

### 5.267 `send_live_location`

Send a live location message (`messages.sendMedia` with `inputMediaGeoLive`).

- Parameters: `chat`, `latitude` (-90..90), `longitude` (-180..180) required; `period` (optional, 60-86400 seconds, default 900), `heading` (optional, 0-359), `proximity_notification_radius` (optional, 0-100000 meters), `reply_to_id`, `silent`, `schedule_date`, `noforwards`, `send_as`, `effect`, `account_index`
- Returns: `{chat_id, sent: true, kind: "geo_live", period, heading?, proximity_notification_radius?, send_id?, message_id?, scheduled?, schedule_date?}`; when not confirmed within 12 seconds returns `{chat_id, sent: false, queued: true, confirmed: false, kind: "geo_live", period, ...}`.
- Notes: uses `SendTracker` (kind `geo_live`).
- Errors: `chat is required and must be a non-empty string.`, `latitude and longitude are required numbers.`, `Chat not found in the loaded chat list: ...`, `Send failed: <error type>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10 test group): `latitude=55.7558, longitude=37.6173, period=60, heading=90, proximity_notification_radius=500, noforwards=true` returned `{sent: true, kind: "geo_live", period: 60, heading: 90, proximity_notification_radius: 500}` and the message landed (message_id 16, `get_media_info` returned `media.type: "location"`); missing coordinates, `period=10` and `latitude=95` returned the matching validation errors.

### 5.268 `stop_live_location`

Stop a previously sent live location (`messages.editMessage` with `inputMediaGeoLive(stopped=true)`).

- Parameters: `chat`, `message_id` required; `latitude`/`longitude` (optional, when both provided they form the `inputGeoPoint`, otherwise `inputGeoPointEmpty` is sent), `account_index` (optional)
- Returns: `{chat_id, message_id, stopped: true}`
- Errors: `chat is required and must be a non-empty string.`, `message_id must be an integer in range 1..2147483647`, `latitude and longitude must be provided together as numbers.`, `Chat not found in the loaded chat list: ...`, `Stop live location failed: <error type>`, `Stopping live location timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10 test group): calling on freshly sent live location messages (message_id 17/18) returned `{chat_id, message_id, stopped: true}`, covering both explicit latitude/longitude and omitted coordinates (`inputGeoPointEmpty`); an expired old message (message_id 16) returned `Stop live location failed: MESSAGE_EDIT_TIME_EXPIRED`; a nonexistent message returned `MESSAGE_ID_INVALID`; missing/zero `message_id` returned `message_id must be an integer in range 1..2147483647` (fixed `ParseInt` defaulting to 0 which was accepted and triggered an `_type != 0` crash); providing only one of latitude/longitude returned `latitude and longitude must be provided together as numbers.`.

### 5.269 `set_chat_notify_settings`

Update per-chat notification settings (`account.updateNotifySettings`). Fetches the current settings first, merges the provided fields, submits, then re-fetches and refreshes the local cache.

- Parameters: `chat` (required), `show_previews?` (bool), `silent?` (bool), `mute_until?` (0..2147483647 Unix timestamp; 0 = unmute, 2147483647 = forever), `sound?` (`"default"`/`"none"` or `{type: default|none|local|ringtone, title?, data?, id?}`), `stories_muted?`, `stories_hide_sender?`, `stories_sound?`, `account_index?`
- Returns: `{updated: true, ...refreshed state fields matching get_chat_notify_settings}`; when the refresh fails returns `{updated: true, chat_id, state_refresh_error}`
- Errors: `chat is required and must be a non-empty string.`, `sound must be "default", "none" or an object with type.`, `local sound requires a non-empty data string.`, `ringtone sound requires a positive id.`, `sound.type must be one of: default, none, local, ringtone.`, `Chat not found in the loaded chat list: ...`, `Failed to load notification settings: <TYPE>`, `Update notification settings failed: <TYPE>`, `Updating notification settings timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10 test group `500000000000002`): `set_chat_notify_settings(show_previews=false, mute_until=1797960000, sound="none", stories_muted=true, stories_hide_sender=true)` returned `{updated: true, muted: true, mute_until: 1797960000, show_previews: false, sound: {type: "none"}, stories_muted: true, stories_hide_sender: true, ...}` and `get_chat_notify_settings` matched; restoring defaults worked. `silent=true` returned `silent: false` from the server (the server did not persist the silent field). Validation errors verified; fixed a crash where validation paths called an emptied `done` after `std::move(done)`.

### 5.270 `get_faved_stickers`

List favorite stickers (`messages.getFavedStickers`); read-only.

- Parameters: `limit?` (1-200, default 50), `offset?` (default 0), `account_index?`
- Returns: `{stickers: [{index, document_id, emoji?, format?, width?, height?}], count, total, packs: [{emoticon, documents}], hash, offset, limit, not_modified?}`
- Errors: `limit must be an integer in range 1..200`, `offset must be an integer in range 0..1000000`, `Failed to load faved stickers: <TYPE>`, `Loading faved stickers timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): initially returned `{stickers: [], count: 0, total: 0, packs: [], hash: "0"}`; after faving the `HotCherry` sticker (document_id `1391391008142393345`) returned 1 sticker and 2 packs; unfaving restored it to empty.

### 5.271 `get_recent_stickers`

List recently used stickers (`messages.getRecentStickers`); read-only.

- Parameters: `limit?` (1-200, default 50), `offset?` (default 0), `attached?` (bool, default false, TL `attached`), `account_index?`
- Returns: `{stickers, dates?, count, total, packs, hash, offset, limit, attached, not_modified?}`
- Errors: `limit`/`offset`/`attached` validation, `Failed to load recent stickers: <TYPE>`, `Loading recent stickers timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{stickers: [], dates: [], count: 0, total: 0, packs: [], hash: "0", attached: false}`.

### 5.272 `fave_sticker`

Add or remove a sticker from favorites (`messages.faveSticker`).

- Parameters: `document_id` (required, cached sticker document id), `unfave?` (bool, default false), `account_index?`
- Returns: `{updated: true, document_id, faved, toggled}` (refreshes the local favorites list when removing)
- Errors: `document_id must be a positive integer or numeric string.`, `Document not found in local cache: <id>`, `Document is not a sticker: <id>`, `Fave sticker failed: <TYPE>`, `Faving sticker timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): `fave_sticker(document_id="1391391008142393345")` returned `{updated: true, faved: true, toggled: true}`, `get_faved_stickers` showed it, and `unfave: true` restored it to empty.

### 5.273 `toggle_sticker_set`

Install, uninstall, archive or unarchive a sticker set (`messages.toggleStickerSets`).

- Parameters: `set` (required, short name or cached numeric id), `uninstall?`, `archive?`, `unarchive?` (at most one true; none means install), `account_index?`
- Returns: `{updated: true, set, action: "install"|"uninstall"|"archive"|"unarchive", toggled}`
- Errors: `set is required and must be a non-empty string.`, `Provide only one of uninstall, archive or unarchive.`, `Sticker set not found in local cache: <id>. Call get_sticker_set first.`, `Toggle sticker set failed: <TYPE>`, `Toggling sticker set timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): `toggle_sticker_set(set="HotCherry", archive=true)` and `unarchive=true` both returned `{updated: true, action: "archive"/"unarchive", toggled: true}`; both flags returned `Provide only one of uninstall, archive or unarchive.`; an unknown set returned `Toggle sticker set failed: STICKERSET_INVALID`.

### 5.274 `save_gif`

Save or unsave a GIF (`messages.saveGif`).

- Parameters: `document_id` (required, cached GIF document id), `unsave?` (bool, default false), `account_index?`
- Returns: `{updated: true, document_id, saved, toggled}`
- Errors: `document_id must be a positive integer or numeric string.`, `Document not found in local cache: <id>`, `Document is not a GIF: <id>`, `Save GIF failed: <TYPE>`, `Saving GIF timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): saving the @gif animation (document_id `5849514791638402784`) returned `{updated: true, saved: true, toggled: true}`, `get_saved_gifs` showed it, and `unsave: true` restored it to empty; a non-GIF document returned `Document is not a GIF: 1`.

### 5.275 `get_inline_bot_results`

Query an inline bot (`messages.getInlineBotResults`); read-only.

- Parameters: `bot` (required, `@username` or cached chat id; resolved by username if not cached), `query?` (string, may be empty), `offset?` (pagination string), `chat?` (optional context chat, defaults to current account), `account_index?`
- Returns: `{bot_id, bot_username, query, offset, chat_id?, query_id, gallery, cache_time, next_offset?, switch_pm?: {text, start_param}, switch_webview?: {text, url}, results: [{id, type, title?, description?, url?, thumb?, content?, photo_id?, document_id?, send_message: {type, message?, ...}}], count, users}`
- Errors: `bot is required and must be a non-empty string.`, `query is required and must be a string.`, `offset must be a string.`, `Chat not found in the loaded chat list: ...`, `Bot not found in the loaded chat list: ...`, `Chat is not a bot: <bot>`, `Failed to resolve username: <TYPE>`, `Get inline bot results failed: <TYPE>`, `Loading inline bot results timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `get_inline_bot_results(bot="@gif", query="hello")` resolved bot `140267078` (@gif) and returned 50 results (`query_id: "7933501941256135180"`, `next_offset: "50"`, `gallery: true`; first item `type: "gif"`, `document_id: "5849514791638402784"`, `send_message.type: "media_auto"`); missing `bot` and non-string `query` errors verified.

### 5.276 `send_inline_bot_result`

Send an inline bot result into a chat (`messages.sendInlineBotResult`).

- Parameters: `chat`, `query_id`, `result_id` required (the latter two from `get_inline_bot_results`); `reply_to_id?`, `silent?`, `schedule_date?`, `hide_via?`, `send_as?`, `account_index?`
- Returns: `{chat_id, sent: true, kind: "inline", query_id, result_id, send_id?, message_id?, scheduled?, schedule_date?}`; when not confirmed within 12 seconds returns the queued variant.
- Errors: `chat is required and must be a non-empty string.`, `query_id must be a positive integer or numeric string.`, `result_id is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Send failed: <TYPE>`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10): sending with the above `query_id` and first `result_id` returned `{sent: true, kind: "inline", query_id: "7933501941256135180", result_id: "gif5849514791638402784"}` and landed as an animation message (message_id 31, deleted).

### 5.277 `get_left_channels`

List channels/supergroups the account has left (`channels.getLeftChannels`); read-only.

- Parameters: `offset?` (default 0), `account_index?`
- Returns: `{channels: [...], count, total, offset, takeout: true, finish_error?}`
- Notes: opens a temporary takeout session following tdesktop's export flow: calls `account.initTakeoutSession(message_megagroups|message_channels)` on the export DC (`ShiftDcId(0, kExportDcShift)`) to get a `takeout_id`, wraps `channels.getLeftChannels(offset)` in `invokeWithTakeout`, then finishes with `invokeWithTakeout(account.finishTakeoutSession(success))`; failed or timed-out requests also send `finishTakeoutSession(flags=0)`. Successful responses include `takeout: true`; if finishing fails a `finish_error` field is added.
- Errors: `offset` validation, `Get left channels failed: <TYPE>` (e.g. `TAKEOUT_INIT_DELAY_86400`: a takeout session can only be initialized once per account every 24 hours, the server returns the remaining seconds), `Loading left channels timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-23, v0.56.0): account 0 returned `{channels: [], count: 0, total: 0, offset: 0, takeout: true}` (takeout flow succeeded); account 10 returned `Get left channels failed: TAKEOUT_INIT_DELAY_86357` because it had initialized a takeout session recently (about 24-hour cooldown). Later, after account 10's cooldown expired, the first call succeeded (`takeout: true`, empty list) and an immediate second call returned `Get left channels failed: TAKEOUT_INIT_DELAY_85486`, showing that each successful takeout init re-arms an about 24-hour cooldown for the same account. Account 0 was then also called successfully once (dashboard live verification) and entered the same about 24-hour cooldown.

### 5.278 `get_contact_statuses`

Get online statuses of contacts (`contacts.getStatuses`); read-only.

- Parameters: `account_index?`
- Returns: `{statuses: [{user_id, name?, username?, status: "online"|"offline"|"recently"|"last_week"|"last_month"|"empty", expires?, was_online?, by_me?}], count}`
- Errors: `Get contact statuses failed: <TYPE>`, `Loading contact statuses timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned 2 contacts `contact-2` (user_id 1000000012, `offline`, `was_online`) and `contact-1` (1000000011, `offline`).

### 5.279 `get_top_reactions`

List top reactions (`messages.getTopReactions`); read-only.

- Parameters: `limit?` (1-100, default 100), `account_index?`
- Returns: `{reactions: [{type: "emoji"|"custom_emoji"|"paid"|"empty", emoji?, custom_emoji_id?}], count, hash, not_modified?}`
- Errors: `limit` validation, `Get top reactions failed: <TYPE>`, `Loading top reactions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `limit=20` returned 20 top reactions (❤/👍/👎/🔥/🥰...), `hash: "2129208310029305052"`.

### 5.280 `get_recent_reactions`

List recently used reactions (`messages.getRecentReactions`); read-only.

- Parameters: `limit?` (1-100, default 100), `account_index?`
- Returns: `{reactions: [{type, emoji?, custom_emoji_id?}], count, hash, not_modified?}`
- Errors: `limit` validation, `Get recent reactions failed: <TYPE>`, `Loading recent reactions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{reactions: [], count: 0, hash: "0"}`.

### 5.281 `set_default_reaction`

Set the default reaction (`messages.setDefaultReaction`).

- Parameters: `emoji?` or `custom_emoji_id?` (exactly one of them), `account_index?`
- Returns: `{updated: true, emoji?/custom_emoji_id?, toggled}`
- Errors: `Provide either emoji or custom_emoji_id, not both.`, `emoji or custom_emoji_id is required.`, `emoji must be a non-empty string.`, `custom_emoji_id must be a positive integer or numeric string.`, `Set default reaction failed: <TYPE>`, `Setting default reaction timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): `emoji="👍"` returned `{updated: true, emoji: "👍", toggled: true}`; both emoji+custom_emoji_id and neither returned the matching errors.

### 5.282 `clear_recent_reactions`

Clear the recent reactions list (`messages.clearRecentReactions`).

- Parameters: `account_index?`
- Returns: `{cleared: true, toggled}`
- Errors: `Clear recent reactions failed: <TYPE>`, `Clearing recent reactions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): returned `{cleared: true, toggled: true}`, and `get_recent_reactions` was empty afterwards.

### 5.283 `get_reactions_notify_settings`

Get reaction notification settings (`account.getReactionsNotifySettings`); read-only.

- Parameters: `account_index?`
- Returns: `{messages_notify_from: "contacts"|"all"|"none", stories_notify_from, poll_votes_notify_from, show_previews, sound: {type, title?, data?, id?}}`
- Errors: `Get reactions notify settings failed: <TYPE>`, `Loading reactions notify settings timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{messages_notify_from: "contacts", stories_notify_from: "contacts", poll_votes_notify_from: "contacts", show_previews: true, sound: {type: "local", title: "default", data: "default"}}`.

### 5.284 `set_reactions_notify_settings`

Update reaction notification settings (`account.setReactionsNotifySettings`). Fetches current settings, merges provided fields and submits.

- Parameters: `messages_notify_from?`, `stories_notify_from?`, `poll_votes_notify_from?` (`contacts`/`all`/`none`), `show_previews?` (bool), `sound?` (`"default"`/`"none"` or object), `account_index?`
- Returns: `{updated: true, messages_notify_from, stories_notify_from, poll_votes_notify_from, show_previews, sound}`
- Errors: `messages_notify_from must be one of: contacts, all, none.`, `show_previews must be a boolean`, `sound` validation, `Failed to load reactions notify settings: <TYPE>`, `Update reactions notify settings failed: <TYPE>`, `Updating reactions notify settings timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): setting `messages_notify_from="all", show_previews=false, sound="none"` returned the updated settings and persisted; restoring `contacts/contacts/contacts/show_previews=true/sound="default"` restored them; an invalid value returned `messages_notify_from must be one of: contacts, all, none.`.

### 5.285 `get_emoji_status`

Get the current emoji status and available emoji statuses (`account.getDefaultEmojiStatuses` / `getRecentEmojiStatuses` / `getChannelDefaultEmojiStatuses` / `getCollectibleEmojiStatuses`); read-only.

- Parameters: `scope?` (`default` (default) / `recent` / `channel_default` / `collectible`), `chat?` (optional; omit for the current account), `account_index?`
- Returns: `{scope, user_id?/chat_id?, has_status, document_id?, collectible_id?, title?, statuses: [{document_id?, collectible_id?, title?, slug?, pattern_document_id?, until?, empty?}], count, hash, not_modified?}`
- Errors: `scope must be one of: default, recent, channel_default, collectible.`, `chat must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Get emoji status failed: <TYPE>`, `Loading emoji statuses timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{user_id: "1000000010", has_status: false, count: 186, hash: "9681391884680236818", statuses: [{document_id: "5413694143601842851"}, ...]}` (fixed status objects serializing as empty); channel `500000000000001` returned `chat_id` and the same status list.

### 5.286 `set_emoji_status`

Set or clear the account/channel emoji status (`account.updateEmojiStatus` / `channels.updateEmojiStatus`).

- Parameters: `document_id?` (omit or 0 to clear), `until?` (0..2147483647, 0 = permanent), `chat?` (optional channel/supergroup; omit for the current account), `account_index?`
- Returns: `{updated: true, target: "account"|"channel", user_id?/chat_id?, document_id, until, cleared}`
- Errors: `document_id must be a non-negative integer or numeric string.`, `chat must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `chat must be a channel or supergroup.`, `Set emoji status failed: <TYPE>` (e.g. `PREMIUM_ACCOUNT_REQUIRED`), `Setting emoji status timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): `document_id=0` returned `{updated: true, cleared: true, target: "account", user_id: "1000000010"}`; an invalid document returned `Set emoji status failed: DOCUMENT_INVALID` (account and channel); a non-channel chat returned `chat must be a channel or supergroup.`; `document_id="abc"` returned the validation error (setting a real status requires Premium/a valid status document, not live-tested).

### 5.287 `get_search_results_calendar`

Get search result calendar periods for a chat (`messages.getSearchResultsCalendar`); read-only.

- Parameters: `chat` (required), `filter?` (same as `search_messages`, default all), `offset_id?`, `offset_date?`, `account_index?`
- Returns: `{chat_id, filter, offset_id, offset_date, inexact, count, min_date, min_msg_id, offset_id_offset?, periods: [{date, min_msg_id, max_msg_id, count}], messages, messages_count}`
- Errors: `chat is required and must be a non-empty string.`, `Unsupported filter: ...`, `Chat not found in the loaded chat list: ...`, `Get search results calendar failed: <TYPE>`, `Loading search results calendar timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10 test group): `filter="all"` returned `Get search results calendar failed: FILTER_NOT_SUPPORTED` (the server rejects the empty filter); `filter="photo"` returned `{count: 5, min_date: 1797892891, min_msg_id: 6, periods: [{date: 1797868800, min_msg_id: 20, max_msg_id: 28, count: 5}], messages: [message_id 20], messages_count: 1}`; an invalid filter returned `Unsupported filter: bogus...`.

### 5.288 `get_search_results_positions`

Get search result positions for a chat (`messages.getSearchResultsPositions`); read-only.

- Parameters: `chat` (required), `filter?`, `offset_id?`, `limit?` (1-100, default 100), `account_index?`
- Returns: `{chat_id, filter, offset_id, limit, count, positions: [{msg_id, date, offset}], positions_count}`
- Errors: `chat`/`filter`/`limit` validation, `Unsupported filter: ...`, `Chat not found in the loaded chat list: ...`, `Get search results positions failed: <TYPE>`, `Loading search results positions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10 test group): `filter="all", limit=5` returned `count: 16` and 16 `positions: [{msg_id, date, offset}]` (`positions_count: 16`).

### 5.289 `get_message_edit_data`

Check whether a message can be edited and whether its caption is editable (`messages.getMessageEditData`); read-only.

- Parameters: `chat`, `message_id` (required), `account_index?`
- Returns: `{chat_id, message_id, caption}`
- Errors: `chat is required and must be a non-empty string.`, `message_id must be an integer in range 1..2147483647`, `Chat not found in the loaded chat list: ...`, `Get message edit data failed: <TYPE>`, `Loading message edit data timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10 test group): test message 30 returned `{caption: false}`; missing `message_id` returned the range error.

### 5.290 `get_outbox_read_date`

Get the read date of an outgoing message in a private chat (`messages.getOutboxReadDate`); read-only.

- Parameters: `chat`, `message_id` (required), `account_index?`
- Returns: `{chat_id, message_id, date}`
- Errors: `chat`/`message_id` validation, `Chat not found in the loaded chat list: ...`, `Get outbox read date failed: <TYPE>` (e.g. `USER_PRIVACY_RESTRICTED`, `MESSAGE_TOO_OLD`), `Loading outbox read date timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): an old private message returned `Get outbox read date failed: MESSAGE_TOO_OLD`; a group message returned `PEER_ID_INVALID` (private chats only).

### 5.291 `get_admined_bots`

List bots created/owned by the current account (`bots.getAdminedBots`); read-only.

- Parameters: `account_index?`
- Returns: `{bots: [{user_id, name, username, phone, is_contact, bot, verified, premium, is_self}], count}`
- Errors: `Get admined bots failed: <TYPE>`, `Loading admined bots timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{bots: [], count: 0}`.

### 5.292 `get_chats_to_send_story`

List chats/channels where the account can post stories (`stories.getChatsToSend`); read-only.

- Parameters: `account_index?`
- Returns: `{channels: [...], count, total}`
- Errors: `Get story chats failed: <TYPE>`, `Loading story chats timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned 2 chats (`Test Discussion Group 10` and `Test Discussion Channel 10`, `count: 2`).

### 5.293 `report_reaction`

Report a reaction on a message in a group/channel (`messages.reportReaction`).

- Parameters: `chat`, `message_id`, `sender` (required, user id or `@username` of the reaction author), `account_index?`
- Returns: `{chat_id, message_id, sender_id, reported}`
- Errors: `chat is required and must be a non-empty string.`, `message_id must be an integer in range 1..2147483647`, `sender is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Sender chat not found in the loaded chat list: ...`, `Report reaction failed: <TYPE>`, `Reporting reaction timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test: not tested per user request (mock and build verification only).

### 5.294 `search_sticker_sets`

Search sticker sets/packs by name (`messages.searchStickerSets`); read-only.

- Parameters: `query` (required non-empty), `exclude_featured?` (bool, default false, TL `exclude_featured`), `limit?` (1-200, default 50), `offset?` (default 0), `stickers_per_set?` (0-200, default 0; `covers` are always returned), `account_index?`
- Returns: `{query, exclude_featured, sets: [{set_id, access_hash, title, short_name, count, installed, archived, official, masks, emoji, creator, special, not_loaded, install_date?, stickers_loaded, stickers?, covers, featured, unread}], count, total, hash, offset, limit, stickers_per_set, not_modified?}`
- Errors: `query is required and must be a non-empty string.`, `exclude_featured must be a boolean`, `limit`/`offset`/`stickers_per_set` validation, `Search sticker sets failed: <TYPE>`, `Searching sticker sets timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `search_sticker_sets(query="Hot", limit=5, stickers_per_set=1)` returned 5 sets (first `Hot_grandpa`, with 5 `covers`, `not_loaded: true`, `hash: "4731436694479710172"`); `query="cats", exclude_featured=true, limit=3` returned 3 sets; empty/missing `query` returned `query is required and must be a non-empty string.`.

### 5.295 `get_featured_stickers`

List featured sticker sets (`messages.getFeaturedStickers`); read-only; also refreshes the local featured stickers cache.

- Parameters: `limit?` (1-200, default 50), `offset?` (default 0), `stickers_per_set?` (0-200, default 0), `account_index?`
- Returns: `{sets: [...same set shape as search_sticker_sets...], count, total, count_total, hash, premium, unread: [set_id strings], offset, limit, stickers_per_set, not_modified?}`
- Errors: `limit`/`offset`/`stickers_per_set` validation, `Get featured stickers failed: <TYPE>`, `Loading featured stickers timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `limit=3, stickers_per_set=1` returned `{count: 3, count_total: 232, premium: true, hash: "15423874357095666506", sets: [UtyaDuck, HotCherry, ...], unread: []}`, and `offset=2` returned the next sets; the local featured stickers cache was refreshed.

### 5.296 `save_recent_sticker`

Add or remove a sticker from the recent stickers list (`messages.saveRecentSticker`).

- Parameters: `document_id` (required, cached sticker document id), `unsave?` (bool, default false), `attached?` (bool, default false, TL `attached`), `account_index?`
- Returns: `{updated: true, document_id, recent, attached, toggled}` (on `unsave=true` the local recent set is also updated)
- Errors: `document_id must be a positive integer or numeric string.`, `Document not found in local cache: <id>`, `Document is not a sticker: <id>`, `Save recent sticker failed: <TYPE>`, `Saving recent sticker timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): `save_recent_sticker(document_id="1391391008142393345")` returned `{updated: true, recent: true, toggled: true}` and `get_recent_stickers` returned the sticker (with `dates`); `unsave: true` restored it to empty; a non-sticker document returned `Document is not a sticker: 1`; `document_id="abc"` returned the validation error.

### 5.297 `get_my_stickers`

List sticker sets created/owned by the current account (`messages.getMyStickers`); read-only.

- Parameters: `offset_id?` (set id, default 0), `limit?` (1-100, default 30), `stickers_per_set?` (0-200, default 0), `account_index?`
- Returns: `{sets: [...same set shape as search_sticker_sets...], count, total, offset_id, limit, stickers_per_set}`
- Errors: `offset_id must be a non-negative integer or numeric string.`, `limit`/`stickers_per_set` validation, `Get my stickers failed: <TYPE>`, `Loading my stickers timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{sets: [], count: 0, total: 0, offset_id: "0", limit: 5, stickers_per_set: 1}` (no created sets).

### 5.298 `read_featured_stickers`

Mark featured sticker sets as read (`messages.readFeaturedStickers`).

- Parameters: `ids` (required, 1-200 set id strings/integers from `get_featured_stickers` `unread`), `account_index?`
- Returns: `{updated: true, count, toggled}`
- Errors: `ids is required and must be a non-empty array of set ids.`, `ids must contain between 1 and 200 ids.`, `ids must contain positive integer set ids.`, `Read featured stickers failed: <TYPE>`, `Reading featured stickers timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): reading the first two unread ids from `get_featured_stickers` returned `{updated: true, count: 2, toggled: true}` and the unread count dropped from 228 to 226.

### 5.299 `get_featured_emoji_stickers`

List featured emoji sticker sets (`messages.getFeaturedEmojiStickers`); read-only and refreshes the local emoji featured cache.

- Parameters: `limit?` (1-200, default 50), `offset?`, `stickers_per_set?` (0-200, default 0), `account_index?`
- Returns: `{kind: "emoji", sets, count, total, count_total, hash, premium, unread, offset, limit, stickers_per_set, not_modified?}`
- Errors: paging validation, `Get featured emoji stickers failed: <TYPE>`, `Loading featured emoji stickers timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `limit=3` returned `{kind: "emoji", count: 3, count_total: 99, premium: false, hash: "3698952422842285701", sets: [DuckEmoji, CrayonsEmoji, ...]}`.

### 5.300 `search_emoji_sticker_sets`

Search emoji sticker sets by name (`messages.searchEmojiStickerSets`); read-only.

- Parameters: `query` (required non-empty), `exclude_featured?`, `limit?`, `offset?`, `stickers_per_set?`, `account_index?`
- Returns: `{kind: "emoji", query, exclude_featured, sets, count, total, hash, offset, limit, stickers_per_set, not_modified?}`
- Errors: `query is required and must be a non-empty string.`, `Search emoji sticker sets failed: <TYPE>`, `Searching emoji sticker sets timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `query="smile", limit=3` returned an empty list (`count: 0, total: 0`).

### 5.301 `get_groups_for_discussion`

List groups that can be linked as a channel discussion group (`channels.getGroupsForDiscussion`); read-only.

- Parameters: `account_index?`
- Returns: `{channels: [...], count, total}`
- Errors: `Get groups for discussion failed: <TYPE>`, `Loading discussion groups timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned 2 groups (`Test Group 10` and `Test Discussion Group 10`).

### 5.302 `get_pinned_stories`

List pinned stories of a peer (`stories.getPinnedStories`); read-only.

- Parameters: `chat` (required), `offset_id?`, `limit?` (1-100, default 20), `account_index?`
- Returns: `{chat_id, kind: "pinned", stories, count, total, pinned_to_top?, offset_id, limit}`
- Errors: `chat`/`offset_id`/`limit` validation, `Chat not found in the loaded chat list: ...`, `Get pinned stories failed: <TYPE>`, `Loading pinned stories timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): channel `500000000000001` returned `{kind: "pinned", stories: [], count: 0, total: 0}`.

### 5.303 `get_archived_stories`

List archived stories of a peer (`stories.getStoriesArchive`); read-only.

- Parameters: `chat` (required), `offset_id?`, `limit?` (1-100, default 20), `account_index?`
- Returns: `{chat_id, kind: "archived", stories, count, total, pinned_to_top?, offset_id, limit}`
- Errors: `Get archived stories failed: <TYPE>`, `Loading archived stories timed out.`; other errors same as `get_pinned_stories`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): channel `500000000000001` returned `{kind: "archived", stories: [], count: 0, total: 0}`; mcp-http live tests returned `PEER_ID_INVALID` for private chats, `CHAT_ADMIN_REQUIRED` for groups/channels, and an empty list for Saved Messages.
- Notes: Telegram server limitations — private chats return `PEER_ID_INVALID`; groups/channels usually require admin rights and otherwise return `CHAT_ADMIN_REQUIRED`; Saved Messages works and usually returns an empty list.

### 5.304 `get_messages_reactions`

Refresh and return reactions for up to 100 messages (`messages.getMessagesReactions`); read-only.

- Parameters: `chat` (required), `message_ids` (required, 1-100 ids), `account_index?`
- Returns: `{chat_id, message_ids, results: [{message_id, reactions?: [{emoji?, custom_emoji_id?, count, my}], count?, missing?}], count}`
- Errors: `chat`/`message_ids` validation, `Chat not found in the loaded chat list: ...`, `Get messages reactions failed: <TYPE>`, `Getting messages reactions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10 test group): `message_ids=[9, 20]` were auto-fetched when uncached and returned `{count: 2, results: [{message_id: 9, reactions: [], count: 0}, {message_id: 20, reactions: [], count: 0}]}` (no missing entries).

### 5.305 `get_available_reactions`

List globally available reactions (`messages.getAvailableReactions`); read-only.

- Parameters: `hash?` (int, default 0), `account_index?`
- Returns: `{reactions: [{reaction, title, premium, inactive, static_icon_id, appear_animation_id, select_animation_id, activate_animation_id, effect_animation_id, around_animation_id?, center_icon_id?}], count, hash, not_modified?}`
- Errors: `hash` validation, `Get available reactions failed: <TYPE>`, `Loading available reactions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned 74 reactions (❤/👍/..., with titles and animation document ids), `hash: 1046478762`.

### 5.306 `get_default_tag_reactions`

List default reactions for saved tags (`messages.getDefaultTagReactions`); read-only.

- Parameters: `account_index?`
- Returns: `{reactions: [{type, emoji?, custom_emoji_id?}], count, hash, not_modified?}`
- Errors: `Get default tag reactions failed: <TYPE>`, `Loading default tag reactions timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned 16 custom emoji reactions, `hash: "16378426256629824157"`.

### 5.307 `get_authorization_ttl`

Get the account login session TTL in days (`account.getAuthorizations`); read-only.

- Parameters: `account_index?`
- Returns: `{authorization_ttl_days, count}`
- Errors: `Get authorization TTL failed: <TYPE>`, `Loading authorization TTL timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22): account 10 returned `{authorization_ttl_days: 183, count: 2}`; account 0 returned `{authorization_ttl_days: 183, count: 6}`.

### 5.308 `set_authorization_ttl`

Set how many days a login session stays active (`account.setAuthorizationTTL`).

- Parameters: `days` (required, 1-365; client UI uses 7/30/90/180/365), `account_index?`
- Returns: `{updated: true, authorization_ttl_days, toggled}`
- Errors: `days must be an integer in range 1..365`, `Set authorization TTL failed: <TYPE>`, `Setting authorization TTL timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22): on account 0 `days=30` returned `{updated: true, authorization_ttl_days: 30, toggled: true}`, read back 30 and restoring `183` succeeded; account 10 returned `Set authorization TTL failed: FRESH_RESET_AUTHORISATION_FORBIDDEN` due to the fresh-session restriction; `days=0`/missing returned the range error.

### 5.309 `change_authorization_settings`

Change per-session authorization settings (`account.changeAuthorizationSettings`).

- Parameters: `hash?` (default `0` for current session; other sessions use the hash from `get_active_sessions`), `calls_disabled?`, `encrypted_requests_disabled?`, `confirmed?`, `account_index?`
- Returns: `{updated: true, hash, calls_disabled?, encrypted_requests_disabled?, confirmed?, toggled}`
- Errors: `hash must be a non-negative integer or numeric string.`, boolean validation, `Change authorization settings failed: <TYPE>`, `Changing authorization settings timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.
- Live test (2026-12-22, account 10): current session `hash="0", calls_disabled=true` returned `{updated: true, hash: "0", calls_disabled: true, toggled: true}` and `get_active_sessions` showed `calls_disabled: true`; restoring `false` removed the field; `hash="abc"` returned the validation error; a call without settings returned `toggled: true`.

### 5.310 `update_personal_channel`

Set the personal channel shown on the profile (`account.updatePersonalChannel`).

- Parameters: `chat` (required channel/supergroup), `account_index?`
- Returns: `{updated: true, chat_id, title, toggled}`
- Errors: `chat is required and must be a non-empty string.`, `chat must be a channel or supergroup.`, `Chat not found in the loaded chat list: ...`, `Update personal channel failed: <TYPE>`, `Updating personal channel timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): a non-channel user returned `chat must be a channel or supergroup.`; missing `chat` returned the validation error (successful set was not live-tested to avoid changing the profile).

### 5.311 `get_contact_sign_up_notification`

Get the contact sign-up notification flag (`account.getContactSignUpNotification`); read-only.

- Parameters: `account_index?`
- Returns: `{enabled}`
- Errors: `Get contact sign up notification failed: <TYPE>`, `Loading contact sign up notification timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{enabled: false}`.

### 5.312 `set_contact_sign_up_notification`

Set contact sign-up notifications (`account.setContactSignUpNotification`).

- Parameters: `silent` (required bool), `account_index?`
- Returns: `{updated: true, silent, toggled}`
- Errors: `silent is required and must be a boolean.`, `Set contact sign up notification failed: <TYPE>`, `Setting contact sign up notification timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): `silent=true` returned `{updated: true, silent: true, toggled: true}` and read back `{enabled: true}`; restoring `false` read back `{enabled: false}`; missing `silent` returned the validation error.

### 5.313 `get_saved_ringtones`

List saved ringtones (`account.getSavedRingtones`); read-only.

- Parameters: `account_index?`
- Returns: `{ringtones: [{document_id, file_name, mime_type, size, duration_ms?}], count, hash, not_modified?}`
- Errors: `Get saved ringtones failed: <TYPE>`, `Loading saved ringtones timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): initially returned `{ringtones: [], count: 0, hash: "0"}`.

### 5.314 `save_ringtone`

Save or unsave a ringtone (`account.saveRingtone`).

- Parameters: `document_id` (required cached audio document), `unsave?` (bool, default false), `account_index?`
- Returns: `{updated: true, document_id, saved, converted, converted_document?}`
- Errors: `document_id` validation, `Document not found in local cache: <id>`, `Save ringtone failed: <TYPE>`, `Saving ringtone timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): after sending a 1-second MP3 (document_id `4996813622735800525`), `save_ringtone` returned `{updated: true, saved: true, converted: false}` and `get_saved_ringtones` showed it; `unsave=true` restored it to empty; a non-ringtone document returned `Save ringtone failed: RINGTONE_INVALID`; the test audio message was deleted.

### 5.315 `get_saved_dialogs`

List Saved Messages dialogs (`messages.getSavedDialogs`); read-only.

- Parameters: `exclude_pinned?`, `limit?` (1-100, default 50), `offset_id?`, `offset_date?`, `account_index?`
- Returns: `{dialogs: [{chat_id, type?, title?, username?, pinned, top_message}], count, total, pinned_only: false, exclude_pinned, offset_id, offset_date, limit, not_modified?}`
- Errors: paging validation, `Get saved dialogs failed: <TYPE>`, `Loading saved dialogs timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{dialogs: [], count: 0, total: 0}`.

### 5.316 `get_pinned_saved_dialogs`

List pinned Saved Messages dialogs (`messages.getPinnedSavedDialogs`); read-only.

- Parameters: `account_index?`
- Returns: `{dialogs, count, total, pinned_only: true, not_modified?}`
- Errors: `Get saved dialogs failed: <TYPE>`, `Loading saved dialogs timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{dialogs: [], count: 0, total: 0, pinned_only: true}`.

### 5.317 `get_saved_history`

Read history of a Saved Messages dialog (`messages.getSavedHistory`); read-only.

- Parameters: `chat` (required), `limit?` (1-100, default 50), `offset_id?`, `offset_date?`, `add_offset?` (-1000..1000), `max_id?`, `min_id?`, `account_index?`
- Returns: `{chat_id, messages, count, total, offset_id, offset_date, add_offset, limit, max_id, min_id}`
- Errors: `chat`/paging validation, `Chat not found in the loaded chat list: ...`, `Get saved history failed: <TYPE>`, `Loading saved history timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): for contact-1 returned `{messages: [], count: 0, total: 0}`.

### 5.318 `toggle_saved_dialog_pin`

Pin or unpin a Saved Messages dialog (`messages.toggleSavedDialogPin`).

- Parameters: `chat` (required), `pinned` (required bool), `account_index?`
- Returns: `{updated: true, chat_id, pinned, toggled}`
- Errors: `chat`/`pinned` validation, `Chat not found in the loaded chat list: ...`, `Toggle saved dialog pin failed: <TYPE>`, `Toggling saved dialog pin timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): for contact-1 without saved history `pinned=true` returned `Toggle saved dialog pin failed: PEER_HISTORY_EMPTY`; `pinned=false` returned `{updated: true, pinned: false, toggled: true}`; missing `pinned` returned the validation error.

### 5.319 `get_quick_replies`

List quick replies (`messages.getQuickReplies`); read-only.

- Parameters: `account_index?`
- Returns: `{quick_replies: [{shortcut_id, shortcut, top_message, count}], count, messages, messages_count, not_modified?}`
- Errors: `Get quick replies failed: <TYPE>`, `Loading quick replies timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{quick_replies: [], count: 0, messages: [], messages_count: 0}`.

### 5.320 `get_quick_reply_messages`

Read messages of a quick reply shortcut (`messages.getQuickReplyMessages`); read-only.

- Parameters: `shortcut_id` (required int), `ids?` (1-100 message ids), `limit?` (1-100, default 50), `offset?`, `account_index?`
- Returns: `{shortcut_id, messages, count, total, offset, limit}`
- Errors: `shortcut_id`/`ids`/paging validation, `Get quick reply messages failed: <TYPE>`, `Loading quick reply messages timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `shortcut_id=1` returned an empty list `{messages: [], count: 0, total: 0}`.

### 5.321 `get_attach_menu_bots`

List attach menu bots (`messages.getAttachMenuBots`); read-only.

- Parameters: `account_index?`
- Returns: `{bots: [{bot_id, short_name, inactive, has_settings, request_write_access, show_in_attach_menu, show_in_side_menu, side_menu_disclaimer_needed, peer_types?, icons}], count, users, hash, not_modified?}`
- Errors: `Get attach menu bots failed: <TYPE>`, `Loading attach menu bots timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{bots: [], count: 0, hash: "255", users: []}`.

### 5.322 `get_attach_menu_bot`

Get one attach menu bot (`messages.getAttachMenuBot`); read-only.

- Parameters: `bot` (required user id or `@username`; resolved by username if not cached), `account_index?`
- Returns: `{bot: {...same bot shape as get_attach_menu_bots...}, users}`
- Errors: `bot is required and must be a non-empty string.`, `Bot not found in the loaded chat list: ...`, `Chat is not a bot: <bot>`, `Failed to resolve username: <TYPE>`, `Get attach menu bot failed: <TYPE>`, `Loading attach menu bot timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `bot="@gif"` returned `Get attach menu bot failed: BOT_INVALID` (no attach menu); a non-bot returned `Chat is not a bot: ...`.

### 5.323 `toggle_bot_in_attach_menu`

Enable or disable an attach menu bot (`messages.toggleBotInAttachMenu`).

- Parameters: `bot` (required), `enabled` (required bool), `write_allowed?` (bool, default false), `account_index?`
- Returns: `{updated: true, bot_id, enabled, write_allowed, toggled}`
- Errors: `bot`/`enabled` validation, `Chat is not a bot: ...`, `Toggle bot in attach menu failed: <TYPE>`, `Toggling bot in attach menu timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-22, account 10): a non-bot returned `Chat is not a bot: 1000000011`; missing `enabled` returned the validation error (successful toggle not live-tested).

### 5.324 `get_emoji_keywords`

Get emoji keywords for a language (`messages.getEmojiKeywords`); read-only.

- Parameters: `lang_code?` (default `en`), `account_index?`
- Returns: `{lang_code, from_version, version, keywords: [{keyword, emoticons, deleted?}], count}`
- Errors: `lang_code must be a non-empty string.`, `Get emoji keywords failed: <TYPE>`, `Loading emoji keywords timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `lang_code="en"` returned 4286 keywords (`from_version: 0`, first `lion -> ["🦁"]`).

### 5.325 `get_emoji_keywords_languages`

Get emoji keyword language list (`messages.getEmojiKeywordsLanguages`); read-only.

- Parameters: `lang_codes?` (array of strings, default `["en"]`), `account_index?`
- Returns: `{languages: [{lang_code}], count}`
- Errors: `lang_codes must be a non-empty array of strings.`, `lang_codes must contain between 1 and 100 codes.`, `lang_codes must contain non-empty strings.`, `Get emoji keyword languages failed: <TYPE>`, `Loading emoji keyword languages timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): `lang_codes=["en", "zh-hans"]` returned `{languages: [{lang_code: "en"}, {lang_code: "zh-hans"}], count: 2}`.

### 5.326 `get_attached_stickers`

Get sticker sets attached to a photo or document (`messages.getAttachedStickers`); read-only.

- Parameters: `photo_id?` or `document_id?` (exactly one, cached id), `stickers_per_set?` (0-200, default 0), `account_index?`
- Returns: `{sets: [...], count, stickers_per_set}`
- Errors: `Provide either photo_id or document_id, not both.`, `photo_id or document_id is required.`, `Photo/Document not found in local cache: <id>`, `Get attached stickers failed: <TYPE>`, `Loading attached stickers timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): missing id returned `photo_id or document_id is required.`; test group photo `photo_id=5844588318581002468` returned `{sets: [], count: 0}`; `photo_id=1`/`document_id=1` returned `Get attached stickers failed: MEDIA_EMPTY`.

### 5.327 `get_suggested_dialog_filters`

Get suggested folder filters (`messages.getSuggestedDialogFilters`); read-only.

- Parameters: `account_index?`
- Returns: `{filters: [{description, type: "filter"|"default"|"chatlist", id?, title?, emoticon?, color?, contacts?, non_contacts?, groups?, broadcasts?, bots?, exclude_muted?, exclude_read?, exclude_archived?, has_my_invites?, pinned_peers_count?, include_peers_count?, exclude_peers_count?}], count}`
- Errors: `Get suggested dialog filters failed: <TYPE>`, `Loading suggested dialog filters timed out.`; timeout 12 seconds.
- Tool annotations: `annotations: { readOnlyHint: true }`.
- Live test (2026-12-22, account 10): returned `{filters: [], count: 0}`.

### 5.328 `download_sticker`

Export a cached sticker / custom emoji document to a local file (sidecar composite tool that calls the control channel `download_sticker` command). `document_id` can come from `get_sticker_set`, `get_featured_stickers`, `get_featured_emoji_stickers`, `get_faved_stickers`, `get_recent_stickers`, `search_stickers` or a custom emoji in a message.

- Parameters: `document_id` (required, positive integer or numeric string), `output_path` (required, absolute or relative to the sidecar root; parent directories are created), `overwrite?` (default false), `thumb?` (default false), `account_index?`
- Notes: `thumb=false` (default) exports the original sticker file (webp / tgs / webm) through `DocumentData::save` (reusing `DownloadMediaData`, 50 MB limit, 45-second backend timeout, partial files are removed on failure); `thumb=true` exports a static preview image decoded from the sticker thumbnail (`DocumentData::createMediaView()` + `DocumentData::loadThumbnail`, PNG by default, JPEG quality 92 when `output_path` ends with `.jpg`/`.jpeg`, 12-second backend timeout), so lists can render TGS/WebM/WebP stickers directly with `<img>`. The thumbnail size is whatever the server provides (commonly 128×128 or 256×256); `width`/`height` in the response are the actual pixels.
- Returns (`thumb=false`): `{document_id, path, size, media_type: "document", format: "webp"|"tgs"|"webm", mime, width?, height?, file_name, emoji?, thumb: false}`
- Returns (`thumb=true`): `{document_id, path, size, thumb: true, format: "png"|"jpg", mime: "image/png"|"image/jpeg", width, height, source_format?, emoji?}`
- Errors: `document_id` validation (`document_id is required and must be a positive integer or numeric string.`), `output_path` validation (`output_path is required and must be a non-empty string.`, `output_path must be an absolute path.`, `output_path is a directory, not a file: ...`, `File already exists: ...`, `Output directory does not exist: ...`, `Failed to overwrite existing file: ...`), `Sticker document not found in local cache: <id>`, `Media is too large to download (...)`, `Failed to download media.`, `Media download timed out.`, `Sticker has no thumbnail.`, `Sticker thumbnail is not available.`, `Failed to save sticker thumbnail.`, `Sticker thumbnail download timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live tests (account 10): original files and PNG thumbnails (128×128) exported for a HotCherry tgs sticker, a KittyMeme webp sticker and a DuckEmoji custom emoji, plus JPEG thumbnails (128×128) for the tgs sticker; re-export without `overwrite` returned `File already exists`; unknown id returned `Sticker document not found in local cache: 1`; no `webm` sticker was found in the local cache (not live-tested).

### 5.329 `get_archived_stickers`

List archived sticker sets (`messages.getArchivedStickers`, read-only).

- Parameters: `offset_id?` (non-negative integer or numeric string, default 0, last set id of the previous page), `limit?` (1–100, default 30), `masks?` (default false; true lists archived mask sets), `stickers_per_set?` (0–200, default 0), `account_index?`
- Returns: `{sets: [...same set shape as search_sticker_sets with covers/featured/unread...], count, total, offset_id, limit, masks, stickers_per_set}`
- Errors: `offset_id must be a non-negative integer or numeric string.`, `limit`/`stickers_per_set`/`masks` validation, `Get archived stickers failed: <TYPE>`, `Loading archived stickers timed out.`
- Tool annotations: `annotations: { readOnlyHint: true, destructiveHint: false }`.

### 5.330 `get_old_featured_stickers`

List older official featured sticker sets (`messages.getOldFeaturedStickers`, read-only).

- Parameters: `limit?` (1–200, default 50), `offset?` (0–1000000, default 0), `stickers_per_set?` (0–200, default 0), `account_index?`
- Returns: `{sets, count, total, count_total, hash, premium, unread, offset, limit, stickers_per_set, not_modified?}` (same shape as `get_featured_stickers`)
- Errors: `limit`/`offset`/`stickers_per_set` validation, `Get old featured stickers failed: <TYPE>`, `Loading old featured stickers timed out.`
- Tool annotations: `annotations: { readOnlyHint: true, destructiveHint: false }`.

### 5.331 `toggle_story_pinned`

Pin or unpin stories to the profile (`stories.togglePinned`).

- Parameters: `story_id` or `story_ids` (1–100, one of them required), `pinned` (required boolean; true pins, false unpins), `chat?` (optional channel/group id or @username, defaults to own account), `account_index?`
- Returns: `{updated: true, chat_id, pinned, story_ids: [ids returned by the server], count}`
- Notes: updates `in_profile` on cached local story objects on success.
- Errors: `story_id`/`story_ids` validation, `pinned is required and must be a boolean.`, `chat must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `Toggle story pinned failed: <TYPE>`, `Toggle story pinned timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.332 `toggle_story_pinned_to_top`

Pin or unpin stories to the top of the profile (`stories.togglePinnedToTop`).

- Parameters: same as 5.331 (`story_id` or `story_ids`, required `pinned`, `chat?`, `account_index?`)
- Notes: the server expects the full pinned list; the backend derives it from `pinnedToTop` of the locally saved-stories album (`kStoriesAlbumIdSaved`): pinning adds the requested ids (deduplicated) and sorts them by id descending, failing when the count exceeds `stories_pinned_to_top_count_max` (default 3); unpinning removes the requested ids from the current list. When the local pinned list is not loaded yet it is loaded first (up to 8 seconds). Updates `pinned_to_top` on cached local story objects on success.
- Returns: `{updated: true, chat_id, pinned, story_ids: [requested ids], pinned_to_top: [full pinned list], count}`
- Errors: same as 5.331 plus `Too many pinned-to-top stories (maximum is N).`, `Loading pinned stories timed out.`, `Toggle story pinned to top failed: <TYPE>`, `Toggle story pinned to top timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.

### 5.333 `get_stories_by_id`

Get stories by id for a chat (`stories.getStoriesByID` through local `Stories::resolve`).

- Parameters: `chat` (required chat id or @username), `story_id` or `story_ids` (1–100, one of them required), `fetch?` (default true; resolves uncached stories from the server, up to 8 seconds), `account_index?`
- Returns: `{chat_id, title, stories: [...same story shape as get_story...], count, missing_ids: [not found or deleted ids], missing_count}`
- Errors: `chat is required and must be a non-empty string.`, `Chat not found in the loaded chat list: ...`, `story_id`/`story_ids`/`fetch` validation, `Session was closed.`, `Story peer is not available.`
- Tool annotations: `annotations: { readOnlyHint: true, destructiveHint: false }`.

### 5.334 `edit_close_friends`

Replace the close friends list (`contacts.editCloseFriends`).

- Parameters: `users` (required array of user ids, numeric strings or @usernames, at most 1000 entries; an empty array clears the list), `account_index?`
- Returns: `{updated: true, users: [{user_id, name, username}], count}`
- Notes: every entry is resolved from the loaded chat list and must be a user account; the local `UserData` close-friend flag is updated on success. The sidecar validates the array type, item types and length and trims string items.
- Errors: `users is required and must be an array.`, `users[i] must be a user id, @username or numeric string.`, `users must contain at most 1000 entries.`, `User not found in the loaded chat list: ...`, `Not a user account: ...`, `Edit close friends failed: <TYPE>`, `Editing close friends timed out.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: true }`.


### 5.335 `get_chat_summary`

Sidecar composite tool: returns chat info and the latest messages in one call (calls `get_chat_info`, then `get_messages`).

- Parameters: `chat` (required; chat id, @username or contact alias), `limit?` (default 10, range 1-50, forwarded to `get_messages`), `fetch?` (default true; request fresh chat info and messages from the server), `account_index?`
- Returns: `{chat_id, title, type, unread, muted, info: {...full get_chat_info result...}, messages: [...], count, total}`
- Notes: read-only; no new control-channel command. Messages are newest first (same as `get_messages`). If `get_chat_info` or `get_messages` fails, the corresponding error is returned.
- Tool annotations: `annotations: { readOnlyHint: true, destructiveHint: false }`.
- Live test (2026-12-23, account 10, test group `Test Discussion Group 10`): `get_chat_summary {chat:"500000000000002", limit:3}` returned `title:"Test Discussion Group 10"`, `type:"group"`, `unread:0`, `muted:false`, `count:3`, `total:3`, 3 `messages` and full `info`; `limit:0` returned `limit must be an integer in range 1..50.`.

### 5.336 `mark_chats_read`

Sidecar composite tool: marks several chats as read in one call (loops `mark_chat_read`).

- Parameters: `chats` (required array of 1-100 chat ids, @usernames, t.me links or contact aliases; items are trimmed and contact aliases resolved), `account_index?`
- Returns: `{results: [{chat, ok, result|error}], count, marked_count, failed_count}`
- Notes: write tool (`readOnlyHint: false`) that changes read state; a failed chat does not stop the remaining chats and is recorded as `ok: false` with `error`. No new control-channel command.
- Validation errors: `chats is required and must be a non-empty array.`, `chats must contain at most 100 entries.`, `chats[i] must be a non-empty string.`
- Tool annotations: `annotations: { readOnlyHint: false, destructiveHint: false }`.
- Live test (2026-12-23, account 10): `mark_chats_read {chats:["500000000000002"]}` returned `marked_count:1`, `results:[{chat:"500000000000002", ok:true, result:{chat_id:"500000000000002", marked_read:true, unread_before:0}}]`; `{chats:["500000000000002","no_such_chat_zzz"]}` returned `marked_count:1, failed_count:1` with `ok:false` and `error:"Chat not found in the loaded chat list: no_such_chat_zzz"`.

---

## 6. Security Notes

- The control channel is disabled by default and only listens when `TDESKTOP_MCP_PORT` is set.
- The control channel only binds `127.0.0.1` and validates `Host`; always configure a strong random `TDESKTOP_MCP_TOKEN` between the sidecar and Telegram.
- When the token is left empty the logs warn, and any local process can call the control channel.
- Read-only and trimming: with `TDESKTOP_MCP_READ_ONLY=1` only the 138 read-only tools (`annotations.readOnlyHint == true`) are exposed; send/write/download/login/account-management tools are hidden from `tools/list` and rejected by `tools/call`. Use `TDESKTOP_MCP_ENABLE_TOOLS` (allowlist, fail-closed) or `TDESKTOP_MCP_DISABLE_TOOLS` (denylist) for finer control, e.g. `TDESKTOP_MCP_DISABLE_TOOLS=delete_account,logout_account,terminate_session,terminate_other_sessions`.
- `send_message`, `reply_to_message`, `send_contact`, `send_location`, `send_dice`, `send_poll`, `send_todo_list`, `send_existing_media`, `send_photo`, `send_document`, `send_voice`, `send_album`, `send_video`, `send_animation`, `send_audio`, `send_video_note`, `send_sticker`, `send_story`, `edit_story`, `delete_story`, `create_story_album`, `update_story_album`, `delete_story_album`, `reorder_story_albums`, `set_chat_discussion`, `unlink_chat_discussion`, `terminate_session`, `terminate_other_sessions`, `logout_account`, `delete_account`, `set_cloud_password`, `remove_cloud_password`, `set_cloud_password_email`, `confirm_cloud_password_email`, `send_login_email_code`, `verify_login_email`, `send_story_reaction`, `report_messages`, `report_spam`, `send_external_media`, `send_live_location`, `stop_live_location`, `set_chat_notify_settings`, `fave_sticker`, `toggle_sticker_set`, `save_gif`, `save_recent_sticker`, `read_featured_stickers`, `set_authorization_ttl`, `change_authorization_settings`, `update_personal_channel`, `set_contact_sign_up_notification`, `save_ringtone`, `toggle_saved_dialog_pin`, `toggle_bot_in_attach_menu`, `send_inline_bot_result`, `set_default_reaction`, `clear_recent_reactions`, `set_reactions_notify_settings`, `set_emoji_status`, `report_reaction`, `click_bot_button`, `mark_chat_unread`, `retract_vote`, `toggle_todo_item`, `edit_message_media`, `add_contact`, `delete_contact`, `import_contacts`, `delete_contacts`, `create_folder`, `update_folder`, `delete_folder`, `reorder_folders`, `add_chat_to_folder`, `remove_chat_from_folder`, `block_user`, `unblock_user`, `create_community`, `edit_community`, `delete_community`, `add_community_chat`, `remove_community_chat`, `set_community_collapsed`, `approve_community_request`, `decline_community_request`, `approve_all_community_requests`, `decline_all_community_requests`, `ban_community_participant`, `unban_community_participant`, `set_bot_commands`, `reset_bot_commands`, `edit_message`, `edit_caption`, `edit_scheduled_message`, `send_scheduled_now`, `delete_message`, `delete_messages_bulk`, `forward_message`, `forward_messages_bulk`, `vote_poll`, `close_poll`, `pin_chat`, `unpin_chat`, `set_draft`, `clear_draft`, `delete_scheduled_message`, `join_chat`, `leave_chat`, `create_channel`, `create_group`, `add_chat_members`, `remove_chat_member`, `edit_chat_info`, `export_invite_link`, `create_forum_topic`, `edit_forum_topic`, `close_forum_topic`, `reopen_forum_topic`, `pin_forum_topic`, `unpin_forum_topic`, `update_profile`, `update_username`, `update_birthday`, `set_profile_photo`, `remove_profile_photo`, `edit_invite_link`, `revoke_invite_link`, `delete_invite_link`, `delete_revoked_invite_links`, `set_chat_photo`, `remove_chat_photo`, `update_chat_settings`, `approve_join_request`, `decline_join_request`, `set_chat_available_reactions`, `delete_forum_topic`, `reorder_pinned_forum_topics`, `qr_login_start`, `qr_login_poll`, `qr_login_submit_password`, `qr_login_cancel`, `qr_login_accept`, `phone_login_start`, `phone_login_submit_code`, `phone_login_submit_password`, `phone_login_cancel`, `passkey_login_start`, `passkey_login_submit_assertion`, `passkey_login_submit_password`, `passkey_login_cancel`, `passkey_register_submit`, `passkey_delete`, `import_tdata_account` and other write tools produce real side effects as the user; keep manual approval on the MCP client side.
- QR login related: the `token`/`qr_link` returned by `qr_login_start`/`qr_login_poll` are equivalent to login credentials, and `qr_login_accept` authorizes other devices to log in as the current account; these tokens only appear in return values and are not written to `control_audit.jsonl` or event logs. The password passed to `qr_login_submit_password` is only used for SRP verification, not persisted and not logged.
- `send_photo` / `send_document` / `send_voice` / `send_album` / `send_video` / `send_animation` / `send_audio` / `send_video_note` / `send_story` / `edit_message_media` and `send_poll(photo)` read and upload any readable local file (no path whitelist — removed per earlier request), and `download_media` / `download_sticker` / `download_story_media` / `get_peer_photo` / `download_user_photo` write to any specified local path (also no path whitelist); enable only in trusted environments.
- Logs do not record message content or tokens; the persisted event file `control_events.jsonl` contains message content and is stored only in the Telegram working directory.
- The webhook's `TDESKTOP_MCP_WEBHOOK_TOKEN` and `TDESKTOP_MCP_WEBHOOK_SECRET` are read only from environment variables and not logged; the signature header is `X-Telegram-Signature: sha256=<HMAC-SHA256(request body, secret)>`.

---

## 7. Debugging and Verification

### 7.1 Verify the sidecar only (no tdesktop build/run needed)

```bash
cd <repo>
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"test","version":"0"}}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' \
  '{"jsonrpc":"2.0","id":3,"method":"ping"}' \
  | ./ThirdParty/python/Scripts/python.exe sidecar/telegram_mcp_server.py
```

When Telegram is not running, `tools/call` returns `isError: true` with a message that the control channel cannot be reached.

### 7.1.1 Fixed test scripts

```bash
# Offline tests (mock control channel, no Telegram needed; covers all 336 tool schemas,
# structuredContent, rich text parsing, new tools, aliases, resource templates, rate limiting)
python sidecar/test_mock.py

# Live instance regression tests (really sends messages, polls, albums, forwards and downloads media to a temp directory;
# does not delete any existing messages; requires a running instance and TDESKTOP_MCP_LIVE_WRITE=1)
TDESKTOP_MCP_LIVE_WRITE=1 python sidecar/test_write.py
```

`test_write.py` supports running by section: `TDESKTOP_TEST_ONLY=forum,join_request` runs only the listed sections (bypassing their own environment switches), `TDESKTOP_TEST_SKIP=default,admin_write` skips the listed sections (when both are set, the difference of ONLY and SKIP is used); section names: `default`, `create_channel`, `create_group`, `member`, `admin_read`, `admin_write`, `ttl`, `forum`, `join_request`, `join_channel`, `qr_login`, `folder_rules`, `user_photo`, `events`, `community_write`, `story_media`, `story_albums`; an unknown section name exits with an error; when `TDESKTOP_TEST_ONLY` is not set the original behavior is kept (default section + per-section environment switches). `test_write.py` can use `TDESKTOP_TEST_CHAT` (default: account 0's Saved Messages) and `TDESKTOP_TEST_POLL_CHAT` (default: @SpamBot in the list) to specify test chats; setting `TDESKTOP_TEST_JOIN_CHANNEL` (e.g. `@telegram`) additionally runs the join → list check → leave channel round-trip; setting `TDESKTOP_TEST_CREATE_CHANNEL=1` runs channel creation, join via invite link, channel admin member list and admin log tests (if the test account is restricted and returns `USER_RESTRICTED`, prints `[skip] test account is restricted ...` and skips without failing); setting `TDESKTOP_TEST_CREATE_GROUP=1` runs the basic group creation test using account 1 as a member (falls back to a user cached on account 0 when account 1 is not in account 0's local cache; likewise skips on `USER_RESTRICTED`). Admin read-only paths (`get_chat_settings` admin rights, `get_join_requests`, `get_channel_admin_log`, `get_chat_members(banned)`, `get_chat_boost_list`, `get_invite_links`, `get_invite_importers(link)`) automatically discover the admin fixture and run; setting `TDESKTOP_TEST_ADMIN_WRITE=1` additionally runs admin write operations (`edit_chat_info` change title and restore, `export_invite_link` → `edit_invite_link` → `revoke_invite_link` → `delete_revoked_invite_links`/`delete_invite_link` link lifecycle, `update_chat_settings` slow mode set/restore, `set_chat_photo`/`remove_chat_photo` when there is no original photo), which may trigger Telegram channel edit rate limits if run frequently (`FLOOD_WAIT`, in which case requests time out, the suite prints `[PAUSED]` and pauses with exit code 3, skipping subsequent cases without retrying or waiting for the rate limit window); setting `TDESKTOP_TEST_FORUM_TOGGLE=1` (can run independently of `TDESKTOP_TEST_ADMIN_WRITE=1`; skipped if the admin fixture is already a forum) temporarily converts the admin supergroup to a forum, tests forum topic create/edit/close/reopen/pin/get by id, pinning a second topic and reordering, and `delete_forum_topic` deletion, then disables forum mode in `finally`; setting `TDESKTOP_TEST_JOIN_REQUEST=1` (can run independently of `TDESKTOP_TEST_ADMIN_WRITE=1`) temporarily enables `request_to_join` on the admin group and exports a `request_needed` invite link, has account 1 request to join via that link, the admin views it with `get_join_requests`, then tests `approve_join_request` (joins the member list) and `decline_join_request` after re-requesting, and at the end leaves, restores `request_to_join` and deletes the test link. New optional sections (each needs its environment variable set to `1`, or select it with `TDESKTOP_TEST_ONLY`): `folder_rules` (`TDESKTOP_TEST_FOLDER_RULES=1`, folder `rules`/`pinned_chats`/`exclude_chats`/12-character title limit; account overridden by `TDESKTOP_TEST_FOLDER_ACCOUNT`, default 10), `user_photo` (`TDESKTOP_TEST_USER_PHOTO=1`, `get_user_photos` + `download_user_photo` with/without `user`, parent directory creation, existing file/invalid id/uncached errors; account `TDESKTOP_TEST_USER_PHOTO_ACCOUNT` default 0, user `TDESKTOP_TEST_USER_PHOTO_USER` default self), `events` (`TDESKTOP_TEST_EVENTS=1`, creates a supergroup and triggers `chat_title_changed`/`member_changed`/`admin_changed` then cleans up; account `TDESKTOP_TEST_EVENTS_ACCOUNT` default 10), `community_write` (`TDESKTOP_TEST_COMMUNITY_WRITE=1`, community create/link (including hidden)/collapse/empty approval lists/participant chats/ban-unban/duplicate link error/unlink and refresh; account `TDESKTOP_TEST_COMMUNITY_ACCOUNT` default 10), `story_media` (`TDESKTOP_TEST_STORY_MEDIA=1`, `send_story` with `media_areas`, `edit_story` caption/privacy/clear areas/add-remove music, `get_story_views`/`get_story_reactions`; account `TDESKTOP_TEST_STORY_MEDIA_ACCOUNT` default 10; skipped when there is no story quota), `story_albums` (`TDESKTOP_TEST_STORY_ALBUMS=1`, story album create/list/album stories/rename/`send_story(albums=...)`/second album/album reorder/story add-remove and order/delete and cleanup; account `TDESKTOP_TEST_STORY_ALBUM_ACCOUNT` default auto, tries accounts with story quota in order and skips when none has quota). Admin write tests also cover the remaining `update_chat_settings` fields (`history_visible`, `request_to_join`, `allows_forwarding`, `default_restrictions`; `signatures` and `join_to_send` verify server restriction errors on supergroups) and `set_chat_available_reactions` set/restore, asserting the corresponding admin log events; setting `TDESKTOP_TEST_TTL=1` additionally tests `ttl_period=86400` set/log/restore (`messages.setHistoryTTL` is rate-limited by Telegram, the restore request may time out on `FLOOD_WAIT` and the client retries automatically after the wait). Scheduled messages created by the default regression (`scheduled forward`, `scheduled album`) are deleted via `delete_scheduled_message` after asserting they exist (only scheduled messages created by this test are deleted), to avoid filling up Telegram's scheduled message quota (100 per chat, exceeding returns `SCHEDULE_TOO_MUCH`); the default regression also verifies parameter and error paths of `phone_login_*`/`passkey_login_*` (missing phone/invalid phone, missing code, submit/resend/poll with no pending login, cancel returning `cancelled=false`); the default regression also verifies parameter and error paths of `qr_login_*` (no pending login, empty password, invalid token/link) and `import_tdata_account` error paths (missing path, path does not exist, not a directory, not a tdata folder, `account_indexes` not an array, `passcode` not a string); setting `TDESKTOP_TEST_TDATA_PATH` (pointing to a real `tdata` or a working directory containing `tdata`, e.g. the test instance's own directory) calls `import_tdata_account` to verify real tdata parsing, and already logged-in accounts should all end up in `skipped` (`reason: duplicate`); setting `TDESKTOP_TEST_CONTACT_PHONE` (optional, a real phone number) runs the `add_contact` → `delete_contact` round-trip and the `import_contacts` → `delete_contacts` bulk round-trip under `TDESKTOP_TEST_SLOW=1` (really modifies that account's contacts); setting `TDESKTOP_TEST_STORY=1` really posts a `privacy=contacts` photo story under `TDESKTOP_TEST_SLOW=1`, then `list_my_stories` → `edit_story` caption → `edit_story` privacy exceptions (skipped when non-Premium accounts return `PREMIUM_ACCOUNT_REQUIRED`) → `delete_story` delete and verify removal from the list; `TDESKTOP_TEST_STORY_ACCOUNT` defaults to `auto` (automatically picks an account with remaining story quota in the order `2..44, 1, 0, 45`), or a single account index or comma-separated list; when an account returns `STORY_SEND_FLOOD_WEEKLY`/`STORIES_TOO_MUCH` the next account is tried automatically, and if none has quota it prints `[skip]` without failing, and only test stories whose caption starts with `mcp ` are cleaned up; `TDESKTOP_TEST_SLOW=1` also tests `send_poll` with `photo`, `send_poll` with `media` (video), a quiz with `photo` + `solution_media` (verifying `attached_media`/`solution_media` of `get_poll_results`), `edit_message_media` local image replacement with caption update, `edit_message_media` reusing an existing photo by `photo_id`, and `edit_message_media` editing a single album item (local replacement + reusing an existing photo, verifying album grouping is preserved); the default regression adds missing-file and `photo`/`media` mutual exclusion for `send_poll(photo)`, missing params/non-media/invalid privacy/period for `send_story`, missing params/multiple sources/message not found for `edit_message_media`, parameters and contacts-not-found for `import_contacts`/`delete_contacts`, and error paths for `list_my_stories`/`delete_story`/`edit_story`; `TDESKTOP_TEST_SLOW=1` also uses PIL to generate GIFs to test `send_animation`, uses `ffmpeg` to generate mp4/mp3/ogg to test `send_video`, `send_video_note`, `send_audio`, `send_voice` with caption, and tests venue `send_location` (venue) and `forward_message`'s `silent`; the default regression adds invalid files and missing params for `send_video`/`send_animation`/`send_audio`/`send_video_note`, venue without address for `send_location`, and parameter and user-not-found error paths for `add_contact`/`delete_contact`. Setting `TDESKTOP_TEST_QR_LOGIN=1` runs the real QR login flow: `qr_login_start` obtains a token → `qr_login_poll` stays `pending` → account 0 calls `qr_login_accept` with the raw base64url token → `qr_login_poll` returns `password_needed` (account 0 has two-step verification enabled) → if `TDESKTOP_TEST_2FA_PASSWORD` is set, calls `qr_login_submit_password` to submit the cloud password, returning `success` with `duplicate=true` (account 0 is already logged in, the temporary session is logged out, the temporary account is cleaned up, account count unchanged); when that environment variable is not set, prints `[skip] account 0 has 2FA enabled; set TDESKTOP_TEST_2FA_PASSWORD ...` and cancels.

> Note: the detailed per-version live verification records (which contain real test environment data) were moved to a private archive and are not published; this public version keeps only the generic test commands and options above. Usage note: Telegram applies a shared rate limit to channel-edit operations of the same account in the same supergroup (after triggering, related requests return `FLOOD_WAIT_N` for about 10–15 minutes and new requests do not succeed); when bulk-changing group avatars/names, batch per account (at most 10 per account per window), and on `FLOOD_WAIT` stop immediately and wait for the window to end; for regressions prefer `TDESKTOP_TEST_ONLY=<section>` to run only the needed sections.

### 7.2 Verify the control channel (acceptance checklist before compiling)

```bash
# Health check
curl -s http://127.0.0.1:8797/health

# Get status
curl -s -X POST http://127.0.0.1:8797/control \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TDESKTOP_MCP_TOKEN" \
  -d '{"command":"get_status","args":{}}'

# List chats
curl -s -X POST http://127.0.0.1:8797/control \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TDESKTOP_MCP_TOKEN" \
  -d '{"command":"list_chats","args":{"limit":10}}'

# Send a message
curl -s -X POST http://127.0.0.1:8797/control \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TDESKTOP_MCP_TOKEN" \
  -d '{"command":"send_message","args":{"chat":"123456789","text":"hello"}}'
```

Troubleshooting table:

| Symptom | Cause / resolution |
|---|---|
| sidecar returns `Cannot reach Telegram Desktop control channel` | Telegram is not running or `TDESKTOP_MCP_PORT` is not set; or the `TDESKTOP_CONTROL_URL` port does not match |
| `Control channel HTTP 401` | `TDESKTOP_MCP_TOKEN` differs between the two sides or is not set |
| `Control channel HTTP 403` | `Host` header is not `127.0.0.1:<port>` / `localhost:<port>` |
| `Control channel HTTP 415` | Request does not use `Content-Type: application/json` |
| `Telegram Desktop is locked by passcode` | The client is locked by a local passcode; unlock it in the window first |
| `Active account is not logged in yet` | Just started and not logged in yet, or the active slot is not logged in; call `list_accounts` first and then specify `account_index` |
| `Chat not found in the loaded chat list` | `chat` is not in the local cache of the main chat list; check the id with `list_chats` first |
| `send_message` returns queued/confirmed=false | The server did not confirm within 12 seconds; the message may be sent later, check the client UI |

---

## 8. Known Limitations and Future Directions

- Write tools (`send_message`, `send_contact`, `send_location`, `send_dice`, `send_poll`, `send_todo_list`, `send_existing_media`, `send_photo`, `send_document`, `send_voice`, `edit_message`, `edit_scheduled_message`, `send_scheduled_now`, `delete_message`, `delete_messages_bulk`, `forward_message`, `mark_chat_read`, `mute_chat`, `pin_message`, `pin_chat`, `unpin_chat`, `set_draft`, `clear_draft`, `delete_scheduled_message`, etc.) act on real account data and should keep manual confirmation on the client side.
- Supported: text/rich text, contact cards, location/venue, dice, polls/quizzes (create, vote, refresh results, close, voter list, `photo`/`media` attached image/video/document, `solution_media` explanation media), todo lists, custom emoji entities, local video/animation/audio/video note uploads, media spoiler, contact add/delete (`add_contact`/`delete_contact`), bulk contacts (`import_contacts`/`delete_contacts`), posting stories (`send_story`, with privacy exceptions `allow_users`/`exclude_users`, `music`, `albums`, `media_areas`), viewing/editing/deleting stories (`list_my_stories`/`edit_story`/`delete_story`; `edit_story` supports privacy exceptions `allow_users`/`exclude_users`, media replacement `file_path`, music/remove music, `media_areas`), story album management (`get_story_albums`/`get_story_album_stories`/`create_story_album`/`update_story_album`/`delete_story_album`/`reorder_story_albums`), folder write operations (`create_folder`/`update_folder`/`delete_folder`/`reorder_folders`/`add_chat_to_folder`/`remove_chat_from_folder`), blocking users (`block_user`/`unblock_user`/`list_blocked`), Communities write operations (`create_community`/`edit_community`/`delete_community`/`add_community_chat`/`remove_community_chat`/`set_community_collapsed`/`get_community_peer_link_requests`/`approve_community_request`/`decline_community_request`/`approve_all_community_requests`/`decline_all_community_requests`/`ban_community_participant`/`unban_community_participant`/`get_community_participant_chats`), Bot command settings (`get_bot_commands`/`set_bot_commands`/`reset_bot_commands`), editing message media (`edit_message_media`, local file or reusing existing media, supports single album items), switching active account (`switch_account`), scheduled text/media messages, real-time events (new messages/offline catch-up/edits/deletions/reactions/read receipts/polls/pins/members/title/admins) + webhooks, send status tracking, search filters (media type/date/sender/scope), reaction user lists, channel message statistics, user photo lists, media metadata, media download (photo/document, limit 50 MB), reusing existing media (`message_id`/`document_id`/`photo_id`), local upload of photo/document/voice (OGG/OPUS)/video/animation/audio/video note, media spoiler, location venue, album sending (2–10 files, supports scheduling), bulk forward (1–100 messages, supports `silent`/`schedule_date`, preserves album grouping), message/text translation, media caption editing, read-only lists of archived chats/folders/stories, story details and story media download, story viewers/reactions lists, read-only Communities list and per-community details, `list_chats` type filter (channel/group/user/bot) and channel detail fields, joining/leaving channels and supergroups (@username, t.me links, invite links), creating basic groups/channels, adding/removing group members, editing group/channel title and description, exporting invite links, group/channel settings, join requests, invite link importers, reading messages by link, sticker set list/search/send sticker/sticker set details/saved GIFs, message views, boost status and list, forum topic read/write and get by id, profile editing (name/bio/username/birthday/avatar set and remove), invite link edit/revoke/delete, group settings update (slow mode/history visibility/join method/signatures/forwarding/forum mode/TTL/default restrictions), available reactions query, group avatar set/remove, channel admin log and post comments, MCP resources/prompts/progress; not supported: sticker stories, poll/todo rich text and todo attached media (MTProto `todoList`/`TodoListData` have no attached media field), forum topic write operations, more profile fields.
- Real-time events: `get_events`/`wait_for_events` cover `new_message` (`newItemAdded`, fired when added to history with `unread=true`), `offline_message` (`sync_offline_events`), `message_edited` (`messageUpdates(Edited)`), `message_deleted` (`itemRemoved`, regular messages only), `reaction` (`itemDataChanges` comparing reactions signature changes), `pinned_changed` (`itemDataChanges` comparing `isPinned()`), `poll_updated` (`pollUpdates` comparing poll signature), `read_outbox` (`historyUpdates(OutboxRead)`), `chat_title_changed` (`peerUpdates(Name)`), `member_changed` (`peerUpdates(Members)`, only records a baseline on first load), `admin_changed` (`chatAdminChanges`/`chatMemberRankChanges`); loading history produces no events; messages received while offline do not produce events automatically, use `sync_offline_events` to scan unread chats and fill the gap (existing `new_message`/`offline_message` events are deduplicated, and repeated calls in the same process only fill in new messages). The buffer holds at most 2000 events and is persisted to `control_events.jsonl` (compacted after about 4000 lines); after restart `epoch` changes but `event_id` keeps increasing, so the old `since_id` can be used to read persisted events; old events beyond the limit are dropped with `dropped_count` incremented. The old `wait_for_new_message` (single-chat polling) is kept for compatibility.
- Send status: `send_message`, `send_contact`, `send_location`, `send_dice`, `send_poll`, `send_todo_list`, `send_existing_media`, `send_photo`, `send_document`, `send_voice`, `send_album`, `send_video`, `send_animation`, `send_audio`, `send_video_note` all create `SendTracker` records and return `send_id` (with `message_id` when the local echo is captured); `get_send_status` queries/refreshes status by `send_id` (keeps the most recent 500, cleared on restart). Failure text for `send_message`/`send_contact`/`send_location`/`send_dice`/`send_poll`/`send_todo_list` is unified as `Send failed: <error type>`.
- Search filters: `search_messages` directly builds `messages.search` (`filter`, `min_date`, `max_date`, `from`), and `search_global_messages` supports `filter`, `min_date`, `max_date`, `scope` (all/channels/groups/users). Live tests showed the Telegram server ignores a future `min_date` (`max_date` works normally); `from` is only supported in groups, channels and Saved Messages.
- Reaction users: `get_reaction_users` uses `messages.getMessageReactionsList`, supporting `emoji`/`custom_emoji_id` filters and `offset` paging; live tests showed Saved Messages may return `MSG_ID_INVALID` from the server, while regular private chats/groups/channels work normally. `poll_updated` was verified live via `vote_poll` / `close_poll` (voting and closing each produce one event); `admin_changed`, `chat_title_changed` and `member_changed` were verified live on account 10's supergroup via `promote_chat_member`/`set_chat_member_rank`/`demote_chat_member`, `edit_chat_info` and `add_chat_members`/`remove_chat_member` (control-channel admin and member add/remove operations push events explicitly in their success callbacks; see the live test in 5.65).
- Scheduled messages: `get_scheduled_messages` requests `messages.getScheduledHistory` directly and empty lists return immediately; `delete_scheduled_message` sends `messages.deleteScheduledMessages` directly; `edit_scheduled_message` edits text via `Api::EditTextMessage`; `send_scheduled_now` sends immediately via `messages.sendScheduledMessages`; the latter three locate the scheduled message via `WithScheduledItem` (auto-triggers loading and waits up to 1.5 seconds if the component is not loaded).
- Media and files: `get_media_info` only reads metadata of locally cached messages; `download_media` supports photos and documents (limit 50 MB), documents via `DocumentData::save`, photos via `PhotoData::createMediaView()->wanted(Large)` + `PhotoMedia::saveToFile`, and failed downloads clean up incomplete files; `send_existing_media` depends on a locally cached source message or document/photo id; `send_photo` / `send_document` / `send_voice` / `send_album` / `send_video` / `send_animation` / `send_audio` / `send_video_note` upload via `ApiWrap::sendFiles` + `FileLoadTask`, and the backend waits up to 12 seconds for local echo confirmation (control channel command timeout 60 seconds), so large uploads may return queued or hit the control channel timeout; `send_voice` only supports OGG/OPUS; `send_photo` falls back to sending as a document for non-image files; `send_album` is limited to 2–10 files and cannot mix photos/videos with documents/audio (audio is treated as documents); `send_video`/`send_video_note` accept mp4/mov/m4v/webm (other video containers may be transcoded); `send_animation` accepts animated GIFs or videos and sends as animation; `send_audio` accepts mp3/m4a/aac/ogg/oga/opus/flac and sends as music (can override `title`/`performer`); `send_video_note` sends round videos via `ApiWrap::sendVoiceMessage` (in-memory bytes + `SendMediaType::Round`), file limit 100 MB; the `spoiler` of `send_photo`/`send_document`/`send_album`/`send_video`/`send_animation` writes the local media spoiler flag.
- Polls/Todos: `send_poll` / `send_todo_list` really send via `Api::Polls::create` / `Api::TodoLists::create` and wait for server confirmation; `vote_poll` / `get_poll_results` / `close_poll` / `get_poll_voters` are implemented via `messages.sendVote` / `messages.getPollResults` / `messages.editMessage` / `messages.getPollVotes`, applying updates and returning the latest poll state immediately after voting/closing, and `vote_poll`'s `options` accepts option indexes or exact text/bytes; `get_poll_voters` supports filtering by option and `offset` paging, and when filtering by option the server returns `input_option` entries which are filled in with the filtered option's `option`/`option_index`/`option_text`; options/title/items are plain text, and question and option count limits are finally validated by the server; `send_poll` supports `solution_media` (only with `quiz=true`, uploaded via `PollMediaUploader` into `PollData.solutionMedia`, `PollDataToInputMedia` carries `f_solution_media`), and `get_poll_results` additionally returns `solution`, `attached_media`, `solution_media`; todo lists may require Telegram Premium. Custom emoji entities are accepted by `ParseMessageTags` with `custom_emoji` + `custom_emoji_id`; actual availability is validated by the Telegram server/account permissions.
- Bulk forward and translation: `forward_messages_bulk` forwards 1–100 cached messages at once (supports `silent` and a future `schedule_date`), the callback returns the forwarded message ids, and not confirmed within 12 seconds returns queued; when all messages of an album are included Telegram preserves grouping (`get_messages` and other message objects additionally return `grouped_id` when belonging to an album; live tests showed forwarded album items have the same `grouped_id`); `translate_message` uses `messages.translateText`, message mode requires the message to be cached, text mode can translate arbitrary text, both are subject to Telegram rate limits and language support.
- Read-only extensions: `list_archived_chats` reads the local chat list of the archive folder (`Data::Folder::kId`), and `fetch=true` actively fetches via `ApiWrap::requestDialogs` and waits up to 8 seconds; `list_folders` / `get_folder_chats` are based on `Data::ChatFilters`, `folder_id: 0` returns the main chat list, custom folder membership comes from locally loaded chats and filter rules, and `get_folder_chats(fetch=true)` waits for the main list to load when it is not loaded yet (up to 8 seconds); `list_stories` is based on `Data::Stories`, and `fetch=true` calls `Stories::loadMore` and waits for sources to load (up to 8 seconds); `get_story` / `download_story_media` get/resolve a single story via `Stories::lookup` + `Stories::resolve`, downloading reuses `DownloadMediaData` (documents via `DocumentData::save`, photos via `PhotoData::createMediaView()->wanted(Large)`), limit 50 MB, backend timeout 45 seconds; `get_story_views` / `get_story_reactions` support `offset` paging: the former requests `stories.getStoryViewsList` directly; the latter requests `stories.getStoryReactionsList` for channel/other users' stories and for the current account's own stories falls back to `stories.getStoryViewsList(reactions_first=true)` filtering reaction/forward/repost entries (`getStoryReactionsList` returns `PEER_ID_INVALID` for `inputPeerSelf`).
- Account scan (10 test accounts 0..9): none had active stories, joined communities or custom folders; account 8 (4 archived chats) and account 9 (2 archived chats) verified non-empty `list_archived_chats` results; the archive/unarchive round-trip of `list_archived_chats` was verified on account 0. The limitations of 0..9 were covered by the QR-logged-in unrestricted regular account 10 (non-Premium): real story success paths (`send_story` with `media_areas`/`music`, `edit_story`, `get_story`, `get_story_views`, `get_story_reactions`, `download_story_media`, `delete_story`), custom folder `rules`/`pinned_chats`/`exclude_chats` with `get_folder_chats`, and Communities create/link/collapse/ban/participant query/unlink were all verified on the live instance (see section 7); accounts 0..9 still only verified empty lists and error paths.
- Communities: `list_communities` calls `communities.getJoinedCommunities` and processes the returned chats, reading channels with `ChannelData::isCommunity()`; `about` and `linked_peers` come from FullPeer (`CommunityInfo::applyLinkedPeers`), returning cached values by default, and with `refresh=true` calling `requestFullPeer` for each community and waiting up to 8 seconds; the `community` parameter can return only the specified community details by chat id or @username (matches the joined list first, then falls back to `FindPeer`), returning `Community not found: <value>` when not found. Account 10 live-verified `create_community`, `edit_community`, `delete_community`, `add_community_chat` (including `visible=false`), `remove_community_chat`, `set_community_collapsed`, `get_community_peer_link_requests` (empty), `approve_all_community_requests`/`decline_all_community_requests` (empty list), `get_community_participant_chats` (self/other), `ban_community_participant`/`unban_community_participant`; linking an already linked chat again returns `PEER_LINK_NOT_MODIFIED`, and after `remove_community_chat` the chat disappears from `linked_peers` only after about 1 second and a refresh.
- Media caption editing: `edit_caption` changes the caption of a media message or album item via `Api::EditCaption`, supporting rich text entities and empty string to remove the caption; plain text messages or media with `allowsEditCaption()` false return `Message has no editable media caption.`; server rejection (no permission, message too old, etc.) returns `Edit failed: <ERROR_TYPE>`.
- Channel reading and join/leave: `list_chats` / `list_archived_chats` / `get_folder_chats` support `type` filtering (`all`/`user`/`bot`/`group`/`channel`), and `get_chat_info` returns for channels/supergroups `am_in`, `am_creator`, `has_admin_rights`, `can_post_messages`, `slowmode_seconds`, `adds_signature`, `signature_profiles`, `is_public`, `invite_link`, `usernames`, discussion group (`discussion_link_known`/`discussion_chat_id`/`discussion_title`), `linked_community_id`, `restricted_count`/`kicked_count`/`pending_requests_count`; `join_chat` supports public usernames/t.me links/chat ids/invite links (`t.me/+hash`, `t.me/joinchat/hash`, `tg://join?invite=hash`), `leave_chat` supports channels/supergroups (`channels.leaveChannel`) and basic groups (`messages.deleteChatUser`); `create_channel` supports broadcast/megagroup/forum and tries to create a permanent invite link, `create_group` creates a basic group via `messages.createChat` and returns `missing_invitees`; `add_chat_members` calls `messages.addChatUser` per user for basic groups and `channels.inviteToChannel` in batches of 100 for supergroups/channels; `remove_chat_member` uses `messages.deleteChatUser` for basic groups (supports `revoke_history`) and `channels.editBanned` + `KickedRestrictedRights` for supergroups/channels; `edit_chat_info` uses `messages.editChatTitle`/`channels.editTitle` for titles and `messages.editChatAbout` for descriptions; `export_invite_link` calls `messages.exportChatInvite` directly and parses `chatInviteExported`; `get_chat_settings` aggregates `defaultRestrictions`/`adminRights`/`slowmodeSeconds`/`messagesTTL`/`hiddenPreHistory`/`joinToWrite`/`requestToJoin` and other fields; `get_join_requests`/`get_invite_importers` read pending requests and invite link importers via `messages.getChatInviteImporters`; `get_message_by_link` reuses `Api::SingleMessageSearch` to parse `t.me/...` and `tg://...` links and fetch messages; `get_channel_admin_log` supports query/admin filters/cursor paging; `get_post_comments` reads post comments via `messages.getDiscussionMessage` + `messages.getReplies`. Live tests passed: `@telegram` join/leave round-trip, already-joined channel `already_member`, invalid username `USERNAME_NOT_OCCUPIED`, broadcast channel `get_messages` reading (fixed the cache scan start bug when `lastMessage()` is a local client message id), non-admin admin log `CHAT_ADMIN_REQUIRED`, post comments on a channel without discussion group `MSG_ID_INVALID`; all 10 test accounts returned `USER_RESTRICTED` when creating channels; account 10 verified successful `create_channel`/`create_group` creation, the full invite link set and joining via link, supergroup admin member list/admin log, `add_chat_members`/`remove_chat_member`/`edit_chat_info`, approval-required `request_sent`, and `get_post_comments` returning success (see the account 10 live test record in section 7); leaving a basic group was not verified live per request (mock and code paths are covered).
- QR login: `qr_login_start` temporarily adds a session-less account via `Main::Domain::add` and reuses its `MTP::Instance` to send `auth.exportLoginToken`; supports DC migration (`loginTokenMigrateTo` → `setMainDcId` + `auth.importLoginToken`, up to 3 times), two-step verification (`SESSION_PASSWORD_NEEDED` → `account.getPassword` + SRP `auth.checkPassword`), duplicate account detection (`duplicate=true` logs out the temporary session with `auth.logOut` and removes the temporary account), and `qr_login_accept` (`auth.acceptLoginToken`, returning the new session's `authorization` info). A successful new account login persists via `createSession` + `writeMtpData`/`writeAccounts`/`Local::sync`. Live test (2026-12-22): `qr_login_start`/`qr_login_poll` produced a QR code scanned by the user's phone, returned `password_needed`, then `qr_login_submit_password` submitted the two-step verification password and logged in a brand-new account (`status: "success", duplicate: false, account_index: 10, user_id: "1000000010", user_name: "Test User 10"`); the account persisted and remained usable after restarting the instance. Duplicate account/cancel/error paths are covered by the default regression.
- tdata account import (`import_tdata_account`): reads the source `tdata`'s `key_data` (open/passcode wrap) and each account's MTP authorization file (`dbiMtpAuthorization`), adds accounts and writes to the current `tdata` via `Main::Account` + `Storage::Domain::startAdded` + `setMtpAuthorization`; with `verify=true` validates authorization with `users.getFullUser(inputUserSelf)`, and a 401 authorization failure rolls back (`forcedLogOut` + `removeRedundantAccounts`) and records it in `failed`. Only MTP authorization is imported; the source account's local cache is not copied. Live test (2026-12-21, `D:/path/to/tdata` 35 single-account tdata folders): 33 new accounts imported successfully with `verified=true` (index 12–44, `get_me` returned name/phone number), 2 duplicate imports went to `skipped` (`reason: duplicate`), and after restarting the instance all 45 accounts were logged in again; replacing `key_datas` with another tdata's so the authorization file cannot be decrypted returned an error without adding an account (`No accounts imported from tdata: account 0: mtp authorization file is missing or unreadable`); error paths (missing path, path does not exist, not a directory, not tdata, wrong parameter types) are covered by the default regression. Multi-account UI import and corrupted authorization file edge cases were verified live (a 2-account `baseAB` imported into a 1-account instance, progress/results correct, account count 3; a corrupted authorization file added no account); multi-account `tdata` with a local passcode and a successful MCP import with the correct `passcode` were also verified live (2026-12-22, see 5.149); runtime 401 authorization failure rollback was verified with `tdata_tamper.py`.
- Message reading depends on the local cache + a single-page history request; `edit_message` / `delete_message` / `forward_message` / `get_message_context` / `get_messages_by_ids` / reactions / pins and others require the message to be in the local cache; `search_messages` returns at most 50 per call; message objects additionally return `grouped_id` when belonging to an album.
- `search_global_messages`, `get_chat_members`, `get_invite_links`, `get_common_chats`, `list_forum_topics`, `get_topic_messages`, `get_message_reads`, `get_call_history`, `get_channel_stats`, `get_message_stats`, `get_user_photos`, `set_draft`, `clear_draft` are all real-time MTProto requests (12-second timeout), subject to network, permissions and Telegram rate limits; `get_chat_members` on basic groups only supports `recent`/`admins` (live tests showed `search`/`bots` return `filter ... is only supported for supergroups and channels.`), while `banned`/`kicked`/`search` are supergroups/channels only; live tests showed supergroup `recent`/`admins`/`search`/`bots` work normally, `banned` returns `CHAT_ADMIN_REQUIRED` on non-admin accounts; live tests showed non-admin calls on a broadcast channel (TeleHub) return `CHAT_ADMIN_REQUIRED` (channel member lists are admin-only); `get_message_reads` in private chats is restricted by privacy settings (returns `available: false` + `reason`), and groups require permission to view members; `get_channel_stats`, `get_invite_links`, `get_message_stats` require admin rights; `get_message_stats` mainly supports broadcast channel posts, and supergroup messages may be rejected by the server.
- `get_full_user` / `get_chat_info` use cached fields by default; `fetch: true` first calls `ApiWrap::requestFullPeer` to actively request FullPeer (waits up to 8 seconds, returns the current cache on timeout); `get_user_status` / `list_contacts` / `search_contacts` still only use already-loaded cached data.
- `send_message` sends via `MTPmessages_SendMessage` + `sendPreparedMessage`, supports `disable_web_page_preview` / `web_page_preview`, and returns the real error type on server rejection (`Send failed: <ERROR_TYPE>`); `send_contact` was also changed to `MTP_inputMediaContact` + `sendPreparedMessage` returning the real error type; `send_location` / `send_poll` / `send_todo_list` likewise return the server error type.
- The `phone` returned by `get_me` / `get_full_user` is the locally cached value; `get_message_link` cannot generate a link for private chats without a username.
- `chat` resolution looks in the main chat list, `peerByUsername` and loaded Peers (numeric ID fallback, including archived chats, effective after recompiling); unknown usernames/uncached Peers cannot be resolved.
- One request operates on one account; switch with `account_index`.
- On control channel port conflicts it automatically tries the next 20 ports in order and writes the actual port to `control_server.json` in the working directory; the sidecar can auto-discover the port via `TDESKTOP_CONTROL_PORT_FILE` (on connection failure it rereads the port file and retries once). When `TDESKTOP_CONTROL_PORT_FILE` is set, the contact alias file uses `contact_aliases.json` in the same directory as that port file for multi-instance isolation; when not set, `sidecar/contact_aliases.json` is shared as before.
- The sidecar uses `ThreadPoolExecutor` to handle requests concurrently (responses match by `id` and may be out of order), so waiting tools do not block other calls; the optional webhook background thread pushes events via `TDESKTOP_MCP_WEBHOOK_URL` (retry with backoff on failure, event type filter, HMAC signature); supports MCP resources (`telegram://accounts|chats|unread|events` and templates `telegram://chats/{account_index}`, `telegram://unread/{account_index}`, `telegram://events/{since_id}`, with `events` etc. subscribable for updates), prompts (`summarize_unread`/`draft_reply`/`export_chat`), `notifications/progress`, `structuredContent`/`outputSchema`, and optional rate limiting (`TDESKTOP_MCP_RATE_LIMIT`/`TDESKTOP_MCP_WRITE_RATE_LIMIT`); every control channel command is written to `control_audit.jsonl` in the working directory (only `ts/command/ok/duration_ms`, no parameters or message content; in-memory buffering with batch flush about every 1 second/64 KB, rotating above 5 MB); tool schema/description changes only require editing `sidecar/telegram_mcp_server.py`.

- Empty-list paths / pending non-empty verification: the following read paths have so far been verified only with empty lists or error paths, and need non-empty data coverage: `approve_community_request`/`decline_community_request` (non-empty pending requests; `approve_all_community_requests`/`decline_all_community_requests` were only tested with empty lists), non-empty `get_community_peer_link_requests`, non-empty `get_archived_stories`, non-empty `get_chat_boost_list`, non-empty results of `get_archived_stickers` (as of 2026-12-23 none of the 46 test accounts has archived sticker sets); non-empty / write paths now verified live: non-empty `get_join_requests` (`join_request` section lists account 1's request) and non-empty `get_invite_importers` (after approval the importers list contains account 1), non-empty `get_pinned_stories` and real pin/unpin with `toggle_story_pinned`/`toggle_story_pinned_to_top` (`tier12` section asserts them after `send_story pinned=true`, passing live on 2026-12-23; after unpinning to top, the local `get_stories_by_id` `pinned_to_top` refresh delay remains, while server-side `get_pinned_stories` no longer returns `pinned_to_top`); `get_stories_by_id` hitting an existing story and real pin/unpin with `toggle_story_pinned`/`toggle_story_pinned_to_top` were verified on 2026-12-23 with imported account 11 (the 35 new accounts index 11–45 from `D:\path\to\tdata` can all send stories); a real `edit_close_friends` write was verified on 2026-12-23 with account 10 (set `1000000011`, then cleared).
- Pending / not implemented: channel stories remain blocked by `BOOSTS_REQUIRED`; sticker stories are not implemented because this layer's `scheme.h` has no `inputMediaSticker` constructor and tdesktop's `SendStoryMedia` does not support them; poll stories were verified unsupported server-side (`MEDIA_FILE_INVALID`) and reverted. Non-empty Communities approval (`get_community_peer_link_requests` etc.) needs another account to submit a community link request from a client; the control channel has no command for that, so non-empty data cannot be produced (`list_communities` is currently empty); a non-empty `get_chat_boost_list` needs a Premium account; non-empty `get_archived_stickers` remains blocked because none of the 46 accounts has archived sticker sets.

Future extensions:

- More advanced story types such as sticker stories (`send_story` currently supports photo/video, music, albums and media areas; poll stories are unsupported server-side and were removed).
- Restricted capabilities: paid media/Stars (`inputMediaPaidMedia`), Giveaways, inline WebView/Bot Apps, channel stories (requires boost), Premium multi-story album ordering, etc.
- Success paths pending live verification: successful `transcribe_voice` transcription (requires Premium; non-Premium returns `PREMIUM_ACCOUNT_REQUIRED`), `send_story_to_chat` with a public story (non-Premium account story quota exhausted), setting a real `set_emoji_status` (requires Premium/a valid status document; an invalid document returns `DOCUMENT_INVALID`), and real `report_messages`/`report_spam`/`report_reaction` reports (not tested per user request).
- Server limitations: `get_left_channels` now uses a takeout session, but Telegram allows initializing a takeout session only once per account every 24 hours, returning `TAKEOUT_INIT_DELAY_<seconds>` during the cooldown; `get_search_results_calendar` with `filter=all` returns `FILTER_NOT_SUPPORTED` (a specific filter such as `photo` is required); multi-emoji `send_reaction` keeps only the last reaction on non-Premium accounts; `set_authorization_ttl` returns `FRESH_RESET_AUTHORISATION_FORBIDDEN` on fresh-session accounts (older accounts can change it); `toggle_saved_dialog_pin` requires existing saved history for the dialog (otherwise `PEER_HISTORY_EMPTY`); `get_attach_menu_bot` returns `BOT_INVALID` for bots without an attach menu.
- Success-path regression for real channel stories (requires boost/Premium to post to a channel) and non-empty community link approval requests (`approve_community_request`/`decline_community_request` with a non-empty list); multi-story album ordering with a Premium account (multiple active stories at once).
- Paths not yet verified: leaving a basic group (test groups are not left per request), `approve_community_request`/`decline_community_request` with non-empty community link requests, reaction/viewer lists for broadcast channel stories (`send_story` to a channel returns `BOOSTS_REQUIRED`), multi-story ordering inside a story album (non-Premium accounts can only have 1 active story at a time; needs a Premium account or archived stories), real `toggle_todo_item` toggling (`send_todo_list` returns `PREMIUM_ACCOUNT_REQUIRED` on non-Premium accounts; needs a Premium account), and terminating a real other active session (the other iPhone session of account 10 was not logged out; `terminate_other_sessions` returned `FRESH_RESET_AUTHORISATION_FORBIDDEN` on the fresh session).
- Todo attached media: neither MTProto `todoList` nor tdesktop `TodoListData` has an attached media field, so it is not implementable at the protocol layer currently.

---

## 9. Incremental Development and Build Advice

tdesktop is a monolithic project; old build logs show linking `Telegram.exe` takes about 3–4 minutes per link (Debug 212 seconds, Release 195 seconds), but **day-to-day tool iteration no longer requires touching tdesktop**:

| Change | What to do | Time |
|---|---|---|
| Tool descriptions/schemas/parameter validation/MCP protocol details/new composite logic | Edit `sidecar/telegram_mcp_server.py` and restart the sidecar | Seconds |
| Minor return structure tweaks of existing control commands | Edit `control/control_api.cpp`, then incremental compile + link | Single-file compile + one link |
| New commands that need access to tdesktop internal data | Edit `control/control_api.cpp` (maybe `control_server.cpp`) + add the matching tool in the sidecar + incremental compile | Single-file compile + one link |

tdesktop-side optimization points:

1. Keep the `out` directory and only do incremental builds:
   ```powershell
   cmake --build <repo>\tdesktop\out --config Debug --target Telegram
   ```
2. Do not modify `Telegram/SourceFiles/stdafx.h` (PCH; changing it triggers a full rebuild); do not modify headers included by 360+ source files such as `core/application.h`; the bridge startup hook is already inside `application.cpp`.
3. New files are registered only once in `Telegram/CMakeLists.txt`; later changes to `.cpp` files do not trigger reconfiguration.
4. To check syntax, you can first use Ninja to compile only the object file target, then run a full link when runtime verification is needed.

