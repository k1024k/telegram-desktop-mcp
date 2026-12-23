English | [简体中文](README.zh-CN.md)

# Telegram Desktop MCP

A Model Context Protocol (MCP) bridge for a locally running Telegram Desktop
client. It has two parts:

1. **Telegram Desktop fork** — adds a loopback-only HTTP control channel
   (`POST /control`) and an "Import from tdata" account-import dialog to
   Telegram Desktop. The control channel exposes 318 backend commands covering
   accounts, chats, messages, media, polls, stories, stickers, folders,
   communities, group/channel administration, privacy, sessions, login flows
   and more.
2. **Python sidecar** — a stdio MCP server (`sidecar/telegram_mcp_server.py`,
   Python standard library only) that exposes **336 MCP tools** (318 backend
   commands + 18 composite tools, 138 read-only). Tool schemas, validation,
   profiles, resources, prompts and optional webhooks live in the sidecar, so
   they can be changed without rebuilding Telegram Desktop.

Full per-tool documentation: **[public/MCP.en.md](public/MCP.en.md)** ·
Chinese: **[public/MCP.md](public/MCP.md)**.

Web dashboard (demo): **[k1024k/telegram-desktop-mcp-dashboard](https://github.com/k1024k/telegram-desktop-mcp-dashboard)**.

## Architecture

```
MCP client (CodeBuddy / Claude / ...)
        │  MCP over stdio
        ▼
sidecar/telegram_mcp_server.py
        │  HTTP POST /control (127.0.0.1 only, Bearer token)
        ▼
Telegram Desktop (fork, control channel)
        │  MTProto
        ▼
Telegram servers
```

- The control channel listens on `127.0.0.1` only and validates the `Host`
  header (`127.0.0.1` / `localhost`).
- One request operates on one account, selected with `account_index`.
- The sidecar never talks to Telegram directly; every tool call becomes a
  control command handled by the running Telegram Desktop process.

## Requirements

- **Telegram Desktop fork** built from the changes in this repository (see
  below).
- **Python 3.11+** for the sidecar and tests (CI runs 3.11 and 3.12). The
  sidecar has no third-party dependencies.
- Optional: `pycryptodome` (`pip install pycryptodome`) only for the helper
  scripts `sidecar/passkey_soft.py` and `sidecar/tdata_tamper.py`.

## Getting the Telegram Desktop fork

The fork is based on upstream `telegramdesktop/tdesktop` `dev` at
`be80088b69` (2026-12-22, version 7.5.4): 30 commits, 25 files, about +50k
lines. The changes are shipped in two equivalent forms:

- **Patch series** — `patches/tdesktop/0001-*.patch` … `0030-*.patch`. On a
  clean upstream checkout at that base commit:

  ```bash
  git am patches/tdesktop/*.patch
  ```

- **Branch** — the maintainers' fork carries the same 30 commits on a branch
  based on upstream `dev`.

Then build Telegram Desktop with the official build instructions for your
platform (Windows / macOS / Linux).

## Running Telegram Desktop with the control channel

The control channel is **disabled by default**. It starts only when
`TDESKTOP_MCP_PORT` is set:

| Variable | Required | Description |
|---|---|---|
| `TDESKTOP_MCP_PORT` | yes (to enable) | Port to listen on (`127.0.0.1` only). Empty or invalid disables the channel. If busy, the next 20 ports are tried and the actual port is written to `control_server.json`. |
| `TDESKTOP_MCP_TOKEN` | strongly recommended | Bearer token required for `POST /control`. If empty, authentication is disabled and a warning is written to the log. |

Windows PowerShell:

```powershell
$env:TDESKTOP_MCP_PORT  = "8797"
$env:TDESKTOP_MCP_TOKEN = "<your-strong-random-token>"
.\Telegram.exe
```

Linux / macOS:

```bash
TDESKTOP_MCP_PORT=8797 TDESKTOP_MCP_TOKEN='<your-strong-random-token>' ./Telegram
```

When started, Telegram Desktop writes `control_server.json`
(`{"pid":..., "port":..., "requested_port":...}`) into its working directory.
Every command is appended to `control_audit.jsonl` in the same directory
(`ts`, `command`, `ok`, `duration_ms` only — never arguments or message
content; rotates above 5 MB).

Health check:

```bash
curl -s http://127.0.0.1:8797/health
# {"ok":true,"service":"tdesktop-control","version":"..."}
```

The fork also adds **Settings → Advanced → Import from tdata**, which imports
accounts from another Telegram Desktop `tdata` folder (supports local passcodes
and an optional verification step).

## Running the MCP sidecar

```bash
python sidecar/telegram_mcp_server.py
```

The process speaks MCP over stdio. Point your MCP client at it:

```json
{
  "mcpServers": {
    "telegram": {
      "type": "stdio",
      "command": "python",
      "args": ["/path/to/repo/sidecar/telegram_mcp_server.py"],
      "env": {
        "TDESKTOP_CONTROL_URL": "http://127.0.0.1:8797/control",
        "TDESKTOP_MCP_TOKEN": "<same-token-as-Telegram-Desktop>"
      }
    }
  }
}
```

### Sidecar environment variables

| Variable | Default | Description |
|---|---|---|
| `TDESKTOP_CONTROL_URL` | `http://127.0.0.1:8797/control` | Control channel URL. |
| `TDESKTOP_CONTROL_PORT_FILE` | unset | Path to `control_server.json`. When `TDESKTOP_CONTROL_URL` is not set, the sidecar reads the actual port from this file (and retries once on connection failure). The local contact-alias file is then stored next to this port file. |
| `TDESKTOP_MCP_TOKEN` | empty | Bearer token; must match `TDESKTOP_MCP_TOKEN` of Telegram Desktop. |
| `TDESKTOP_MCP_PROFILE` | `full` | Tool profile: `full` (336), `readonly` (138), `chat` (227), `admin` (296). Unknown values fall back to `full`. Filter order: profile → `ENABLE_TOOLS` → `READ_ONLY` → `DISABLE_TOOLS`. |
| `TDESKTOP_MCP_READ_ONLY` | unset | Set to `1` to hide all tools whose `readOnlyHint` is not true. |
| `TDESKTOP_MCP_ENABLE_TOOLS` | unset | Comma-separated allow-list of tool names. |
| `TDESKTOP_MCP_DISABLE_TOOLS` | unset | Comma-separated deny-list of tool names. |
| `TDESKTOP_MCP_RATE_LIMIT` | unset | Optional total calls-per-minute limit. |
| `TDESKTOP_MCP_WRITE_RATE_LIMIT` | unset | Optional write-tool calls-per-minute limit. |
| `TDESKTOP_MCP_DEBUG` | unset | Any non-empty value logs debug lines to stderr (stdout stays MCP-only). |
| `TDESKTOP_MCP_WEBHOOK_URL` | unset | Optional webhook target; a background thread polls events and POSTs them (at-least-once, backoff). |
| `TDESKTOP_MCP_WEBHOOK_TOKEN` | empty | Optional Bearer token sent with webhook requests. |
| `TDESKTOP_MCP_WEBHOOK_SECRET` | empty | Optional HMAC-SHA256 secret for `X-Telegram-Signature: sha256=<hex>`. |
| `TDESKTOP_MCP_WEBHOOK_EVENTS` | all | Optional comma-separated event-type filter (e.g. `new_message,offline_message`). |

The sidecar also serves MCP resources (`telegram://accounts`, `telegram://chats`,
`telegram://unread`, `telegram://events` and templates such as
`telegram://chats/{account_index}`) and prompts (`summarize_unread`,
`draft_reply`, `export_chat`).

## Tools

- **336 tools** = 318 backend control commands + 18 sidecar composite tools.
- **138 read-only tools** (`readOnlyHint: true`).
- Profiles: `full` 336, `readonly` 138, `chat` 227, `admin` 296.
- Composite tools include `get_chat_summary` (`get_chat_info` +
  `get_messages`) and `mark_chats_read` (loops `mark_chat_read`, resolves
  contact aliases, reports per-chat results).

See [public/MCP.en.md](public/MCP.en.md) for every tool's parameters, return
shape and error messages, and [public/MCP.md](public/MCP.md) for the Chinese
edition.

## Security notes

- The control channel binds to `127.0.0.1` only and rejects requests whose
  `Host` header is not `127.0.0.1` / `localhost`.
- **Always set a strong `TDESKTOP_MCP_TOKEN`** and pass the same value to the
  sidecar. If `TDESKTOP_MCP_TOKEN` is empty, Telegram Desktop disables
  authentication (with a log warning) and any local process can call the
  channel.
- `testtoken` appears in the repository only as a local development default for
  the test helpers (`sidecar/test_client.py`, `sidecar/test_write.py`,
  `sidecar/passkey_soft.py`); it is not a production credential. Override
  `TDESKTOP_MCP_TOKEN` when running tests against your own instance.
- The audit log records only timestamp, command name, success flag and
  duration; arguments and message content are never written.
- Write tools send, edit and delete real Telegram data. Use
  `TDESKTOP_MCP_PROFILE=readonly` or `TDESKTOP_MCP_READ_ONLY=1` when you only
  need read access, and never expose the control port to a network.
- `sidecar/passkey_soft.py` stores a private key in a local state file; treat
  that file as a credential and delete the passkey when done.

## Testing

Offline mock tests (no Telegram instance needed, used by CI):

```bash
python sidecar/test_mock.py
# All 1577 mock checks passed.
```

Live regression tests require a running Telegram Desktop with the control
channel enabled. They send real messages/stories and clean up what they create:

```bash
export TDESKTOP_MCP_LIVE_WRITE=1
export TDESKTOP_TEST_ONLY=default        # or tier12, join_request, ...
python sidecar/test_write.py
```

Current baseline: `default` 399 checks, `tier12` 134 checks, `join_request`
9 checks. `sidecar/test_write.py` supports `TDESKTOP_TEST_ONLY` /
`TDESKTOP_TEST_SKIP` section selection; see the script docstring and
[public/MCP.en.md](public/MCP.en.md) §7 for details. Story-based tests pick an
account with remaining story quota automatically.

CI: `.github/workflows/mock-tests.yml` runs `python sidecar/test_mock.py` on
ubuntu-latest and windows-latest with Python 3.11 and 3.12.

Release build: `.github/workflows/release.yml` (`workflow_dispatch` or a `v*`
tag push) builds the Windows x64 Release fork on `windows-latest` (checks out
the upstream base commit + `git am patches/tdesktop/*.patch`, prepares and
caches the third-party Libraries, runs `cmake --build --config Release --target
Telegram`), packages `telegram-desktop-mcp-<version>-win64.zip`, and when
publishing creates or updates the GitHub release for that tag.

## Repository layout

```
.github/workflows/mock-tests.yml   offline mock-test CI
.github/workflows/release.yml      Windows Release build + GitHub release
public/MCP.md                      tool reference (Chinese)
public/MCP.en.md                   tool reference (English)
patches/tdesktop/*.patch           Telegram Desktop fork patch series (30 patches)
sidecar/telegram_mcp_server.py     MCP stdio sidecar (stdlib only)
sidecar/test_mock.py               offline mock tests (1577 checks)
sidecar/test_write.py              live regression tests (opt-in)
sidecar/test_client.py             small MCP test client / CLI helper
sidecar/passkey_soft.py            optional software WebAuthn helper (needs pycryptodome)
sidecar/tdata_tamper.py            optional tdata test helper (needs pycryptodome)
README.md / README.zh-CN.md        English / Chinese README
CHANGELOG.md                       release notes
LICENSE                            GPL-3.0
```

The detailed per-version live verification records are kept in a private
maintainer archive and are not part of this repository.

## License

GPL-3.0. This project is a derivative work of
[Telegram Desktop](https://github.com/telegramdesktop/tdesktop) (GPL-3.0); see
[LICENSE](LICENSE) and upstream `LEGAL`.

## Links

- Web dashboard (demo): https://github.com/k1024k/telegram-desktop-mcp-dashboard
- Telegram channel: https://t.me/telehubbbb
