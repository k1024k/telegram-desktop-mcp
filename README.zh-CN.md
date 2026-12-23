[English](README.md) | 简体中文

# Telegram Desktop MCP

本地 Telegram Desktop 客户端的 Model Context Protocol (MCP) 桥接，由两部分组成：

1. **Telegram Desktop 派生版（fork）** — 在 Telegram Desktop 中嵌入仅监听本机回环地址的 HTTP 控制通道（`POST /control`）以及「从 tdata 导入」账号对话框。控制通道提供 318 个后端命令，覆盖账号、会话、消息、媒体、投票、故事、贴纸、文件夹、Communities、群/频道管理、隐私、会话管理、登录流程等。
2. **Python sidecar** — 一个 stdio MCP 服务（`sidecar/telegram_mcp_server.py`，仅使用 Python 标准库），暴露 **336 个 MCP 工具**（318 个后端命令 + 18 个组合工具，其中 138 个只读）。工具 schema、参数校验、profile、resources、prompts 和可选 webhook 都在 sidecar 中，修改无需重新编译 Telegram Desktop。

完整工具文档：**[public/MCP.md](public/MCP.md)**（中文）· **[public/MCP.en.md](public/MCP.en.md)**（英文）。

Web 控制台（演示）：**[k1024k/telegram-desktop-mcp-dashboard](https://github.com/k1024k/telegram-desktop-mcp-dashboard)**。

## 架构

```
MCP 客户端（CodeBuddy / Claude / ...）
        │  MCP over stdio
        ▼
sidecar/telegram_mcp_server.py
        │  HTTP POST /control（仅 127.0.0.1，Bearer token）
        ▼
Telegram Desktop（fork，控制通道）
        │  MTProto
        ▼
Telegram 服务器
```

- 控制通道只监听 `127.0.0.1`，并校验 `Host` 头（仅接受 `127.0.0.1` / `localhost`）。
- 一次请求只操作一个账号，通过 `account_index` 切换。
- sidecar 不直接访问 Telegram；每个工具调用都会变成运行中的 Telegram Desktop 进程处理的控制命令。

## 环境要求

- 使用本仓库改动构建的 **Telegram Desktop fork**（见下文）。
- **Python 3.11+** 运行 sidecar 和测试（CI 使用 3.11 与 3.12）。sidecar 无第三方依赖。
- 可选：`pycryptodome`（`pip install pycryptodome`），仅 `sidecar/passkey_soft.py` 与 `sidecar/tdata_tamper.py` 两个辅助脚本需要。

## 获取 Telegram Desktop fork

fork 基于上游 `telegramdesktop/tdesktop` `dev` 的 `be80088b69`（2026-12-22，版本 7.5.4）：30 个提交、25 个文件、约 +50k 行。改动以两种等价形式提供：

- **Patch 系列** — `patches/tdesktop/0001-*.patch` … `0030-*.patch`。在干净的对应上游提交上执行：

  ```bash
  git am patches/tdesktop/*.patch
  ```

- **分支** — 维护者 fork 的同一分支包含相同的 30 个提交，基于上游 `dev`。

然后按对应平台的官方构建说明编译 Telegram Desktop（Windows / macOS / Linux）。

## 启动带控制通道的 Telegram Desktop

控制通道**默认关闭**，只有设置 `TDESKTOP_MCP_PORT` 时才启动：

| 变量 | 是否必填 | 说明 |
|---|---|---|
| `TDESKTOP_MCP_PORT` | 启用时必填 | 监听端口（仅 `127.0.0.1`）。为空或非法值时不启用。端口被占用时自动顺延尝试后续 20 个端口，并把实际端口写入 `control_server.json`。 |
| `TDESKTOP_MCP_TOKEN` | 强烈建议设置 | `POST /control` 的 Bearer token。为空时关闭鉴权并在日志中警告。 |

Windows PowerShell：

```powershell
$env:TDESKTOP_MCP_PORT  = "8797"
$env:TDESKTOP_MCP_TOKEN = "<强随机 token>"
.\Telegram.exe
```

Linux / macOS：

```bash
TDESKTOP_MCP_PORT=8797 TDESKTOP_MCP_TOKEN='<强随机 token>' ./Telegram
```

启动后 Telegram Desktop 会在其工作目录写入 `control_server.json`（`{"pid":..., "port":..., "requested_port":...}`）。每条命令都会追加到同目录的 `control_audit.jsonl`（仅 `ts`、`command`、`ok`、`duration_ms`，不记录参数与正文；超过 5 MB 轮转）。

健康检查：

```bash
curl -s http://127.0.0.1:8797/health
# {"ok":true,"service":"tdesktop-control","version":"..."}
```

fork 还新增了 **设置 → 高级 → 从 tdata 导入**，可从另一个 Telegram Desktop `tdata` 文件夹导入账号（支持本地密码与可选校验步骤）。

## 运行 MCP sidecar

```bash
python sidecar/telegram_mcp_server.py
```

该进程通过 stdio 使用 MCP 协议，在 MCP 客户端中配置：

```json
{
  "mcpServers": {
    "telegram": {
      "type": "stdio",
      "command": "python",
      "args": ["/path/to/repo/sidecar/telegram_mcp_server.py"],
      "env": {
        "TDESKTOP_CONTROL_URL": "http://127.0.0.1:8797/control",
        "TDESKTOP_MCP_TOKEN": "<与 Telegram Desktop 相同的 token>"
      }
    }
  }
}
```

### sidecar 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `TDESKTOP_CONTROL_URL` | `http://127.0.0.1:8797/control` | 控制通道地址。 |
| `TDESKTOP_CONTROL_PORT_FILE` | 未设置 | `control_server.json` 路径。未设置 `TDESKTOP_CONTROL_URL` 时从该文件读取实际端口（连接失败会重读重试一次）；联系人别名文件也会放在该端口文件同目录。 |
| `TDESKTOP_MCP_TOKEN` | 空 | Bearer token，必须与 Telegram Desktop 的 `TDESKTOP_MCP_TOKEN` 一致。 |
| `TDESKTOP_MCP_PROFILE` | `full` | 工具 profile：`full`（336）、`readonly`（138）、`chat`（227）、`admin`（296）；未知值回退 `full`。过滤顺序：profile → `ENABLE_TOOLS` → `READ_ONLY` → `DISABLE_TOOLS`。 |
| `TDESKTOP_MCP_READ_ONLY` | 未设置 | 设为 `1` 时隐藏所有 `readOnlyHint` 不为 true 的工具。 |
| `TDESKTOP_MCP_ENABLE_TOOLS` | 未设置 | 逗号分隔的工具名白名单。 |
| `TDESKTOP_MCP_DISABLE_TOOLS` | 未设置 | 逗号分隔的工具名黑名单。 |
| `TDESKTOP_MCP_RATE_LIMIT` | 未设置 | 可选的每分钟总调用次数限制。 |
| `TDESKTOP_MCP_WRITE_RATE_LIMIT` | 未设置 | 可选的每分钟写工具调用次数限制。 |
| `TDESKTOP_MCP_DEBUG` | 未设置 | 任意非空值时向 stderr 输出调试日志（stdout 仅用于 MCP 协议）。 |
| `TDESKTOP_MCP_WEBHOOK_URL` | 未设置 | 可选 webhook 地址；后台线程轮询事件并 POST（at-least-once，失败退避）。 |
| `TDESKTOP_MCP_WEBHOOK_TOKEN` | 空 | 可选，webhook 请求携带的 Bearer token。 |
| `TDESKTOP_MCP_WEBHOOK_SECRET` | 空 | 可选，用于计算 `X-Telegram-Signature: sha256=<hex>` 的 HMAC-SHA256 密钥。 |
| `TDESKTOP_MCP_WEBHOOK_EVENTS` | 全部 | 可选，逗号分隔的事件类型过滤（如 `new_message,offline_message`）。 |

sidecar 同时提供 MCP resources（`telegram://accounts`、`telegram://chats`、`telegram://unread`、`telegram://events` 及 `telegram://chats/{account_index}` 等模板）和 prompts（`summarize_unread`、`draft_reply`、`export_chat`）。

## 工具概览

- **336 个工具** = 318 个后端控制命令 + 18 个 sidecar 组合工具。
- **138 个只读工具**（`readOnlyHint: true`）。
- profile：`full` 336、`readonly` 138、`chat` 227、`admin` 296。
- 组合工具包括 `get_chat_summary`（`get_chat_info` + `get_messages`）与 `mark_chats_read`（逐个 `mark_chat_read`，解析联系人别名，返回逐项结果）。

每个工具的参数、返回结构与错误信息见 [public/MCP.md](public/MCP.md)（中文）与 [public/MCP.en.md](public/MCP.en.md)（英文）。

## 安全说明

- 控制通道只绑定 `127.0.0.1`，并拒绝 `Host` 头不是 `127.0.0.1` / `localhost` 的请求。
- **务必设置强随机 `TDESKTOP_MCP_TOKEN`**，并在 sidecar 中使用相同值。`TDESKTOP_MCP_TOKEN` 为空时 Telegram Desktop 会关闭鉴权（日志警告），任何本地进程都可以调用控制通道。
- `testtoken` 仅作为测试辅助脚本（`sidecar/test_client.py`、`sidecar/test_write.py`、`sidecar/passkey_soft.py`）的本地开发默认值出现，不是生产凭据；对自己的实例运行测试时请覆盖 `TDESKTOP_MCP_TOKEN`。
- 审计日志只记录时间、命令名、成功标记与耗时，不记录参数和消息正文。
- 写工具会真实发送、编辑和删除 Telegram 数据。只需要读取时请使用 `TDESKTOP_MCP_PROFILE=readonly` 或 `TDESKTOP_MCP_READ_ONLY=1`，不要把控制端口暴露到网络。
- `sidecar/passkey_soft.py` 会在本地状态文件保存私钥，请将其视为凭据，用完后删除对应 passkey。

## 测试

离线 mock 测试（无需 Telegram 实例，CI 使用）：

```bash
python sidecar/test_mock.py
# All 1577 mock checks passed.
```

实机回归测试需要运行中的 Telegram Desktop 并启用控制通道。测试会发送真实消息/故事，并清理创建的内容：

```bash
export TDESKTOP_MCP_LIVE_WRITE=1
export TDESKTOP_TEST_ONLY=default        # 或 tier12、join_request 等
python sidecar/test_write.py
```

当前基线：`default` 399 项、`tier12` 134 项、`join_request` 9 项。`sidecar/test_write.py` 支持 `TDESKTOP_TEST_ONLY` / `TDESKTOP_TEST_SKIP` 选择分段，详见脚本顶部说明与 [public/MCP.md](public/MCP.md) 第 7 节；故事类测试会自动挑选仍有故事配额的账号。

CI：`.github/workflows/mock-tests.yml` 在 ubuntu-latest 与 windows-latest 上用 Python 3.11 / 3.12 运行 `python sidecar/test_mock.py`。

发布构建：`.github/workflows/release.yml`（`workflow_dispatch` 或推送 `v*` tag 触发）在 `windows-latest` 上构建 Windows x64 Release 版（checkout 上游基线提交 + `git am patches/tdesktop/*.patch`，准备并缓存第三方 Libraries，`cmake --build --config Release --target Telegram`），打包 `telegram-desktop-mcp-<version>-win64.zip`，发布时创建或更新该 tag 的 GitHub Release。

## 仓库结构

```
.github/workflows/mock-tests.yml   离线 mock 测试 CI
.github/workflows/release.yml      Windows Release 构建 + GitHub Release
public/MCP.md                      工具文档（中文）
public/MCP.en.md                   工具文档（英文）
patches/tdesktop/*.patch           Telegram Desktop fork 的 patch 系列（30 个）
sidecar/telegram_mcp_server.py     MCP stdio sidecar（仅标准库）
sidecar/test_mock.py               离线 mock 测试（1577 项）
sidecar/test_write.py              实机回归测试（需显式开启）
sidecar/test_client.py             小型 MCP 测试客户端 / 命令行辅助
sidecar/passkey_soft.py            可选软件 WebAuthn 辅助脚本（需 pycryptodome）
sidecar/tdata_tamper.py            可选 tdata 测试辅助脚本（需 pycryptodome）
README.md / README.zh-CN.md        英文 / 中文 README
CHANGELOG.md                       版本记录
LICENSE                            GPL-3.0
```

逐版本的详细实机验证记录保存在维护者私有留档中，不随本仓库发布。

## 许可

GPL-3.0。本项目是 [Telegram Desktop](https://github.com/telegramdesktop/tdesktop)（GPL-3.0）的派生作品；见 [LICENSE](LICENSE) 及上游 `LEGAL`。

## 链接

- Web 控制台（演示）：https://github.com/k1024k/telegram-desktop-mcp-dashboard
- Telegram 频道：https://t.me/telehubbbb
