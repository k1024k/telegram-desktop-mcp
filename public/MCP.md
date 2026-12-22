# Telegram Desktop MCP 文档（sidecar 架构）

**中文** | [English](MCP.en.md)

把当前已登录的 Telegram Desktop 实例的能力暴露给 AI 客户端（CodeBuddy Code 等），采用「**tdesktop 内置薄控制通道 + 独立 MCP sidecar 进程**」两层结构：

- Telegram Desktop 内只保留一个仅监听本机的 HTTP 控制通道（`POST /control`），负责访问客户端内部数据。
- MCP 协议层、工具 schema、工具描述和校验全部在独立的 Python sidecar 进程里，通过 stdio 与客户端通信。
- 改工具描述、schema、MCP 协议细节只需改 Python 文件，**不用重新编译 tdesktop**；只有新增需要访问客户端内部数据的能力时才需要重编 tdesktop。

路径与状态：

- tdesktop 源码：`<repo>\tdesktop`（上游 `dev` + 本地改动）
- MCP sidecar：`<repo>\sidecar\telegram_mcp_server.py`（仅用 Python 标准库）
- 客户端配置：`<repo>\.mcp.json`
- 当前状态：共 336 个 MCP 工具（318 个后端命令 + 18 个 sidecar 组合工具，含文件夹写操作（创建/修改/删除/排序/增删会话）、屏蔽用户（屏蔽/取消屏蔽/屏蔽列表）、Communities 写操作（创建/编辑/删除/关联会话/请求审批/封禁/参与者聊天）、故事音乐/相册/媒体区域/媒体替换、故事相册管理（列表/相册故事/创建/更新/删除/排序）、频道讨论群绑定/解绑、活跃会话列表与终止、账号登出/注销、云密码/两步验证管理（`get_password_state`/`set_cloud_password`/`remove_cloud_password`/`set_cloud_password_email`/`confirm_cloud_password_email`/`send_login_email_code`/`verify_login_email`）、通用消息回复串（`get_message_replies`）、用户名解析（`resolve_username`）、手机号解析（`resolve_phone`）、会话设置（`get_peer_settings`）、用户名可用性检查（`check_username`）、网页预览（`get_web_page_preview`）、机器人信息（`get_bot_info`）、频道推荐（`get_channel_recommendations`）、可用消息特效（`get_available_effects`）、把故事发送到会话（`send_story_to_chat`）、语音转文字（`transcribe_voice`）、管理公开频道列表（`get_admined_public_channels`）、举报消息/垃圾信息（`report_messages`/`report_spam`）、远程 URL 媒体（`send_external_media`）、实时位置（`send_live_location`/`stop_live_location`）、通知设置写入（`set_chat_notify_settings`）、贴纸/GIF 管理（`get_faved_stickers`/`get_recent_stickers`/`fave_sticker`/`toggle_sticker_set`/`save_gif`/`search_sticker_sets`/`get_featured_stickers`/`save_recent_sticker`/`get_my_stickers`/`read_featured_stickers`/`get_featured_emoji_stickers`/`search_emoji_sticker_sets`/`get_attached_stickers`/`download_sticker`/`get_archived_stickers`/`get_old_featured_stickers`/`get_stories_by_id`/`toggle_story_pinned`/`toggle_story_pinned_to_top`/`edit_close_friends`、`get_chat_summary`/`mark_chats_read`）、讨论群候选（`get_groups_for_discussion`）、置顶/归档故事（`get_pinned_stories`/`get_archived_stories`）、批量消息反应（`get_messages_reactions`）、可用反应列表/默认标签反应（`get_available_reactions`/`get_default_tag_reactions`）、账号会话 TTL（`get_authorization_ttl`/`set_authorization_ttl`/`change_authorization_settings`）、个人频道/联系人注册通知/铃声（`update_personal_channel`/`get_contact_sign_up_notification`/`set_contact_sign_up_notification`/`get_saved_ringtones`/`save_ringtone`）、已保存消息会话与历史（`get_saved_dialogs`/`get_pinned_saved_dialogs`/`get_saved_history`/`toggle_saved_dialog_pin`）、快捷回复（`get_quick_replies`/`get_quick_reply_messages`）、附件菜单机器人（`get_attach_menu_bots`/`get_attach_menu_bot`/`toggle_bot_in_attach_menu`）、Emoji 关键词（`get_emoji_keywords`/`get_emoji_keywords_languages`）、推荐文件夹（`get_suggested_dialog_filters`）、内联机器人（`get_inline_bot_results`/`send_inline_bot_result`）、反应设置（`get_top_reactions`/`get_recent_reactions`/`set_default_reaction`/`clear_recent_reactions`/`get_reactions_notify_settings`/`set_reactions_notify_settings`）、Emoji 状态（`get_emoji_status`/`set_emoji_status`）、搜索日历/位置（`get_search_results_calendar`/`get_search_results_positions`）、消息编辑数据/已读时间（`get_message_edit_data`/`get_outbox_read_date`）、管理机器人/可发故事频道（`get_admined_bots`/`get_chats_to_send_story`）、已退出频道（`get_left_channels`）、联系人状态（`get_contact_statuses`）、举报反应（`report_reaction`）、多表情反应（`send_reaction` 的 `emojis`）、所有 `send_*` 通用发送选项（`noforwards`/`invert_media`/`send_as`/`effect`）、强制网页预览（`send_message`/`reply_to_message` 的 `force_large_media`/`force_small_media`/`webpage_url`/`webpage_optional`）、未缓存消息自动补拉（编辑/删除/转发/反应/置顶/投票/媒体/翻译/机器人按钮等命令在本地缓存未命中时自动拉取一次再执行）、邀请链接预览（`get_chat_invite_info`）、故事反应（`send_story_reaction`）、会话通知设置读取（`get_chat_notify_settings`）、机器人菜单按钮查询、机器人内联/回复键盘按钮序列化与点击、标记未读、投票撤回、Todo 勾选、Bot 命令读取/设置/重置，媒体元数据/复用媒体/本地上传/媒体下载、投票创建/投票/结果/关闭/投票人列表、批量转发、相册发送、消息翻译、媒体 caption 编辑、归档会话/文件夹/故事只读、故事详情与媒体下载、故事浏览者/反应列表、Communities 只读与按社区查详情、频道/群组筛选阅读与频道详情、群/频道设置与修改、可用反应读取与设置、加入申请列表与审批/拒绝、邀请链接导入者、按链接读取消息、贴纸包/贴纸搜索（包/emoji）/贴纸发送/贴纸包详情/已保存 GIF、消息浏览量、Boost 状态与列表、论坛话题读写与按 id 查询/删除/置顶排序、个人资料修改（姓名/简介/用户名/生日/头像设置与移除）、新建普通群/频道、添加/移除群成员、编辑群/频道标题简介、导出/编辑/撤销/删除邀请链接、设置/移除群头像、加入/退出频道与群组、频道管理员日志、频道帖子评论、扫码登录（开始/轮询/提交两步验证密码/取消/接受 token）、手机号登录（发送验证码/提交验证码/重发/两步验证密码/取消）、Passkey 登录（初始化 WebAuthn 选项/平台认证器/提交断言/两步验证密码/轮询/取消）、Passkey 注册（开始注册/提交注册/列表/删除，可用本地私钥软件认证器完成注册与登录）、tdata 账号导入（识别 tdata 文件夹并导入其中已登录账号）、切换活动账号（`switch_account`）、发送状态追踪、实时事件与 webhook、离线事件补偿、消息统计、用户头像（`get_user_photos`/`get_peer_photo`/`download_user_photo`）、定时消息管理、FullPeer 主动刷新、搜索过滤、反应用户列表，本地视频/动画/音频/圆视频上传、媒体 spoiler、位置场所（venue）、联系人添加/删除、批量联系人导入/删除、带图/视频/文档投票、发布/编辑/删除/查看故事（支持隐私例外用户 `allow_users`/`exclude_users`）、编辑消息媒体（本地文件或复用已有媒体），以及位置/骰子/Todo/自定义 emoji 等；个人隐私设置读取与修改（`get_privacy_settings`/`set_privacy_setting`，支持头像/手机号/最后上线/通话/转发/语音/简介/生日/礼物自动保存等隐私键与例外用户）；群管理新增管理员任免/权限、成员限制/解封、管理员头衔、单成员详情、公开用户名、清空历史、解散群、普通群升级超级群、管理员日志事件过滤与导出，以及批量踢人/加人/限制/审批组合工具）；控制通道端口冲突时自动顺延并写 `control_server.json` 并记录 `control_audit.jsonl` 审计日志，sidecar 支持端口文件发现、线程池并发、MCP resources（含资源模板）/prompts/progress 通知、structuredContent/outputSchema、可选限流、webhook 推送与只读模式/工具白名单黑名单（`TDESKTOP_MCP_READ_ONLY`/`TDESKTOP_MCP_ENABLE_TOOLS`/`TDESKTOP_MCP_DISABLE_TOOLS`/`TDESKTOP_MCP_PROFILE`）；tdesktop 源码（含本轮新增文件夹/屏蔽/Communities/Bot 命令与故事编辑改动）已重新编译（0 warning）并在 46 账号测试实例上完成实机验证（`test_mock.py` 1577 项全过；sidecar v0.60.0 的工具 profile、组合工具与 `get_chat_summary`/`mark_chats_read` 已在测试实例实机验证；投票故事 `send_story_poll` 曾编译并实机验证，服务端对 `stories.sendStory`+`inputMediaPoll` 全部变体返回 `MEDIA_FILE_INVALID`，判定服务端不支持后已回退并移除）

---

## 1. 架构

```
┌─────────────────────┐   MCP stdio（换行分隔 JSON-RPC）   ┌──────────────────────────────┐
│ CodeBuddy / MCP 客户端│ ◀────────────────────────────────▶ │ python telegram_mcp_server.py │
└─────────────────────┘                                    │  tools/list / tools/call      │
                                                           └──────────────┬───────────────┘
                                                                          │ HTTP POST /control
                                                                          │ Authorization: Bearer ...
                                                                          ▼
                                                ┌──────────────────────────────────────────┐
                                                │ Telegram Desktop 主进程                    │
                                                │ Control::Server (QTcpServer, 仅 127.0.0.1) │
                                                │   └─ Control::Execute -> Main/Data/ApiWrap │
                                                └──────────────────────────────────────────┘
```

为什么这样分：

- 直接复用客户端已登录的 `tdata`、会话列表和消息缓存，不需要 Bot Token，也不需要 TDLib 重新登录。
- MCP 协议和工具定义迭代频繁，放在 Python 进程里秒级生效。
- tdesktop 侧只做「参数 JSON → 内部 API → 结果 JSON」的薄封装，改动面小、重编影响可控。

### 源码文件

| 文件 | 作用 |
|---|---|
| `tdesktop/Telegram/SourceFiles/control/control_server.h/.cpp` | `Control::Server`：环境变量配置、HTTP 解析、Host/Bearer 校验、命令分发与超时 |
| `tdesktop/Telegram/SourceFiles/control/control_api.h/.cpp` | `Control::Execute`：311 个底层命令（状态/账号/会话/归档会话/文件夹/文件夹会话/文件夹写操作/屏蔽用户/故事列表/故事详情/故事媒体下载/故事浏览者/故事反应/故事相册列表/相册故事/创建故事相册/更新故事相册/删除故事相册/排序故事相册/频道讨论群绑定/解绑/活跃会话/终止会话/终止其他会话/账号登出/账号注销/云密码状态/设置云密码/移除云密码/设置云密码恢复邮箱/确认云密码恢复邮箱/发送登录邮箱验证码/确认登录邮箱/消息回复串/解析用户名/解析手机号/会话设置/检查用户名/网页预览/机器人信息/频道推荐/可用消息特效/故事发送到会话/语音转文字/管理公开频道/举报消息/举报垃圾/远程 URL 媒体/实时位置/停止实时位置/通知设置写入/收藏贴纸/最近贴纸/收藏贴纸切换/贴纸包安装归档/保存 GIF/贴纸包搜索/推荐贴纸包/保存最近贴纸/我的贴纸包/标记推荐已读/推荐 Emoji 贴纸包/搜索 Emoji 贴纸包/讨论群候选/置顶故事/归档故事/批量消息反应/可用反应列表/默认标签反应/账号会话 TTL 查看/设置/授权设置修改/个人频道/联系人注册通知读取/设置/已保存铃声/保存铃声/已保存消息会话/置顶已保存会话/已保存消息历史/已保存会话置顶切换/快捷回复/快捷回复消息/附件菜单机器人/单个附件菜单机器人/附件菜单机器人开关/Emoji 关键词/Emoji 关键词语言/附带贴纸包/推荐文件夹/内联机器人查询/发送内联机器人结果/已退出频道/联系人状态/热门反应/最近反应/默认反应/清空最近反应/反应通知设置读取/反应通知设置写入/Emoji 状态读取/设置/搜索日历/搜索位置/消息编辑数据/发出消息已读时间/管理机器人/可发故事频道/举报反应/邀请链接预览/发送故事反应/会话通知设置读取/机器人菜单按钮/机器人按钮点击/标记未读/投票撤回/Todo 勾选/社区列表/社区写操作/消息/发送/编辑/编辑 caption/转发/批量转发/反应/置顶/联系人/论坛话题读取/论坛话题创建/编辑/关闭/重开/置顶/取消置顶/删除话题/置顶话题排序/论坛话题按 id/全局搜索/群成员/群设置/群设置修改/可用反应读取/设置可用反应/加入申请/批准加入申请/拒绝加入申请/邀请链接导入者/按链接读消息/贴纸包/搜索贴纸/发贴纸/贴纸包详情/已保存 GIF/消息浏览量/Boost 状态/Boost 列表/个人资料/用户名/生日修改/设置头像/移除头像/编辑邀请链接/撤销邀请链接/删除邀请链接/删除已撤销邀请链接/设置群头像/移除群头像/邀请链接/共同群组/新建普通群/新建频道/添加成员/移除成员/编辑群信息/导出邀请链接/加入会话/退出会话/管理员日志/帖子评论/扫码登录开始/轮询/提交密码/取消/接受 token/手机号登录/Passkey 登录/Passkey 注册（开始/提交/列表/删除）/tdata 账号导入/草稿/已读回执/通话记录/频道统计/位置/骰子/投票创建/投票/结果/关闭/投票人列表/Todo/定时消息/实时事件/离线事件补偿/发送状态/消息统计/用户头像/媒体信息/媒体下载/复用媒体/本地上传（图片/文档/语音/视频/动画/音频/圆视频）/相册发送/添加联系人/删除联系人/批量导入联系人/批量删除联系人/带图/视频/文档投票/发布故事/查看/编辑/删除故事/编辑消息媒体/消息翻译/反应用户/FullPeer 刷新等）的实现，调用 `Main::Domain` / `Data::Session` / `ApiWrap` / MTProto 请求；内置 `Control::EventHub`（订阅各账号 `newItemAdded`/`messageUpdates(Edited)`/`itemRemoved`/`itemDataChanges`/`historyUpdates(OutboxRead)`/`pollUpdates`/`peerUpdates(Name, Members)`/`chatAdminChanges`/`chatMemberRankChanges`，持久化到 `control_events.jsonl`）与 `SendTracker`（发送状态追踪） |
| `tdesktop/Telegram/SourceFiles/core/application.cpp` | 在 `Application::Private` 中持有 `Control::Server`：`run()` 里 `startDomain()` 后启动，析构开头关闭 |
| `tdesktop/Telegram/CMakeLists.txt` | 注册 `control/control_api.*`、`control/control_server.*` |
| `sidecar/telegram_mcp_server.py` | 独立 MCP stdio 服务器（Python 3 标准库）：`initialize`、`tools/list`、`tools/call`、`ping`、`resources/list|read|subscribe|unsubscribe`、`prompts/list|get`，支持进度通知、线程池并发与 webhook 后台线程；转发到控制通道 |
| `.mcp.json` | CodeBuddy 项目级 MCP 配置（`type: "stdio"` 指向 sidecar） |

> 设计上 tdesktop 只改了 `core/application.cpp`（4 行）+ `CMakeLists.txt`（4 行），没有改 `core/application.h` 等被大量源文件包含的头文件，避免大面积重编译。

---

## 2. 启用

### 2.1 启动 Telegram Desktop（开启控制通道）

通过环境变量控制，未设置 `TDESKTOP_MCP_PORT` 时不启动、不监听任何端口。

| 环境变量 | 说明 |
|---|---|
| `TDESKTOP_MCP_PORT` | 控制通道监听端口（仅 `127.0.0.1`）。为空或非法值时不启动。端口被占用时自动顺延尝试后续 20 个端口（+1..+20），日志会输出 `Port X is busy, using 127.0.0.1:Y instead`，并把实际端口写入工作目录的 `control_server.json`（`{port, requested_port, pid}`）。 |
| `TDESKTOP_MCP_TOKEN` | 可选 Bearer Token。设置后所有 `/control` 请求必须带 `Authorization: Bearer <token>`；留空时任何本机进程都可调用（日志警告）。 |

PowerShell 示例：

```powershell
$env:TDESKTOP_MCP_PORT  = "8797"
$env:TDESKTOP_MCP_TOKEN = "change-me-to-a-long-random-string"
& "<repo>\tdesktop\out\Debug\Telegram.exe"
```

启动后日志会出现：

```
Control Server Info: Listening on 127.0.0.1:8797, auth: bearer token
```

多实例：不同实例用不同 `-workdir`（独立 tdata 副本）即可同时运行；若端口冲突会自动顺延，实际端口可从各工作目录的 `control_server.json` 读取。

### 2.2 sidecar 环境变量

sidecar 由 CodeBuddy 按 `.mcp.json` 启动，也支持手工运行：

| 环境变量 | 默认 | 说明 |
|---|---|---|
| `TDESKTOP_CONTROL_URL` | 空 | 显式指定控制通道地址（如 `http://127.0.0.1:8797/control`）；设置后优先于端口文件 |
| `TDESKTOP_CONTROL_PORT_FILE` | 未设置 | 未设置 `TDESKTOP_CONTROL_URL` 时，从该 JSON 文件（Telegram 工作目录下的 `control_server.json`）读取 `port` 拼接 `http://127.0.0.1:<port>/control`；连接失败时会重新读取并重试一次（适配端口自动顺延/重启）。设置后联系人别名文件也改用该端口文件同目录下的 `contact_aliases.json`，实现多实例别名隔离；未设置时仍用 `sidecar/contact_aliases.json` |
| `TDESKTOP_MCP_TOKEN` | 空 | 与启动 Telegram 时设置的 Token 保持一致 |
| `TDESKTOP_MCP_DEBUG` | 未设置 | 设置任意非空值时向 stderr 输出调试日志（stderr 不参与 MCP 协议） |
| `TDESKTOP_MCP_WEBHOOK_URL` | 未设置 | 设置后启动后台线程：持续长轮询 `get_events` 并把事件 POST 到该 URL（JSON `{events, count, filtered_out, next_event_id, epoch, dropped_count}`；`epoch_changed` 时发送 `{type: "epoch_changed", epoch, previous_epoch, next_event_id}`） |
| `TDESKTOP_MCP_WEBHOOK_TOKEN` | 空 | 可选；webhook POST 带 `Authorization: Bearer <token>` 请求头 |
| `TDESKTOP_MCP_WEBHOOK_SECRET` | 空 | 可选；设置后对请求体计算 HMAC-SHA256，并带 `X-Telegram-Signature: sha256=<hex>` 请求头 |
| `TDESKTOP_MCP_WEBHOOK_EVENTS` | 空（全部） | 可选；逗号分隔的事件类型白名单（如 `new_message,offline_message,message_edited`），不匹配的事件会跳过但游标继续前进 |
| `TDESKTOP_MCP_RATE_LIMIT` | 0（关闭） | 可选；`tools/call` 全局限流：60 秒滑动窗口内最多调用次数，超出时返回 `isError: true` 和 `Rate limit exceeded (...); retry in Xs.` |
| `TDESKTOP_MCP_WRITE_RATE_LIMIT` | 0（关闭） | 可选；仅对非只读工具（`readOnlyHint != true`）生效的 60 秒窗口限流，用于保护发送/修改类 Telegram 请求；读工具不受影响 |
| `TDESKTOP_MCP_READ_ONLY` | 未设置 | 设为 `1`/`true`/`yes`/`on` 时进入只读模式：`tools/list` 只暴露 `annotations.readOnlyHint == true` 的工具（当前 138 个，写/发送/下载/登录/账号管理类全部隐藏），`tools/call` 调用被隐藏工具返回 `isError: true` 和 `Tool '<name>' is disabled in read-only mode (TDESKTOP_MCP_READ_ONLY).` |
| `TDESKTOP_MCP_PROFILE` | `full` | 可选；工具 profile 预设：`full`（全部 336 个）、`readonly`（仅只读 138 个，等同 `TDESKTOP_MCP_READ_ONLY`）、`chat`（只读 + 聊天写操作共 227 个）、`admin`（除账号/登录/安全类 40 个外的 296 个）；未知值记录日志并回退为 `full`。过滤顺序：profile 最先，然后 `ENABLE_TOOLS`、`READ_ONLY`、`DISABLE_TOOLS`；被 profile 隐藏的工具调用返回 `Tool '<name>' is not available in profile '<profile>' (TDESKTOP_MCP_PROFILE).` |
| `TDESKTOP_MCP_ENABLE_TOOLS` | 空（全部） | 可选；逗号（或分号）分隔的工具名白名单：只暴露并允许列出的工具，未列出工具在 `tools/list` 中隐藏，调用返回 `Tool '<name>' is not enabled (not listed in TDESKTOP_MCP_ENABLE_TOOLS).`；若列表里全是未知名称则一个工具都不暴露（fail-closed），未知名称可通过 `TDESKTOP_MCP_DEBUG` 日志查看 |
| `TDESKTOP_MCP_DISABLE_TOOLS` | 空 | 可选；逗号（或分号）分隔的工具名黑名单：隐藏并拒绝列出的工具，调用返回 `Tool '<name>' is disabled by TDESKTOP_MCP_DISABLE_TOOLS.`；未知名称忽略。组合顺序：先 `ENABLE_TOOLS` 白名单，再 `READ_ONLY` 过滤非只读工具，最后排除 `DISABLE_TOOLS` |

---

## 3. 客户端接入

`<repo>\.mcp.json`（已创建）：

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

- CodeBuddy 按需拉起 sidecar 进程，通过 stdin/stdout 交换换行分隔的 JSON-RPC 2.0 消息。
- `${TDESKTOP_MCP_TOKEN}` 在客户端侧按环境变量展开；需要与启动 Telegram 时的值一致（也可以直接把 Token 写进 `env`，但不要提交到公开仓库）。
- CodeBuddy 中通过 `/mcp` 查看连接状态，工具名显示为 `mcp__telegram__<tool>`。
- 写操作建议保留人工确认：

```jsonc
{
  "permissions": {
    "ask": ["mcp__telegram__send_message"]
  }
}
```

---

## 4. 协议实现

### 4.1 sidecar：MCP over stdio

- 传输：stdin/stdout，每行一条 JSON-RPC 2.0 消息，UTF-8，紧凑 JSON；stdout 只输出协议消息，日志只写 stderr。
- 并发：stdin 读线程把每条消息提交给 `ThreadPoolExecutor`（16 个 worker），响应按 JSON-RPC `id` 匹配，可乱序返回；stdout 写入由锁保护。因此 `wait_for_events` / `wait_for_new_message` 等等待型工具运行期间，其他工具调用可以正常并行处理。联系人别名文件的读写也有锁保护。
- 进度通知：`tools/call` 支持 `params._meta.progressToken`，`wait_for_events`、`wait_for_new_message`、`get_history`/`export_*` 等长操作会发送 `notifications/progress`（`{progressToken, progress, total?, message?}`）。
- 结构化输出：每个工具在 `tools/list` 中都带 `outputSchema`（对象类型、`additionalProperties: true`）；`tools/call` 结果除 `content` 文本外同时返回 `structuredContent`（成功时为结果 JSON 对象，失败时为 `{"error": "..."}`）。
- 限流：可选环境变量 `TDESKTOP_MCP_RATE_LIMIT`（全局）和 `TDESKTOP_MCP_WRITE_RATE_LIMIT`（仅写工具）按 60 秒滑动窗口限制 `tools/call` 次数，默认关闭；超限返回 `isError: true` 和剩余重试秒数。
- Resources：暴露 `telegram://accounts`、`telegram://chats`、`telegram://unread`、`telegram://events` 四个只读 JSON 资源，以及资源模板 `telegram://chats/{account_index}`、`telegram://unread/{account_index}`、`telegram://events/{since_id}`；`resources/subscribe` 支持 `telegram://events`（以及 `chats`/`unread`），事件到达时发送 `notifications/resources/updated`。
- Prompts：内置 `summarize_unread`、`draft_reply`、`export_chat` 三个 prompt 模板。
- Webhook：设置 `TDESKTOP_MCP_WEBHOOK_URL` 后额外启动一个 daemon 线程，独立长轮询事件并 POST 到该 URL（at-least-once：POST 失败按 1s/2s/4s/8s 退避重试 5 次，仍失败则等待 5 秒后以同一游标重试，不推进游标）；支持事件类型过滤与 HMAC 签名，与 MCP 工具消费互不影响。
- 工具注解：`tools/list` 中每个工具都包含 `readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint` 四项。
- 支持的方法：

| 方法 | 说明 |
|---|---|
| `initialize` | 返回 `protocolVersion`、`capabilities: {tools: {listChanged: false}, resources: {subscribe: true, listChanged: false}, prompts: {listChanged: false}}`、`serverInfo: {name: "telegram-mcp", version: "0.38.0"}`、`instructions`。支持版本：`2025-06-18`、`2025-03-26`、`2024-11-05`；回显受支持版本，否则回退 `2025-03-26`。 |
| `notifications/initialized` 及其他 `notifications/*` | 无 `id` 通知不回任何消息。 |
| `ping` | 返回 `{}`。 |
| `tools/list` | 返回 336 个工具的 `name` / `description` / `inputSchema` / `outputSchema` / `annotations`。 |
| `tools/call` | `params: { name, arguments, _meta? }`；转发到控制通道后包装为 MCP 工具结果（含 `content`、`structuredContent`、`isError`）。 |
| `resources/list` / `resources/templates/list` | 列出 4 个静态资源和 3 个资源模板。 |
| `resources/read` | 读取静态资源或按模板实例化（如 `telegram://chats/0`、`telegram://events/0`），返回 `contents: [{uri, mimeType: "application/json", text}]`；未知资源或非法模板参数返回 `-32002`。 |
| `resources/subscribe` / `resources/unsubscribe` | 订阅/取消订阅资源更新通知（仅支持 `telegram://events`、`telegram://chats`、`telegram://unread`）。 |
| `prompts/list` / `prompts/get` | 列出/渲染 prompt 模板；缺少必填参数返回 `-32602`。 |

- 错误处理：
  - JSON 解析失败：`-32700`；非 `"2.0"` 或缺少 `method`：`-32600`；方法不存在：`-32601`。
  - 单个请求支持批量数组（逐项处理并返回数组）。
  - 工具执行失败统一放在 `result`：`{ "content": [{ "type": "text", "text": "<错误信息>" }], "isError": true }`；成功时 `text` 是结果对象的紧凑 JSON 字符串，`isError: false`。

### 4.2 控制通道：`POST /control`

请求（带 `Content-Type: application/json`）：

```json
{
  "command": "list_chats",
  "args": { "limit": 10 }
}
```

成功响应（HTTP 200）：

```json
{ "ok": true, "result": { "chats": [], "total": 0, "has_more": false, "chats_loaded": true } }
```

失败响应（HTTP 200 或 4xx）：

```json
{ "ok": false, "error": "Active account is not logged in yet." }
```

HTTP 端点与约束：

| 方法与路径 | 行为 |
|---|---|
| `POST /control` | 执行命令，返回 `application/json` |
| `GET /health` | 返回 `{"ok":true,"service":"tdesktop-control","version":"<AppVersionStr>"}`（不校验 Token，仍校验 Host） |
| `GET /control` | `405`，`Allow: POST` |
| `DELETE /control` | `204` |
| `OPTIONS /control` | `204` |

- 只接受 `Content-Type: application/json`（可带 charset），否则 `415`。
- 必须带 `Content-Length`（不支持 `Transfer-Encoding: chunked`），否则 `411` / `400`。
- 请求体上限 1 MB（超过 `413`）；请求头上限 64 KB（超过 `431`）。
- 校验 `Host` 只允许 `127.0.0.1[:端口]` / `localhost[:端口]`，否则 `403`（防 DNS rebinding）。
- 开启 Token 时校验 `Authorization: Bearer <token>`，失败返回 `401` + `WWW-Authenticate: Bearer`。
- 每个响应 `Connection: close`，无长连接、无 CORS、无会话 ID。
- 命令整体超时 60 秒（内部控制：历史拉取 8 秒、发消息等待 12 秒、媒体下载 45 秒、其他实时请求 12 秒）。
- 审计日志：每个 `/control` 命令执行结束（含成功、失败和超时）都会记录一行 JSON：`{"ts": <Unix 秒>, "command": "<命令名>", "ok": <bool>, "duration_ms": <耗时>}`；只记录命令名、耗时和成功状态，不记录参数、消息正文或 Token。记录先进入内存缓冲，累计 64 KB 或约 1 秒定时批量追加写入工作目录的 `control_audit.jsonl`（`aboutToQuit` 与控制服务 stop 时强制 flush），避免每个请求开关文件阻塞 UI 线程；flush 时检查文件超过 5 MB 则轮转为 `control_audit.jsonl.1`。
- 线程模型：`control/control_server.cpp` 的 `ControlWorker` 运行在独立 `QThread` 中，负责 `QTcpServer`/`QTcpSocket`、HTTP 解析、JSON 序列化、审计日志写入和命令超时计时；只有 `Control::Execute` 通过 `QMetaObject::invokeMethod(qApp, ..., Qt::QueuedConnection)` 回到 UI 主线程执行，完成回调再 queued 回 worker 线程调用 `finishCommand` 写响应；`Server::Private::stop()` 阻塞调用 `stopOnThread` 刷新审计日志并退出线程。
- sidecar 请求控制通道超时 25 秒。

---

## 5. 工具参考

工具定义在 `sidecar/telegram_mcp_server.py`（当前共 336 个：318 个后端命令 + 18 个 sidecar 组合工具）；除组合工具外，控制通道命令名与工具名一致。通用约定：

- 返回字段中的 Telegram ID 均用字符串表示（`chat_id`、`from_id`、`user_id`），避免 JavaScript 精度丢失；请求中的 `chat` 可直接传回该字符串。
- `account_index`：来自 `list_accounts` 的 `index`，不传时使用当前活跃账号。
- 读取消息时，正文超过 4096 字符会截断并标记 `text_truncated: true`；写入类工具（`send_message`、`reply_to_message`、`edit_message`、`edit_scheduled_message`、`set_draft` 以及媒体/文件发送的 `caption`）在 sidecar 和后端都会校验 4096 字符上限并拒绝超长文本。
- 发送类工具（`send_message`、`reply_to_message`、`send_contact`、`send_location`、`send_dice`、`send_poll`、`send_todo_list`、`send_existing_media`、`send_photo`、`send_document`、`send_voice`、`send_album`、`send_video`、`send_animation`、`send_audio`、`send_video_note`、`send_sticker`、`forward_message`）支持可选 `silent`（boolean，静音发送）和 `schedule_date`（Unix 秒时间戳，必须晚于当前时间，或 `2147483646` 表示“对方在线时发送”）；定时发送成功时返回 `scheduled: true` 和 `schedule_date`。`schedule_date` 必须在未来，否则直接报错。
- 发送状态追踪：上述发送工具（除 `reply_to_message` 透传 `send_message` 的返回值外）成功或返回 queued 时都会带 `send_id`，确认后尽量带 `message_id`（本地/服务端消息 id）；可用 `get_send_status` 按 `send_id` 刷新状态（`pending` / `confirmed` / `failed`）。
- 搜索过滤：`search_messages` / `search_global_messages` 支持 `filter`（`all`/`photo`/`video`/`photo_video`/`document`/`url`/`gif`/`voice`/`music`/`chat_photos`/`phone_calls`/`round_voice`/`round_video`/`mentions`/`geo`/`contacts`/`pinned`/`poll`）、`min_date` / `max_date`（Unix 秒）；`search_messages` 还支持 `from`（群组/频道/收藏夹中按发送者过滤）。使用非 `all` 过滤器时 `query` 可为空。
- 定时消息的 `message_id`：`get_scheduled_messages` 返回的是服务端定时消息 id（不是本地消息 id），用于 `delete_scheduled_message`、`send_scheduled_now`、`edit_scheduled_message`。
- 实时事件：`get_event_cursor` 返回 `head_event_id` / `epoch` / `dropped_count`；`get_events` 和 `wait_for_events` 用 `since_id` 消费事件、用 `epoch` 检测 Telegram Desktop 重启，并支持 `types` 按事件类型过滤和 `has_more`/`next_event_id` 分页（每次最多 100 条，超过需多次调用）。事件类型包括 `new_message`、`offline_message`、`message_edited`、`message_deleted`、`reaction`、`read_outbox`、`poll_updated`、`pinned_changed`、`member_changed`、`chat_title_changed`、`admin_changed`；事件缓冲区持久化在 Telegram 工作目录的 `control_events.jsonl`（最多保留 2000 条），追加写入同样走内存缓冲（累计 256 KB 或约 1 秒批量 flush，退出时强制 flush），`event_id` 跨重启继续递增。
- 媒体与文件：`get_media_info` 读取已缓存消息的媒体元数据；`download_media` 把消息的图片/文档下载到本地（上限 50 MB）；`send_existing_media` 复用 Telegram 上已有的图片/文档（无需上传，支持 `message_id`、`document_id` 或 `photo_id`）；`send_photo` / `send_document` / `send_voice` / `send_video` / `send_animation` / `send_audio` / `send_video_note` 上传本地文件（走 `ApiWrap::sendFiles` → `FileLoadTask`）；`send_album` 把 2–10 个本地文件作为相册发送（全部为图片/视频，或全部为文档）。图片/文档/视频/动画/相册支持 `spoiler: true` 隐藏媒体内容直到点击。
- MCP 资源：`telegram://accounts`、`telegram://chats`、`telegram://unread`、`telegram://events`；prompt 模板：`summarize_unread`、`draft_reply`、`export_chat`。

### 5.1 `get_status`

获取客户端状态，不需要账号参数，未登录时不报错。

- 参数：无
- 返回示例：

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

列出 `Main::Domain` 中所有账号槽位。

- 参数：无
- 返回示例：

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

遍历主会话列表（`Data::Session::chatsList()->indexed()->all()`），按最近活跃排序。

- 参数：

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `account_index` | integer | 活跃账号 | 账号索引 |
| `limit` | integer | 20 | 1–100 |
| `offset` | integer | 0 | 跳过前 N 条匹配结果 |
| `type` | string | `all` | 可选类型过滤：`all`、`user`、`bot`、`group`（普通群/超级群）、`channel`（广播频道） |
| `query` | string | 无 | 按标题或用户名子串过滤，忽略大小写 |

- 返回示例：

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

- `type` 取值：`user`、`bot`、`group`（普通群和超级群）、`channel`、`unknown`。
- 仅包含主列表会话；归档会话、论坛主题不在本工具范围。

### 5.4 `get_messages`

读取指定会话的消息，按 `message_id` 从新到旧返回。

- 参数：

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `chat` | string | 必填 | `list_chats` 返回的 `chat_id` 或 `@username` |
| `limit` | integer | 20 | 1–100 |
| `before_id` | integer | 0 | 只取 `message_id < before_id` 的消息 |
| `fetch` | boolean | true | 本地缓存不足时是否向服务端请求一页历史 |
| `account_index` | integer | 活跃账号 | 账号索引 |

- 工作方式：
  1. 先从本地已加载消息按 `message_id` 递减扫描（单次最多扫描 1000 个 id 位置）。
  2. 数量不足且 `fetch=true` 时调用 `ApiWrap::requestHistory`（`LoadDirection::Before`，一页 50 条），等待最多 8 秒后重新扫描。
  3. 超时或仍未取满时标记 `incomplete: true`。
- 消息对象在存在机器人键盘（内联键盘 `replyInlineMarkup` 或回复键盘 `replyKeyboardMarkup`）时额外返回 `reply_markup: {inline: bool, rows: [[{text, type, data?, url?, button_id?, forward_text?}]]}`：`type` 为 `HistoryMessageMarkupButton::Type` 小写名（`default`/`url`/`callback`/`callback_with_password`/`request_phone`/`request_location`/`request_poll`/`request_peer`/`switch_inline`/`switch_inline_same`/`game`/`buy`/`auth`/`user_profile`/`web_view`/`simple_web_view`/`copy_text`/`disabled`/`suggest_decline`/`suggest_accept`/`suggest_change`/`create_bot`/`other`）；`callback`/`callback_with_password` 的 `data` 为 base64，`url`/`web_view`/`simple_web_view`/`auth`/`user_profile` 输出 `url`（UTF-8）；`inline=false` 表示机器人回复键盘（`ReplyMarkupFlag::Inline` 未设置）。`fetch=true` 拉取历史时会同步更新已有消息的 `reply_markup`（解决本地缓存缺失键盘问题）。
- 返回示例：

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

以当前登录用户身份发送消息（真实发送，非草稿）；支持纯文本和富文本（`parse_mode` 或 `entities`），支持静音发送和定时发送。

- 参数：

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `chat` | string | 必填 | `chat_id` 或 `@username` |
| `text` | string | 必填 | 非空文本；使用 `parse_mode` 时为带格式标记的原文 |
| `parse_mode` | string | 无 | `Markdown` / `MarkdownV2` / `HTML`；sidecar 解析成纯文本 + `entities` 后发给后端 |
| `entities` | array | 无 | 显式实体数组：`{type, offset, length}`（UTF-16 偏移）；`type` 支持 `bold`、`italic`、`underline`、`strike`、`spoiler`、`code`、`pre`（可选 `language`）、`blockquote`、`text_link`（必填 `url`）、`url`、`custom_emoji`（必填 `custom_emoji_id`）。不能与 `parse_mode` 同时使用 |
| `reply_to_id` | integer | 0 | 回复的消息 `message_id` |
| `silent` | boolean | 无 | 可选；`true` 静音发送，`false` 明确关闭静音，不传则沿用客户端默认设置 |
| `schedule_date` | integer | 0 | 可选；Unix 秒时间戳（必须晚于当前时间，`2147483646` 表示“对方在线时发送”），设置后消息进入定时消息列表而非立即发送 |
| `disable_web_page_preview` | boolean | false | 可选；`true` 时设置 `no_webpage` 标志，不生成链接预览 |
| `web_page_preview` | boolean | true | 可选；设为 `false` 等同 `disable_web_page_preview=true` |
| `force_large_media` | boolean | false | 可选；通过 `inputMediaWebPage` 强制大图预览（走 `messages.sendMedia`），不能与 `force_small_media` 同时使用 |
| `force_small_media` | boolean | false | 可选；通过 `inputMediaWebPage` 强制小图预览，不能与 `force_large_media` 同时使用 |
| `webpage_url` | string | 自动提取 | 可选；`inputMediaWebPage` 的预览 URL，强制预览且未提供时自动从文本中提取第一个 `http(s)://` 链接 |
| `webpage_optional` | boolean | true | 可选；`inputMediaWebPage` 的 TL `optional` 标志（后端也兼容 `optional` 别名） |
| `noforwards` | boolean | false | 可选；禁止转发/保存该消息（TL `noforwards`） |
| `invert_media` | boolean | false | 可选；媒体显示在文字上方（TL `invert_media`） |
| `send_as` | string | 无 | 可选；以指定用户/频道身份发送（会话 id 或 `@username`，需在已加载会话列表中；普通群会被拒绝） |
| `effect` | integer/string | 无 | 可选；消息特效 id，来自 `get_available_effects` |
| `account_index` | integer | 活跃账号 | 账号索引 |

- 通用发送选项：`noforwards`、`invert_media`、`send_as`、`effect` 也适用于所有 `send_*` 工具（媒体上传、相册、已有媒体、贴纸、联系人、位置、骰子、投票、Todo 与 `send_story_to_chat`），写入 `Api::SendOptions` 并传给 `MTPmessages_SendMessage` / `SendMedia` / `SendMultiMedia`（核心 `SendOptions.noForwards` 已新增，并在 `api_sending.cpp` 与 `apiwrap.cpp` 各发送路径透传）。`send_as` 从已加载会话列表解析，且必须是用户或频道。

- 富文本解析：`Markdown`/`MarkdownV2` 支持 `*bold*` 或 `**bold**`、`_italic_`、`__underline__` 或 `^^underline^^`、`~strike~` 或 `~~strike~~`、`||spoiler||`、`` `code` ``、```` ```lang\npre``` ````、`[text](url)`、行首 `> quote`；`HTML` 支持 `<b>/<strong>`、`<i>/<em>`、`<u>/<ins>`、`<s>/<strike>/<del>`、`<code>`、`<pre>`、`<a href>`、`<blockquote>`、`<tg-spoiler>`、`<span class="tg-spoiler">`；`\` 可转义 Markdown 标记。解析后 `text` 为空会返回错误。
- 后端也直接接受 `tags`（`[{offset, length, id}]`，`id` 为 tdesktop 输入框标签如 `**`、`__`、`~~`、`` ` ``、```` ```lang ````、`||`、`^^`、`>` 或链接 URL，不允许重叠）。
- `custom_emoji` 实体：`text` 中对应位置放一个自定义 emoji 占位字符（通常 UTF-16 长度 2，如 `😀`），`custom_emoji_id` 为 Telegram 自定义 emoji 的 document id（数字字符串或正整数）；`ConvertEntitiesToTextTags` 会转成 `CustomEmojiLink` tag，再由 `Api::EntitiesToMTP` 发送；账号是否能用自定义 emoji 由 Telegram 服务端校验。
- 实现：后端把 `entities` 用 `TextUtilities::ConvertEntitiesToTextTags` 转成 `TextWithTags::Tags`，设置 `TextWithTags{ .text, .tags }`；`Api::SendAction(history)` + `Api::MessageToSend`，`silent`/`schedule_date` 写入 `action.options.silent` / `action.options.scheduled`。单个骰子 emoji 仍交给 `Api::SendDice`；普通文本用 `TextUtilities::PrepareForSending` 处理后通过 `Api::PrepareSendMedia` 同级的 `MTPmessages_SendMessage` + `Data::Histories::sendPreparedMessage` 发送（含实体、草稿清理、回复、静音、定时等 flags），等待服务端响应，最长 12 秒。
- 成功返回：`{ "chat_id": "123456789", "sent": true, "send_id": "1", "message_id"?: <本地/服务端消息 id> }`；定时发送时额外返回 `"scheduled": true, "schedule_date": <时间戳>`。可用 `get_send_status` 按 `send_id` 查询后续状态。
- 被 Telegram 拒绝：`isError: true`，错误文本为 `Send failed: <错误类型>`（例如 `CHAT_WRITE_FORBIDDEN`、`PEER_FLOOD`、`SLOWMODE_WAIT_...`、`PREMIUM_ACCOUNT_REQUIRED`），不再只返回通用提示；无法发送文本的会话在发送前直接返回 `You cannot send messages to this chat.`。
- 12 秒内未确认：仍返回成功结果，但 `{ "chat_id": "...", "sent": false, "queued": true, "confirmed": false, "send_id": "1" }`（定时发送同样带 `scheduled`/`schedule_date`）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.6 `get_chat_info`

获取单个会话/用户的详细信息。

- 参数：`chat`（必填）、`fetch`（可选 boolean，默认 false：先调用 `ApiWrap::requestFullPeer` 请求 FullPeer 信息并最多等待 8 秒，再返回；超时则返回当前缓存值）、`account_index`（可选）
- 返回字段：`chat_id`、`type`、`title`、`username`、`photo_id?`（会话/用户头像的 photo id，无头像时省略）、`about`、`verified`、`premium`、`bot`、`is_self`、`broadcast`、`megagroup`、`forum`；频道/超级群还包含 `members_count_known`、`members_count`、`admins_count`、`restricted_count`、`kicked_count`、`pending_requests_count`、`am_in`（当前账号是否已加入）、`am_creator`、`has_admin_rights`、`can_post_messages`、`slowmode_seconds`、`adds_signature`、`signature_profiles`、`is_public`、`invite_link?`、`usernames`、`discussion_link_known`、`discussion_chat_id?`、`discussion_title?`、`linked_community_id?`；以及 `unread`、`unread_mentions`、`unread_reactions`、`muted`、`last_message`。

### 5.7 `search_messages`

在单个会话内搜索消息（直接构造 `messages.search` 请求，支持文本、内容过滤、日期范围和发送者过滤）。

- 参数：
  - `chat`（必填）
  - `query`（字符串；`filter` 为 `all` 或未指定时必填非空；其他过滤器下可为空）
  - `filter`（可选，默认 `all`）：`all`、`photo`、`video`、`photo_video`、`document`、`url`、`gif`、`voice`、`music`、`chat_photos`、`phone_calls`、`round_voice`、`round_video`、`mentions`、`geo`、`contacts`、`pinned`、`poll`
  - `min_date` / `max_date`（可选，Unix 秒，0 = 不限；`max_date` 为过去时间可用于限定历史范围；`min_date` 大于 `max_date` 报错）
  - `from`（可选，用户 id 或 `@username`；仅群组、频道和 Saved Messages 支持，私聊传入会报错）
  - `limit`（1–50，默认 20）、`account_index`（可选）
- 返回：`chat_id`、`query`、`pinned`（`filter == "pinned"`）、`filter`、`min_date`、`max_date`、`messages`（同 `get_messages` 的消息结构）、`count`、`total`（服务端匹配总数）
- 超时 10 秒返回 `isError: true`；不支持的 `filter` 返回 `Unsupported filter: ...`。
- 说明：Telegram 服务端可能忽略“未来时间”的 `min_date`（实测 `min_date` 设为当前时间之后时结果不受限），需要限定范围时建议用 `max_date`。

### 5.8 `get_pinned_messages`

获取会话的置顶消息。

- 参数：`chat`（必填）、`limit`（1–50，默认 20）、`account_index`（可选）
- 返回：`chat_id`、`query: ""`、`pinned: true`、`messages`、`count`、`total`；超时 10 秒返回错误。

### 5.9 `list_unread_chats`

列出有未读消息的会话（sidecar 复合工具：调用 `list_chats` 取最近 100 个会话后按 `unread > 0` 过滤，不需要 tdesktop 新增命令）。

- 参数：`limit`（1–100，默认 20）、`account_index`（可选）
- 返回：`chats`、`total`（最近 100 个会话中未读会话数）、`has_more`、`scanned_chats`、`note`。

### 5.10 `mark_chat_read`

将会话标记为已读（`Data::Histories::readInbox`）。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`chat_id`、`marked_read: true`、`unread_before`。实际已读同步可能异步完成。

### 5.11 `mute_chat`

静音或取消静音会话（`NotifySettings::update`）。

- 参数：`chat`（必填）、`muted`（必填 boolean）、`seconds`（可选整数，默认 0：`muted=true` 时 0 表示永久静音，>0 表示静音该秒数；`muted=false` 时忽略）、`account_index`（可选）
- 返回：`chat_id`、`muted`（更新后的实际状态）、`seconds`。

### 5.12 `edit_message`

编辑当前用户发送的文本消息（`Api::EditTextMessage`）；支持纯文本和富文本（`parse_mode` 或 `entities`，同 `send_message`）。

- 参数：`chat`（必填）、`message_id`（必填，正整数）、`text`（必填，非空，最长 4096 字符）、`parse_mode` / `entities`（可选，同 `send_message`）、`account_index`（可选）
- 限制：消息必须已在本地缓存中（可先用 `get_messages` / `search_messages` 获取 `message_id`）；`text` 超过 4096 字符直接报错。
- 返回：`chat_id`、`message_id`、`edited: true`；服务端失败返回 `Edit failed: <错误>`，12 秒超时返回错误。

### 5.13 `delete_message`

删除单条消息（`Data::Histories::deleteMessages`）。

- 参数：`chat`（必填）、`message_id`（必填）、`revoke`（可选 boolean，默认 true：对所有人删除；false 仅本地删除）、`account_index`（可选）
- 限制：消息必须已在本地缓存中。
- 返回：`chat_id`、`message_id`、`deleted: true`、`revoked`。

### 5.14 `forward_message`

将一条消息转发到另一个会话，保留原发送者信息（`ApiWrap::forwardMessages`）。

- 参数：`from_chat`（必填）、`message_id`（必填）、`to_chat`（必填）、`silent`（可选，boolean，静音转发）、`schedule_date`（可选，Unix 秒时间戳，必须晚于当前时间）、`account_index`（可选）
- 返回：成功 `{from_chat_id, to_chat_id, source_message_id, message_ids: [...], forwarded: true}`（定时转发带 `scheduled: true`、`schedule_date`）；12 秒未确认 `{..., forwarded: false, queued: true, confirmed: false, local_message_id?, scheduled?, schedule_date?}`。
- 限制：源消息必须已在本地缓存中；这是真实发送操作。

### 5.15 `unmute_chat`

`mute_chat` 的薄包装（`muted=false`）。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回同 `mute_chat`：`chat_id`、`muted: false`、`seconds: 0`。

### 5.16 `reply_to_message`

`send_message` 的薄包装，用 `reply_to_id=message_id` 回复指定消息。

- 参数：`chat`、`message_id`、`text`（必填）、`parse_mode` / `entities`（可选，同 `send_message`）、`silent` / `schedule_date`（可选，同 `send_message`）、`disable_web_page_preview` / `web_page_preview`（可选，同 `send_message`）、`account_index`（可选）
- 真实发送消息，返回值同 `send_message`。

### 5.17 `delete_messages_bulk`

sidecar 循环调用 `delete_message` 批量删除（最多 100 个 id），单条失败不中断后续。

- 参数：`chat`（必填）、`message_ids`（必填，1–100 个正整数）、`revoke`（默认 true）、`account_index`（可选）
- 返回：`chat`、`requested`、`deleted`（成功 id 数组）、`deleted_count`、`failed`（`{message_id, error}` 数组）、`failed_count`、`revoked`。

### 5.18 `export_chat_history`

分页调用 `get_messages`，把单个会话最近消息导出为本地 JSON（按时间从旧到新）。

- 参数：`chat`、`output_path`（必填）、`limit`（1–1000，默认 100）、`fetch`（默认 true）、`account_index`（可选）
- 文件内容：`exported_at`、`chat_id`、`title`、`order: "oldest_first"`、`message_count`、`incomplete`、`messages`。
- 返回：`path`、`chat_id`、`title`、`message_count`、`incomplete`、`pages_fetched`、`order`。

### 5.19 `export_unread_messages`

读取最近 100 个会话，筛选未读会话，逐个调用 `get_messages` 导出到 JSON。`unread` 边界为近似：取该会话最近 `min(limit_per_chat, unread)` 条消息。

- 参数：`output_path`（必填）、`limit_per_chat`（1–100，默认 20）、`max_chats`（1–100，默认 20）、`fetch`（默认 true）、`account_index`（可选）
- 返回：`path`、`chat_count`、`message_count`、`chats: [{chat_id, title, unread, count, error}]`。

### 5.20 `wait_for_new_message`

sidecar 轮询实现：以当前最新消息 id（或 `since_message_id`）为基线，每 1.5 秒调用一次 `get_messages(fetch=false)`，检测到 `message_id > baseline` 的新消息立即返回，或超时返回。

- 参数：`chat`（必填）、`timeout_seconds`（1–120，默认 30）、`since_message_id`（可选）、`account_index`（可选）
- 返回：`chat_id`、`title`、`since_message_id`、`new_messages`（按 id 升序）、`count`、`timed_out`。
- 限制：等待期间会阻塞该 sidecar 进程的其他调用；只读取 tdesktop 本地缓存，不做真实事件推送。

### 5.21 `set_contact_alias`

为会话记住一个本地别名；之后所有接受 `chat`/`from_chat`/`to_chat` 的工具都会自动把别名解析为该会话的 `chat_id`。通过 `get_chat_info` 校验会话存在后写入本地 JSON 文件。

- 参数：`alias`（必填，最长 100 字符，忽略大小写）、`chat`（必填）、`account_index`（可选）
- 返回：`alias`、`chat_id`、`title`、`username`、`saved: true`。

### 5.22 `list_contact_aliases`

列出已保存的联系人别名及其 `chat_id`、`title`、`username`。参数：无。

### 5.23 `delete_contact_alias`

删除一个联系人别名（忽略大小写精确匹配）。

- 参数：`alias`（必填）
- 返回：`alias`、`chat_id`、`deleted: true`；不存在时返回 `isError: true`。

### 5.24 `get_message_link`

生成消息链接：有公开 username 时返回 `https://t.me/<username>/<message_id>`；私有频道/超级群返回 `https://t.me/c/<channel_id>/<message_id>`；私聊且无 username 时返回错误。

- 参数：`chat`、`message_id`（必填）、`account_index`（可选）
- 返回：`chat_id`、`message_id`、`link`、`is_public`。

### 5.25 `get_messages_by_ids`

按指定的服务器消息 id 从本地缓存取消息，保持请求顺序；未缓存的 id 放入 `missing_ids`。

- 参数：`chat`、`message_ids`（1–100 个正整数，必填）、`account_index`（可选）
- 返回：`chat_id`、`title`、`messages`、`count`、`missing_ids`。

### 5.26 `get_message_context`

获取目标消息及其前后上下文。先扫描本地缓存，缺失且 `fetch=true` 时调用 `requestHistory(Around)` 并等待最多 8 秒。

- 参数：`chat`、`message_id`（必填）、`before`（0–20，默认 5）、`after`（0–20，默认 5）、`fetch`（默认 true）、`account_index`（可选）
- 返回：`chat_id`、`title`、`target_message_id`、`target_found`、`before_count`、`after_count`、`count`、`incomplete`、`messages`（按时间从旧到新）。

### 5.27 `get_history`

分页调用 `get_messages` 获取会话历史消息（按时间从旧到新，最多 500 条）。

- 参数：`chat`（必填）、`limit`（1–500，默认 100）、`fetch`（默认 true）、`account_index`（可选）
- 返回：`chat_id`、`title`、`order: "oldest_first"`、`count`、`incomplete`、`pages_fetched`、`messages`。

### 5.28 `send_typing`

在当前会话显示“正在输入…”状态（`SendProgressManager`，TDESKTOP 会自动取消）。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`chat_id`、`typing: true`。

### 5.29 `pin_message` / 5.30 `unpin_message`

置顶/取消置顶一条消息（`messages.updatePinnedMessage`）。`pin_message` 要求消息在本地缓存且可置顶。

- 参数：`chat`、`message_id`（必填）、`account_index`（可选）
- 返回：`chat_id`、`message_id`、`pinned`。

### 5.31 `unpin_all_messages`

取消会话内全部置顶消息（`messages.unpinAllMessages`）。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`chat_id`、`unpinned_all: true`。

### 5.32 `send_reaction` / 5.33 `remove_reaction`

给消息添加/移除表情反应（通过 `HistoryItem::toggleReaction`；已存在时 `send_reaction` 不重复切换）。支持多表情：`emojis` 数组一次添加/移除多个反应，重复项自动去重；内部逐条切换并触发 `messages.sendReaction`（最终请求包含全部已选反应）。

- 参数：`chat`、`message_id`、`emoji`（可选，如 `👍`）、`emojis`（可选，字符串数组，1–100 个）、`account_index`（可选）；`emoji` 与 `emojis` 至少提供一个
- 返回：`chat_id`、`message_id`、`emoji`（第一个）、`emojis`（全部）、`reacted`、`changed`、`added`/`removed`、`skipped`。不支持付费 reaction。
- 错误：`emoji must be a string.`、`emojis must be an array of non-empty strings.`、`emoji or emojis is required and must be non-empty.`、`Paid reactions are not supported by this tool.`、`Message cannot be reacted to.`、`Message not found in local cache: <id>`（本地缓存未命中时自动补拉一次）。

### 5.34 `get_message_reactions`

获取消息反应列表。

- 参数：`chat`、`message_id`（必填）、`account_index`（可选）
- 返回：`chat_id`、`message_id`、`count`、`reactions: [{emoji?, custom_emoji_id?, count, my}]`。
- 查看具体哪些用户点了反应请用 `get_reaction_users`（5.78）。

### 5.35 `archive_chat` / 5.36 `unarchive_chat`

归档/取消归档会话（`ApiWrap::toggleHistoryArchived`），12 秒超时。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`chat_id`、`archived`。

### 5.37 `get_me`

获取当前登录用户资料（`user_id`、`name`、`username`、`phone`、`about`、`is_contact`、`bot`、`verified`、`premium`、`is_self`、`online`、`status`、`online_till?`）。参数：无。

### 5.38 `get_full_user`

按用户 id 或 `@username` 获取用户资料，字段同 `get_me`。

- 参数：`user`（必填）、`fetch`（可选 boolean，默认 false：先调用 `ApiWrap::requestFullPeer` 请求 FullPeer 信息并最多等待 8 秒，再返回；超时返回当前缓存值）、`account_index`（可选）
- 返回：用户资料对象；不是用户时返回错误。

### 5.39 `get_user_status`

获取用户在线/最近在线状态（`LastseenStatus`）。

- 参数：`user`（必填）、`account_index`（可选）
- 返回：`user_id`、`name`、`online`、`status`（`online`/`recently`/`within_week`/`within_month`/`long_ago`/`hidden`/`unknown`）、`hidden`、`online_till?`。

### 5.40 `list_contacts`

列出联系人（`isContact()`），按名称排序。

- 参数：`limit`（1–200，默认 50）、`offset`（默认 0）、`account_index`（可选）
- 返回：`contacts`、`total`、`count`、`offset`、`limit`。

### 5.41 `search_contacts`

按名称、用户名或手机号子串搜索联系人（忽略大小写）。

- 参数：`query`（必填）、`limit`（1–100，默认 20）、`account_index`（可选）
- 返回：`query`、`contacts`、`total`、`count`。
- 添加/删除联系人见 5.168 `add_contact` / 5.169 `delete_contact`。

### 5.42 `list_forum_topic_icons`

列出 tdesktop 内置论坛话题图标颜色和名称。参数：无。

- 返回：`icons: [{color_id, color, name}]`、`count`。

### 5.43 `send_contact`

以当前登录用户身份向会话发送联系人名片（`MTP_inputMediaContact` + `MTPmessages_SendMedia`，真实发送）。

- 参数：

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `chat` | string | 必填 | 接收名片的会话 `chat_id` 或 `@username` |
| `user` | string | 与 `phone` 二选一 | 要分享的联系人（`chat_id` 或 `@username`），该联系人必须在你的通讯录中有手机号（后端用 `Data::Session::findContactPhone` 取号） |
| `phone` | string | 与 `user` 二选一 | 任意名片的手机号 |
| `first_name` | string | 配合 `phone` 必填 | 名片名字 |
| `last_name` | string | 可选 | 名片姓氏 |
| `reply_to_id` | integer | 0 | 可选，回复的消息 `message_id` |
| `silent` | boolean | 无 | 可选，静音发送（同 `send_message`） |
| `schedule_date` | integer | 0 | 可选，Unix 秒时间戳定时发送（同 `send_message`） |
| `account_index` | integer | 活跃账号 | 账号索引 |

- `user` 和 `phone` 不能同时提供。
- 实现：`Api::SendAction(history)` 后使用 `Api::PrepareSendMedia` + `Data::Histories::sendPreparedMessage<MTPmessages_SendMedia>` 发送 `MTP_inputMediaContact`，等待服务端响应，最长 12 秒。
- 成功返回：`{ "chat_id": "123456789", "sent": true, "kind": "contact", "send_id": "2", "message_id"?: <id> }`；定时发送时额外返回 `scheduled: true, schedule_date`；12 秒未确认返回 `sent: false, queued: true, confirmed: false, kind: "contact", send_id`；被 Telegram 拒绝返回 `isError: true` 和 `Send failed: <错误类型>`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.44 `search_global_messages`

跨会话全局搜索消息（`messages.searchGlobal` + `Api::ParseGlobalMediaResult`）。

- 参数：
  - `query`（字符串；`filter` 为 `all` 或未指定时必填非空；其他过滤器下可为空）
  - `filter`（可选，默认 `all`，取值同 `search_messages`）
  - `scope`（可选，默认 `all`）：`all`、`channels`（仅广播频道）、`groups`（仅群组）、`users`（仅用户）
  - `min_date` / `max_date`（可选，Unix 秒，0 = 不限）
  - `limit`（1–50，默认 20）
  - `offset_rate`、`offset_id`、`offset_peer`（可选分页参数，来自上次返回的 `next_rate`、`next_offset_id`、`next_offset_peer`）
  - `account_index`（可选）
- 返回：`query`、`filter`、`scope`、`min_date`、`max_date`、`messages`（每条消息在 `get_messages` 消息结构基础上附加 `chat_id`、`chat_title`、`chat_type`、`chat_username`）、`count`、`total`、`next_rate`，有下一页时还包含 `next_offset_peer`、`next_offset_id`。
- 超时 10 秒返回错误；不支持的 `filter` / `scope` 返回明确错误。

### 5.45 `get_chat_members`

列出群成员/管理员（超级群/频道用 `channels.getParticipants` + `Api::ChatParticipants::Parse/ParseRecent`；普通群用 `messages.getFullChat`）。

- 参数：
  - `chat`（必填）
  - `filter`（`recent` 默认 / `admins` / `banned` / `kicked` / `bots` / `search`；普通群仅支持 `recent`、`admins`）
  - `query`（`banned` / `kicked` / `search` 时可选的搜索文本；`filter=search` 时必填）
  - `limit`（1–200，默认 50）、`offset`（默认 0）、`account_index`（可选）
- 返回：`chat_id`、`filter`、`members: [{user_id, peer_id, type, name?, username?, rank?, since?, by_id?, subscription_until_date?}]`、`count`、`total`、`offset`、`limit`、`has_more`；普通群额外有 `available`（成员列表是否可见）。
- `type` 取值：`creator`、`admin`、`member`、`restricted`、`left`、`banned`。
- 实测（10 账号测试数据）：普通群 `recent`/`admins` 成功、`search`/`bots` 返回仅支持超级群/频道；超级群 `recent`/`admins`/`search`/`bots` 成功、非管理员 `banned` 返回 `CHAT_ADMIN_REQUIRED`；广播频道（TeleHub）非管理员调用返回 `CHAT_ADMIN_REQUIRED`（Telegram 仅允许管理员读取频道成员）。`test_write.py` 会自动发现普通群、超级群与频道并覆盖这些用例。

### 5.46 `get_invite_links`

列出群/频道管理员导出的邀请链接（`messages.getExportedChatInvites`）。

- 参数：`chat`（必填）、`admin`（可选，管理员 `user_id` 或 `@username`，默认当前账号）、`limit`（1–100，默认 50）、`revoked`（默认 false，true 时列出已撤销链接）、`offset_date` / `offset_link`（可选分页）、`account_index`（可选）
- 返回：`chat_id`、`invites: [{link, admin_id, date, start_date?, expire_date?, usage_limit?, usage?, requested?, subscription_expired?, title?, request_needed, permanent, revoked}]`、`count`、`total`、`revoked`。

### 5.47 `get_common_chats`

列出当前账号与指定用户的共同群组/频道（`messages.getCommonChats`）。

- 参数：`user`（必填，用户 id 或 `@username`）、`limit`（1–100，默认 50）、`max_id`（可选分页游标，来自上次 `next_max_id`）、`account_index`（可选）
- 返回：`chats: [{chat_id, type, title, username, members_count?}]`、`count`、`next_max_id`（返回数量达到 `limit` 时为最后一个会话 id，否则 0）。

### 5.48 `list_forum_topics`

列出论坛超级群的话题（`messages.getForumTopics`）。

- 参数：`chat`（必填，必须是论坛群）、`query`（可选标题搜索）、`closed`（可选 boolean 过滤）、`limit`（1–100，默认 20）、`offset_date` / `offset_id` / `offset_topic`（可选分页）、`account_index`（可选）
- 返回：`chat_id`、`topics: [{topic_id, title, date, icon_color, icon_emoji_id?, top_message_id, read_inbox_max_id, read_outbox_max_id, unread_count, unread_mentions, unread_reactions, closed, pinned, hidden, my, creator_id}]`、`count`、`total`、`next_offsets: {offset_date, offset_id, offset_topic}`（有结果时返回）。

### 5.49 `get_topic_messages`

读取论坛话题内的消息（`messages.getReplies` + `Api::ParseSearchResult`），支持按 `message_id` 定位话题与上下文。

- 参数：`chat`（必填，论坛超级群）、`topic_id`（可选，话题根消息 id；与 `message_id` 至少提供一个）、`message_id`（可选，话题内某条消息 id；未提供 `topic_id` 时从消息解析所属话题，消息未缓存时先 `channels.getMessages` 拉取；默认返回截至该消息的一页上下文，即内部使用 `before_id = message_id + 1`，可用 `before_id` 覆盖）、`limit`（1–100，默认 20）、`before_id`（可选，读取更早的消息）、`account_index`（可选）
- 返回：`chat_id`、`topic_id`、`message_id`（传入时）、`messages`（同 `get_messages` 消息结构）、`count`、`total`。
- 错误：`Either topic_id or message_id is required.`、`Topic messages are only available for forum supergroups.`、`Message not found: <id>`、`Failed to resolve message topic: <ERROR_TYPE>`、`Failed to load topic messages: <ERROR_TYPE>`；超时 12 秒。

### 5.50 `pin_chat` / 5.51 `unpin_chat`

置顶/取消置顶会话（`Data::Session::setChatPinned` + `messages.toggleDialogPin`）。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`chat_id`、`pinned`（`pin_chat` 为 true，`unpin_chat` 为 false）；失败或 12 秒超时返回错误。

### 5.52 `get_draft`

读取会话已保存的草稿（优先 `History::cloudDraft`，其次 `History::localDraft`）。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`chat_id`、`title`、`has_draft`；有草稿时包含 `draft: {chat_id, source: "cloud"|"local", text, entities, entity_count, date, reply_to_id?}`。

### 5.53 `set_draft`

保存会话草稿到 Telegram 云端（`ApiWrap::saveDraftToCloud` / `messages.saveDraft`），成功后同时写入本地草稿。

- 参数：`chat`（必填）、`text`（必填，非空，最长 4096 字符）、`parse_mode` / `entities`（可选，同 `send_message`）、`reply_to_id`（可选，草稿回复的消息 id）、`account_index`（可选）
- 返回：`chat_id`、`saved: true`、`text`、`reply_to_id?`；失败或 12 秒超时返回错误。

### 5.54 `clear_draft`

清空会话草稿（清除本地/云端草稿并发送空草稿 `messages.saveDraft`）。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`chat_id`、`cleared: true`；失败或 12 秒超时返回错误。

### 5.55 `get_message_reads`

查询消息已读回执：私聊调用 `messages.getOutboxReadDate` 返回已读时间；群组/频道调用 `messages.getMessageReadParticipants` 返回读者列表。

- 参数：`chat`（必填）、`message_id`（必填）、`account_index`（可选）
- 私聊返回：`chat_id`、`message_id`、`kind: "private"`、`available`、`read`、`read_date?`、`error?`、`reason?`（`user_hidden` / `self_hidden` / `too_old`）。
- 群组返回：`chat_id`、`message_id`、`kind: "group"`、`available`、`readers: [{user_id, date, name?, username?}]`、`count`、`error?`。

### 5.56 `get_call_history`

列出通话记录（`messages.search` + `inputMessagesFilterPhoneCalls`）。

- 参数：`limit`（1–100，默认 50）、`before_id`（可选分页）、`missed_only`（默认 false，仅未接来电）、`account_index`（可选）
- 返回：`calls: [{message_id, chat_id, chat_title, date, out, from_id, from_name, duration, video, state, conference_id?, participants?}]`、`count`、`total`、`missed_only`、`next_before_id?`。
- `state` 取值：`missed`、`busy`、`disconnected`、`hangup`、`migrate_conference_call`、`invitation`、`active`。

### 5.57 `get_channel_stats`

获取频道/超级群统计（`stats.getBroadcastStats` / `stats.getMegagroupStats`）。

- 参数：`chat`（必填，频道或超级群）、`account_index`（可选）
- 频道返回：`chat_id`、`kind: "broadcast"`、`period: {min_date, max_date}`、`followers`、`views_per_post`、`shares_per_post`、`reactions_per_post`、`views_per_story`、`shares_per_story`、`reactions_per_story`（均为 `{current, previous}`）、`enabled_notifications: {part, total, percent}`。
- 超级群返回：`chat_id`、`kind: "megagroup"`、`period`、`members`、`messages`、`viewers`、`posters`（均为 `{current, previous}`）、`top_posters: [{user_id, name?, username?, messages, avg_chars}]`、`top_admins: [{user_id, name?, username?, deleted, kicked, banned}]`、`top_inviters: [{user_id, name?, username?, invitations}]`。

### 5.58 `send_location`

以当前登录用户身份发送地理位置消息（`MTP_inputMediaGeoPoint`）或场所消息（`MTP_inputMediaVenue`，真实发送）。

- 参数：
  - `chat`（必填）
  - `latitude`（必填，number，-90..90）
  - `longitude`（必填，number，-180..180）
  - `title` / `address`（可选，提供场所名和地址时改发 `MTP_inputMediaVenue`，两者必须同时非空）
  - `provider`（可选，场所数据提供方，默认 `telegram`）、`venue_id`（可选，默认空）、`venue_type`（可选，默认 `other`）
  - `reply_to_id`（可选，integer，0..0x7FFFFFFF）
  - `silent`（可选，boolean，静音发送）
  - `schedule_date`（可选，integer，Unix 秒时间戳，必须晚于当前时间）
  - `account_index`（可选）
- 实现：`Api::SendAction(history)` 设置 `replyTo`、`options.silent`、`options.scheduled` 后，调用 `Api::PrepareSendMedia` + `Data::Histories::sendPreparedMessage<MTPmessages_SendMedia>` 发送 `MTP_inputMediaGeoPoint(...)` 或 `MTP_inputMediaVenue(...)`，最长 12 秒。只提供 `title`/`address`/`provider`/`venue_id`/`venue_type` 中任意一项时进入场所模式，缺少 `title` 或 `address` 返回 `title and address are required for a venue.`。
- 成功返回：`{ "chat_id": "...", "sent": true, "kind": "location", "send_id": "3", "message_id"?: <id> }`；场所消息额外带 `venue: true`；定时发送额外带 `scheduled: true, schedule_date`；12 秒未确认返回 queued + `send_id`；失败返回 `Send failed: <错误类型>`。
- 失败返回 `isError: true`，消息包含服务端错误类型（如 `CHAT_WRITE_FORBIDDEN`）；12 秒未确认返回 `{sent: false, queued: true, confirmed: false, kind: "location"}`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.59 `send_dice`

发送骰子/随机动画 emoji 消息（`Api::SendDice` + `MTP_inputMediaDice`，真实发送）。

- 参数：
  - `chat`（必填）
  - `emoji`（可选，string，默认 `🎲`；支持 `🎲` 骰子、`🎯` 飞镖、`🎰` 老虎机、`⚽` 足球、`🏀` 篮球）
  - `reply_to_id`（可选，integer）
  - `silent`（可选，boolean）
  - `schedule_date`（可选，integer）
  - `account_index`（可选）
- 实现：构造 `Api::MessageToSend` 并调用 `Api::SendDice(message)`；该函数会创建本地回显消息并发送 `inputMediaDice`。后端随后每 150ms 检查本地消息状态（`isSending()` / `hasFailed()`）直到确认、失败或 12 秒超时。
- 成功返回：`{ "chat_id": "...", "sent": true, "kind": "dice", "emoji": "🎲", "send_id": "4", "message_id"?: <id> }`（定时发送带 `scheduled: true, schedule_date`）；本地发送失败返回 `isError: true` 和 `Send failed: ...`；12 秒未确认返回 `{sent: false, queued: true, confirmed: false, kind: "dice", emoji, send_id}`。
- 不支持的 emoji 返回 `Unsupported dice emoji: ...`。注意：`send_message` 传入单个骰子 emoji 时也会走 `Api::SendDice`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.60 `send_poll`

发送原生投票或 Quiz（`Api::Polls::create` + `PollDataToInputMedia`，真实发送）。

- 参数：

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `chat` | string | 必填 | 目标会话 |
| `question` | string | 必填 | 投票问题（非空，纯文本） |
| `options` | array | 必填 | 2–32 个非空选项字符串（每个最长 100 字符，纯文本） |
| `quiz` | boolean | false | 发送为 Quiz（有唯一正确答案） |
| `correct_option` | integer | 无 | Quiz 必填，正确答案的 0-based 下标 |
| `multiple_choice` | boolean | false | 允许多选；不能与 `quiz` 同时为 true |
| `public_votes` | boolean | false | 公开谁投了哪个选项；false 为匿名投票 |
| `shuffle_answers` | boolean | false | 打乱选项顺序 |
| `revoting_disabled` | boolean | false | 禁止修改投票 |
| `open_answers` | boolean | false | 允许其他人添加选项 |
| `hide_results_until_close` | boolean | false | 关闭前隐藏结果；要求 `close_period > 0` |
| `close_period` | integer | 0 | 自动关闭的秒数；0 表示不自动关闭 |
| `description` | string | 空 | 可选的投票描述/说明文本 |
| `solution` | string | 空 | Quiz 的答案解析；仅 `quiz=true` 时允许 |
| `photo` | string | 无 | 可选，本地图片路径；强制按照片上传并附加到投票（与 `media` 互斥） |
| `media` | string | 无 | 可选，本地媒体路径；按真实 MIME 自动选择照片/视频/文档上传并附加到投票（与 `photo` 互斥） |
| `solution_media` | string | 无 | 可选，本地媒体路径（图片/视频/文档自动识别）；附加到 Quiz 答案解析（写入 `PollData.solutionMedia`），仅 `quiz=true` 时允许，可与 `photo`/`media` 同时使用 |
| `reply_to_id` | integer | 0 | 回复的消息 `message_id` |
| `silent` | boolean | 无 | 静音发送 |
| `schedule_date` | integer | 0 | Unix 秒时间戳定时发送 |
| `account_index` | integer | 活跃账号 | 账号索引 |

- 实现：后端构造 `PollData`（随机 `PollId`，选项 `option` 字节为 `'0'..'?'`，设置 `Quiz`/`MultiChoice`/`PublicVotes`/`ShuffleAnswers`/`RevotingDisabled`/`OpenAnswers`/`HideResultsUntilClose` flags、`closePeriod`、`solution`），调用 `session->api().polls().create(poll, description, action, done, fail)`，等待服务端确认，最长 12 秒。`photo`/`media` 与 `solution_media` 均通过 `PollMediaUploader`（`startPhotoUpload`/`startVideoUpload`/`startDocumentUpload`）上传，先传附加媒体再传解析媒体（最多各 30 秒），完成后分别写入 `PollData.attachedMedia` / `PollData.solutionMedia`；`PollDataToInputMedia` 自动带上 `attached_media` / `solution_media` flags。
- 成功返回：`{ "chat_id": "...", "sent": true, "kind": "poll", "quiz": false, "send_id": "5", "message_id"?: <id>, "attached_media"?: true, "solution_media"?: true }`；定时发送额外带 `scheduled: true, schedule_date`；失败返回 `Send failed: <错误类型>`。`get_poll_results` 返回的 `poll` 中新增 `solution` 文本以及 `attached_media`/`solution_media`（`{type: "photo", photo_id}` 或 `{type: "document", document_id}`）。
- 失败返回 `isError: true`，包含服务端错误类型（如 `PREMIUM_ACCOUNT_REQUIRED`、`POLL_OPTIONS_TOO_MANY` 等）；12 秒未确认返回 `{sent: false, queued: true, confirmed: false, kind: "poll", quiz}`。
- 错误：`solution_media must be a non-empty string.`、`File not found: ...`、`solution_media is a directory, not a file: ...`、`File is empty: ...`、`solution_media is only valid when quiz is true.`、`Poll media upload failed...`、`Poll media upload timed out.`、`Photo file must be an image.`
- 限制：支持 `photo`/`media` 附加媒体与 `solution_media` 解析媒体；不支持投票/Todo 富文本；题目长度、选项数量上限由 Telegram 服务端最终校验。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.61 `send_todo_list`

发送原生 Todo 清单消息（`Api::TodoLists::create` + `TodoListDataToInputMedia`，真实发送）。

- 参数：
  - `chat`（必填）
  - `title`（必填，非空字符串）
  - `items`（必填，1–32 个非空字符串，任务 id 按顺序为 1..N）
  - `others_can_append`（可选，boolean，默认 false：允许其他成员添加任务）
  - `others_can_complete`（可选，boolean，默认 false：允许其他成员勾选任务）
  - `reply_to_id`（可选，integer）
  - `silent`（可选，boolean）
  - `schedule_date`（可选，integer）
  - `account_index`（可选）
- 实现：后端构造 `TodoListData`（标题、`TodoListItem` 列表、`OthersCanAppend`/`OthersCanComplete` flags），调用 `session->api().todoLists().create(todo, action, done, fail)`，等待服务端确认，最长 12 秒。
- 成功返回：`{ "chat_id": "...", "sent": true, "kind": "todo", "item_count": 2, "send_id": "6", "message_id"?: <id> }`；定时发送额外带 `scheduled: true, schedule_date`；失败返回 `Send failed: <错误类型>`。
- 失败返回 `isError: true`，包含服务端错误（如 `PREMIUM_ACCOUNT_REQUIRED` 等）；12 秒未确认返回 `{sent: false, queued: true, confirmed: false, kind: "todo", item_count}`。
- 注意：Todo 清单可能需要 Telegram Premium，由服务端校验；标题/任务长度上限由服务端校验；不支持富文本。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.62 `get_scheduled_messages`

列出某个会话的定时消息（直接请求 `messages.getScheduledHistory`）。

- 参数：`chat`（必填）、`limit`（1–100，默认 20）、`account_index`（可选）
- 实现：直接向 Telegram 发送 `MTPmessages_GetScheduledHistory(peer->input(), 0)` 并从响应的 `MTPMessage` 解析 `message_id`（服务端定时消息 id）、`date`（计划发送时间）、`out`、`from_id`/`from_name`/`from_username`、`is_service`、`has_media`、`text`；空列表也立即返回，不再固定等待 1.5 秒。同时触发一次 `scheduledMessages().updates(history)` 预热组件，便于后续编辑/删除/立即发送。最长 12 秒超时。
- 返回：`{chat_id, title, messages: [...], count, total}`；消息字段与 `get_messages` 相同（`message_id` 为定时消息 id，可用于 `edit_scheduled_message` / `send_scheduled_now` / `delete_scheduled_message`）。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.63 `delete_scheduled_message`

删除一条尚未发送的定时消息（`messages.deleteScheduledMessages`）。

- 参数：`chat`（必填）、`message_id`（必填，来自 `get_scheduled_messages` 的 `message_id`）、`account_index`（可选）
- 实现：通过 `WithScheduledItem` 定位定时消息（组件未加载时会自动触发 `updates(history)` 并最多等待 1.5 秒），然后直接发送 `MTPmessages_DeleteScheduledMessages(peer->input(), [message_id])`，成功后 `applyUpdates` 并返回，最长 12 秒。
- 成功返回：`{chat_id, message_id, deleted: true}`；找不到返回 `Scheduled message not found: <id>`；服务端失败返回 `Delete failed: <错误类型>`；超时返回错误。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.64 `get_event_cursor`

获取实时消息事件的当前游标（不需要账号参数）。

- 参数：无
- 返回：`head_event_id`（当前最新事件 id，尚无事件时为 0）、`oldest_event_id`（缓冲区最旧事件 id，空时为 0）、`buffered_count`（缓冲区事件数）、`dropped_count`（因超过 2000 条上限被丢弃的旧事件累计数）、`epoch`（本次进程启动生成的随机十六进制串，用于识别 Telegram Desktop 重启）。
- 实现：`Control::EventHub` 首次被访问时遍历 `Core::App().domain().accounts()`，为每个已登录会话订阅 `newItemAdded`、`messageUpdates(Edited)`、`itemRemoved`、`itemDataChanges`（反应/置顶）、`historyUpdates(OutboxRead)`、`pollUpdates`、`peerUpdates(Name, Members)`、`chatAdminChanges`、`chatMemberRankChanges`；每个事件带单调递增 `event_id`，保存在内存环形缓冲区（最多 2000 条），并追加写入工作目录的 `control_events.jsonl`（超过 4000 行时压缩为最近 2000 条）。启动时从该文件恢复缓冲区并让 `event_id` 从上次最大值继续递增。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.65 `get_events`

读取/长轮询事件（`Control::EventHub`）。

- 参数：

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `since_id` | integer | 无 | 返回 `event_id > since_id` 的事件；省略时使用当前 `head_event_id`（只等待之后的新事件）；传 `0` 可读取缓冲区中全部事件 |
| `timeout_ms` | integer | 0 | 长轮询超时（0–10000 毫秒）；0 立即返回，>0 时没有匹配事件就挂起等待，直到有事件或超时 |
| `limit` | integer | 20 | 最多返回事件数（1–100） |
| `account_index` | integer | 无 | 只返回指定账号的事件 |
| `chat` | string | 无 | 只返回指定会话的事件（`chat_id`、`@username` 或别名） |
| `incoming_only` | boolean | true | 为 true 时跳过自己账号发出的事件（`out: true`） |
| `types` | array/string | 无 | 可选事件类型过滤：字符串数组（如 `["new_message","reaction"]`）或逗号分隔字符串（如 `"new_message,reaction"`）；省略/空表示全部类型；数组最多 32 项 |
| `epoch` | string | 无 | 可选；与当前 epoch 不一致时立即返回 `epoch_changed: true`、`events: []`，`next_event_id` 为新的 `head_event_id` |

- 事件通用字段：`{event_id, type, epoch, account_index, chat_id, chat_type, chat_title, chat_username, out}`；各类型附加字段：
  - `new_message`：`message`（同 `get_messages` 的消息结构）
  - `offline_message`：`message`、`offline: true`（由 `sync_offline_events` 生成）
  - `message_edited`：`message`（编辑后的消息）
  - `message_deleted`：`message`（删除前快照）
  - `reaction`：`message_id`、`reactions: [{emoji? | custom_emoji_id?, count, my}]`、`message`
  - `read_outbox`：`read_till`（对方已读到的消息 id；`out` 固定为 false，不受 `incoming_only` 过滤）
  - `poll_updated`：`message_id`、`poll: {question, quiz, closed, public_votes, multiple_choice, total_voters, options: [{text, votes, chosen, correct}]}`、`message`（首次见到投票时仅记录基线，之后结果变化才产生事件）
  - `pinned_changed`：`message_id`、`has_pinned`、`message`（单条消息置顶/取消置顶时产生）
  - `member_changed`：`kind: "members"`、`members_count_known`、`members_count?`、`admins_count?`（首次加载仅记录基线，计数变化才产生事件；控制通道 `add_chat_members`/`remove_chat_member`/`approve_join_request` 成功后按成员增减主动推送）
  - `chat_title_changed`：`title`、`username`
  - `admin_changed`：`user_id`、`user_name`、`rank`、`kind: "rights" | "rank"`（控制通道 `promote_chat_member`/`demote_chat_member`/`set_chat_member_rank` 成功后主动推送）
- 返回：`{events: [...], count, next_event_id, head_event_id, oldest_event_id, epoch, dropped_count, has_more, timed_out}`；有事件时 `timed_out: false`，无事件（包括非阻塞调用）时 `timed_out: true`；`next_event_id` 为本次返回的最后一个事件 id（无事件时为 `since_id`），下次调用作为 `since_id` 可继续消费。每次最多返回 `limit` 条（上限 100）；`has_more: true` 表示还有更多匹配事件，用 `next_event_id` 继续翻页。事件超过 2000 条时最旧的会被丢弃并累加 `dropped_count`，可通过 `oldest_event_id` / `dropped_count` 判断是否丢失。
- 覆盖范围：`new_message` 仅包含订阅之后实时收到的消息（`newItemAdded` 仅在 `unread=true` 加入历史时触发），加载历史不产生事件；编辑、删除、反应、已读回执、投票、置顶、成员/标题/管理员变化分别由对应 `Data::Session`/`Data::Changes` 信号产生。事件持久化在 `control_events.jsonl`，重启后 `epoch` 变化但 `event_id` 继续递增；消费方带旧 `epoch` 调用会先收到 `epoch_changed: true`，随后可不带 `epoch`（或用新 `epoch`）以旧 `since_id` 补读已持久化的事件；离线期间收到的消息不会自动产生事件，可用 `sync_offline_events`（5.77）扫描未读会话补齐。
- 实测（2026-12-22，账号 10 超级群）：`add_chat_members` → `member_changed`（`members_count: 2`）、`remove_chat_member` → `member_changed`（`members_count: 1`）、`promote_chat_member` → `admin_changed`（`kind: "rights"`）、`set_chat_member_rank` → `admin_changed`（`kind: "rank"`, `rank: "MCP Rank"`）、`demote_chat_member` → `admin_changed`（`kind: "rights"`）、`edit_chat_info` 改名 → `chat_title_changed`（首轮实测 event 54）；`admin_changed` 原先在控制通道管理操作后不产生（tdesktop 只在 UI 操作触发 `chatAdminChanges`），现由 `EventHub::notifyAdminChanged` 在 `promote_chat_member`/`demote_chat_member`/`set_chat_member_rank` 成功回调中主动推送；`member_changed` 对控制通道成员增删由 `EventHub::notifyMemberChanged` 在成员数已知且未被服务端更新改动时更新本地计数并推送；账号 0 通过邀请链接加入新群时首次观察只记录基线，不产生 `member_changed`（后续计数变化才产生）。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.66 `wait_for_events`

跨会话、跨账号等待新事件（sidecar 组合工具，循环调用后端 `get_events` 长轮询，每次最多 10 秒，总超时 1–120 秒）。

- 参数：`timeout_seconds`（1–120，默认 30）、`since_id`（可选，同 `get_events`）、`limit`（1–100，默认 20）、`types`（可选，同 `get_events`）、`account_index`（可选）、`chat`（可选）、`incoming_only`（默认 true）、`epoch`（可选）
- 行为：一旦有匹配事件立即返回；超时返回 `events: []`、`count: 0`、`timed_out: true`、`next_event_id` 保持不变；`epoch` 不一致时立即返回 `epoch_changed: true`、新的 `epoch` 和 `next_event_id`。
- 返回：`{events, count, next_event_id, epoch, dropped_count, has_more, timed_out}`（`epoch_changed: true` 时额外包含该字段）。
- 并发：sidecar 采用线程池并发处理请求，`wait_for_events` 等待期间其他工具（如 `get_status`、`send_message`）可正常调用并返回。
- 进度：`tools/call` 带 `_meta.progressToken` 时，等待期间会按已等待秒数发送 `notifications/progress`。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.67 `get_message_stats`

获取频道/超级群单条消息的统计（`stats.getMessageStats` + `channels.getMessages` + `stats.getMessagePublicForwards`）。

- 参数：`chat`（必填，频道或超级群）、`message_id`（必填）、`limit`（1–100，默认 20，公开转发列表条数）、`offset`（可选，公开转发分页 token，取上次返回的 `next_offset`）、`account_index`（可选）
- 返回：`chat_id`、`message_id`、`views_graph`、`reactions_graph`（`{json?, zoom_token?}` 或 `{pending: true, token}` 或 `{error}`，`json` 为 Telegram 返回的统计图表 JSON 对象）、`views`、`forwards`、`reactions`（来自 `channels.getMessages`；失败时返回 `counts_error` 而不含这三个字段）、`public_forwards_count`、`public_forwards: [{type: "message", chat_id, chat_title?, chat_username?, message} | {type: "story"}]`、`next_offset`（失败时返回 `public_forwards_error`）。
- 错误：`stats.getMessageStats` 失败（如非管理员 `CHAT_ADMIN_REQUIRED`、不支持的会话类型）时整体返回 `isError: true` 和 `Failed to load message statistics: <错误类型>`；超时 12 秒。
- 限制：消息统计主要适用于广播频道帖子，超级群消息可能被服务端拒绝；需要频道管理员权限。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.68 `get_user_photos`

列出用户的头像/相册照片（`photos.getUserPhotos`）。

- 参数：`user`（必填，用户 id 或 `@username`）、`limit`（1–100，默认 20）、`after_id`（可选，照片 id 字符串或整数，取上次返回的 `next_after_id` 翻页）、`account_index`（可选）
- 返回：`user_id`、`name`、`photos: [{photo_id, date, dc_id, sizes: [{type, width?, height?, size?}]}]`、`count`、`total`、`next_after_id?`（还有更多照片时返回，作为下次 `after_id`）。
- 说明：`photo_id` 和 `next_after_id` 用字符串返回以避免 JavaScript 精度丢失；超时 12 秒；失败返回 `Failed to load user photos: <错误类型>`。返回的每张照片会同时通过 `Session::processPhoto` 写入本地 `PhotoData` 缓存，供 `download_user_photo`（不传 `user` 时）直接下载。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.69 `send_scheduled_now`

立即发送某条尚未发送的定时消息（`messages.sendScheduledMessages`，真实发送）。

- 参数：`chat`（必填）、`message_id`（必填，来自 `get_scheduled_messages` 的 `message_id`）、`account_index`（可选）
- 实现：通过 `WithScheduledItem` 定位定时消息（组件未加载时自动触发 `updates(history)` 并最多等待 1.5 秒），检查 `allowsSendNow()`，发送 `MTPmessages_SendScheduledMessages(peer->input(), [message_id])`，成功后 `applyUpdates` 并返回，最长 12 秒。
- 成功返回：`{chat_id, message_id, sent: true}`；找不到返回 `Scheduled message not found: <id>`；服务端失败返回 `Send failed: <错误类型>`；超时返回错误。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.70 `edit_scheduled_message`

编辑尚未发送的定时文本消息（`Api::EditTextMessage`，支持富文本）。

- 参数：`chat`（必填）、`message_id`（必填，来自 `get_scheduled_messages`）、`text`（必填，非空，最长 4096 字符）、`parse_mode` / `entities`（可选，同 `edit_message`）、`account_index`（可选）
- 实现：通过 `WithScheduledItem` 按服务端定时消息 id 定位定时消息后调用 `Api::EditTextMessage`（`SendOptions.scheduled` 设为该消息的计划发送时间 `item->date()`，并带上 `scheduleRepeatPeriod`/`shortcutId`，与桌面端编辑定时消息的行为一致；内部通过 `EditMessageRequestId` 对定时消息使用 `scheduledMessages().lookupId(item)` 作为 `messages.editMessage` 的 id），等待确认，最长 12 秒。
- 成功返回：`{chat_id, message_id, edited: true}`；找不到返回 `Scheduled message not found: <id>`；失败返回 `Edit failed: <错误类型>`；超时返回 `Edit request timed out.`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.71 `get_media_info`

读取本地缓存消息的媒体元数据（不下载媒体文件）。

- 参数：`chat`（必填）、`message_id`（必填，需在本地缓存中）、`account_index`（可选）
- 返回：`{chat_id, message_id, has_media, media?}`；无媒体时 `has_media: false`。`media` 字段：
  - 文档类（`document`/`sticker`/`voice`/`video_note`/`animation`/`video`/`audio`）：`type`、`document_id`（字符串）、`file_name`、`size`、`mime`、`width?`、`height?`、`duration_ms?`
  - 图片：`type: "photo"`、`photo_id`（字符串）、`width?`、`height?`
  - 投票：`type: "poll"`、`question`、`quiz`、`options_count`、`closed`、`total_voters`
  - 网页：`type: "webpage"`、`url`、`title`、`site_name`
  - 名片：`type: "contact"`、`first_name`、`last_name`、`phone`、`user_id?`
  - 通话：`type: "call"`、`duration`、`video`、`state`
  - 清单：`type: "todo"`、`title`、`items_count`
  - 其他：`type: "location"` / `"story"` / `"other"`；有 TTL 时附带 `ttl_seconds`
- 说明：消息不在本地缓存返回 `Message not found in local cache: <id>`。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.72 `send_existing_media`

复用 Telegram 上已有的图片/文档（文件、视频、贴纸、GIF、语音、音频）重新发送，无需上传（`Api::SendExistingDocument` / `Api::SendExistingPhoto`，真实发送）。

- 参数：

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `chat` | string | 必填 | 目标会话 |
| `message_id` | integer | 三选一 | 源消息 id（需在本地缓存中，且包含 document 或 photo 媒体） |
| `from_chat` | string | `chat` | `message_id` 所在的源会话 |
| `document_id` | string / integer | 三选一 | 客户端已缓存的 Telegram document id |
| `photo_id` | string / integer | 三选一 | 客户端已缓存的 Telegram photo id |
| `caption` | string | 空 | 可选说明文字；可配合 `parse_mode` / `entities` |
| `parse_mode` / `entities` | - | 无 | 同 `send_message`（作用于 `caption`） |
| `reply_to_id` | integer | 0 | 可选，回复的消息 `message_id` |
| `silent` / `schedule_date` | - | - | 同 `send_message` |
| `account_index` | integer | 活跃账号 | 账号索引 |

- 实现：通过源消息的 `media->document()` / `media->photo()`、`Data::Session::document(DocumentId)` 或 `Data::Session::photo(PhotoId)` 获取媒体（缓存中不存在时返回 `Document not found in local cache: <id>` / `Photo not found in local cache: <id>`），`document_id`/`photo_id`/`message_id` 只能提供一个；调用 `Api::SendExistingDocument` / `Api::SendExistingPhoto`；本地回显通过 `newItemAdded` 捕获并跟踪 `itemIdChanged`，每 150ms 检查 `isSending()`/`hasFailed()` 直到确认、失败或 12 秒超时。
- 返回：成功 `{chat_id, sent: true, kind: "document" | "photo", send_id, message_id?}`（定时发送带 `scheduled`/`schedule_date`）；12 秒未确认 `{sent: false, queued: true, confirmed: false, kind, send_id, message_id?}`（可用 `get_send_status` 查询后续状态）；本地失败返回 `isError: true`（`Send failed: ...`）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.73 `send_photo`

上传本地图片文件并作为照片发送（若无法作为照片发送，tdesktop 会回退为文档）。

- 参数：`chat`（必填）、`file_path`（必填，本地文件路径；不存在/目录/空文件直接报错）、`caption`（可选，可配 `parse_mode`/`entities`）、`spoiler`（可选，boolean，媒体 spoiler）、`reply_to_id`、`silent`、`schedule_date`、`account_index`
- 实现：后端校验路径后构造 `Ui::PreparedFile`（`type=Photo`、`sendLargePhotos=true`、`spoiler`），调用 `ApiWrap::sendFiles(..., SendMediaType::Photo, nullptr, action)`（`FileLoadTask` 上传链路）；本地回显通过 `newItemAdded` 捕获并轮询状态，最长 12 秒。
- 返回：成功 `{chat_id, sent: true, kind: "photo", send_id, message_id?}`（定时带 `scheduled`/`schedule_date`）；超时 `{sent: false, queued: true, confirmed: false, kind: "photo", send_id, message_id?}`（用 `get_send_status` 刷新）；失败 `isError: true`（如 `Send failed: File not found`、`File is empty`、`Telegram Desktop did not start sending the message.`）。
- 注意：后端等待本地回显确认最长 12 秒，大文件上传可能返回 queued 或触发控制通道超时（控制通道命令超时 60 秒）；小文件通常快速完成。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.74 `send_document`

上传本地文件并作为文档发送（`FileLoadTask` + `ApiWrap::sendFiles(..., SendMediaType::File, ...)`）。

- 参数：`chat`（必填）、`file_path`（必填）、`caption`（可选，可配 `parse_mode`/`entities`）、`spoiler`（可选，boolean，媒体 spoiler）、`reply_to_id`、`silent`、`schedule_date`、`account_index`
- 返回：成功 `{chat_id, sent: true, kind: "document", send_id, message_id?}`（定时带 `scheduled`/`schedule_date`）；超时 queued（带 `send_id`）；失败 `isError: true`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.75 `send_voice`

上传本地 OGG/OPUS 音频文件并作为语音消息发送。

- 参数：`chat`（必填）、`file_path`（必填，必须是 OGG/OPUS 音频，如 `.ogg`/`.opus`/`.oga`）、`caption`（可选，可配 `parse_mode`/`entities`）、`reply_to_id`、`silent`、`schedule_date`、`account_index`
- 实现：后端用 `FileLoadTask::ReadMediaInformation` 检查 `Song::isOggOpus`（否则报 `Voice file must be an OGG/OPUS audio file.`），构造 `Ui::PreparedFile`（`type=Music`、`sendAsVoice=true`、`caption`）并调用 `ApiWrap::sendFiles(..., SendMediaType::Audio, ...)`；时长与波形由 `FileLoadTask` 计算。
- 返回：成功 `{chat_id, sent: true, kind: "voice", send_id, message_id?}`（定时带 `scheduled`/`schedule_date`）；超时 queued（带 `send_id`）；失败 `isError: true`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.76 `get_send_status`

查询发送任务状态（`SendTracker`），用于刷新 `queued`/`pending` 的发送结果。

- 参数：`send_id`（可选，字符串或整数；省略时列出最近 50 条发送记录）
- 返回（指定 `send_id`）：`{send_id, chat_id, kind, status: "pending" | "confirmed" | "failed", pending, confirmed, failed, queued?, error?, message_id?, scheduled?, schedule_date?, created_at, updated_at}`；省略 `send_id` 返回 `{sends: [...], count}`。
- 说明：`send_message`、`send_contact`、`send_location`、`send_dice`、`send_poll`、`send_todo_list`、`send_existing_media`、`send_photo`、`send_document`、`send_voice` 创建记录并返回 `send_id`；记录保存最近 500 条（内存，重启清空）。若已捕获本地消息 id，查询时会检查消息状态（`isSending()` / `hasFailed()`），服务端 id 变化会自动更新 `message_id`；未捕获消息 id 的记录仅依赖发送回调（`queued` 时保持 `pending`）。未知 id 返回 `Send not found: <id>`。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.77 `sync_offline_events`

扫描未读会话并生成 `offline_message` 事件，用于补齐离线期间或事件缓冲建立之前收到的消息。

- 参数：`account_index`（可选）、`chat`（可选，`chat_id` / `@username` / 别名；只扫描该会话）、`limit_per_chat`（1–100，默认 20）、`max_chats`（1–100，默认 50，最多扫描的未读会话数）、`incoming_only`（默认 true，跳过自己发出的消息）
- 行为：遍历每个会话主列表，只处理 `unread > 0` 的会话；从最后一条消息向前扫描最多 1000 个 id 位置，取最近 `limit_per_chat` 条符合过滤条件的消息；对每个消息检查是否已存在相同 `(account_index, chat_id, message_id)` 的 `new_message`/`offline_message` 事件（扫描最近 2000 条缓冲），已存在则跳过；否则生成 `offline_message` 事件（写入缓冲、持久化、通知等待者/webhook）并按时间顺序返回。同一进程内再次调用会跳过已同步的消息（按会话记录最大已同步消息 id）。
- 返回：`{events: [...], count, scanned_chats, unread_chats_scanned, matched_chats, head_event_id, epoch}`；单次最多返回 500 条事件。
- 注意：只处理当前主会话列表中已加载的未读会话；事件缓冲区上限仍为 2000 条，超过会丢弃最旧事件并累加 `dropped_count`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: true }`。

### 5.78 `get_reaction_users`

列出给某条消息点反应的用户（`messages.getMessageReactionsList`），可按表情或自定义 emoji 过滤。

- 参数：`chat`（必填）、`message_id`（必填）、`emoji`（可选，如 `👍`；省略时返回所有反应的用户）、`custom_emoji_id`（可选，字符串或整数，与 `emoji` 二选一）、`limit`（1–100，默认 50）、`offset`（可选，分页 token，取上次返回的 `next_offset`）、`account_index`（可选）
- 返回：`chat_id`、`message_id`、`emoji?` / `custom_emoji_id?`（过滤条件）、`users: [{peer_id, type, name, username, date, my, emoji? | custom_emoji_id?}]`、`count`、`total`（该消息/该反应的总数）、`next_offset?`（还有下一页时）。
- 错误：服务端拒绝时返回 `Failed to load reaction users: <ERROR_TYPE>`（如未知消息 `MSG_ID_INVALID`、无权限）；超时 12 秒。
- 限制：Saved Messages（收藏夹）中调用可能被服务端返回 `MSG_ID_INVALID`；普通私聊、群组、频道可正常使用；`emoji` 与 `custom_emoji_id` 不能同时提供；不支持付费 reaction。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.79 `vote_poll`

在投票/Quiz 中投票（`messages.sendVote`）。

- 参数：`chat`（必填）、`message_id`（必填）、`options`（必填，非空数组，元素为 0 起始的选项下标整数，或精确的选项文本/选项编码字符串；重复项自动去重）、`account_index`（可选）
- 返回：`{chat_id, message_id, voted: true, poll: {question, quiz, closed, public_votes, multiple_choice, voted, shuffle_answers, revoting_disabled, open_answers, hide_results_until_close, close_period?, close_date?, total_voters, options: [{text, option, votes, chosen, correct}]}}`（投票后立即返回更新后的投票状态）
- 错误：`Message has no poll.`、`Poll is already closed.`、`This poll allows only one answer.`（单选投票一次提交多个选项）、`options[i] index is out of range (0..N)`、`options[i] does not match any poll option: ...`、`Vote failed: <ERROR_TYPE>`（如 `REVOTE_NOT_ALLOWED`、`POLL_VOTE_REQUIRED` 等由服务端返回）；超时 12 秒。
- 说明：投票是真实账号操作；自己的投票会触发 `poll_updated` 事件（`get_events` 默认 `incoming_only=true` 会过滤自己发出的消息事件，验证时传 `incoming_only=false`）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.80 `get_poll_results`

读取投票/Quiz 的当前结果（`messages.getPollResults`）。

- 参数：`chat`（必填）、`message_id`（必填）、`refresh`（boolean，默认 `true`；`false` 直接返回本地缓存状态）、`account_index`（可选）
- 返回：`{chat_id, message_id, poll: {...}}`，`poll` 字段同 `vote_poll`（包含每个选项的 `votes`/`chosen`/`correct`、`total_voters`、`closed` 等）。
- 错误：`Message has no poll.`、`Failed to get poll results: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.81 `close_poll`

关闭投票/Quiz（`messages.editMessage` 携带 `close=true` 的投票媒体），关闭后不能再投票。

- 参数：`chat`（必填）、`message_id`（必填）、`account_index`（可选）
- 返回：`{chat_id, message_id, closed: true, poll: {...}}`；已关闭的投票直接返回 `{closed: true, already_closed: true, poll: {...}}`（幂等）。
- 错误：`Message has no poll.`、`Close poll failed: <ERROR_TYPE>`；超时 12 秒。关闭成功会触发 `poll_updated` 事件。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true }`。

### 5.82 `download_media`

把消息附带的图片或文档下载到本地文件（上限 50 MB）。

- 参数：`chat`（必填）、`message_id`（必填）、`output_path`（必填，目标文件路径；相对路径由 sidecar 解析为绝对路径并自动创建父目录）、`overwrite`（boolean，默认 `false`；目标已存在时报错，`true` 时先删除旧文件再下载）、`account_index`（可选）
- 返回：`{chat_id, message_id, path, size, media_type: "photo" | "document", file_name, document_id? | photo_id?, mime?, width?, height?}`
- 实现：文档通过 `DocumentData::save(origin, path, LoadFromCloudOrLocal, true)` 下载并监听 `documentLoadProgress`；照片通过 `PhotoData::createMediaView()` + `view->wanted(Large, origin)` 下载并监听 `photoLoadProgress`，完成后用 `PhotoMedia::saveToFile` 写出 JPEG；后端超时 45 秒，sidecar 对 `download_media` 使用 55 秒 HTTP 超时（控制通道整体超时 60 秒）。
- 错误：`Message has no downloadable document or photo.`、`File already exists: <path>`、`Output directory does not exist: <dir>`、`Media is too large to download (...)`、`Failed to download photo.`、`Media download timed out.`；失败时会删除未完成的输出文件。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.83 `forward_messages_bulk`

把 1–100 条消息从源会话批量转发到目标会话（`ApiWrap::forwardMessages`，保留原始发送者信息）。

- 参数：`from_chat`（必填）、`to_chat`（必填）、`message_ids`（必填，1–100 个整数，源消息需在本地缓存中）、`silent`（可选，静音转发）、`schedule_date`（可选，Unix 秒时间戳，必须晚于当前时间）、`account_index`（可选）
- 返回：成功 `{from_chat_id, to_chat_id, source_message_ids, message_ids, count, forwarded: true}`（定时转发带 `scheduled: true`、`schedule_date`）；12 秒未确认 `{from_chat_id, to_chat_id, source_message_ids, forwarded: false, queued: true, confirmed: false, local_message_id?, scheduled?, schedule_date?}`。
- 说明：所有源消息在同一 `messages.forwardMessages` 请求中发出；若包含某相册的全部消息，Telegram 会保留相册分组。
- 错误：`message_ids must contain between 1 and 100 message ids.`、`Message not found in local cache: <id>`、`Source chat not found...` / `Target chat not found...`、`Forward was not confirmed by Telegram Desktop.`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.84 `send_album`

把 2–10 个本地文件作为一条相册（grouped media）上传发送（`ApiWrap::sendFiles` + `SendingAlbum`）。

- 参数：`chat`（必填）、`file_paths`（必填，2–10 个本地文件路径；需全部为图片/视频，或全部为文档/音频）、`caption`（可选，作用于相册第一条，可配 `parse_mode`/`entities`）、`spoiler`（可选，boolean，应用到相册各项）、`reply_to_id`、`silent`、`schedule_date`、`account_index`（可选）
- 类型判定：按扩展名区分图片（jpg/jpeg/png/webp/bmp/tif/tiff/heic，作为照片压缩发送）、视频（mp4/mov/mkv/webm/avi/m4v/3gp/mpg/mpeg/ts）、音频（mp3/ogg/oga/opus/flac/wav/m4a/aac）和其他文档；图片/视频与文档/音频不能混在同一次相册中。
- 返回：成功 `{chat_id, sent: true, kind: "album", send_id, message_ids: [...], count, message_id?}`（`message_id` 为第一条）；12 秒未确认 `{chat_id, sent: false, queued: true, confirmed: false, kind: "album", send_id, message_ids: [...], count, message_id?}`；本地失败返回 `isError: true`（`Send failed: ...`）。`get_send_status` 可查询 `send_id`。
- 错误：`file_paths must contain between 2 and 10 local file paths.`、`Album files must be either all photos/videos or all documents.`、`File not found: <path>`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.85 `translate_message`

翻译一条消息或任意文本（`messages.translateText`）。

- 参数：`to_lang`（必填，目标语言代码，如 `en`、`ru`、`zh-Hans`）、`chat` + `message_id`（消息模式，二选一）或 `text`（文本模式，二选一，不能与 chat/message_id 同时提供）、`account_index`（可选）
- 返回：`{to_lang, translations: [...], text, count}`；消息模式额外返回 `chat_id`、`message_id`。
- 错误：`Either chat + message_id or text is required.`、`Provide either chat + message_id or text, not both.`、`Translation failed: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.86 `list_archived_chats`

列出归档会话（`FolderId = 1`，`Data::Folder::chatsList()`），字段与 `list_chats` 相同。

- 参数：`limit`（1–100，默认 20）、`offset`（默认 0）、`type`（可选，`all`/`user`/`bot`/`group`/`channel`）、`query`（可选，按标题/用户名过滤）、`fetch`（boolean，默认 `false`；为 `true` 且归档未加载时调用 `ApiWrap::requestDialogs(folder)` 并最多等待 8 秒直到 `chatsListLoadedEvents`）、`account_index`（可选）
- 返回：`{chats: [...], count, total, has_more, chats_loaded}`；未加载且 `fetch=false` 时返回空列表与 `chats_loaded: false`。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.87 `list_folders`

列出会话文件夹/过滤器（`Data::Session::chatsFilters().list()`）。

- 参数：`account_index`（可选）
- 返回：`{folders: [{folder_id, title, icon_emoji, color_index?, is_default, chatlist, has_my_links, chosen_chats_only, static_title, rules: [contacts|non_contacts|groups|channels|bots|no_muted|no_read|no_archived], pinned_count, always_count, never_count}], count, loaded}`；`folder_id: 0` 为默认“全部会话”。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.88 `get_folder_chats`

列出某个文件夹内的会话（`folder_id: 0` 返回主会话列表；其他 id 使用 `ChatFilters::chatsList(folderId)`）。

- 参数：`folder_id`（必填，非负整数，来自 `list_folders`）、`limit`（1–100，默认 20）、`offset`（默认 0）、`type`（可选，`all`/`user`/`bot`/`group`/`channel`）、`query`（可选）、`fetch`（boolean，默认 `false`；主会话列表未加载时先调用 `ApiWrap::requestDialogs()` 并最多等待 8 秒）、`account_index`（可选）
- 返回：`{folder_id, title, chats: [...], count, total, has_more, chats_loaded}`；未知 id 返回 `Folder not found: <id>`。
- 说明：只读取本地已加载的文件夹会话列表（成员关系由 tdesktop 根据已加载会话与过滤器规则维护）；`fetch=true` 在会话列表尚未加载时等待主列表加载完成后再构建结果。
- 实测（2026-12-22，账号 10）：`rules`（contacts/non_contacts/groups/channels/bots/no_muted/no_read/no_archived）、`pinned_chats`、`exclude_chats` 成功路径全部通过（45 项），`get_folder_chats` 返回的会话与规则/包含/置顶/排除一致，测试文件夹已删除。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.89 `list_stories`

列出故事来源（`Data::Stories::sources(NotHidden/Hidden)`）及其故事 id、时间、过期时间。

- 参数：`include_hidden`（boolean，默认 `false`，同时包含隐藏来源）、`fetch`（boolean，默认 `true`；来源未加载时调用 `Stories::loadMore` 并最多等待 8 秒）、`limit`（来源数 1–100，默认 50）、`limit_stories`（每个来源最多返回的故事数 1–100，默认 20，最新优先）、`account_index`（可选）
- 返回：`{sources: [{chat_id, type, title, username, last_date, count, unread_count, premium, has_video_stream, hidden, read_till?, stories: [{story_id, date, expires, video_stream}], stories_count?}], count, known, include_hidden}`。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.90 `edit_caption`

编辑媒体消息（图片、文档、视频、语音、GIF 等）或相册条目的 caption（`Api::EditCaption`）。

- 参数：`chat`（必填）、`message_id`（必填）、`caption`（必填，字符串；传空字符串表示移除 caption）、`parse_mode` / `entities`（可选，同 `edit_message`）、`account_index`（可选）
- 返回：`{chat_id, message_id, edited: true, caption}`（`caption` 为纯文本）。
- 错误：`Message has no editable media caption.`（纯文本消息或不可编辑媒体的消息）、`Edit failed: <ERROR_TYPE>`（如无权限、消息过旧）；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.91 `get_story`

获取单条故事的详情（`Data::Stories::lookup` + `Stories::resolve`）。

- 参数：`chat`（必填，故事所属用户/频道 id 或 @username）、`story_id`（必填，来自 `list_stories`）、`fetch`（boolean，默认 `true`；本地未知时调用 `Stories::resolve` 从 Telegram 解析，最多等待 8 秒）、`account_index`（可选）
- 返回：`{chat_id, story_id, peer_type, title, username, date, expires, expired, mine, out, in_profile, pinned_to_top, forbids_forward, edited, privacy (public|close_friends|contacts|selected_contacts|other), caption, views, forwards, reactions, repost?: {modified, source_chat_id?, source_title?, source_name?, source_story_id?}, album_ids: [...], media: {type, photo_id? | document_id?, file_name?, size?, mime?, width?, height?, duration_ms?}}`
- 错误：`Story not found in local cache: <id>`（`fetch=false` 且未缓存）、`Story not found or deleted: <id>`、`Story not found: <id>`（解析超时或服务端无结果）；解析最多等待 8 秒。
- 实测（2026-12-22，账号 10 非 Premium 自故事）：`privacy` 输入 `everyone` 时输出为 `public`，`selected` 输出 `selected_contacts`；`caption`、`media`（photo）、`edited`、`forbids_forward` 等字段正常返回。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.92 `download_story_media`

把故事的照片或文档下载到本地文件（上限 50 MB，与 `download_media` 共用下载实现）。

- 参数：`chat`（必填）、`story_id`（必填）、`output_path`（必填，相对路径由 sidecar 解析并创建父目录）、`overwrite`（boolean，默认 `false`）、`fetch`（boolean，默认 `true`；未知故事先解析）、`account_index`（可选）
- 返回：`{chat_id, story_id, path, size, media_type: "photo" | "document", file_name, document_id? | photo_id?, mime?, width?, height?}`
- 错误：`Story not found in local cache: <id>`、`Story not found or deleted: <id>`、`Story has no downloadable document or photo.`、`File already exists: <path>` 等；后端超时 45 秒，sidecar 超时 55 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.93 `list_communities`

列出已加入的社区（`communities.getJoinedCommunities`）。

- 参数：`community`（可选，社区 chat id 或 @username，仅返回该社区的详情；未加入/找不到返回 `Community not found: <value>`）、`include_peers`（boolean，默认 `true`，返回每个社区的 `linked_peers` 数组）、`refresh`（boolean，默认 `false`；为 `true` 时对每个社区调用 `requestFullPeer` 刷新简介与关联会话，最多等待 8 秒）、`account_index`（可选）
- 返回：`{communities: [{chat_id, title, username, about, collapsed_in_dialogs, linked_peers: [{chat_id, type, title, username, visible?, can_view_history, joined}], linked_peers_count}], count}`
- 错误：`Failed to load communities: <ERROR_TYPE>`、`Community not found: <value>`；超时 12 秒。测试账号没有已加入社区时返回空列表。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.94 `get_poll_voters`

列出投票/Quiz 的投票人（`messages.getPollVotes`，公开投票可查看具体投票人）。

- 参数：`chat`（必填）、`message_id`（必填，需本地缓存且为投票消息）、`option`（可选，0 起始选项下标、精确选项文本或选项编码，用于按选项过滤）、`offset`（可选，分页 token，取上次返回的 `next_offset`）、`limit`（1–100，默认 50）、`account_index`（可选）
- 返回：`{chat_id, message_id, option?, votes: [{kind: "vote" | "input_option" | "multiple", peer_id, type, name, username, date, option?, option_index?, option_text?, options?: [{option, option_index?, option_text?}]}], count, total, next_offset?}`；按 `option` 过滤时服务端返回 `input_option` 条目，会补全所过滤选项的 `option`/`option_index`/`option_text`。
- 错误：`Message has no poll.`、`option does not match any poll option: ...`、`option index is out of range (0..N)`、`Failed to load poll voters: <ERROR_TYPE>`（匿名投票或服务端拒绝）；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.95 `get_story_views`

列出故事浏览者（`stories.getStoryViewsList`）。

- 参数：`chat`（必填，故事所属用户/频道）、`story_id`（必填）、`offset`（可选，`next_offset` 分页）、`limit`（1–100，默认 50）、`account_index`（可选）
- 返回：`{chat_id, story_id, views_count, forwards_count, reactions_count, total, views: [{kind: "view" | "repost" | "forward", peer_id?, type?, name?, username?, date?, blocked?, blocked_my_stories_from?, emoji? | custom_emoji_id?}], count, next_offset?}`
- 错误：`Failed to load story views: <ERROR_TYPE>`（如 `STORIES_NEVER_CREATED`、`PEER_ID_INVALID`）；超时 12 秒。
- 实测（2026-12-22，账号 10 自故事）：返回 `views_count/forwards_count/reactions_count/total` 均为 0、`views: []`；频道故事因发送返回 `BOOSTS_REQUIRED`（非 Premium/未 boost 频道）未能实测。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.96 `get_story_reactions`

列出故事的反应、转发与 repost（`stories.getStoryReactionsList`）。

- 参数：`chat`（必填）、`story_id`（必填）、`offset`（可选，`next_offset` 分页）、`limit`（1–100，默认 50）、`account_index`（可选）
- 返回：`{chat_id, story_id, reactions: [{kind: "reaction" | "repost" | "forward", peer_id?, type?, name?, username?, date?, emoji? | custom_emoji_id?}], count, total, next_offset?}`
- 错误：`Failed to load story reactions: <ERROR_TYPE>`；超时 12 秒。
- 实现：对频道/其他用户故事调用 `stories.getStoryReactionsList`；对当前账号自己的故事（`inputPeerSelf` 会被 `stories.getStoryReactionsList` 返回 `PEER_ID_INVALID`）改用 `stories.getStoryViewsList(reactions_first=true)` 并筛选带 `reaction` 的 `StoryView`（同时保留 repost/forward 条目），`total = reactions_count + forwards_count`。
- 实测（2026-12-22，账号 10 自故事）：修复后返回 `{count: 0, total: 0, reactions: []}`；频道故事因 `BOOSTS_REQUIRED` 未能实测。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.97 `join_chat`

加入公开频道/群组，或通过邀请链接加入（`channels.joinChannel` / `messages.importChatInvite`）。

- 参数：`chat`（必填，支持 `@username`、`t.me/username` 链接、数字 chat id，或邀请链接 `t.me/+hash`、`t.me/joinchat/hash`、`tg://join?invite=hash`）、`account_index`（可选）
- 返回：成功 `{joined: true, chat_id, title, type, username}`；已加入返回 `{joined: true, already_member: true, ...}`；需要审批的群/频道返回 `{joined: false, request_sent: true, ...}`；邀请链接加入额外返回 `invite_hash`。
- 实现：先识别邀请链接走 `messages.importChatInvite`；否则 `FindPeer` 查找已加载会话，未找到时对用户名调用 `contacts.resolveUsername` 解析并 `processChats`，再对频道/超级群调用 `channels.joinChannel`；`chatInviteJoinResultWebView`（需完成机器人 web view）返回错误，`INVITE_REQUEST_SENT` 视为 `request_sent: true`。
- 错误：`Chat not found: ... Use @username, a t.me link, or an invite link.`、`Failed to resolve username: <ERROR_TYPE>`（如 `USERNAME_NOT_OCCUPIED`）、`Only channels and groups can be joined: ...`、`Join failed: <ERROR_TYPE>`（如 `CHANNELS_TOO_MUCH`、`CHANNEL_PRIVATE`、`USER_BANNED_IN_CHANNEL`、`USERS_TOO_MUCH`）；解析/加入各 12 秒超时，sidecar 35 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.98 `leave_chat`

退出频道、超级群或普通群（频道/超级群用 `channels.leaveChannel`，普通群用 `messages.deleteChatUser`）。

- 参数：`chat`（必填，chat id、`@username` 或 `t.me/username` 链接；未加载时先 `contacts.resolveUsername` 解析）、`account_index`（可选）
- 返回：成功 `{left: true, chat_id, title, type, username}`；未加入的频道/超级群返回 `{left: true, already_left: true, ...}`。
- 错误：`Chat not found in the loaded chat list: ...`、`Failed to resolve username: <ERROR_TYPE>`、`Only channels and groups can be left.`、`Leave failed: <ERROR_TYPE>`；超时 12 秒，sidecar 35 秒。
- 实测：账号 0 对公开频道 `@telegram`（Telegram News）执行 join → 出现在 `list_chats(type=channel)` → 再次 join 返回 `already_member` → leave → 从列表移除；对已加入的 TeleHub 调用 join 返回 `already_member: true`；无效用户名返回 `Failed to resolve username: USERNAME_NOT_OCCUPIED`。普通群退出（`messages.deleteChatUser`）已实现但未在真实实例验证（避免不可逆退出测试群）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.99 `create_channel`

新建广播频道、超级群或论坛（`channels.createChannel`）。

- 参数：`title`（必填，非空标题）、`about`（可选简介）、`type`（`broadcast` 默认 / `megagroup` / `forum`）、`ttl_period`（可选自动删除秒数，仅 `megagroup`）、`account_index`（可选）
- 返回：`{created: true, chat_id, title, kind, about, username?, invite_link?}`；创建后等待 FullPeer（最多 8 秒），若没有邀请链接则调用 `InviteLinks::create` 创建永久邀请链接并尽量返回 `invite_link`。
- 错误：`Create channel failed: <ERROR_TYPE>`（如测试账号全部返回 `USER_RESTRICTED`）、`ttl_period is only supported for megagroup.`、`type must be one of: broadcast, megagroup, forum.`；超时 12 秒（sidecar 35 秒）。
- 实测：账号 0–9 调用均返回 `Create channel failed: USER_RESTRICTED`（账号受 Telegram 限制，无法新建频道）；扫码登录的未受限普通账号（index 10）成功创建广播频道与超级群（megagroup），创建响应含 `chat_id`/`kind`/`invite_link`，并验证了邀请链接加入（账号 0 通过邀请链接 `join_chat` 成功）、超级群管理员成员列表/管理员日志/管理操作成功路径；`test_write.py` 中该用例由 `TDESKTOP_TEST_CREATE_CHANNEL=1` 开关控制。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.100 `get_channel_admin_log`

读取频道/超级群管理员操作日志（`channels.getAdminLog`，需管理员权限）。

- 参数：`chat`（必填）、`limit`（1–100，默认 50）、`query`（可选搜索文本）、`admins`（可选数组，管理员 user id 或 @username）、`events_filter`（可选数组，事件类型名：`join`/`leave`/`invite`/`ban`/`unban`/`kick`/`unkick`/`promote`/`demote`/`info`/`settings`/`pinned`/`edit`/`delete`/`group_call`/`invites`/`send`/`forums`/`sub_extend`/`edit_rank`）、`max_id`（可选分页游标，取上次返回的 `next_max_id`）、`min_id`（可选最小事件 id）、`account_index`（可选）
- 返回：`{chat_id, events: [{event_id, date, user_id, user_name?, user_username?, action: {type, prev_value?/new_value?, prev_message_id?/new_message_id?, message_id?, message_date?, topic_id?, topic_title?, prev_rank?/new_rank?, user_id?}}], count, limit, query?, events_filter?, next_max_id?}`；`action.type` 覆盖 50+ 种事件（如 `change_title`、`change_about`、`change_username`、`toggle_invites`、`toggle_slow_mode`、`update_pinned`、`edit_message`、`delete_message`、`participant_join`、`participant_leave`、`participant_toggle_admin`、`change_linked_chat`、`toggle_forum`、`create_topic`、`exported_invite_*`、`participant_edit_rank` 等），未知类型返回 `unknown`。
- 错误：`Admin log is only available for channels and supergroups.`、`Admin not found: <text>`、`Unknown admin log event type: <name>`、`Failed to load admin log: <ERROR_TYPE>`（非管理员实测返回 `CHAT_ADMIN_REQUIRED`）；超时 12 秒。
- 实测：非管理员账号调用 TeleHub 返回 `Failed to load admin log: CHAT_ADMIN_REQUIRED`；非频道会话返回 `Admin log is only available for channels and supergroups.`；账号 10 在其创建的超级群上成功返回事件（含 `exported_invite_delete`、`change_about`、`participant_*` 等，`count: 10`）。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.101 `get_post_comments`

读取频道帖子评论：先调用 `messages.getDiscussionMessage(channel, message_id)` 解析关联讨论群及讨论根消息，再对讨论群调用 `messages.getReplies(discussion_peer, root_id, before_id, ...)`。

- 参数：`chat`（必填，频道）、`message_id`（必填，频道帖子 id）、`limit`（1–100，默认 20）、`before_id`（可选分页游标，上一页最旧评论 id）、`account_index`（可选）
- 返回：`{chat_id, message_id, discussion_chat_id, discussion_root_id, messages: [...], count, total, limit}`；无讨论群/无评论时返回 `messages: []` 或服务端错误。
- 错误：`Post comments are only available for channels.`、`Failed to load post comments: <ERROR_TYPE>`（实测未开启讨论群的 TeleHub 与 @telegram 帖子返回 `MSG_ID_INVALID`）；超时 12 秒。
- 实测：`get_messages` 读取广播频道帖子成功（修复了频道 `lastMessage()` 为本地客户端消息 id 时本地缓存扫描起点错误的问题，改用 `lastServerMessage()` / `IsServerMsgId` 判断）；广播频道帖子未关联讨论群时返回 `Failed to load post comments: MSG_ID_INVALID`；账号 10 在超级群中：无回复的消息返回成功且 `count: 0, total: 0, messages: []`（`discussion_chat_id` 为该超级群、`discussion_root_id` 为根消息 id），对根消息 `reply_to_id` 回复后再查返回 `count: 1, total: 1` 并列出回复消息；未在真实实例验证「广播频道 + 关联讨论群」的评论成功路径（MCP 无关联讨论群工具）。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.102 `create_group`

新建普通群/小群（`messages.createChat`，与 `create_channel` 的超级群/频道不同）。

- 参数：`title`（必填，非空标题）、`members`（必填数组，1–200 个用户 id 或 `@username`/`t.me` 链接，至少一个非当前账号的用户；当前账号自动加入，重复用户和自己会被忽略）、`ttl_period`（可选自动删除秒数）、`account_index`（可选）
- 返回：`{created: true, chat_id, chat_id_bare, title, kind: "group", members_count, requested_member_ids, ttl_period?, missing_invitees?: [{user_id, premium_would_allow_invite?, premium_required_for_pm?}]}`；`chat_id` 为 peer id 字符串（与 `list_chats` 一致），`chat_id_bare` 为裸 chat id，`missing_invitees` 是受隐私设置限制未能加入的用户。
- 实现：逐个解析成员（数字 id 查 `userLoaded`/`peerLoaded`，用户名先查 `peerByUsername` 再 `contacts.resolveUsername`），过滤自己并去重后调用 `messages.createChat`，通过 `applyUpdates` 处理返回的 `updates` 并从中取出新建的 `chat`；整体超时 12 秒（sidecar 35 秒）。
- 错误：`members is required and must be an array of user ids or @usernames.`、`members must contain at least one user.`、`At least one member other than the current account is required.`、`User not found in local cache: <id>`、`Member is not a user: <text>`、`Failed to resolve username: <ERROR_TYPE>`、`Create group failed: <ERROR_TYPE>`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.103 `add_chat_members`

向群组、超级群或频道添加成员。

- 参数：`chat`（必填，群或频道）、`members`（必填数组，1–200 个用户 id 或 `@username`/`t.me` 链接；自己会被跳过）、`forward_messages`（可选 0–100，仅普通群，`messages.addChatUser` 的 `fwd_limit`，默认 0）、`account_index`（可选）
- 返回：`{added: true, chat_id, title, type, requested_user_ids: [...], count, self_skipped?, missing_invitees?: [{user_id, premium_would_allow_invite?, premium_required_for_pm?}]}`
- 实现：成员解析复用 `ResolveUsersList`（数字 id 查本地缓存，用户名先 `peerByUsername` 再 `contacts.resolveUsername`，自动去重）。普通群对每个用户单独调用 `messages.addChatUser`；超级群/频道按每批 100 人调用 `channels.inviteToChannel`，每个响应都 `applyUpdates` 并收集 `missing_invitees`。
- 错误：`chat must be a group or channel.`、`At least one member other than the current account is required.`、`Add member failed: <ERROR_TYPE>`（普通群）、`Add members failed: <ERROR_TYPE>`（超级群/频道）、`User not found in local cache: <id>`、`Member is not a user: <text>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.104 `remove_chat_member`

将成员移出群组、超级群或频道。

- 参数：`chat`（必填，群或频道）、`user`（必填，用户 id 或 `@username`）、`revoke_history`（可选 boolean，默认 `false`，仅普通群使用 `messages.deleteChatUser` 的 `revoke_history`）、`account_index`（可选）
- 返回：`{removed: true, chat_id, title, type, user_id, user_name, user_username?}`
- 实现：普通群调用 `messages.deleteChatUser(chat->inputChat(), user->inputUser())`；超级群/频道调用 `channels.editBanned(channel, user, RestrictionsToMTP(ChannelData::KickedRestrictedRights(user)))`（踢出而非永久封禁），成功后 `applyUpdates`。不允许移出自己，返回 `Use leave_chat to leave a chat as the current account.`。
- 错误：`chat must be a group or channel.`、`Use leave_chat to leave a chat as the current account.`、`Remove member failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.105 `edit_chat_info`

修改群组、超级群或频道的标题和/或简介。

- 参数：`chat`（必填，群或频道）、`title`（可选，非空字符串）、`about`（可选字符串，空字符串表示清空；至少提供 `title` 或 `about` 之一）、`account_index`（可选）
- 返回：`{edited: true, chat_id, title, about, title_updated?, about_updated?}`
- 实现：普通群标题用 `messages.editChatTitle`，超级群/频道标题用 `channels.editTitle`；简介统一用 `messages.editChatAbout(peer->input(), about)`（返回 `Bool`，成功后本地 `setAbout`）。先改标题再改简介；`CHAT_NOT_MODIFIED`/`CHAT_TITLE_NOT_MODIFIED`/`CHAT_ABOUT_NOT_MODIFIED` 视为成功并更新本地缓存。
- 错误：`title must be a non-empty string.`、`about must be a string.`、`Provide at least one of title or about.`、`edit_chat_info is only available for groups and channels.`、`Edit chat title failed: <ERROR_TYPE>`、`Edit chat about failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.106 `export_invite_link`

为群组、超级群或频道创建/导出邀请链接（`messages.exportChatInvite`）。

- 参数：`chat`（必填，群或频道）、`title`（可选标签，Telegram 限制 32 字符）、`expire_date`（可选过期 Unix 时间戳，0 表示永不过期）、`usage_limit`（可选使用次数上限，0 表示不限）、`request_needed`（可选 boolean，默认 `false`，加入需管理员审批）、`account_index`（可选）
- 返回：`{exported: true, chat_id, link, admin_id, date, start_date?, expire_date?, usage_limit?, usage?, requested?, title?, request_needed, permanent, revoked}`
- 实现：直接调用 `MTPmessages_ExportChatInvite`（不经过 `Api::InviteLinks::create`，以便捕获错误并解析 `chatInviteExported`）。
- 错误：`chat must be a group or channel.`、`Telegram did not return an invite link.`、`Export invite link failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.107 `get_chat_settings`

读取群组/超级群/频道的设置（只读）。

- 参数：`chat`（必填，群或频道）、`fetch`（可选 boolean，默认 `false`；为 `true` 时先请求 FullPeer 刷新，最多等待 8 秒）、`account_index`（可选）
- 返回：公共字段 `{chat_id, type, title, username, is_forum, is_broadcast, is_megagroup, allows_forwarding, ttl_period}`；普通群额外包含 `is_public: false`、`am_in`、`am_creator`、`has_admin_rights`、`slowmode_seconds: 0`、`has_welcome_messages`、`members_count`、`invite_link`、`default_restrictions`、`admin_rights`、`can_add_members`、`anyone_can_add_members`、`can_edit_information`、`can_edit_permissions`、`can_edit_prehistory_hidden`、`history_visible: true`、`join_to_write: false`、`request_to_join: false`；频道/超级群额外包含 `is_public`、`am_in`、`am_creator`、`has_admin_rights`、`slowmode_seconds`、`has_welcome_messages`、`invite_link`、`default_restrictions`、`admin_rights`、`can_add_members`、`anyone_can_add_members`、`can_edit_information`、`can_edit_permissions`、`can_edit_prehistory_hidden`、`history_visible`（`!hiddenPreHistory()`）、`join_to_write`、`request_to_join`、`pending_requests_count`、`can_post_messages`、`adds_signature`、`signature_profiles`、`anti_spam`、`can_view_members`、`can_view_admins`、`can_view_banned`、`members_count_known`/`members_count`、`admins_count`、`restricted_count`、`kicked_count`、`discussion_link_known`/`discussion_chat_id`/`discussion_title`、`usernames`、`my_restrictions`、`restricted_until`。
- 说明：`default_restrictions` 为限制名数组（如 `send_stickers`、`send_photos`、`add_participants`、`pin_messages`、`send_reactions` 等）；`admin_rights` 为当前账号在该群/频道的管理员权限名数组（如 `change_info`、`delete_messages`、`ban_users`、`invite_by_link_or_add`、`pin_messages`、`process_join_requests` 等）。
- 错误：`get_chat_settings is only available for groups and channels.`、`Chat not found in the loaded chat list: ...`。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.108 `get_join_requests`

读取群组/频道的待审批加入申请（`messages.getChatInviteImporters` 带 `requested` 标志，需管理员权限）。

- 参数：`chat`（必填）、`limit`（1–100，默认 20）、`query`（可选搜索）、`link`（可选，按邀请链接过滤申请，如 `https://t.me/+hash`）、`offset_date`（可选分页日期，取上次返回的 `next_offset_date`）、`offset_user`（可选分页用户 id 或 `@username`，取 `next_offset_user`）、`account_index`（可选）
- 返回：`{chat_id, title, requested_only: true, query?, link?, requests: [{user_id, name?, username?, date, requested, via_filter_link, about?, approved_by?}], count, total, limit, has_more, next_offset_date?, next_offset_user?}`
- 实现：与 `get_invite_importers` 共用 `RequestInviteImporters`；`offset_user` 通过 `FindPeer` 解析为已缓存的用户。
- 错误：`Join requests are only available for groups and channels.`、`Offset user not found in the loaded chat list: ...`、`offset_user must be a user.`、`Failed to load join requests: <ERROR_TYPE>`（非管理员通常返回 `CHAT_ADMIN_REQUIRED`）；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.109 `get_invite_importers`

读取通过邀请链接加入群组/频道的用户列表（`messages.getChatInviteImporters`，需管理员权限）。

- 参数：`chat`（必填）、`link`（必填，指定邀请链接，如 `https://t.me/+hash`，可用 `get_invite_links` 或 `export_invite_link` 获取；实测不传 `link` 时 Telegram 返回 `INVITE_HASH_EXPIRED`）、`query`（可选搜索）、`limit`（1–100，默认 20）、`offset_date`（可选）、`offset_user`（可选用户 id 或 `@username`）、`account_index`（可选）
- 返回：`{chat_id, title, requested_only: false, link, query?, importers: [{user_id, name?, username?, date, requested, via_filter_link, about?, approved_by?}], count, total, limit, has_more, next_offset_date?, next_offset_user?}`
- 错误：`link is required and must be a non-empty string.`、`Invite importers are only available for groups and channels.`、`Offset user not found in the loaded chat list: ...`、`offset_user must be a user.`、`Failed to load invite importers: <ERROR_TYPE>`；超时 12 秒。
- 实测：管理员账号（账号 2）在管理员超级群中带 `link` 调用成功返回导入者列表（可为空）；不传 `link` 返回 `INVITE_HASH_EXPIRED`，因此已改为必填。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.110 `get_message_by_link`

按 Telegram 消息链接读取消息（只读）。

- 参数：`link`（必填，支持 `t.me/<username>/<post_id>`、`t.me/c/<channel_id>/<post_id>`、`t.me/<username>/<topic>/<post_id>`、`tg://resolve?domain=...&post=...`、`tg://privatepost?channel=...&post=...`）、`account_index`（可选）
- 返回：`{link, chat_id, title, type, username, message_id, message: {...}}`（`message` 为与 `get_messages` 相同的序列化结构）
- 实现：复用 `Api::SingleMessageSearch`（内部使用 `Core::TryConvertUrlToLocal` 把 t.me 链接转换为 `tg://resolve`/`tg://privatepost`，按用户名解析或按频道 id 加载频道后调用 `channels.getMessages` 拉取消息并写入缓存）。
- 错误：`Unsupported message link: ...`（非 Telegram 链接）、`Message not found by link: ...`（解析失败、无权限或消息不存在）、`Looking up message link timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.111 `get_sticker_sets`

列出已安装贴纸包、Masks、自定义 emoji 贴纸包、最近使用贴纸或收藏贴纸。

- 参数：`type`（可选：`stickers` 默认 / `masks` / `emoji` / `recent` / `faved` / `all`）、`fetch`（可选 boolean，默认 `true`；为 `true` 时调用 `messages.getAllStickers` / `getMaskStickers` / `getEmojiStickers` / `getRecentStickers` / `getFavedStickers` 刷新并等待各贴纸包内容加载，最多 8 秒）、`limit`（1–100，默认 20）、`offset`（默认 0）、`stickers_per_set`（0–200，默认 20，0 表示不返回贴纸列表）、`account_index`（可选）
- 返回：`{type, sets: [{set_id, access_hash, title, short_name, count, installed, archived, official, masks, emoji, creator, special, not_loaded, install_date?, stickers_loaded, stickers?: [{index, document_id, emoji?, format: "webp"|"tgs"|"webm", width?, height?}]}], count, total, offset, limit, stickers_per_set, timed_out?, errors?}`
- 实现：从 `Data::Stickers` 缓存读取；`fetch=true` 时通过 `RequestStickerSource` 请求并喂入 `Stickers::setsReceived`/`masksReceived`/`emojiReceived`/`specialSetReceived`，监听 `stickers.updated()` 直到当前页贴纸包内容加载完成或 8 秒超时（`timed_out: true`）。
- 错误：`type must be one of: stickers, masks, emoji, recent, faved, all.`；单个来源请求失败会记录在 `errors` 数组中，仍返回缓存数据。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.112 `search_stickers`

按关键词搜索贴纸包（`messages.searchStickerSets`），或按 emoji 搜索贴纸（`messages.searchStickers`）。

- 参数：`query`（可选；贴纸包模式必填，非空关键词）、`emoticon`（可选，按 emoji 搜索贴纸，如 `😺`，启用贴纸模式）、`emojis`（可选 boolean，搜索自定义 emoji 贴纸，启用贴纸模式）、`limit`（1–100，默认 20）、`offset`（默认 0；贴纸包模式为本地切片，贴纸模式传给接口）、`stickers_per_set`（0–200，默认 0，仅贴纸包模式）、`account_index`（可选）
- 返回（贴纸包模式）：`{query, sets: [...], count, total, offset, limit, stickers_per_set}`；`sets` 字段同 `get_sticker_sets`。
- 返回（贴纸模式）：`{query, emoticon, emojis, stickers: [{index, document_id, emoji?, format, width?, height?}], count, offset, limit, next_offset?}`。
- 错误：`query is required and must be a non-empty string.`（非贴纸模式且 query 为空）、`Search stickers failed: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.113 `send_sticker`

发送贴纸：按已缓存的 `document_id` 或贴纸包 `set` + `index` 发送。

- 参数：`chat`（必填）、`document_id`（可选，已缓存的贴纸 document id，与 `set` 二选一）、`set`（可选，贴纸包 `short_name` 或数字 `set_id`）、`index`（可选 0 起始下标，默认 0，配合 `set`）、`reply_to_id`（可选）、`silent`、`schedule_date`、`account_index`（可选）
- 返回：与 `send_existing_media` 相同：`{chat_id, sent, kind: "sticker", send_id?, message_id?, queued?, scheduled?, schedule_date?}`。
- 实现：`document_id` 走 `Data::Session::document` 并校验 `DocumentData::sticker()`；`set` 优先查 `Data::Stickers` 缓存，否则调用 `messages.getStickerSet` 并通过 `Stickers::feedSetFull` 缓存，再取 `stickers[index]`；发送复用 `SendExistingMediaItem`（`Api::SendExistingDocument` + 本地回显追踪）。
- 错误：`Either document_id or set is required.`、`Provide either document_id or set, not both.`、`Document not found in local cache: <id>`、`Document is not a sticker: <id>`、`Sticker index is out of range (0..N).`、`Failed to load sticker set: <ERROR_TYPE>`；超时 12 秒（sidecar 25 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.114 `get_message_views`

读取频道/超级群消息的浏览量、转发数、回复数（`messages.getMessagesViews`）。

- 参数：`chat`（必填，频道或超级群）、`message_id`（可选单个 id）、`message_ids`（可选数组，1–100 个；与 `message_id` 合并去重）、`increment`（可选 boolean，默认 `false`；`true` 会把消息标记为已浏览并增加计数）、`account_index`（可选）
- 返回：`{chat_id, title, increment, views: [{message_id, views, forwards, replies?, comments?}], count}`
- 错误：`Either message_id or message_ids is required.`、`Message views are only available for channels and supergroups.`、`Failed to load message views: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.115 `get_chat_boost_status`

读取频道/超级群的 Boost 状态与等级（`premium.getBoostsStatus`）。

- 参数：`chat`（必填，频道或超级群）、`account_index`（可选）
- 返回：`{chat_id, title, level, current_level_boosts, boosts, gift_boosts?, next_level_boosts?, boost_url, my_boost, my_boost_slots?, premium_audience?: {part, total}, prepaid_giveaways_count?}`
- 错误：`Boost status is only available for channels and supergroups.`、`Failed to load boost status: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.116 `get_sticker_set`

按 `short_name` 或数字 `set_id` 获取完整贴纸包（`messages.getStickerSet`）。

- 参数：`set`（必填，`short_name` 或数字 `set_id`）、`limit`（0–1000，默认 100；0 表示返回全部贴纸）、`account_index`（可选）
- 返回：与 `get_sticker_sets` 单个 set 相同的结构（`set_id`、`access_hash`、`title`、`short_name`、`count`、标志、`install_date?`、`stickers_loaded`、`stickers`）
- 错误：`set is required and must be a non-empty string.`、`Sticker set not found: <set>`、`Failed to load sticker set: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.117 `get_saved_gifs`

列出已保存的 GIF（`messages.getSavedGifs`）。

- 参数：`fetch`（可选 boolean，默认 `true`，先从 Telegram 刷新）、`limit`（1–200，默认 50）、`offset`（默认 0）、`account_index`（可选）
- 返回：`{gifs: [{document_id, mime_type, width?, height?, size, duration_ms?}], count, total, offset, limit}`
- 错误：`Failed to load saved GIFs: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.118 `get_chat_boost_list`

列出频道/超级群的 Boost（`premium.getBoostsList`）。

- 参数：`chat`（必填，频道或超级群）、`gifts`（可选 boolean，默认 `false`，列出礼物 Boost）、`limit`（1–100，默认 20）、`offset`（可选分页 token，取上次返回的 `next_offset`）、`account_index`（可选）
- 返回：`{chat_id, title, gifts, boosts: [{id, user_id?, name?, username?, date, expires, multiplier?, stars?, giveaway_msg_id?, used_gift_slug?, gift, giveaway, unclaimed}], count, total, has_more, next_offset?}`
- 错误：`Boost list is only available for channels and supergroups.`、`Failed to load boost list: <ERROR_TYPE>`（实测非管理员频道返回 `CHAT_ADMIN_REQUIRED`）；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.119 `create_forum_topic`

在论坛超级群创建话题（`messages.createForumTopic`）。

- 参数：`chat`（必填，论坛超级群）、`title`（必填，非空标题）、`icon_color`（可选整数，默认使用 `Data::ForumTopicColorIds()` 的第一个颜色）、`icon_emoji_id`（可选自定义 emoji id）、`account_index`（可选）
- 返回：`{created: true, chat_id, topic_id, title, icon_color, icon_emoji_id?}`
- 实现：发送 `random_id` 后从 `updates` 中按 `updateMessageID`（匹配 `random_id`）或 `updateNewMessage`/`updateNewChannelMessage` 里的 `messageActionTopicCreate` 服务消息提取 `topic_id`，再 `applyUpdates`。
- 错误：`Chat is not a forum.`、`title is required and must be a non-empty string.`、`Create forum topic failed: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.120 `edit_forum_topic`

编辑论坛话题（`messages.editForumTopic`）：标题、图标 emoji、关闭/隐藏。

- 参数：`chat`（必填，论坛超级群）、`topic_id`（必填，话题根消息 id）、`title`（可选，非空）、`icon_emoji_id`（可选，0 表示清除）、`closed`（可选 boolean）、`hidden`（可选 boolean）；至少提供一项
- 返回：`{edited: true, chat_id, topic_id, title?, icon_emoji_id?, closed?, hidden?, not_modified?}`；`TOPIC_NOT_MODIFIED` 视为成功并返回 `not_modified: true`。
- 错误：`Chat is not a forum.`、`Provide at least one of title, icon_emoji_id, closed or hidden.`、`Failed to edit forum topic: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.121 `close_forum_topic` / 5.122 `reopen_forum_topic`

关闭/重开论坛话题（`messages.editForumTopic` 带 `closed` 标志）。

- 参数：`chat`（必填，论坛超级群）、`topic_id`（必填）、`account_index`（可选）
- 返回：`{updated: true, chat_id, topic_id, closed: true|false, not_modified?}`
- 错误：`Chat is not a forum.`、`Failed to close forum topic: <ERROR_TYPE>` / `Failed to reopen forum topic: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.123 `pin_forum_topic` / 5.124 `unpin_forum_topic`

置顶/取消置顶论坛话题（`messages.updatePinnedForumTopic`）。

- 参数：`chat`（必填，论坛超级群）、`topic_id`（必填）、`account_index`（可选）
- 返回：`{updated: true, chat_id, topic_id, pinned: true|false}`
- 错误：`Chat is not a forum.`、`Failed to update pinned forum topic: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.125 `update_profile`

修改当前账号资料（`account.updateProfile`）。

- 参数：`first_name`（可选，非空）、`last_name`（可选，空字符串清除）、`about`（可选，空字符串清除简介）；至少提供一项；`account_index`（可选）
- 返回：`{updated: true, user_id, first_name, last_name, name, username, about, birthday?: {day, month, year?}, not_modified?}`
- 说明：`NAME_NOT_MODIFIED`/`ABOUT_NOT_MODIFIED` 视为成功；成功后 `processUser` 并本地更新 `about`。
- 错误：`Provide at least one of first_name, last_name or about.`、`first_name must be a non-empty string.`、`Update profile failed: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.126 `update_username`

修改当前账号用户名（`account.updateUsername`）。

- 参数：`username`（必填字符串，可带 `@` 会自动去掉；空字符串表示移除用户名）、`account_index`（可选）
- 返回：同 `update_profile` 的当前资料结构（含 `updated: true`）
- 错误：`username is required and must be a string.`、`Update username failed: <ERROR_TYPE>`（如 `USERNAME_OCCUPIED`、`USERNAME_INVALID`）；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.127 `update_birthday`

设置或清除当前账号生日（`account.updateBirthday`）。

- 参数：`day`（1–31）、`month`（1–12）、`year`（可选 0–2100，0 表示不显示年份）、`clear`（可选 boolean，清除生日）、`account_index`（可选）
- 返回：同 `update_profile` 的当前资料结构（含 `updated: true`，清除时含 `cleared: true`）
- 错误：`Invalid birthday: provide day (1-31) and month (1-12), with optional year.`、`Update birthday failed: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.128 `set_profile_photo`

设置当前账号的头像：复用已有缓存照片或上传本地图片。

- 参数：`photo_id`（可选，已缓存的 Telegram 照片 id，来自 `get_user_photos` 或消息媒体）与 `file_path`（可选，本地图片路径 PNG/JPG/WebP）二选一；`account_index`（可选）
- 返回：`{updated: true, photo_id?, user_id}`（上传模式在完成后调用 `photos.getUserPhotos` 取最新照片 id 作为 `photo_id`）
- 实现：`photo_id` 走 `photos.updateProfilePhoto`（`PhotoData::mtpInput()`），成功后 `processPhoto` + `processUsers`；`file_path` 用 `QImage` 加载后调用 `Api::PeerPhoto::upload`（`PreparePeerPhoto` + `Storage::Uploader`），通过 `subscribeToUpload` 监听完成/失败，超时 45 秒（sidecar 60 秒）。
- 错误：`Either photo_id or file_path is required.`、`Provide either photo_id or file_path, not both.`、`Photo not found in local cache: <id>`、`File not found: <path>`、`Failed to load image: <path>`、`Set profile photo failed: <ERROR_TYPE>`、`Set profile photo failed (upload failed).`；超时 45 秒/12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.129 `remove_profile_photo`

移除当前账号头像（`photos.updateProfilePhoto` + `MTP_inputPhotoEmpty()`）。

- 参数：`account_index`（可选）
- 返回：`{removed: true, user_id}`
- 实现：成功后 `processPhoto` + `processUsers` 并本地 `setPhoto(MTP_userProfilePhotoEmpty())`。
- 错误：`Remove profile photo failed: <ERROR_TYPE>`；超时 12 秒（sidecar 25 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.130 `edit_invite_link`

编辑已导出的邀请链接（`messages.editExportedChatInvite`）。

- 参数：`chat`（必填，群或频道）、`link`（必填，邀请链接）、`title`（可选，空字符串清除标签）、`expire_date`（可选，0 表示永不过期）、`usage_limit`（可选，0 表示不限）、`request_needed`（可选 boolean）；至少提供一项；`account_index`（可选）
- 返回：`{edited: true, chat_id, link, admin_id, date, start_date?, expire_date?, usage_limit?, usage?, requested?, title?, request_needed, permanent, revoked}`
- 实现：根据传入参数设置 `f_title`/`f_expire_date`/`f_usage_limit`/`f_request_needed` 标志，解析 `messages.exportedChatInvite` / `exportedChatInviteReplaced` 的 `vinvite()`。
- 错误：`link is required and must be a non-empty string.`、`Provide at least one of title, expire_date, usage_limit or request_needed.`、`chat must be a group or channel.`、`Edit invite link failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.131 `revoke_invite_link`

撤销已导出的邀请链接（`messages.editExportedChatInvite` 带 `revoked` 标志）。

- 参数：`chat`（必填，群或频道）、`link`（必填，邀请链接）、`account_index`（可选）
- 返回：`{revoked: true, chat_id, link, admin_id, date, ..., revoked: true}`（邀请字段同 `edit_invite_link`）
- 错误：`link is required and must be a non-empty string.`、`chat must be a group or channel.`、`Revoke invite link failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.132 `set_chat_photo`

设置群组、超级群或频道头像：复用已缓存照片或上传本地图片。

- 参数：`chat`（必填，群或频道）、`photo_id`（可选，已缓存照片 id）与 `file_path`（可选，本地图片路径 PNG/JPG/WebP）二选一；`account_index`（可选）
- 返回：`{updated: true, chat_id, title, type, photo_id?}`
- 实现：`photo_id` 走 `messages.editChatPhoto`（普通群）或 `channels.editPhoto`（超级群/频道）并传入 `MTP_inputChatPhoto(photo->mtpInput())`；`file_path` 用 `QImage` 加载后调用 `Api::PeerPhoto::upload(peer, ...)`（内部对群/频道走 `editChatPhoto`/`channels.editPhoto` 的 uploaded photo 分支），通过 `subscribeToUpload` 监听完成/失败，超时 45 秒（sidecar 60 秒）。需要管理员权限。
- 错误：`Either photo_id or file_path is required.`、`Provide either photo_id or file_path, not both.`、`set_chat_photo is only available for groups and channels.`、`Photo not found in local cache: <id>`、`Failed to load image: <path>`、`Set chat photo failed: <ERROR_TYPE>`、`Set chat photo failed (upload failed).`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.133 `remove_chat_photo`

移除群组、超级群或频道头像（`messages.editChatPhoto` / `channels.editPhoto` + `MTP_inputChatPhotoEmpty()`）。

- 参数：`chat`（必填，群或频道）、`account_index`（可选）
- 返回：`{removed: true, chat_id, title, type}`
- 错误：`remove_chat_photo is only available for groups and channels.`、`Remove chat photo failed: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.134 `delete_invite_link`

永久删除已导出的邀请链接（先 `messages.editExportedChatInvite` 撤销，再 `messages.deleteExportedChatInvite`；Telegram 只允许删除已撤销的链接，直接删活动链接会返回 `INVITE_REVOKED_MISSING`）。

- 参数：`chat`（必填，群或频道）、`link`（必填，邀请链接）、`account_index`（可选）
- 返回：`{deleted: true, chat_id, link}`
- 错误：`link is required and must be a non-empty string.`、`chat must be a group or channel.`、`Delete invite link failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.135 `delete_revoked_invite_links`

删除某个管理员名下所有已撤销的邀请链接（`messages.deleteRevokedExportedChatInvites`）。

- 参数：`chat`（必填，群或频道）、`admin`（可选，管理员 user id 或 `@username`，默认当前账号）、`account_index`（可选）
- 返回：`{deleted: true, chat_id, admin_id}`
- 错误：`Admin not found in the loaded chat list: ...`、`admin must be a user.`、`chat must be a group or channel.`、`Delete revoked invite links failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.136 `update_chat_settings`

修改群组/频道设置（管理员写操作，可一次传多个字段，按固定顺序依次执行）。

- 参数：`chat`（必填，群或频道）、`slow_mode_seconds`（0–86400，仅超级群/频道）、`history_visible`（boolean，仅超级群/频道，`togglePreHistoryHidden(!value)`）、`join_to_send`（boolean，仅超级群/频道）、`request_to_join`（boolean，仅超级群/频道）、`signatures`（boolean，仅超级群/频道，保留现有 `signature_profiles`）、`allows_forwarding`（boolean，群与频道）、`forum`（boolean，仅超级群/频道，`channels.toggleForum`，可用于把已有超级群转换为论坛群或关闭论坛模式）、`ttl_period`（0–2147483647，`messages.setHistoryTTL`）、`default_restrictions`（字符串数组，`messages.editChatDefaultBannedRights`，限制名同 `get_chat_settings` 的 `default_restrictions`）；至少提供一项；`account_index`（可选）
- 返回：`{updated: true, chat_id, title, type, <所请求字段的原值>}`；`CHAT_NOT_MODIFIED` 视为成功。
- 实现：`RunChatSettingsUpdate` 使用共享状态依次发送 `channels.toggleSlowMode` / `togglePreHistoryHidden` / `toggleJoinToSend` / `toggleJoinRequest` / `toggleSignatures` / `messages.toggleNoForwards` / `channels.toggleForum` / `messages.setHistoryTTL` / `messages.editChatDefaultBannedRights`，每步成功后 `applyUpdates`，任一步失败返回 `Update chat settings (<field>) failed: <ERROR_TYPE>`；整体超时 12 秒（sidecar 35 秒）。
- 服务端限制：`signatures` 仅广播频道可用（超级群返回 `CHAT_ID_INVALID`）；`join_to_send` 需要群已绑定讨论组（否则返回 `DISCUSSION_CHAT_REQUIRED`）；`ttl_period` 合法值从 86400（1 天）起，更小的值返回 `TTL_PERIOD_INVALID`，且 `messages.setHistoryTTL` 受 Telegram 频率限制（短时间内再次修改会触发 `FLOOD_WAIT`，表现为 12 秒超时，Telegram Desktop 会在等待结束后自动重试）。
- 错误：`Provide at least one setting to update.`、`Unknown restriction name: <name>`、`<field> is only supported for supergroups and channels.`、`update_chat_settings is only available for groups and channels.`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.137 `get_chat_available_reactions`

读取群组/频道的可用反应配置（`PeerData::allowedReactions()`）。

- 参数：`chat`（必填，群或频道）、`fetch`（可选 boolean，默认 `false`，为 `true` 时先刷新 FullPeer）、`account_index`（可选）
- 返回：`{chat_id, title, type, mode: "all"|"default"|"some"|"none", max_count, paid_enabled, reactions: [{emoji?, custom_emoji_id?}], count}`
- 错误：`get_chat_available_reactions is only available for groups and channels.`、`Chat not found in the loaded chat list: ...`。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.138 `get_forum_topics_by_id`

按话题 id 批量读取论坛话题（`messages.getForumTopicsByID`）。

- 参数：`chat`（必填，论坛超级群）、`topic_ids`（必填数组，1–100 个正整数）、`account_index`（可选）
- 返回：`{chat_id, topics: [...], count, total}`；话题字段同 `list_forum_topics`（`topic_id`、`title`、`date`、`icon_color`、`icon_emoji_id?`、`top_message_id`、`read_inbox_max_id`、`read_outbox_max_id`、`unread_count`、`unread_mentions`、`unread_reactions`、`closed`、`pinned`、`hidden`、`my`、`creator_id`）。
- 错误：`topic_ids is required and must be an array of positive integers.`、`topic_ids must contain between 1 and 100 ids.`、`Chat is not a forum.`、`Failed to load forum topics: <ERROR_TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.139 `approve_join_request`

批准群组/频道的待处理加入申请（`messages.hideChatJoinRequest` 带 `approved=true`），需要管理员权限，会把申请人加入会话。

- 参数：`chat`（必填，群或频道）、`user`（必填，申请人的 user id 或 `@username`）、`account_index`（可选）
- 返回：`{approved: true, declined: false, chat_id, title, type, user_id, user_name, user_username?}`
- 错误：`chat is required and must be a non-empty string.`、`user is required and must be a user id or @username.`、`Chat not found in the loaded chat list: ...`、`chat must be a group or channel.`、`User not found.`、`Approve join request failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.140 `decline_join_request`

拒绝群组/频道的待处理加入申请（`messages.hideChatJoinRequest` 不带 `approved`），需要管理员权限。

- 参数：`chat`（必填，群或频道）、`user`（必填，申请人的 user id 或 `@username`）、`account_index`（可选）
- 返回：`{approved: false, declined: true, chat_id, title, type, user_id, user_name, user_username?}`
- 错误：同 `approve_join_request`，失败信息为 `Decline join request failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.141 `set_chat_available_reactions`

设置群组/频道的可用反应（`messages.setChatAvailableReactions`），成功后同步更新本地 `allowedReactions`。

- 参数：`chat`（必填，群或频道）、`mode`（必填，`all` 全部含自定义 / `default` 默认集合 / `some` 指定列表 / `none` 关闭）、`reactions`（可选，仅 `mode=some` 时必填且其他模式禁止，元素为 emoji 字符串或自定义 emoji 数字 id）、`reactions_limit`（可选，0–2147483647，0 表示不传）、`paid_enabled`（可选 boolean，仅广播频道支持）、`account_index`（可选）
- 返回：`{updated: true, chat_id, title, type, mode, reactions_limit, paid_enabled, reactions, count}`
- 错误：`mode is required and must be one of: all, default, some, none.`、`reactions is required when mode is some.`、`reactions is only allowed when mode is some.`、`reactions must be an array of emoji strings or custom emoji ids.`、`paid_enabled is only supported for broadcast channels.`、`set_chat_available_reactions is only available for groups and channels.`、`Set chat available reactions failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.142 `delete_forum_topic`

删除论坛话题及其历史消息（`messages.deleteTopicHistory` + `applyAffectedHistory`），需要论坛超级群管理员权限。

- 参数：`chat`（必填，论坛超级群）、`topic_id`（必填，话题根消息 id）、`account_index`（可选）
- 返回：`{deleted: true, chat_id, topic_id}`
- 错误：`topic_id is required and must be an integer between 1 and 2147483647.`、`Chat is not a forum.`、`Delete forum topic failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.143 `reorder_pinned_forum_topics`

调整论坛已置顶话题的顺序（`messages.reorderPinnedForumTopics`），需要论坛超级群管理员权限。

- 参数：`chat`（必填，论坛超级群）、`topic_ids`（必填数组，1–100 个正整数，按目标顺序）、`force`（可选 boolean，默认 `true`）、`account_index`（可选）
- 返回：`{updated: true, chat_id, topic_ids, count, force}`
- 错误：`topic_ids is required and must be an array of positive integers.`、`topic_ids must contain between 1 and 100 ids.`、`topic_ids must contain positive integers.`、`Chat is not a forum.`、`Reorder pinned forum topics failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.144 `qr_login_start`

开始扫码登录流程以添加账号（`auth.exportLoginToken`）：在 `Main::Domain` 中临时添加一个无会话账号，用其 `MTP::Instance` 请求登录 token。

- 参数：无
- 返回（待扫码）：`{status: "pending", account_index, token, qr_link, expires_at, expires_in}`，其中 `token` 为 base64url 编码的原始 token，`qr_link` 为 `tg://login?token=<token>`，可渲染为二维码；`account_index` 为临时账号槽位。
- 返回（需要两步验证）：`{status: "password_needed", account_index, has_password, hint?}`（读取云密码状态失败时可能带 `password_state_error`），此时应调用 `qr_login_submit_password`。
- 流程：`qr_login_start` → 已登录的 Telegram 客户端扫码并调用 `qr_login_accept`（在另一台/另一个账号侧）→ 本端重复 `qr_login_poll` 直到 `status` 为 `success` 或 `password_needed`。`token`/`qr_link` 可直接登录账号，属于敏感凭据，不要泄露或写入日志。
- 错误：`Telegram Desktop has not started.`、`Too many accounts; cannot add a temporary account for QR login.`、`Failed to create a temporary account for QR login.`、`Starting QR login timed out.`、`QR login failed: <ERROR_TYPE>`、`QR login import failed: <ERROR_TYPE>`、`QR login DC migration loop detected.`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.145 `qr_login_poll`

轮询扫码登录状态（再次调用 `auth.exportLoginToken`）。

- 参数：无
- 返回：
  - `{status: "pending", account_index, token, qr_link, expires_at, expires_in}`：尚未被接受；
  - `{status: "password_needed", account_index, hint?}`：需要两步验证密码（`qr_login_start` 或上一次 `qr_login_poll` 已检测到后直接返回，不再发请求）；
  - `{status: "success", user_id, user_name, user_username?, user: {user_id, first_name, last_name, name, username}, duplicate, account_index}`：登录完成。`duplicate=false` 时已通过 `Main::Account::createSession` 创建并持久化新会话（`writeMtpData`/`writeAccounts`/`Local::sync`）；`duplicate=true` 表示该账号已存在于 `account_index`（同时返回 `existing_account_index`、`logged_in_account_index`），后端会对临时会话调用 `auth.logOut` 并移除临时账号。
- 错误：`No QR login in progress. Call qr_login_start first.`、`The pending QR login account is no longer available.`、`Polling QR login timed out.`、`QR login was cancelled.`、`QR login requires signing up, which is not supported.`、`QR login did not return a valid self user.`、`QR login failed: <ERROR_TYPE>`、`QR login import failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.146 `qr_login_submit_password`

提交扫码登录的两步验证云密码（`account.getPassword` 获取 SRP 参数，`Core::ComputeCloudPasswordHash`/`ComputeCloudPasswordCheck` 计算后调用 `auth.checkPassword`）。

- 参数：`password`（必填非空字符串，仅用于 SRP 校验，不存储不记录日志）
- 返回：同 `qr_login_poll` 的 `success` 结构（`status: "success"`, `user_id`, `user_name`, `user_username?`, `user`, `duplicate`, `account_index`）。
- 错误：`password is required and must be a non-empty string.`、`No QR login in progress. Call qr_login_start first.`、`No QR login is waiting for a password. Call qr_login_poll first.`、`The pending QR login account is no longer available.`、`Cloud password is not set for this account.`、`Unsupported cloud password algorithm.`、`Failed to compute the cloud password check.`、`Submitting QR login password timed out.`、`Failed to load cloud password state: <ERROR_TYPE>`、`QR login password check failed: <ERROR_TYPE>`；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.147 `qr_login_cancel`

取消待处理的扫码登录并清理临时账号（通过 `Domain::removeRedundantAccounts` 异步移除）。

- 参数：无
- 返回：`{cancelled: true, account_index}` 或 `{cancelled: false}`（当前没有待处理登录）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.148 `qr_login_accept`

已登录账号接受另一个设备的扫码登录 token（`auth.acceptLoginToken`），使对方以当前账号身份登录。

- 参数：`token`（必填，`tg://login?token=...` 链接或 `qr_login_start`/`qr_login_poll` 返回的原始 base64url token）、`account_index`（可选，接受 token 的已登录账号，默认活跃账号）
- 返回：`{accepted: true, authorization: {current, official_app, device_model, platform, system_version, api_id, app_name, app_version, date_created, date_active, ip, country}}`
- 错误：`token is required and must be a tg://login?token=... link or base64url token.`、`tg://login link has no token parameter.`、`Unsupported login token link; expected tg://login?token=...`、`Login token is empty.`、`Login token is not valid base64url.`、`Login token could not be decoded.`、`Login token is too long.`、`Accepting login token timed out.`、`Accept login token failed: <ERROR_TYPE>`（如 `AUTH_TOKEN_INVALID`、`AUTH_TOKEN_EXPIRED`、`AUTH_TOKEN_ALREADY_ACCEPTED`）；超时 12 秒（sidecar 35 秒）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`（会授权新设备登录当前账号，调用前需用户确认）。

### 5.149 `import_tdata_account`

从另一个 Telegram Desktop 的 `tdata` 文件夹导入已登录账号（新增为本客户端的账号）。

- 参数：
  - `path`（必填非空字符串）：`tdata` 文件夹路径，或包含 `tdata` 的工作目录路径（通过 `key_data` 文件自动识别）；
  - `passcode`（可选字符串）：源 `tdata` 的本地密码（源 `tdata` 设置了本地密码时需要）；
  - `account_indexes`（可选整数数组）：只导入指定的源账号索引（默认导入 `tdata` 内全部账号）；
  - `verify`（可选布尔，默认 `true`）：导入后用 `users.getFullUser(inputUserSelf)` 校验授权是否有效。
- 返回：`{tdata_path, data_name, accounts_found, imported: [{source_index, account_index, user_id, main_dc_id, keys, environment, verified, verification?}], skipped: [{source_index, reason: "duplicate", existing_account_index, user_id}], failed: [{source_index, error}], imported_count}`
- 行为：读取源 `tdata` 的 `key_data*`（解析 open/passcode wrap 并解密 accounts info）和每个账号的 MTP 授权文件（`<md5(dataName)>s` 中的 `dbiMtpAuthorization` 块：`user_id`、`main_dc_id`、auth keys）；在当前实例中用 `Main::Account` + `Storage::Domain::startAdded` 新建账号（取最小空闲 index，配置按源账号 `configs` 的测试/生产环境复制），`setMtpAuthorization` 注入授权后创建会话并写入当前 `tdata`（`writeMtpData`/`writeAccounts`）。只导入 MTP 授权，不复制源账号的本地缓存（对话框、设置等），会话建立后从服务器同步。新增账号会触发 `Main::Domain::accountsChanges`（`accountAddedInStorage` 内 fire），托盘账号菜单、设置里的账号列表等界面会即时刷新。界面入口（均位于 “Add Account” 旁边/下方）：主菜单账号列表底部、设置 → 信息账号列表（两者共用 `AccountsList` 的 `setupImportTdata`）、设置右上角 “⋮” 菜单（与 “Add Account” 并列）、退出登录选项页（`ShowLogoutOptions`）。“Import from tdata” 行（完整版 UI）：选择 tdata 文件夹（或包含 tdata 的工作目录）→ 源 tdata 有本地密码时弹出密码输入框（错误时提示并留在密码框）→ 列出 tdata 内账号并用复选框选择（重复账号/无法读取的账号以文字列出、不可选）→ 逐个导入并显示进度与每个账号结果（已导入/跳过/失败原因）→ 汇总 `Imported / Skipped / Failed` 后点击 Done。UI 与 MCP 共用 `Main::TdataImport`（`main/tdata_import.h/.cpp`）的解析/导入/校验逻辑。UI 实测：主菜单 “Add Account” 下方出现 “Import from tdata” 行 → 文件夹选择框标题 “Choose tdata folder” → 选择已导入的 tdata 时显示 `Found 1 account in this tdata folder:`、`Account 1 — already logged in (account 45)` 和 `No accounts can be imported from this tdata folder.`；选择非 tdata 目录时显示错误框 `Not a tdata folder (key_data file not found): ...`。带本地密码的完整流程已实机验证（2026-12-21）：从 `D:\path\to\tdata` 复制账号 `905000000001` 的 tdata 到临时目录 `setpass`，用该实例界面（设置 → ⋮ → Log out → Set a Passcode）设置本地密码 `000000`（key_datas 408 → 468 字节）；另起临时实例 `instanceA`（账号 `905000000002`，1 个账号）从主菜单 “Import from tdata” 选择 `passcode-test/setpass` → 弹出 “tdata Passcode” 密码框 → 输入错误密码提示 `Incorrect passcode for tdata.` 并留在密码框 → 输入 `000000` 后进入选择框 `Found 1 account in this tdata folder:` / `Account 1 — user 1000000003`（默认勾选；取消勾选时 Import 按钮禁用）→ 重新勾选并点击 Import → 进度框 `Importing 1 of 1...`（Done 禁用）→ 结果框 `Processed 1 of 1 accounts.` / `Imported: 1. Skipped: 0. Failed: 0.` / `Imported: user 1000000003 (account 2)` → 点击 Done 后主菜单账号列表立即显示两个账号（Test User 2、Test User 3），切换后 `get_status` 为 `accounts_count: 2`、活动账号 `Test User 3`（`1000000003`），`get_me` 返回手机号 `905000000001`。同一受密码保护的 tdata 通过 MCP `import_tdata_account` 验证：不传 `passcode` 返回 `tdata is protected by a local passcode; pass passcode to import.`，传错误 `passcode` 返回 `Incorrect passcode for tdata.`。多账号 UI 导入与损坏授权边界实测（2026-12-21 晚）：`baseAB`（先导入 1 个账号，再用 MCP 导入第 2 个，共 2 个账号）作为源 tdata，`targetC`（初始 1 个账号）从主菜单 “Import from tdata” 选择 `baseAB` → 选择框显示 2 个账号（`Found 2 accounts`）→ Import 进度 `Importing 1 of 2...` → 结果 `Processed 2 of 2 accounts. Imported: 2. Skipped: 0. Failed: 0.` / `Imported: user 1000000003 (account 2)`、`Imported: user 1000000041 (account 3)`，`get_status` 显示 `accounts_count: 3`；把 `corrupt_auth/tdata/D877F783D5D3EF8Cs` 字节破坏后通过 MCP 导入返回 `No accounts imported from tdata: account 0: mtp authorization file is missing or unreadable`，账号数保持 3 不变。多账号 + 本地密码 + MCP 正确 `passcode` 成功导入（2026-12-22）：从 `D:\path\to\tdata-10\tdata`（10 个账号的现代 open-wrap tdata）复制副本，按 tdesktop 现代 passcode wrap 格式（scrypt kind=2, N=131072, r=8, p=1, generation=1, committed=1；移除 open wrap，保留原 `infoEncrypted` 与账号授权文件）生成受密码 `000000` 保护的样本；在全新临时实例上调用 `import_tdata_account`：不传 `passcode` 返回 `tdata is protected by a local passcode; pass passcode to import.`，传错误 `passcode` 返回 `Incorrect passcode for tdata.`，传正确 `passcode` + `verify=false` 一次导入全部 10 个账号（`accounts_found: 10, imported_count: 10, failed: []`，账号 1–10 `logged_in: true`）；重置临时实例后再测正确 `passcode` + `account_indexes: [0]` + `verify=true` 返回 `imported_count: 1, verified: true`，`get_me(account_index=1)` 返回 `user_id: 1000000001`、手机号 `15555550101`；临时实例与样本已清理。
- 授权信息失败时的行为：
  - 读取/解密阶段失败（路径不存在、不是 `tdata` 文件夹、`key_data` 损坏、源 `tdata` 有本地密码但未提供或 `passcode` 错误、账号授权文件缺失/损坏/无 auth key）：不修改当前实例，返回错误；单个账号的授权文件损坏时只把该账号记入 `failed`，其余账号继续导入；若没有任何账号导入成功且 `failed` 非空，返回错误并汇总失败原因。
  - 重复账号（当前实例已登录相同环境下的同一 `user_id`）：记入 `skipped`（`reason: "duplicate"`, `existing_account_index`），不新增账号。
  - 运行时授权失败（`verify=true` 时校验请求返回 401，如 `AUTH_KEY_UNREGISTERED`、`AUTH_KEY_INVALID`、`SESSION_REVOKED`、`USER_DEACTIVATED` 等）：立即回滚该账号（`forcedLogOut` + `removeRedundantAccounts`，清理本地数据并从账号列表移除），记入 `failed`（`error: "Authorization failed: <ERROR_TYPE>"`），其他账号不受影响；若全部失败则返回错误。已实测（2026-12-21 晚）：用 `sidecar/tdata_tamper.py` 解密并重加密 tdata（`key_data` 保持有效，仅把 `dbiMtpAuthorization` 中第一组 auth key 的首字节翻转），在全新空实例上调用 `import_tdata_account(verify=true)` 返回 `No accounts imported from tdata: account 0: Authorization failed: AUTH_KEY_UNREGISTERED`（约 6.9 秒），`list_accounts` 仍只有 1 个未登录占位账号（未新增账号、回滚成功）；同一脚本未改密钥的 round-trip 副本导入成功且 `verified=true`（account_index 1），证明篡改前文件格式有效。
  - 校验超时（12 秒内无响应）：保留账号并标记 `verified: false, verification: "timed out"`；若授权实际无效，tdesktop 的全局 401 处理会自动登出并移除该账号（`Account::logOut` → `removeRedundantAccounts`），之后 `list_accounts` 不再显示它；超时后账号若已被自动登出则记入 `failed`。
  - `verify=false`：不校验直接导入（`verified: false, verification: "skipped"`）。
  - 正在进行扫码登录（`qr_login_start` 未取消）时返回错误，需先 `qr_login_cancel`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.150 `phone_login_start`

通过手机号登录新增账号（`auth.sendCode`）。创建临时无会话账号并发送验证码；验证码通常发到该账号已登录的 Telegram 客户端（`code_type: app`）或短信/电话。

- 参数：`phone`（必填非空字符串，带国家码，如 `+905551234567`，至少 5 位数字；内部提取数字并在发送时补 `+`）
- 返回：`{status: "code_sent", method: "phone", account_index, phone, code_type, code_length, next_type?, timeout?, email_pattern?, fragment_url?}`；`code_type` 为 `app`/`sms`/`call`/`flash_call`/`missed_call`/`email_code`/`fragment_sms`/`firebase_sms`/`sms_word`/`sms_phrase` 等；若服务端直接返回 `auth.sentCodeSuccess` 则直接完成登录并返回与 `phone_login_submit_code` 相同的 `success` 结构。
- 错误：`phone is required and must be a non-empty string.`、`phone must contain at least 5 digits.`、`A QR login is in progress; cancel it first.`、`Too many accounts; cannot add a temporary account for phone login.`、`Phone login failed: <TYPE>`（如 `PHONE_NUMBER_INVALID`/`PHONE_NUMBER_BANNED`）、`Starting phone login timed out.`（`FLOOD_WAIT` 时表现为 12 秒超时）；`set_up_email_required` 类型返回 `Phone login requires setting up a login email, which is not supported.`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.151 `phone_login_submit_code`

提交手机号登录验证码（`auth.signIn`，`phone_code` 标志；`email_code` 类型使用 `email_verification` 标志与 `emailVerificationCode`）。

- 参数：`code`（必填非空字符串）
- 返回：`{status: "success", method: "phone", user_id, user_name, user_username?, user: {user_id, first_name, last_name, name, username}, duplicate, account_index}`（`duplicate=true` 时临时账号被登出清理，`account_index` 为已有账号）；或 `{status: "password_needed", method: "phone", account_index, has_password, hint?, password_state_error?}`
- 错误：`code is required and must be a non-empty string.`、`No phone login in progress. Call phone_login_start first.`、`No phone code has been sent yet. Call phone_login_start first.`、`Phone login is waiting for a password. Call phone_login_submit_password.`、`Phone code check failed: <TYPE>`（如 `PHONE_CODE_INVALID`/`PHONE_CODE_EXPIRED`，pending 保留可重试或重发）、`Submitting phone code timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.152 `phone_login_resend_code`

重新发送手机号登录验证码（`auth.resendCode`）。

- 参数：无
- 返回：同 `phone_login_start` 的 `code_sent` 结构（刷新 `code_type`/`code_length`/`next_type`/`timeout`）
- 错误：`No phone login in progress. Call phone_login_start first.`、`No phone code has been sent yet. Call phone_login_start first.`、`Resending phone code failed: <TYPE>`、`Resending phone code timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.153 `phone_login_submit_password`

提交手机号登录的两步验证云密码（`account.getPassword` + SRP `auth.checkPassword`）。密码只用于 SRP 校验，不存储不记录日志。

- 参数：`password`（必填非空字符串）
- 返回：同 `phone_login_submit_code` 的 `success` 结构
- 错误：`password is required and must be a non-empty string.`、`No phone login in progress. Call phone_login_start first.`、`No phone login is waiting for a password. Call phone_login_submit_code first.`、`Phone login password check failed: <TYPE>`（如 `PASSWORD_HASH_INVALID`，可重试）、`Submitting phone login password timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.154 `phone_login_cancel`

取消待处理的手机号登录并清理临时账号（有验证码时发送 `auth.cancelCode`）。

- 参数：无
- 返回：`{cancelled: true, account_index}` 或 `{cancelled: false}`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.155 `passkey_login_start`

使用 Passkey 登录新增账号（`auth.initPasskeyLogin`）。创建临时无会话账号并获取 WebAuthn 请求选项。

- 参数：`platform`（可选布尔，默认 `false`）：`false` 时只返回选项供外部认证器生成断言；`true` 时在本机桌面触发系统 WebAuthn 提示（Windows Hello / 安全密钥 / 混合 QR，`Platform::WebAuthn::Login`）
- 返回：
  - `platform=false`：`{status: "options_ready", method: "passkey", account_index, challenge, rp_id, timeout, user_verification, allow_credentials: [{id, type}]}`（`challenge`/`id` 为 base64url）；随后调用 `passkey_login_submit_assertion`
  - `platform=true`：原生平台认证器同步阻塞直到用户完成系统提示，完成后直接执行 `auth.finishPasskeyLogin` 并返回 `success`/`password_needed`（sidecar 超时 120 秒）；混合 QR 等异步路径返回 `{status: "waiting_for_authenticator", method: "passkey", account_index}`，之后用 `passkey_login_poll` 取结果
- 错误：`A QR login is in progress; cancel it first.`、`Too many accounts; cannot add a temporary account for passkey login.`、`Failed to parse passkey login options.`、`Passkey login failed: <TYPE>`、`Starting passkey login timed out.`、`Finishing passkey login timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.156 `passkey_login_poll`

轮询待处理的 Passkey 登录。

- 参数：无
- 返回：`{status: "waiting_for_authenticator", method: "passkey", account_index}`（平台提示进行中）；`{status: "options_ready", ...}`（外部认证器模式的选项）；`{status: "password_needed", method: "passkey", account_index, hint?}`；或最终 `success` / 错误（异步平台认证器完成后）
- 错误：`No passkey login in progress. Call passkey_login_start first.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.157 `passkey_login_submit_assertion`

用外部认证器生成的 WebAuthn 断言完成 Passkey 登录（`auth.finishPasskeyLogin`）。

- 参数：`client_data_json`（必填，原始 JSON 字符串）、`credential_id`（必填，base64url）、`authenticator_data`（必填，base64url）、`signature`（必填，base64url）、`user_handle`（必填字符串，如 `2:123456789`，格式为 `<dc>:<user_id>`）
- 返回：`{status: "success", method: "passkey", ...}`（同 `phone_login_submit_code`）或 `{status: "password_needed", method: "passkey", ...}`
- 错误：参数校验错误（`client_data_json is required...`、`credential_id is required and must be a non-empty base64url string.` 等）、`No passkey login in progress. Call passkey_login_start first.`、`Passkey login options are not ready. Call passkey_login_start first.`、`Passkey login is waiting for a password. Call passkey_login_submit_password.`、`Passkey login failed: <TYPE>`（如 `PASSKEY_HANDLE_INVALID`）、`Finishing passkey login timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.158 `passkey_login_submit_password`

提交 Passkey 登录的两步验证云密码（SRP `auth.checkPassword`）。

- 参数：`password`（必填非空字符串）
- 返回：同 `passkey_login_submit_assertion`
- 错误：`password is required and must be a non-empty string.`、`No passkey login in progress. Call passkey_login_start first.`、`No passkey login is waiting for a password. Call passkey_login_submit_assertion first.`、`Passkey login password check failed: <TYPE>`、`Submitting passkey login password timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.159 `passkey_login_cancel`

取消待处理的 Passkey 登录并清理临时账号。

- 参数：无
- 返回：`{cancelled: true, account_index}` 或 `{cancelled: false}`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.160 `passkey_register_start`

开始为当前账号注册新的 Passkey（`account.initPasskeyRegistration`）。返回 WebAuthn 创建选项，供认证器（或测试用软件认证器）生成凭据。

- 参数：`account_index`（可选，默认当前账号）
- 返回：`{status: "options_ready", method: "passkey_register", account_index, challenge, rp_id, rp_name, user_handle, user_id, user_name, user_display_name, timeout, pub_key_cred_params: [{type, alg}], options_json}`（`challenge`/`user_id` 为 base64url；`user_handle` 为 `user.id` 解码后的字符串，如 `2:123456789`；`options_json` 为服务端原始 JSON）
- 错误：`Telegram Desktop is locked by passcode.`、`No account with index <n>.`、`Starting passkey registration failed: <TYPE>`、`Failed to parse passkey registration options.`、`Starting passkey registration timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.161 `passkey_register_submit`

提交 Passkey 注册结果（`account.registerPasskey`）。

- 参数：`credential_id`（必填 base64url）、`client_data_json`（必填原始 JSON 字符串）、`attestation_object`（必填 base64url）、`account_index`（可选）
- 返回：`{registered: true, id, name, date, software_emoji_id?, last_usage_date?, account_index}`
- 实现：`MTP_inputPasskeyCredentialPublicKey(id, raw_id, MTP_inputPasskeyResponseRegister(client_data, attestation_data))`，`id`/`raw_id` 均为 `credential_id` 的 base64url（无 padding）。服务端从 `attestation_object`（WebAuthn attestation，`fmt: "none"` 即可）解析公钥并保存凭据；tdesktop 原生 Windows 注册同样使用 `attestationConveyancePreference = NONE`。
- 错误：`credential_id is required and must be a non-empty base64url string.`、`attestation_object is required and must be a non-empty base64url string.`、`client_data_json is required and must be a non-empty string.`、`Register passkey failed: <TYPE>`（如 `PASSKEY_...`）、`Registering passkey timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.162 `passkey_list`

列出当前账号已注册的 Passkey（`account.getPasskeys`）。

- 参数：`account_index`（可选）
- 返回：`{account_index, count, passkeys: [{id, name, date, software_emoji_id?, last_usage_date?}]}`
- 错误：`Loading passkeys failed: <TYPE>`、`Loading passkeys timed out.`
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.163 `passkey_delete`

删除当前账号的一个 Passkey（`account.deletePasskey`），用于清理测试凭据。

- 参数：`id`（必填非空字符串，来自 `passkey_list`/`passkey_register_submit`）、`account_index`（可选）
- 返回：`{deleted: true, id, account_index}`
- 错误：`id is required and must be a non-empty string.`、`Delete passkey failed: <TYPE>`、`Deleting passkey timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.164 `send_video`

上传本地视频文件并作为原生视频消息发送（`FileLoadTask` + `ApiWrap::sendFiles`，`SendMediaType::Photo` 上传但 `PreparedFile::Type::Video`）。

- 参数：`chat`（必填）、`file_path`（必填，本地视频路径；支持 mp4/mov/m4v/webm，其他格式可能被转码）、`caption`（可选，可配 `parse_mode`/`entities`）、`spoiler`（可选，boolean）、`reply_to_id`、`silent`、`schedule_date`、`account_index`
- 实现：用 `FileLoadTask::ReadMediaInformation` 读取视频元数据（时长、尺寸、缩略图），构造 `Ui::PreparedFile`（`type=Video`）并调用 `SendLocalFile`（`ApiWrap::sendFiles` → `FileLoadTask`）；非视频文件返回 `Video file must be a supported video format (mp4, mov, m4v, webm).`。
- 返回：成功 `{chat_id, sent: true, kind: "video", send_id, message_id?}`（定时带 `scheduled`/`schedule_date`）；超时 queued（带 `send_id`）；失败 `isError: true`（`Send failed: ...`）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.165 `send_animation`

上传本地动画 GIF 或视频文件并作为 animation（GIF）消息发送。

- 参数：`chat`（必填）、`file_path`（必填，本地动画 GIF 或视频文件）、`caption`（可选，可配 `parse_mode`/`entities`）、`spoiler`（可选，boolean）、`reply_to_id`、`silent`、`schedule_date`、`account_index`
- 实现：GIF（`PreparedFileInformation::Image` 且 `animated=true`）直接以 `SendMediaType::Photo` 上传并生成 `documentAttributeAnimated`；视频则设置 `video->modifications.gif = true`、`isGifv = true` 后发送（mp4 直接发送，其他容器可能转码为 mp4）；非动画文件返回 `Animation file must be an animated GIF or a video file.`。
- 返回：成功 `{chat_id, sent: true, kind: "animation", send_id, message_id?}`（定时带 `scheduled`/`schedule_date`）；超时 queued（带 `send_id`）；失败 `isError: true`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.166 `send_audio`

上传本地音频文件并作为音乐/音频消息发送（`documentAttributeAudio`，非语音）。

- 参数：`chat`（必填）、`file_path`（必填，支持 mp3/m4a/aac/ogg/oga/opus/flac）、`caption`（可选，可配 `parse_mode`/`entities`）、`title`（可选，覆盖音频标题元数据）、`performer`（可选，覆盖演唱者元数据）、`reply_to_id`、`silent`、`schedule_date`、`account_index`
- 实现：用 `FileLoadTask::ReadMediaInformation` 解析 `Song`（标题/演唱者/时长/封面），按需覆盖 `title`/`performer`，构造 `Ui::PreparedFile`（`type=Music`，不设置 `sendAsVoice`）并以 `SendMediaType::File` 上传；不支持的文件返回 `Audio file must be a supported audio format (mp3, m4a, aac, ogg, opus, flac).`。
- 返回：成功 `{chat_id, sent: true, kind: "audio", send_id, message_id?}`（定时带 `scheduled`/`schedule_date`）；超时 queued（带 `send_id`）；失败 `isError: true`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.167 `send_video_note`

上传本地短视频文件并作为圆视频消息发送（`SendMediaType::Round`）。

- 参数：`chat`（必填）、`file_path`（必填，支持 mp4/mov/m4v/webm）、`reply_to_id`、`silent`、`schedule_date`、`account_index`
- 实现：读取视频元数据后读取本地文件字节（上限 100 MB），调用 `ApiWrap::sendVoiceMessage(bytes, {}, duration, true, nullptr, action)`（tdesktop 录制圆视频使用的 `FileLoadTask` `VoiceArgs` → `SendMediaType::Round` 路径），由 `FileLoadTask` 添加 `round_message` 视频属性；不支持的文件返回 `Video note file must be a supported video format (mp4, mov, m4v, webm).`，超限返回 `Video note file is too large (maximum is 100 MB).`。圆视频不支持 caption，建议使用方形短视频（如 240x240/320x320）。
- 返回：成功 `{chat_id, sent: true, kind: "video_note", send_id, message_id?}`（定时带 `scheduled`/`schedule_date`）；超时 queued（带 `send_id`）；失败 `isError: true`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.168 `add_contact`

把 Telegram 用户添加为联系人，支持两种模式：

- `user` 模式：`contacts.addContact`（`MTPcontacts_AddContact`），适合已知用户 id/@username；`phone` 可覆盖，缺省时依次使用用户缓存手机号和 `Data::Session::findContactPhone`；`first_name`/`last_name` 缺省沿用用户当前姓名；`share_phone=true` 设置 `add_phone_privacy_exception`。
- `phone` 模式：`contacts.importContacts`（`MTPcontacts_ImportContacts` + `MTP_inputPhoneContact`），要求 `phone` + `first_name`（可选 `last_name`）；返回的导入用户通过 `Data::Session::processUsers` 写入本地缓存。

参数：`user`（可选，用户 id 或 `@username`）、`phone`（可选，`user` 模式为覆盖/`phone` 模式为必填）、`first_name`（`phone` 模式必填）、`last_name`（可选）、`share_phone`（可选，boolean，默认 false）、`account_index`（可选）。`user` 和 `phone` 至少提供一个；仅提供 `phone` 时走导入模式；仅提供 `user` 时手机号必须能从缓存/联系人中获取，否则返回 `phone is required when the user has no cached phone number.`。

- 返回：`{added: true, mode: "user" | "phone", was_contact?, share_phone?, user_id?, user_name?, user_username?, phone?, imported_count?}`
- 错误：`Either user or phone (+ first_name) is required.`、`first_name is required when phone is provided.`、`share_phone must be a boolean`、`Add contact failed: <ERROR_TYPE>`、`Adding contact timed out.`、`User not found...`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.169 `delete_contact`

把用户从联系人中移除（`contacts.deleteContacts`，`MTPcontacts_DeleteContacts` + `applyUpdates`）。

- 参数：`user`（可选，用户 id 或 `@username`，经 `ResolveUsersList` 解析）、`phone`（可选，按数字后缀/全量匹配本地联系人手机号）、`account_index`（可选）；`user` 与 `phone` 必须且只能提供一个。
- 返回：`{deleted: true, was_contact, user_id, user_name, user_username?}`
- 错误：`Either user or phone is required.`、`Provide either user or phone, not both.`、`phone must contain digits.`、`Contact not found with phone: <phone>`、`User not found...`、`Delete contact failed: <ERROR_TYPE>`、`Deleting contact timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.170 `import_contacts`

批量导入手机号联系人（`contacts.importContacts`，`MTPcontacts_ImportContacts`）。

- 参数：`contacts`（必填，1–100 个对象数组，每项 `{phone, first_name, last_name?}`）、`account_index`（可选）
- 实现：为每个联系人生成随机 `client_id` 构造 `MTP_inputPhoneContact`，一次请求导入；成功后 `Data::Session::processUsers` 处理返回用户，并按 `client_id` 匹配 `imported` 条目返回。
- 返回：`{total, imported_count, imported: [{index, phone, first_name, last_name, user_id?, user_name?, user_username?}], retry_contacts: [client_id...], not_imported: [{index, phone, reason: "retry" | "not_found"}]}`
- 错误：`contacts is required and must be an array of objects.`、`contacts must contain between 1 and 100 entries.`、`contacts[i]: phone is required...`、`contacts[i]: first_name is required...`、`Import contacts failed: <ERROR_TYPE>`、`Importing contacts timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.171 `delete_contacts`

批量删除联系人（`contacts.deleteContacts`，`MTPcontacts_DeleteContacts` + `applyUpdates`）。

- 参数：`users`（可选，1–100 个用户 id 或 `@username` 字符串数组，经 `ResolveUsersList` 解析）或 `phones`（可选，1–100 个手机号字符串数组，按数字全量/后缀匹配本地联系人），两者必须且只能提供一个；`account_index`（可选）
- 返回：`{deleted_count, deleted: [{user_id, user_name, user_username?}], not_found?: [phone...]}`（`phones` 模式会把未匹配的号码放入 `not_found`，匹配到的联系人去重后一次删除）
- 错误：`Either users or phones is required.`、`Provide either users or phones, not both.`、`users must contain between 1 and 100 entries.`、`users[i] must be a non-empty string.`、`phones[i] must contain digits.`、`No contacts found for provided phones.`、`User not found...`、`Delete contacts failed: <ERROR_TYPE>`、`Deleting contacts timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.172 `send_story`

发布照片或视频故事（`Api::Stories::send` → `stories.sendStory`）。

- 参数：`file_path`（必填，本地照片 ≤10 MB 或视频 ≤30 MB 且 ≤60 秒）、`caption`（可选，可配 `parse_mode`/`entities`）、`privacy`（可选：`everyone` 默认 / `contacts` / `close_friends` / `selected`）、`allow_users`（可选，用户 id 或 `@username` 数组；仅 `privacy=selected` 可用，表示只允许这些用户查看）、`exclude_users`（可选，用户 id 或 `@username` 数组；用于 `everyone`/`contacts`，表示排除这些用户；`selected` 与 `close_friends` 不支持）、`period`（可选，秒，默认 86400；Telegram 仅接受 21600/43200/86400/172800，其他值返回 `STORY_PERIOD_INVALID`）、`pinned`（可选，默认 true）、`no_forwards`（可选，默认 false）、`music`（可选，本地音频文件路径，作为故事音乐上传，适用于照片和视频故事）、`albums`（可选，故事相册 id 数组，最多 20 个）、`media_areas`（可选，媒体区域数组，最多 30 个；每项含 `type`: `url`/`location`/`weather`/`reaction`/`channel_post`，坐标 `x`/`y`/`w`/`h` 为画布百分比、`rotation`、`radius`，以及各类型字段：`url`；`latitude`/`longitude` 及可选 `title`/`address`/`provider`/`venue_id`/`venue_type`/`country_iso2`/`city`；`emoji`/`temperature_c`/`color`；`emoji` 或 `custom_emoji_id` 及可选 `flipped`/`dark`；`chat`/`message_id`）、`chat`（可选，频道 id/@username；省略则发布到当前账号自己的故事）、`account_index`（可选）
- 实现：`FileLoadTask::ReadMediaInformation` 按真实 MIME 识别照片/视频；照片走 `SendStoryPhoto{path}`（`PrepareStoryTask` + 上传 + `inputMediaUploadedPhoto`），视频走 `SendStoryVideo{path, hasAudio}`（`inputMediaUploadedDocument`，无声时带 `nosound_video`）；隐私规则 `Api::UserPrivacy::Rule`（`selected` 映射为 `Option::Nobody` + `always.peers`，`exclude_users` 填充 `never.peers`），用户列表经 `ResolveUsersList` 异步解析后调用 `Api::Stories::send`；按 upload id 轮询上传错误并清理失败上传，命令最多等待 55 秒。
- 返回：成功 `{sent: true, kind: "story", story_id, expires_at, media: "photo" | "video", pinned, no_forwards, period}`；失败 `isError: true`（`Send story failed: <ERROR_TYPE>`）；超时 `Sending story timed out (the upload may still complete).`
- 错误：`allow_users requires privacy=selected.`、`exclude_users is not supported with privacy=selected.`、`exclude_users is not supported with privacy=close_friends.`、`allow_users must be an array of strings.`、`allow_users[i] must be a non-empty string.`、`Resolving story privacy users timed out.`、`User not found...`
- 限制：不支持 GIF 图片（需转视频）；支持 `music`（照片/视频故事均通过 `StoryToSend::music` 先上传音乐再发送）、`albums` 与 `media_areas`（url/location/weather/reaction/channel_post），不支持贴纸故事；`privacy=selected` 允许名单可为空（等价于无人可见）；实际发布权限由 Telegram 服务端校验（可能需要 Premium 或频道管理员权限）。
- 实测（2026-12-22，账号 10 非 Premium）：单条故事带 `music`（ffmpeg 生成 mp3）+ `media_areas` 的 `channel_post` 区域发送成功；此前 `reaction`/`weather`/`location` 区域发送成功；`url` 区域返回 `PREMIUM_ACCOUNT_REQUIRED`；非 Premium 账号同时最多 1 条活跃故事（已有活跃故事时再发返回 `STORIES_TOO_MUCH`，删除后可再发）；向广播频道（`chat=`）发故事返回 `BOOSTS_REQUIRED`；`albums` 已配合故事相册工具实测（见 5.224-5.229）。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.173 `edit_message_media`

替换已发消息的媒体（本地文件上传或复用 Telegram 已有媒体，`messages.editMessage` 带 `media`）。

- 参数：`chat`（必填）、`message_id`（必填，本地缓存中的目标消息，可为普通媒体消息或相册中的单条消息）、`file_path`（本地替换媒体：图片→照片、视频→视频/动画、音频→音乐、其他→文档）、`photo_id`（缓存中的照片 id）、`document_id`（缓存中的文档 id）、`media_message_id` + 可选 `media_chat`（复用源消息的照片/文档媒体）；以上四种媒体来源必须且只能提供一种；`caption`（可选，可配 `parse_mode`/`entities`；省略则保留原 caption 及实体）、`spoiler`（可选，仅 `file_path` 上传模式生效）、`account_index`（可选）
- 相册单条编辑：相册（`grouped_id`）中的每条消息都可作为 `message_id` 单独编辑媒体；编辑后相册分组保持不变，只替换该条消息的媒体，其他相册条目不受影响；`caption` 只作用于被编辑的这条消息（省略时保留该条消息原有 caption，不影响相册其他条目的 caption）。实测本地文件替换与 `photo_id` 复用两种模式均可用。
- 实现（本地文件）：读取媒体元数据（真实 MIME），构造 `Ui::PreparedFile` 与 `Ui::PreparedList`，设置 `action.replaceMediaOf = message_id` 后调用 `ApiWrap::editMedia`；通过轮询目标消息的 `isEditingMedia()` 与媒体签名（document/photo id）判断结果，最长等待 45 秒。
- 实现（复用已有媒体）：从本地缓存解析 `PhotoData`/`DocumentData` 或源消息媒体，构造 `MTP_inputMediaPhoto` / `MTP_inputMediaDocument` 并调用 `Api::EditAlbumMedia`（`messages.editMessage` 带 `media`，带 done/fail 回调），最长等待 12 秒。
- 返回：`{edited: true, kind: "media", media_type: "photo"|"video"|"animation"|"audio"|"document"|"video_note"|"sticker", chat_id, message_id}`
- 错误：`message_id is required.`、`Message not found in local cache: <id>`、`Message has no editable media.`、`Either file_path, photo_id, document_id or media_message_id is required.`、`Provide only one of file_path, photo_id, document_id or media_message_id.`、`Photo not found in local cache: <id>`、`Document not found in local cache: <id>`、`Source message has no photo or document media.`、`Edit media failed: <ERROR_TYPE>`、`Edit media failed (media was not changed; see Telegram Desktop for details).`、`Edit media did not start (the file may be invalid or too large).`、`Edit media timed out.`；服务端是否允许编辑（时间限制、类型、权限）由 Telegram 决定，失败时消息媒体会恢复原状。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.174 `list_my_stories`

查看当前账号（或指定频道）的活跃故事（本地 `Data::Stories` 缓存）。

- 参数：`chat`（可选，频道 id/@username；省略为当前账号自己的故事）、`fetch`（可选，boolean，默认 true；本地 story sources 未加载时触发 `loadMore` 并最多等待 `kFetchTimeoutMs`）、`account_index`（可选）
- 返回：`{chat_id, title, stories: [...], count, sources_known}`；缓存中能找到 `Data::Story` 的条目使用 `SerializeStory` 完整字段（`story_id, date, expires, expired, mine, out, in_profile, pinned_to_top, forbids_forward, edited, privacy, caption, views, forwards, reactions, repost?, album_ids, media{...}` 等；`privacy` 取值 `public`/`contacts`/`close_friends`/`selected_contacts`/`other`），找不到详情的条目返回基本 `{chat_id, story_id, date, expires, video_stream}`。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.175 `delete_story`

删除一个或多个故事（`stories.deleteStories` + 本地 `Data::Stories::applyDeleted`）。

- 参数：`chat`（可选，频道 id/@username；省略为当前账号自己的故事）、`story_id`（单个故事 id）或 `story_ids`（1–100 个 id，二选一）、`account_index`（可选）
- 返回：`{deleted: true, chat_id, story_ids: [...], count}`（返回服务端确认删除的 id 列表）
- 错误：`story_id or story_ids is required.`、`story_ids must contain between 1 and 100 ids.`、`story_ids[i] must be an integer in range 1..2147483647.`、`Chat not found...`、`Delete story failed: <ERROR_TYPE>`、`Deleting story timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.176 `edit_story`

编辑已有故事的标题/文案或隐私（`stories.editStory`）。

- 参数：`chat`（可选，频道 id/@username；省略为当前账号自己的故事）、`story_id`（必填）、`caption`（可选，可配 `parse_mode`/`entities`）、`privacy`（可选：`everyone` / `contacts` / `close_friends` / `selected`）、`allow_users`（可选，用户 id 或 `@username` 数组；仅 `privacy=selected` 可用，表示只允许这些用户查看）、`exclude_users`（可选，用户 id 或 `@username` 数组；用于 `everyone`/`contacts`，`selected` 与 `close_friends` 不支持）、`file_path`（可选，本地照片 ≤10 MB 或视频 ≤30 MB 且 ≤60 秒，替换故事媒体）、`music`（可选，本地音频文件路径，设置故事音乐）、`remove_music`（可选 boolean，默认 false，移除故事音乐；不能与 `music` 同时使用）、`media_areas`（可选，替换故事媒体区域；空数组表示清除；字段同 `send_story`）、`account_index`（可选）；`caption`、`privacy`、`allow_users`、`exclude_users`、`file_path`、`music`、`remove_music`、`media_areas` 至少提供一个（只传 `exclude_users` 时等价于 `privacy=everyone` + 排除用户）
- 实现：通过 `Api::Stories::send(StoryToSend{editId, ...})` 发送 `stories.editStory`（按需设置 `f_media` / `f_media_areas` / `f_caption` / `f_privacy_rules` / `f_music`），隐私规则由 `Api::StoryPrivacyToInput` 生成（`selected` 映射 `Option::Nobody` + `always.peers`，`exclude_users` 填充 `never.peers`），用户列表经 `ResolveUsersList` 异步解析（数字 id 走本地缓存，`@username` 走 `ResolvePeerByUsername`）；媒体替换复用照片/视频上传与转码流程，音乐先经 `messages.uploadMedia` 上传为文档后随编辑请求发送；成功回调返回编辑结果并刷新故事缓存，命令最多等待 46 秒。
- 返回：`{edited: true, chat_id, story_id, caption?, privacy?, allow_users?, exclude_users?, media?, music?, music_removed?, media_areas_count?}`（`privacy` 为规范化后的设置名；传了例外用户时同时回显数组）
- 错误：`story_id is required.`、`Provide at least one of caption, privacy, file_path, music, remove_music or media_areas.`、`privacy must be one of: everyone, contacts, close_friends, selected.`、`allow_users requires privacy=selected.`、`exclude_users is not supported with privacy=selected.`、`exclude_users is not supported with privacy=close_friends.`、`allow_users must be an array of strings.`、`allow_users[i] must be a non-empty string.`、`music and remove_music cannot be used together.`、`Music file not found: <path>`、`Story file must be a photo or video file.`、`Resolving story privacy users timed out.`、`User not found...`、`Chat not found...`、`Edit story failed: <ERROR_TYPE>`、`Editing story timed out.`
- 限制：`media_areas` 最多 30 个、`albums` 仅 `send_story` 支持；媒体区域 `channel_post` 需要本地已缓存的频道；实际权限由 Telegram 校验（非 Premium 账号编辑故事会返回 `PREMIUM_ACCOUNT_REQUIRED`）。
- 实测（2026-12-22，账号 10 非 Premium 自故事）：`caption`、`privacy`（`contacts`/`close_friends`/`selected`+`allow_users`/`everyone`）、`file_path` 替换媒体、`media_areas` 替换与空数组清空、`music` 设置与 `remove_music` 移除均成功；响应字段含 `edited/chat_id/story_id/caption?/privacy?/allow_users?/exclude_users?/media?/music?/music_removed?/media_areas_count?`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.177 `switch_account`

切换 Telegram Desktop 当前活动账号（本地 UI 状态，`Main::Domain::activate`）。

- 参数：`account_index`（必填，来自 `list_accounts` 的 `index`；账号必须已登录）
- 实现：校验 `domain.started()` 后按 `index` 在 `domain.accounts()` 中查找目标账号；`target->maybeSession()` 为空视为未登录；若目标已是活动账号则不调用 `activate`，返回 `already_active: true`。
- 返回：`{switched, already_active, active_account_index, user_id, name, username}`（`switched` 为 true 表示本次发生了切换；切换后 `list_accounts` 的 `active` 标记同步更新）
- 错误：`Telegram is not started yet.`、`account_index is required.`、`account_index must be an integer.`、`account_index must be an integer in range 0..100000.`、`Account index <n> not found.`、`Account index <n> is not logged in.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。


### 5.178 `promote_chat_member`

把成员设为管理员（超级群/频道 `channels.editAdmin`，普通群 `messages.editChatAdmin`）。

- 参数：`chat`（必填）、`user`（必填，用户 id 或 `@username`，经 `ResolveUsersList` 解析）、`rights`（可选，管理员权限名数组，`change_info`/`post_messages`/`edit_messages`/`delete_messages`/`ban_users`/`invite_by_link_or_add`/`invite_users`/`pin_messages`/`add_admins`/`anonymous`/`manage_call`/`other`/`manage_topics`/`post_stories`/`edit_stories`/`delete_stories`/`manage_direct`/`manage_ranks`/`process_join_requests`/`manage_linked_peers`/`manage_welcome_messages`；省略时使用默认集合 `change_info, delete_messages, ban_users, invite_by_link_or_add, pin_messages, manage_call, other`）、`rank`（可选，最长 16 字符）、`account_index`（可选）
- 实现：超级群/频道调用 `MTPchannels_EditAdmin`（`f_rank` flag，`AdminRightsToMTP`，`ApplyUpdatesDeferred`）；普通群仅支持 `messages.editChatAdmin(is_admin=true)`，传 `rights` 或 `rank` 时返回错误，成功后调用 `chat->applyEditAdmin(user, true)`。
- 返回：`{promoted: true, admin: true, chat_id, title, type, user_id, user_name, user_username?, admin_rights?, rank?}`
- 错误：`user is required and must be a user id or @username.`、`rights must contain at least one admin right name.`、`Unknown admin right name: <name>`、`rank must be a string.`、`rank must be at most 16 characters.`、`rights and rank are only supported for supergroups and channels.`、`User not found...`、`Promote member failed: <ERROR_TYPE>`、`Promoting member timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.179 `demote_chat_member`

取消成员的管理员身份（超级群/频道 `channels.editAdmin` 空权限；普通群 `messages.editChatAdmin(is_admin=false)`）。

- 参数：`chat`（必填）、`user`（必填）、`account_index`（可选）
- 返回：`{demoted: true, admin: false, chat_id, title, type, user_id, user_name, user_username?}`
- 错误：`Demote member failed: <ERROR_TYPE>`、`Demoting member timed out.` 及通用错误
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.180 `set_chat_member_rank`

设置或清除超级群/频道中现有管理员的管理员头衔（先 `channels.getParticipant` 取当前权限，再 `channels.editAdmin` 带 `f_rank`）。

- 参数：`chat`（必填，仅超级群/频道）、`user`（必填）、`rank`（必填字符串，最长 16 字符；空字符串清除头衔）、`account_index`（可选）
- 返回：`{updated: true, chat_id, title, type, user_id, user_name, user_username?, rank}`
- 错误：`set_chat_member_rank is only supported for supergroups and channels.`、`rank is required and must be a string.`、`rank must be at most 16 characters.`、`Cannot change the rank of the chat creator.`、`User is not an admin of this chat.`、`Failed to load chat member: <ERROR_TYPE>`、`Set rank failed: <ERROR_TYPE>`、`Setting rank timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.181 `restrict_chat_member`

限制超级群/频道成员（`channels.editBanned` + 限制权限 + `until_date`）。

- 参数：`chat`（必填，仅超级群/频道）、`user`（必填）、`restrictions`（必填，非空限制名数组：`view_messages`/`send_stickers`/`send_gifs`/`send_games`/`send_inline`/`send_polls`/`send_photos`/`send_videos`/`send_video_messages`/`send_music`/`send_voice_messages`/`send_files`/`send_other`/`embed_links`/`change_info`/`add_participants`/`pin_messages`/`create_topics`/`edit_rank`/`send_reactions`/`manage_linked_peers`）、`until_date`（可选，Unix 秒，0=永久，非 0 必须晚于当前时间）、`account_index`（可选）
- 返回：`{restricted: true, chat_id, title, type, user_id, user_name, user_username?, restrictions: [...], until_date}`
- 错误：`restrict_chat_member is only supported for supergroups and channels.`、`restrictions is required and must contain at least one restriction name.`、`restrictions must be an array of restriction names.`、`Unknown restriction name: <name>`、`until_date must be 0 (forever) or a future Unix timestamp.`、`Restrict member failed: <ERROR_TYPE>`、`Restricting member timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.182 `unban_chat_member`

解除超级群/频道成员的封禁或全部限制（`channels.editBanned` 传空 `banned_rights`）。

- 参数：`chat`（必填，仅超级群/频道）、`user`（必填）、`account_index`（可选）
- 返回：`{unbanned: true, chat_id, title, type, user_id, user_name, user_username?}`
- 错误：`unban_chat_member is only supported for supergroups and channels.`、`Unban member failed: <ERROR_TYPE>`、`Unbanning member timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.183 `get_chat_member`

查询单个成员在群/频道中的状态与权限（超级群/频道 `channels.getParticipant`，普通群 `messages.getFullChat`）。

- 参数：`chat`（必填）、`user`（必填，用户 id（需本地缓存）或 `@username`）、`account_index`（可选）
- 返回：`{chat_id, title, type, found, member: {user_id, peer_id, type, name?, username?, rank?, since?, by_id?, subscription_until_date?, admin_rights?, restrictions?, until_date?, admin?}}`；`member.type` 为 `creator`/`admin`/`member`/`restricted`/`banned`/`left`；`found=false` 时 `member` 为 `{user_id, type: "left"}`（`channelParticipantLeft` 或服务端返回 `USER_NOT_PARTICIPANT` 时均如此）。`get_chat_members` 返回的成员条目也补充了 `admin_rights`、`restrictions`、`until_date`。
- 错误：`Failed to load chat member: <ERROR_TYPE>`、`Loading chat member timed out.` 及通用错误
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.184 `set_chat_username`

设置或移除超级群/频道的公开用户名（`channels.updateUsername`）。

- 参数：`chat`（必填，仅超级群/频道）、`username`（必填字符串；空字符串表示移除公开用户名；会去掉前导 `@`；非空时要求 4–32 位字母/数字/下划线）、`account_index`（可选）
- 实现：成功后调用 `channel->setName(name, username)` 更新本地缓存；`USERNAME_NOT_MODIFIED` 视为成功；`MTPBool` 为 false 时返回失败。
- 返回：`{updated: true, chat_id, title, type, username, is_public}`
- 错误：`set_chat_username is only supported for supergroups and channels.`、`username is required and must be a string.`、`username must be 4-32 characters (or empty to remove it).`、`username may contain only letters, digits and underscores.`、`Set username failed: <ERROR_TYPE>`、`Setting username timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.185 `clear_chat_history`

清空聊天记录（普通群 `messages.deleteHistory` + `just_clear`，循环 `applyAffectedHistory` 直到 offset 为 0；超级群/频道 `channels.deleteHistory`），完成后本地调用 `History::clear(ClearType::ClearHistory)`。

- 参数：`chat`（必填）、`for_everyone`（可选，默认 false；true 同时对其他成员删除，需管理员/创建者权限；false 仅清空当前账号）、`account_index`（可选）
- 返回：`{cleared: true, chat_id, title, type, for_everyone}`
- 错误：`Clear history failed: <ERROR_TYPE>`、`Clear history did not finish.`、`Clearing chat history timed out.`（50 秒）
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.186 `delete_chat`

删除群或频道（超级群/频道 `channels.deleteChannel`，需创建者；普通群 `messages.deleteChat`，需创建者），成功后本地 `deleteConversationLocally`。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`{deleted: true, chat_id, title, type}`
- 错误：`Delete chat failed: <ERROR_TYPE>`、`Delete chat failed.`、`Deleting chat timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.187 `migrate_chat_to_supergroup`

把普通群升级为超级群（`ApiWrap::migrateChat` → `messages.migrateChat`，需当前账号是创建者）。

- 参数：`chat`（必填，仅普通群）、`account_index`（可选）
- 返回：`{migrated: true, chat_id, title, new_chat_id, new_title, new_type}`
- 错误：`migrate_chat_to_supergroup is only supported for basic groups.`、`Migrate chat failed: <ERROR>`、`Migrating chat timed out.`（30 秒）
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.188 `bulk_remove_members`

批量移除（踢出）成员（sidecar 组合工具，逐用户调用 `remove_chat_member`）。

- 参数：`chat`（必填）、目标选择（三选一）：`users`（显式用户数组）、`filter`（`recent`/`admins`/`banned`/`kicked`/`bots`/`search`）+ 可选 `query`、`invite_link`（按邀请链接导入者 `get_invite_importers`）；`exclude_users`（可选保护列表）、`exclude_admins`（可选，默认：filter/invite_link 为 true，显式 users 为 false；通过 `get_chat_members(filter=admins)` 获取管理员集合）、`revoke_history`（可选，普通群删除其消息）、`limit`（1–1000，默认 100）、`dry_run`（默认 false）、`delay_ms`（0–60000，默认 1000）、`account_index`（可选）
- 行为：自动跳过当前账号、管理员（按设置）和 `exclude_users`；`dry_run=true` 只返回选中的目标；遇到 `FLOOD_WAIT_N` 时立即停止并返回 `paused: true, flood_wait_seconds, remaining`（不会自动等待）。
- 返回：`{chat, dry_run, selected, processed, succeeded, failed, results: [{user, user_id?, name?, username?, ok, error?, dry_run?, removed?}], skipped: [{user, user_id?, reason: "self"|"admin"|"excluded"}], paused?, flood_wait_seconds?, remaining?}`
- 错误：`Provide users, filter or invite_link.`、`Provide only one of users, filter or invite_link.`、`limit must be an integer in range 1..1000.`、`delay_ms must be an integer in range 0..60000.` 等参数错误；control 错误记录在每条结果中。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.189 `bulk_add_members`

批量添加成员（sidecar 组合工具，逐用户调用 `add_chat_members`）。

- 参数：`chat`（必填）、`members`（必填，用户 id 或 `@username` 数组）、`forward_messages`（0–100，默认 0）、`limit`（1–1000，默认 100）、`dry_run`、`delay_ms`（默认 1000）、`account_index`（可选）
- 返回：同 `bulk_remove_members` 的汇总结构（`skipped: []`）
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.190 `bulk_restrict_members`

批量限制成员（sidecar 组合工具，逐用户调用 `restrict_chat_member`）。

- 参数：`chat`（必填）、目标选择同 `bulk_remove_members`（`users` / `filter`+`query` / `invite_link`）、`restrictions`（必填非空数组）、`until_date`（可选）、`exclude_users`、`exclude_admins`、`limit`、`dry_run`、`delay_ms`、`account_index`（可选）
- 返回：同批量汇总结构，另带 `restrictions`、`until_date`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.191 `bulk_approve_join_requests`

批量通过待审批加入申请（sidecar 组合工具，逐用户调用 `approve_join_request`）。

- 参数：`chat`（必填）、`users`（可选显式列表）或从待审批列表选择（可选 `query`、`link` 邀请链接过滤，分页调用 `get_join_requests`）、`limit`（1–1000，默认 100）、`dry_run`、`delay_ms`、`account_index`（可选）
- 返回：同批量汇总结构（`skipped: []`）
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.192 `export_channel_admin_log`

把频道/超级群管理员日志分页导出到本地 JSON 文件（sidecar 组合工具，循环调用 `get_channel_admin_log`，用 `next_max_id` 作为下一页 `max_id`）。

- 参数：`chat`（必填）、`output_path`（必填，本地 JSON 文件路径）、`query`、`admins`、`events_filter`、`min_id`、`page_size`（1–100，默认 100）、`limit`（1–10000，默认 1000，最多导出事件数）、`account_index`（可选）
- 返回：`{path, chat_id, event_count, pages_fetched}`；文件内容为 `{exported_at, chat_id, event_count, events, query?, admins?, events_filter?, min_id?}`
- 工具注解：`annotations: { readOnlyHint: true }`。


### 5.193 `get_privacy_settings`

读取当前账号的个人隐私设置（`account.getPrivacy`）。

- 参数：`key`（可选，隐私键名：`phone_number`、`added_by_phone`、`last_seen`、`calls`、`invites`、`calls_p2p`、`forwards`、`profile_photo`、`voices`、`about`、`birthday`、`gifts_auto_save`、`no_paid_messages`、`saved_music`；省略时读取全部 14 个键）、`account_index`（可选）
- 实现：对每个键调用 `MTPaccount_GetPrivacy`（并行请求，超时 12 秒），`processUsers`/`processChats` 后用 `Api::PrivacyRulesFromTL` 解析为规则。
- 返回：`{settings: {<key>: {option: "everyone"|"contacts"|"close_friends"|"nobody", allow_users?: [{user_id, name, username?}], exclude_users?: [{user_id, name, username?}], allow_premiums?, allow_miniapps?, exclude_miniapps?}}, count, key?}`（只请求单个键时附带 `key`）。
- 错误：`key must be a string.`、`Unknown privacy key: <text>`、`Failed to load privacy settings: <ERROR_TYPE>`、`Loading privacy settings timed out.`
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.194 `set_privacy_setting`

修改当前账号的一项个人隐私设置（`account.setPrivacy`）。

- 参数：`key`（必填，隐私键名，同 `get_privacy_settings`）、`option`（必填：`everyone` / `contacts` / `close_friends` / `nobody`）、`allow_users`（可选，用户 id 或 `@username` 数组，始终允许的例外用户，经 `ResolveUsersList` 解析）、`exclude_users`（可选，始终排除的例外用户数组）、`allow_premiums`（可选 boolean，非 everyone 选项时允许 Premium 用户）、`allow_miniapps`（可选 boolean，非 everyone 选项时允许 Mini Apps/机器人）、`exclude_miniapps`（可选 boolean，排除 Mini Apps/机器人）、`account_index`（可选）
- 实现：按 `Api::UserPrivacy::RulesToTL` 相同顺序构造 `MTPInputPrivacyRule`（AllowUsers / AllowPremium / AllowBots / DisallowUsers / DisallowBots / 基础选项），调用 `MTPaccount_SetPrivacy`；成功后用返回的规则更新 `Api::UserPrivacy::apply` 本地缓存。
- 返回：`{updated: true, key, setting: {option, allow_users?, exclude_users?, allow_premiums?, allow_miniapps?, exclude_miniapps?}}`（`setting` 为服务端返回并解析后的实际规则）
- 错误：`key is required and must be a string.`、`Unknown privacy key: <text>`、`option is required and must be one of: everyone, contacts, close_friends, nobody.`、`option must be one of: everyone, contacts, close_friends, nobody.`、`allow_users must be an array of strings.`、`allow_users[i] must be a non-empty string.`、`allow_premiums must be a boolean.`、`User not found...`、`Set privacy failed: <ERROR_TYPE>`、`Saving privacy settings timed out.`
- 说明：会替换该隐私键的整条规则，未传入的 `allow_users`/`exclude_users` 会被清空；`PREMIUM_ACCOUNT_REQUIRED` 等服务端限制原样返回。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。


### 5.195 `delete_dialog`

从当前账号的会话列表移除一个会话（只删除当前账号的会话/本地历史，不解散群、不影响其他成员）。

- 参数：`chat`（必填，会话 id 或 `@username`）、`account_index`（可选）
- 实现：普通群/私聊/机器人走 `messages.deleteHistory(just_clear=false, revoke=false)` 并循环 `applyAffectedHistory` 直到 offset 为 0，最后 `deleteConversationLocally`；已加入的频道走 `channels.leaveChannel` 后删除本地会话；未加入的频道只删除本地会话。`USER_NOT_PARTICIPANT` 视为成功。
- 返回：`{deleted: true, chat_id, title, type, left?: true}`（频道离开时带 `left: true`）
- 错误：`chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Delete dialog failed: <ERROR_TYPE>`、`Deleting dialog timed out.`（30 秒）
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。


### 5.196 `get_peer_photo`

通过 Telegram 网络加载用户/群组/频道头像并保存到本地文件（控制通道命令 `get_peer_photo`，经 `peer->createUserpicView()` 下载 160×160 头像）。

- 参数：`chat`（必填，chat_id 或 `@username`）、`output_path`（必填，目标文件路径；sidecar 会把相对路径解析为绝对路径并自动创建父目录）、`overwrite`（可选 boolean，默认 false；已存在文件且为 false 时返回 `File already exists: ...`）、`account_index`（可选）
- 返回：`{chat_id, title, photo_id?, path, size, width, height}`（`photo_id` 在已知时返回；`.png` 后缀保存 PNG，其余后缀保存 JPEG quality 92）
- 错误：`Chat has no photo.`、`Chat photo download timed out.`（12 秒）、`Failed to download chat photo.`、`Failed to save chat photo.`、`File already exists: <path>`、`Output directory does not exist: <dir>`（直接调控制通道时父目录需存在；经 sidecar 调用会自动创建）、`Chat not found in the loaded chat list: ...`、`chat is required and must be a non-empty string.`、`output_path is required and must be a non-empty string.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 说明：头像下载走网络（不走本地缓存缩略图），无头像的会话返回 `Chat has no photo.`；下载结果可配合 `get_chat_info` 的 `photo_id` 判断头像是否变化。

### 5.197 `create_folder`

创建会话文件夹（`messages.updateDialogFilter`，本地 `ChatFilters::set` + 保存顺序）。

- 参数：`title`（必填）、`icon_emoji`（可选）、`color_index`（可选，0–255）、`rules`（可选，数组：`contacts`/`non_contacts`/`groups`/`channels`/`bots`/`no_muted`/`no_read`/`no_archived`）、`chats`（可选，包含的会话）、`pinned_chats`（可选，包含并置顶）、`exclude_chats`（可选，排除）、`account_index`（可选）
- 返回：`{created: true, folder_id, title, icon_emoji, color_index?, is_default, chatlist, has_my_links, chosen_chats_only, static_title, rules, pinned_count, always_count, never_count}`
- 错误：`title is required and must be a non-empty string.`、`Unknown folder rule: <rule>`、`Chat not found in the loaded chat list: ...`、`Create folder failed: <ERROR_TYPE>`、`Creating folder timed out.`；失败会回滚本地文件夹。
- 实测（2026-12-22）：Telegram 文件夹标题上限 12 字符，超长（如 13/17 字符）返回 `Create folder failed: MESSAGE_TOO_LONG`；`pinned_chats` 不计入 `always_count`（实测 `pinned_count: 1, always_count: 1`）；`exclude_chats` 对已在 `pinned_chats`/`chats` 中的会话被忽略（不报错且 `never_count` 不增加），可用于排除规则命中的会话（实测 contacts 规则 + 排除联系人后 `never_count: 1`，移除后归零）。

### 5.198 `update_folder`

修改会话文件夹（`messages.updateDialogFilter` 带 `filter`）。

- 参数：`folder_id`（必填，≥1）、`title`、`icon_emoji`（空字符串清除）、`color_index`（-1 清除，0–255 设置）、`rules`、`chats`、`pinned_chats`、`exclude_chats`（后四者传入时整体替换对应列表）、`account_index`（可选）
- 返回：`{updated: true, ...folder 字段}`；未知 id 返回 `Folder not found: <id>`；失败会恢复原文件夹。
- 实测（2026-12-22）：`rules`/`chats`/`pinned_chats`/`exclude_chats` 整体替换、`icon_emoji`/`color_index` 清除与设置、标题 12 字符限制与 `create_folder` 一致。

### 5.199 `delete_folder`

删除会话文件夹（`messages.updateDialogFilter` 不带 filter）。

- 参数：`folder_id`（必填，≥1）、`account_index`（可选）
- 返回：`{deleted: true, folder_id}`；失败会恢复本地文件夹；超时 `Deleting folder timed out.`。
- 实测（2026-12-22）：删除后 `list_folders` 不再包含该文件夹。

### 5.200 `reorder_folders`

调整文件夹顺序（`messages.updateDialogFiltersOrder`，`ChatFilters::saveOrder`）。

- 参数：`folder_ids`（必填，必须完整包含 `list_folders` 的所有 id 且不重复，可含 0 表示 All chats）、`account_index`（可选）
- 返回：`{reordered: true, folder_ids: [...]}`；缺 id/重复/未知 id 返回对应错误。

### 5.201 `add_chat_to_folder`

把会话加入文件夹（`messages.updateDialogFilter`，规则同 `ChangedFilter`）。

- 参数：`folder_id`（必填，≥1）、`chat`（必填）、`pinned`（可选，默认 false，同时置顶）、`account_index`（可选）
- 返回：`{updated: true, added: true, chat_id, title, folder: {...}}`；失败会恢复原文件夹。

### 5.202 `remove_chat_from_folder`

把会话从文件夹移除（若仍被规则包含则加入 `never` 排除列表）。

- 参数：`folder_id`（必填，≥1）、`chat`（必填）、`account_index`（可选）
- 返回：`{updated: true, removed: true, chat_id, title, folder: {...}}`；失败会恢复原文件夹。

### 5.203 `block_user`

屏蔽用户（`contacts.block`）。

- 参数：`user`（必填，用户 id 或 `@username`，必须是用户账号）、`account_index`（可选）
- 返回：`{blocked: true, user_id, name, username}`；同时更新本地 `PeerData::isBlocked` 并触发 `IsBlocked` peer 更新。
- 错误：`user must be a user account.`、`User not found in the loaded chat list: ...`、`Block user failed: <ERROR_TYPE>`、`Blocking user timed out.`

### 5.204 `unblock_user`

取消屏蔽用户（`contacts.unblock`）。

- 参数：`user`（必填）、`account_index`（可选）
- 返回：`{unblocked: true, user_id, name, username}`；同时更新本地 `isBlocked=false`。
- 错误：`Unblock user failed: <ERROR_TYPE>`、`Unblocking user timed out.`

### 5.205 `list_blocked`

列出屏蔽列表（`contacts.getBlocked`）。

- 参数：`offset`（可选，默认 0）、`limit`（可选，1–100，默认 50）、`account_index`（可选）
- 返回：`{blocked: [{chat_id, user_id?, type, title, username, date}], count, total, offset}`
- 错误：`List blocked failed: <ERROR_TYPE>`、`Loading blocked peers timed out.`

### 5.206 `create_community`

创建社区并关联初始会话（`Api::Communities::create` → `communities.create`）。

- 参数：`title`（必填）、`chat`（必填，要关联的群/频道）、`about`（可选）、`hidden`（可选，默认 false）、`account_index`（可选）
- 返回：`{created: true, chat_id, title, username, about}`
- 错误：`Create community failed: <ERROR_TYPE>`、`Creating community timed out.`

### 5.207 `edit_community`

修改社区标题/简介（`channels.editTitle` / `messages.editChatAbout`）。

- 参数：`community`（必填，社区 chat id 或 `@username`）、`title`（可选）、`about`（可选），至少提供一个；`account_index`（可选）
- 返回：`{edited: true, chat_id, title, about, title_updated?, about_updated?}`
- 错误：`Community not found: <value>`、`Provide at least one of title or about.`、`Edit community title failed: <ERROR_TYPE>`、`Edit community about failed: <ERROR_TYPE>`、`Editing community timed out.`

### 5.208 `delete_community`

删除社区（`channels.deleteChannel`）。

- 参数：`community`（必填）、`account_index`（可选）
- 返回：`{deleted: true, chat_id, title}`；同时从本地会话列表移除；错误 `Delete community failed: <ERROR_TYPE>`、`Deleting community timed out.`

### 5.209 `add_community_chat`

把会话关联到社区（`Api::Communities::addPeerLink` → `communities.togglePeerLink`）。

- 参数：`community`（必填）、`chat`（必填）、`visible`（可选，默认 true）、`account_index`（可选）
- 返回：`{updated: true, added: true, community_id, chat_id, title, request_created?}`；服务端返回 `COMMUNITY_REQUEST_CREATED` 时视为已创建审批请求并返回 `request_created: true`。
- 实测（2026-12-22，账号 10）：首次关联（`visible=true`）与首次隐藏关联（`visible=false`，`linked_peers` 中 `visible: false`）均成功；对已关联会话再次调用返回 `Community peer link failed: PEER_LINK_NOT_MODIFIED`（服务端未修改）。

### 5.210 `remove_community_chat`

取消会话与社区的关联（`communities.togglePeerLink` deleted）。

- 参数：`community`（必填）、`chat`（必填）、`account_index`（可选）
- 返回：`{updated: true, removed: true, community_id, chat_id, title}`
- 实测（2026-12-22，账号 10）：取消关联成功；立即 `list_communities` 可能仍列出旧会话，约 1 秒后 `list_communities(refresh=true)` 不再列出。

### 5.211 `set_community_collapsed`

折叠/展开社区（`communities.toggleCommunityCollapsedInDialogs`）。

- 参数：`community`（必填）、`collapsed`（必填 boolean）、`account_index`（可选）
- 返回：`{updated: true, chat_id, collapsed}`；立即应用本地折叠状态，失败由 `Api::Communities` 回滚。
- 实测（2026-12-22，账号 10）：`collapsed: true`/`false` 均成功，`list_communities` 的 `collapsed_in_dialogs` 同步反映。

### 5.212 `get_community_peer_link_requests`

列出社区待审批的会话关联请求（`communities.getPeerLinkRequests`）。

- 参数：`community`（必填）、`offset`（可选字符串，取上次 `next_offset`）、`limit`（可选，1–100，默认 50）、`account_index`（可选）
- 返回：`{requests: [{chat_id, type, title, username, visible, date, requested_by?: {user_id, name, username}}], count, total_count, next_offset}`
- 实测（2026-12-22，账号 10）：无待审批请求时返回空列表。

### 5.213 `approve_community_request`

批准社区会话关联请求（`communities.togglePeerLinkRequestApproval`）。

- 参数：`community`（必填）、`chat`（必填，申请关联的会话）、`account_index`（可选）
- 返回：`{updated: true, approved: true, community_id, chat_id, title}`
- 实测（2026-12-22，账号 10）：空请求列表下调用成功返回 `updated: true`；非空审批请求未实测。

### 5.214 `decline_community_request`

拒绝社区会话关联请求（`communities.togglePeerLinkRequestApproval` reject）。

- 参数：`community`（必填）、`chat`（必填）、`account_index`（可选）
- 返回：`{updated: true, declined: true, community_id, chat_id, title}`
- 实测（2026-12-22，账号 10）：空请求列表下调用成功返回 `updated: true`；非空审批请求未实测。

### 5.215 `approve_all_community_requests`

批准全部社区会话关联请求（`communities.toggleAllPeerLinkRequestApproval`）。

- 参数：`community`（必填）、`account_index`（可选）
- 返回：`{updated: true, approved_all: true, community_id, title}`
- 实测（2026-12-22，账号 10）：空请求列表下调用成功返回 `updated: true`。

### 5.216 `decline_all_community_requests`

拒绝全部社区会话关联请求（`communities.toggleAllPeerLinkRequestApproval` reject）。

- 参数：`community`（必填）、`account_index`（可选）
- 返回：`{updated: true, declined_all: true, community_id, title}`
- 实测（2026-12-22，账号 10）：空请求列表下调用成功返回 `updated: true`。

### 5.217 `ban_community_participant`

封禁社区参与者（`communities.toggleParticipantBanned`）。

- 参数：`community`（必填）、`user`（必填，经 `ResolveUsersList` 解析）、`account_index`（可选）
- 返回：`{updated: true, banned: true, community_id, user_id, name}`
- 实测（2026-12-22，账号 10）：封禁成功。

### 5.218 `unban_community_participant`

解除社区参与者封禁（`communities.toggleParticipantBanned` unban）。

- 参数：`community`（必填）、`user`（必填）、`account_index`（可选）
- 返回：`{updated: true, unbanned: true, community_id, user_id, name}`
- 实测（2026-12-22，账号 10）：解封成功。

### 5.219 `get_community_participant_chats`

查看社区参与者在社区内创建/加入的会话（`communities.getParticipantJoinedChats`）。

- 参数：`community`（必填）、`user`（必填）、`account_index`（可选）
- 返回：`{community_id, user_id, creator_chats: [{chat_id, type, title, username}], joined_chats: [...]}`
- 实测（2026-12-22，账号 10）：查询自己返回已关联的 `creator_chats`；查询他人返回空列表。

### 5.220 `get_bot_commands`

读取 Bot 命令（`bots.getBotCommands`，Bot 账号使用）。

- 参数：`scope`（可选：`default`/`users`/`chats`/`chat_admins`/`peer`/`peer_admins`/`peer_user`，默认 `default`；`peer`/`peer_admins` 需要 `chat`，`peer_user` 需要 `chat` 和 `user`）、`lang_code`（可选）、`chat`、`user`、`account_index`（可选）
- 返回：`{scope, lang_code, commands: [{command, description, ephemeral?}], count}`
- 错误：`Get bot commands failed: <ERROR_TYPE>`、`Bot commands request timed out.`、`chat is required for scope=...`、`user is required for scope=peer_user.`

### 5.221 `set_bot_commands`

设置 Bot 命令（`bots.setBotCommands`，Bot 账号使用）。

- 参数：`commands`（必填，数组，最多 100 项；每项 `{command, description, ephemeral?}`，`command` 可省略前导 `/`）、`scope`/`lang_code`/`chat`/`user`（同 `get_bot_commands`）、`account_index`（可选）
- 返回：`{updated: true, scope, lang_code, count}`
- 错误：`commands is required and must be an array of objects.`、`commands must contain at most 100 entries.`、`commands[i].command must be a non-empty string.`、`commands[i].description must be a string.`、`Set bot commands failed: <ERROR_TYPE>`

### 5.222 `reset_bot_commands`

重置/清除 Bot 命令（`bots.resetBotCommands`，Bot 账号使用）。

- 参数：`scope`/`lang_code`/`chat`/`user`（同 `get_bot_commands`）、`account_index`（可选）
- 返回：`{reset: true, scope, lang_code}`
- 错误：`Reset bot commands failed: <ERROR_TYPE>`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.223 `download_user_photo`

下载用户头像相册中的某一张照片并保存到本地文件（控制通道命令 `download_user_photo`，基于 `DownloadMediaData` 下载最大尺寸 `PhotoSize::Large` 原图）。

- 参数：`photo_id`（必填，来自 `get_user_photos` 的照片 id，字符串或正整数）、`user`（可选，用户 id 或 `@username`；传入时会重新请求 `photos.getUserPhotos` 查找该照片并刷新 file reference，未传时要求照片已被 `get_user_photos` 加载进本地缓存）、`output_path`（必填，目标文件路径；sidecar 会把相对路径解析为绝对路径并自动创建父目录）、`overwrite`（可选 boolean，默认 false；已存在文件且为 false 时返回 `File already exists: ...`）、`account_index`（可选）
- 返回：`{photo_id, user_id?, path, size, media_type: "photo", file_name, width?, height?}`（`user_id` 在传入 `user` 时返回）
- 说明：`get_user_photos` 现在会把返回的照片写入本地 `PhotoData` 缓存；传入 `user` 时按 `photos.getUserPhotos` 分页（每页最多 100 张）查找 `photo_id`，并以 `FileOriginUserPhoto(userId, photoId)` 作为文件来源（支持 file reference 过期自动刷新）；下载超时 45 秒，查找超时 12 秒；下载结果文件上限 50 MB。
- 错误：`photo_id is required and must be a positive integer.`、`photo_id must be an integer in range 1..9223372036854775807.`、`output_path is required and must be a non-empty string.`、`output_path must be an absolute path.`、`Output directory does not exist: <dir>`（直接调控制通道时父目录需存在；经 sidecar 调用会自动创建）、`File already exists: <path>`、`Photo not found in local cache: <id>. Call get_user_photos first or pass user.`、`User photo not found: <id>`、`Failed to load user photos: <错误类型>`、`Loading user photos timed out.`、`Failed to download photo.`、`Media download timed out.`、`User not found in the loaded chat list: ...`、`user must be a user.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.224 `get_story_albums`

列出当前账号自己故事的故事相册（`stories.getAlbums`）。

- 参数：`account_index`（可选）
- 返回：`{albums: [{album_id, title, icon_photo_id?, icon_video_id?}], count, not_modified?}`
- 说明：仅支持当前账号自己的故事（相册不适用于频道故事）；`icon_photo_id`/`icon_video_id` 为相册封面媒体 id（有故事时服务端会自动设置封面）；每次请求 `hash=0` 获取完整列表，服务端返回 `albumsNotModified` 时带 `not_modified: true`。
- 错误：`Failed to load story albums: <错误类型>`、`Loading story albums timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.225 `get_story_album_stories`

按相册内顺序列出某个故事相册中的故事 id（`stories.getAlbumStories`）。

- 参数：`album_id`（必填，正整数）、`offset`（可选，默认 0）、`limit`（1–100，默认 50）、`account_index`（可选）
- 返回：`{album_id, story_ids: [int], count, total, next_offset?}`（`story_ids` 按相册内顺序；`total > offset + count` 时返回 `next_offset`）
- 错误：`Failed to load story album stories: <错误类型>`、`Loading story album stories timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。

### 5.226 `create_story_album`

为当前账号自己的故事创建故事相册（`stories.createAlbum`）。

- 参数：`title`（必填，1–12 字符）、`story_ids`（可选，最多 100 个已有自故事 id，创建时加入相册）、`account_index`（可选）
- 返回：`{created: true, album_id, title, icon_photo_id?, icon_video_id?}`（封面字段由服务端在相册含故事时返回）
- 说明：标题超过 12 字符直接返回 `title must be at most 12 characters.`（与 tdesktop UI 的 `kAlbumNameLimit = 12` 一致）；创建成功后会把 `album_id` 写入本地已缓存故事的 `album_ids`。
- 错误：`title is required and must be a non-empty string.`、`title must be at most 12 characters.`、`story_ids must be an array of story ids.`、`story_ids must contain at most 100 ids.`、`story_ids[i] must be an integer in range 1..2147483647.`、`Create story album failed: <错误类型>`（如 `ALBUMS_TOO_MANY`）、`Creating story album timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.227 `update_story_album`

更新故事相册（`stories.updateAlbum`）：改名、增删故事、设置相册内顺序。

- 参数：`album_id`（必填，正整数）、`title`（可选，1–12 字符）、`add_story_ids`（可选，1–100 个 id）、`delete_story_ids`（可选，1–100 个 id）、`order`（可选，1–100 个 id，相册内完整故事顺序）、`account_index`（可选）；`title`/`add_story_ids`/`delete_story_ids`/`order` 至少提供一个
- 返回：`{updated: true, album_id, title, icon_photo_id?, icon_video_id?}`
- 说明：`add_story_ids`/`delete_story_ids` 成功后同步更新本地缓存故事的 `album_ids`；`order` 需传入相册内故事的完整顺序（单故事相册传 `[story_id]` 也可）。
- 错误：`Provide at least one of title, add_story_ids, delete_story_ids or order.`、`title must be a non-empty string.`、`title must be at most 12 characters.`、`add_story_ids must contain between 1 and 100 ids.`（`delete_story_ids`/`order` 同理）、`Update story album failed: <错误类型>`、`Updating story album timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.228 `delete_story_album`

删除故事相册（`stories.deleteAlbum`），不会删除相册里的故事。

- 参数：`album_id`（必填，正整数）、`account_index`（可选）
- 返回：`{deleted: true, album_id}`
- 说明：删除成功后从本地缓存故事的 `album_ids` 中移除该相册 id。
- 错误：`Delete story album failed: <错误类型>`、`Deleting story album timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.229 `reorder_story_albums`

调整当前账号故事相册顺序（`stories.reorderAlbums`）。

- 参数：`order`（必填，1–100 个相册 id，按期望顺序）、`account_index`（可选）
- 返回：`{reordered: true, order: [album_id, ...]}`
- 错误：`order is required and must be an array of story ids.`、`order must contain between 1 and 100 ids.`、`Reorder story albums failed: <错误类型>`、`Reordering story albums timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 7 单故事流程）：创建相册 → `send_story(albums=[album_id])`（`get_story.album_ids` 含该相册）→ `get_story_album_stories` 返回 `[story_id]` → 改名 → 创建第二个相册（`story_ids=[story_id]`，同一故事可同时在两个相册）→ `reorder_story_albums([B, A])` 后 `get_story_albums` 顺序变为 `[B, A]` → `update_story_album(delete_story_ids=[s1])` 后相册为空且 `get_story.album_ids` 移除 A → 重新 add 后 `album_ids` 为 `[A, B]` → `order=[s1]` 成功 → 删除 A 后 `album_ids` 为 `[B]` → 删除 B 后列表为空；13 字符标题与空更新均按预期报错。非 Premium 账号同时只能有 1 条活跃故事（发第 2 条返回 `STORIES_TOO_MUCH`），因此多故事相册内排序尚未实测（需 Premium 账号或归档故事）。

### 5.230 `set_chat_discussion`

把超级群绑定为广播频道的讨论群（`channels.setDiscussionGroup`）。

- 参数：`chat`（必填，广播频道 id 或 `@username`）、`group`（必填，超级群 megagroup id 或 `@username`）、`account_index`（可选）
- 返回：`{updated: true, chat_id, discussion_chat_id, discussion_title, history_visibility_enabled?}`
- 说明：`chat` 必须是广播频道，`group` 必须是非论坛超级群（megagroup；普通群需先 `migrate_chat_to_supergroup`）；若讨论群隐藏了历史（`hiddenPreHistory()`），会先自动调用 `channels.togglePreHistoryHidden(false)` 再绑定（返回 `history_visibility_enabled: true`，遇到 `CHAT_NOT_MODIFIED` 继续绑定）；成功后更新本地频道的 `discussionLink`。
- 错误：`chat must be a broadcast channel.`、`group must be a supergroup (megagroup).`、`Forum supergroups cannot be used as a discussion group.`、`Failed to show discussion group history: <错误类型>`、`Set discussion group failed: <错误类型>`、`Setting discussion group timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.231 `unlink_chat_discussion`

解除广播频道与讨论群的绑定（`channels.setDiscussionGroup` 第二参数为 `inputChannelEmpty`）。

- 参数：`chat`（必填，广播频道 id 或 `@username`）、`account_index`（可选）
- 返回：`{updated: true, chat_id, unlinked: true}`
- 错误：`chat must be a broadcast channel.`、`Unlink discussion group failed: <错误类型>`、`Unlinking discussion group timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.232 `get_active_sessions`

列出当前账号的活跃登录会话（`account.getAuthorizations`）。

- 参数：`account_index`（可选）
- 返回：`{sessions: [{hash, current, device_model, platform, system_version, api_id, app_name, app_version, date_created, date_active, ip, country, region, official_app?, password_pending?, calls_disabled?, encrypted_requests_disabled?}], count, authorization_ttl_days}`（`hash` 为无符号 64 位十进制字符串，可能大于 2^63-1；当前设备为 `"0"`）
- 错误：`Failed to load active sessions: <错误类型>`、`Loading active sessions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 2 个会话（当前 Telegram Desktop `hash: "0"`、`current: true`；另一 iPhone 11 iOS 会话 `current: false`）；`change_authorization_settings(hash="0", encrypted_requests_disabled=true)` 后当前会话显示 `encrypted_requests_disabled: true`，恢复 `false` 后字段消失。

### 5.233 `terminate_session`

按会话 hash 终止一个活跃会话（`account.resetAuthorization`）。

- 参数：`hash`（必填，来自 `get_active_sessions` 的会话 hash：无符号 64 位十进制字符串，范围 `0..18446744073709551615`，例如 `"13686323059202991765"`；也接受不超过 2^53-1 的 JSON 整数；`0` 为当前设备，不可终止）、`account_index`（可选）
- 返回：`{terminated: true, hash}`（`hash` 以十进制字符串返回）
- 说明：会登出该设备会话；调用前请确认。按 uint64 解析 hash（`QString::toULongLong` 或安全范围内的 JSON 整数），拒绝 0，随后发送 `MTPaccount_ResetAuthorization(MTP_long(hash))`。实测传不存在的 hash（`"1"`）服务端仍返回成功并返回 `terminated: true`（未登出当前会话）。此前按有符号 int64 解析，导致大于 2^63-1 的 hash（如 `"13686323059202991765"`）被 `hash must be an integer in range 0..9223372036854775807.` 拒绝，现已修复。
- 错误：`hash is required and must be a session hash from get_active_sessions.`、`hash must be a positive session hash from get_active_sessions.`、`Terminate session failed: <错误类型>`、`Terminating session timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.234 `terminate_other_sessions`

终止当前账号除本会话外的所有其他会话（`auth.resetAuthorizations`）。

- 参数：`account_index`（可选）
- 返回：`{terminated: true, others: true}`
- 说明：会登出其他设备；调用前请确认。实测（2026-12-22，账号 10）返回 `Terminate other sessions failed: FRESH_RESET_AUTHORISATION_FORBIDDEN`（Telegram 对新登录会话的安全限制，未终止其他会话）。
- 错误：`Terminate other sessions failed: <错误类型>`、`Terminating other sessions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.235 `mark_chat_unread`

将会话标记为未读（`messages.markDialogUnread`，`unread=true`），与 `mark_chat_read` 对称。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`{chat_id, marked_unread: true, unread_mark: true}`
- 说明：通过 `Histories::changeDialogUnreadMark(history, true)` 立即更新本地未读标记并异步发送请求；实测（2026-12-22，账号 0 对 Saved Messages）调用成功，随后 `mark_chat_read` 恢复。
- 错误：`chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.236 `retract_vote`

撤回当前账号在投票中的投票（`messages.sendVote` 空选项列表）。

- 参数：`chat`（必填）、`message_id`（必填，本地缓存的投票消息 id）、`account_index`（可选）
- 返回：更新后的投票字段（同 `vote_poll`/`get_poll_results` 的 `poll` 等）+ `retracted: true`
- 错误：`Message not found in local cache: <id>`、`Message has no poll.`、`Retract vote failed: <错误类型>`、`Retracting vote timed out.`；超时 12 秒。
- 实测（2026-12-22，账号 0 Saved Messages 测试投票）：投票后 `retract_vote` 返回 `options` 票数归 0、`chosen: false`、`total_voters: 0`、`retracted: true`；测试投票消息已删除。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.237 `toggle_todo_item`

勾选/取消勾选 Todo 清单条目（`messages.toggleTodoCompleted`）。

- 参数：`chat`（必填）、`message_id`（必填，本地缓存的 Todo 消息 id）、`completed`（可选，1–100 个要标记完成的 todo 条目 id 数组）、`incompleted`（可选，1–100 个要标记未完成的条目 id 数组；至少提供一个 id）、`account_index`（可选）
- 返回：`{updated: true, chat_id, message_id, completed: [...], incompleted: [...], todo: {title, version, others_can_append, others_can_complete, items: [{id, text, completed, completed_by?, completed_by_name?, completion_date?}], count}}`
- 说明：todo 条目 id 从 1 开始（`send_todo_list` 生成的条目依次为 1..N），不存在的 id 返回 `Unknown todo item id: <id>`；服务端可能要求 Premium（非 Premium 账号 `send_todo_list` 返回 `PREMIUM_ACCOUNT_REQUIRED`，因此该命令在测试实例上仅通过 mock 与错误路径验证，未完成真实勾选）。
- 错误：`Message not found in local cache: <id>`、`Message has no todo list.`、`completed must be an array of todo item ids.`、`Provide at least one todo item id in completed or incompleted.`、`Toggle todo item failed: <错误类型>`、`Toggling todo item timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.238 `logout_account`

登出指定账号并清理本地会话（`Main::Account::logOut`）。

- 参数：`account_index`（可选，默认当前活动账号）
- 返回：`{logged_out: true, account_index, user_id, user_name}`
- 说明：调用 `account->logOut()` 发送 `auth.logOut`，等待账号 `sessionChanges` 变为空（最多 12 秒）后返回；Telegram Desktop 随后自动移除账号槽位并清理本地数据。账号正在登出时返回 `Account is already logging out.`；超时返回 `Logout timed out (the logout may still complete).`。
- 错误：`Telegram Desktop is locked by passcode.`、`Active account is not logged in yet.`、`Account index <n> is not logged in yet.`、`No account with index <n>.`、`Account is no longer available.`、`Logout timed out (the logout may still complete).`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 备注：按用户要求只实现，未做实机登出测试。

### 5.239 `delete_account`

永久注销指定 Telegram 账号（`account.deleteAccount`），高风险、不可恢复。

- 参数：`password`（可选，云密码/两步验证密码；账号开启两步验证时必填）、`reason`（可选，默认 `MCP delete_account`）、`account_index`（可选，默认当前活动账号）
- 返回：`{deleted: true, account_index, user_id, user_name}`
- 说明：先请求 `account.getPassword` 判断是否设置云密码；有云密码时要求传入 `password`，本地用 `Core::ParseCloudPasswordState` + `ComputeCloudPasswordHash/Check` 计算 SRP 校验后发送 `account.deleteAccount(flags=password)`；无云密码时直接发送 `account.deleteAccount(flags=0)`；成功后调用 `Account::forcedLogOut()` 清理本地会话。缺少密码时返回 `Cloud password is required to delete this account. Pass password to delete_account.`；不支持的算法返回 `Unsupported cloud password algorithm.`；校验计算失败返回 `Failed to compute the cloud password check.`。
- 错误：`password must be a string.`、`reason must be a string.`、`Cloud password is required to delete this account. Pass password to delete_account.`、`Failed to load cloud password state: <错误类型>`、`Unsupported cloud password algorithm.`、`Failed to compute the cloud password check.`、`Delete account failed: <错误类型>`、`Deleting account timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 备注：按用户要求只实现，未做实机注销测试（不可恢复，切勿在真实账号上随意调用）。

### 5.240 `click_bot_button`

点击消息上的机器人内联 callback 按钮（`messages.getBotCallbackAnswer`）。

- 参数：`chat`（必填，解析方式同 `get_messages`）、`message_id`（必填整数，本地缓存消息 id）、`row`（必填，0-based，对应 `reply_markup.rows` 下标）、`column`（必填，0-based）、`password`（可选字符串；`callback_with_password` 按钮必填，普通 callback 按钮忽略）、`account_index`（可选）
- 返回：`{clicked: true, chat_id, message_id, row, column, with_password?, button: {text, type, data}, answer: {text?, url?, alert, cache_time}}`（使用密码时带 `with_password: true`；`button.data` 为 base64；`answer.text`/`answer.url` 仅在非空时返回；`alert` 为 bool，`cache_time` 为 int）
- 说明：支持 `type: "callback"` 与 `type: "callback_with_password"` 内联按钮；`callback_with_password` 需传 `password`，本地通过 `account.getPassword` 计算 SRP 校验并带 `f_password` 标志发送，密码错误返回 `Current password is incorrect.`（由 `PASSWORD_HASH_INVALID` 映射）；其他类型（如 `url`/`web_view`/`copy_text`/回复键盘 `default`）返回 `Button type "<type>" cannot be clicked with click_bot_button (only callback buttons are supported).`；回复键盘消息（`inline=false`）按行列校验后同样按非 callback 类型报错；无键盘消息返回 `Message has no inline buttons.`；`row`/`column` 越界返回 `Button row/column is out of range...`。
- 错误：`chat is required and must be a non-empty string.`、`row is required and must be a non-negative integer.`、`column is required and must be a non-negative integer.`、`password must be a string.`、`password is required for callback_with_password buttons.`、`Message not found in local cache: <id>`、`Message has no inline buttons.`、`Button row is out of range: <row> (rows: <n>).`、`Button column is out of range: <col> (columns in row <row>: <n>).`、`Button type "<type>" ...`、`Current password is incorrect.`、`No cloud password is set for this account.`、`Unsupported cloud password algorithm.`、`Failed to compute the cloud password check.`、`Click bot button failed: <错误类型>`（如 `FLOOD_WAIT`）、`Clicking bot button timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22，账号 5 @SpamBot message_id=33）：`reply_markup` 返回 `{inline: false, rows: [[{text: "OK", type: "default"}], [{text: "What is spam?", type: "default"}], [{text: "I was wrong, please release me", type: "default"}], [{text: "This is a mistake", type: "default"}]]}`（该消息是回复键盘，不是内联键盘）；按用户要求未点击 @SpamBot 任何按钮，仅验证安全错误路径：row 0/column 0 返回 `Button type "default" cannot be clicked...`、row 99 返回行越界、column 9 返回列越界、无键盘消息 32 返回 `Message has no inline buttons.`；密码支持验证：`password: 123` 返回 `password must be a string.`，已缓存的回复键盘带 `password: "x"` 仍返回 `Button type "default" cannot be clicked...`；未实测真实 callback / callback_with_password 按钮点击。

### 5.241 `get_bot_menu_button`

读取机器人私聊的菜单按钮与命令列表（`bots.getBotMenuButton` + `botInfo` 命令；普通用户账号调用 `bots.getBotMenuButton` 会返回 `USER_BOT_REQUIRED`，此时自动回退 `users.getFullUser` 的 `bot_info.menu_button`/`commands`）。

- 参数：`chat`（必填，机器人私聊 id 或 `@username`，解析方式同 `get_messages`）、`account_index`（可选）
- 返回：`{chat_id, title, username, type: "default"|"commands"|"web_app", text, url, commands: [{command, description, ephemeral?}], count, refresh_error?}`
- 说明：`type` 映射：`botMenuButtonDefault` → `default`；`botMenuButtonCommands` → `commands`；`botMenuButton{text,url}` 且 `url` 非空 → `web_app`；`botMenuButton{text,url}` 且 `url` 为空但 `text` 非空 → `commands`（保留自定义 `text`）；两者都为空 → `default`。`text` 为空表示客户端默认文案 "Menu"；`url` 非空表示点击打开 Web App/链接；`commands` 中 `command` 不带前导 `/`（与 `get_bot_commands` 返回一致，如 `"start"`）；`ephemeral` 仅在 true 时返回。命令列表优先取本地 `botInfo->commands`，为空/未初始化时用 `users.getFullUser` 刷新；刷新失败时回退本地缓存并返回 `refresh_error`。`bots.getBotMenuButton` 遇到 `FLOOD_WAIT` 等非 `USER_BOT_REQUIRED`/`BOT_METHOD_INVALID` 错误时透传。
- 错误：`chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Chat is not a bot: <chat>`、`Get bot menu button failed: <错误类型>`、`Loading bot menu button timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 5 @SpamBot `chat=178220800`）：返回 `{chat_id: "178220800", title: "Spam Info Bot", username: "SpamBot", type: "default", text: "", url: "", commands: [{command: "start", description: "check your account’s status"}], count: 1}`；对非机器人用户返回 `Chat is not a bot: <id>`。

### 5.242 `get_password_state`

读取当前账号的云密码（两步验证）状态（`account.getPassword`），只读。

- 参数：`account_index`（可选，默认当前活动账号）
- 返回：`{account_index, has_password, hint, has_recovery, has_secure_values, login_email_pattern, unconfirmed_pattern, pending_reset_date, outdated_client}`（`pending_reset_date` 为 Unix 时间戳，无则 0）
- 说明：调用 `account.getPassword`，将 `secure_random` 加入本地随机种子并用 `Core::ParseCloudPasswordState` 解析；`has_secure_values` 对应 `notEmptyPassport`（存在 Passport 安全值）；不需要提供云密码。
- 错误：`Failed to load cloud password state: <错误类型>`、`Loading cloud password state timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实机只读验证（2026-12-22，测试实例账号 10/0/5/1）：均返回 `has_password: true`、`has_secure_values: false`、`outdated_client: false`、`pending_reset_date: 0`；账号 10 另有 `has_recovery: true`；账号 5/1 返回脱敏的 `login_email_pattern`（`ex****************0@example.com` / `ex****************6@example.com`）；`account_index=999` 返回 `No account with index 999.`。

### 5.243 `set_cloud_password`

启用或修改云密码（两步验证）（`account.updatePasswordSettings`，本地计算 SRP 校验）。

- 参数：`password`（必填，非空的新云密码）、`current_password`（可选字符串；账号已设置云密码时必填）、`hint`（可选字符串，默认空）、`account_index`（可选）
- 返回：`{updated: true, account_index, has_password: true, hint, has_recovery, has_secure_values, login_email_pattern, unconfirmed_pattern, pending_reset_date, outdated_client}`；服务端返回 `EMAIL_UNCONFIRMED_<n>` 时响应额外包含 `email_code_length: n`；最后刷新状态失败时成功响应中带 `state_refresh_error`。
- 说明：先调 `account.getPassword`。未设置云密码时直接以 `inputCheckPasswordEmpty` 发送 `f_new_algo|f_new_password_hash|f_hint`；已设置云密码时必须提供 `current_password`，先通过 `account.getPasswordSettings` 校验（密码错误返回 `PASSWORD_HASH_INVALID`，映射为 `Current password is incorrect.`），如存在 Passport 安全值则用旧密码解密并用新密码重新加密（`f_new_secure_settings`），随后重新 `account.getPassword` 获取新的 SRP 挑战并发送 `account.updatePasswordSettings(check, settings)`。新密码摘要用 `Core::ComputeCloudPasswordDigest` 基于 `account.getPassword` 返回的 `new_algo` 计算。
- 错误：`password is required and must be a non-empty string.`、`current_password must be a string.`、`hint must be a string.`、`current_password is required when a cloud password is already set.`、`Current password is incorrect.`、`Unsupported cloud password algorithm.`、`Failed to compute the cloud password check.`、`Failed to compute the new cloud password digest.`、`Failed to decrypt the existing secure secret; password was not changed.`、`Set cloud password failed: <错误类型>`、`Failed to load cloud password state: <错误类型>`、`Setting cloud password timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实机验证（2026-12-22，账号 10）：缺少 `password` 返回 `password is required and must be a non-empty string.`；`current_password="wrong-password-check"` 返回 `Current password is incorrect.` 且未改动密码；为避免改动测试账号的两步验证状态，未实测成功启用/修改路径。

### 5.244 `remove_cloud_password`

关闭云密码（两步验证）（`account.updatePasswordSettings`，SRP 校验，`new_algo`/`new_password_hash` 为空并清空 `hint`）。

- 参数：`current_password`（必填，非空字符串）、`account_index`（可选）
- 返回：`{removed: true, account_index, has_password: false, hint: "", ...刷新后的密码状态字段}`；最后刷新状态失败时带 `state_refresh_error`。
- 说明：先调 `account.getPassword`；未设置云密码时返回 `No cloud password is set for this account.`；本地根据 `current_password` 计算 SRP 校验后发送 `account.updatePasswordSettings(check, settings)`，flags 为 `f_new_algo|f_new_password_hash|f_hint`，`new_algo` 为 `passwordKdfAlgoUnknown`，`new_password_hash` 与 `hint` 为空。
- 错误：`current_password is required and must be a non-empty string.`、`No cloud password is set for this account.`、`Current password is incorrect.`、`Unsupported cloud password algorithm.`、`Failed to compute the cloud password check.`、`Remove cloud password failed: <错误类型>`、`Failed to load cloud password state: <错误类型>`、`Removing cloud password timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实机验证（2026-12-22，账号 10）：缺少 `current_password` 返回 `current_password is required and must be a non-empty string.`；错误密码返回 `Current password is incorrect.` 且密码状态保持不变；未实测成功关闭路径。

### 5.245 `set_cloud_password_email`

设置或修改云密码恢复邮箱（`account.updatePasswordSettings`，仅带 `f_email`）。

- 参数：`email`（必填，非空字符串）、`current_password`（可选字符串；账号已设置云密码时必填）、`account_index`（可选）
- 返回：`{updated: true, account_index, email, email_code_length, ...刷新后的密码状态字段}`（无需确认时 `email_code_length` 为 0，否则为 `EMAIL_UNCONFIRMED_<n>` 中的 `<n>`；最后刷新状态失败时带 `state_refresh_error`）。
- 说明：先调 `account.getPassword`；账号已有云密码时必须提供 `current_password` 并在本地计算 SRP 校验，无云密码时发送 `inputCheckPasswordEmpty`；发送 `account.updatePasswordSettings`，仅带 `f_email`、`passwordKdfAlgoUnknown`、空 hash/hint 与新邮箱。服务端发送验证码后可能返回 `EMAIL_UNCONFIRMED_<n>`，此时仍返回 `updated: true`、`email_code_length: n` 与刷新后的状态（随后用收到的验证码调用 `confirm_cloud_password_email`）。
- 错误：`email is required and must be a non-empty string.`、`current_password must be a string.`、`current_password is required when a cloud password is already set.`、`Current password is incorrect.`、`Unsupported cloud password algorithm.`、`Failed to compute the cloud password check.`、`Set cloud password email failed: <错误类型>`、`Failed to load cloud password state: <错误类型>`、`Setting cloud password email timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实机验证（2026-12-22，账号 10）：缺少 `email` 返回 `email is required and must be a non-empty string.`；错误 `current_password` 返回 `Current password is incorrect.` 且状态未变；成功/确认流程需要邮箱验证码，未实测。

### 5.246 `confirm_cloud_password_email`

用 Telegram 发送的验证码确认云密码恢复邮箱（`account.confirmPasswordEmail`）。

- 参数：`code`（必填，非空字符串）、`account_index`（可选）
- 返回：`{confirmed: true, account_index, ...刷新后的密码状态字段}`；最后刷新状态失败时带 `state_refresh_error`。
- 说明：调用 `account.confirmPasswordEmail(code)` 后重新拉取 `account.getPassword`；`CODE_INVALID` 映射为 `Email confirmation code is incorrect.`。
- 错误：`code is required and must be a non-empty string.`、`Email confirmation code is incorrect.`、`Confirm cloud password email failed: <错误类型>`、`Confirming cloud password email timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实机验证（2026-12-22，账号 10）：缺少 `code` 返回 `code is required and must be a non-empty string.`；确认流程未实测。

### 5.247 `send_login_email_code`

向新的登录邮箱发送验证码（`account.sendVerifyEmailCode`，用途 `emailVerifyPurposeLoginChange`），不需要云密码。

- 参数：`email`（必填，非空字符串，自动 trim）、`account_index`（可选）
- 返回：`{sent: true, account_index, email, length, email_pattern}`（`length` 为验证码位数，`email_pattern` 来自 `account.sentEmailCode`）
- 说明：调用 `account.sendVerifyEmailCode(MTP_emailVerifyPurposeLoginChange(), MTP_string(email))`；验证码发往新邮箱，需再用 `verify_login_email` 确认；验证成功前登录邮箱不会改变。
- 错误：`email is required and must be a non-empty string.`、`Send login email code failed: <错误类型>`（保留服务端错误类型，如 `EMAIL_INVALID`、`EMAIL_NOT_ALLOWED`、`EMAIL_HASH_EXPIRED`、`FLOOD_WAIT_<n>`）、`Sending login email code timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.248 `verify_login_email`

用 `send_login_email_code` 发送的验证码确认新的登录邮箱（`account.verifyEmail`，用途 `emailVerifyPurposeLoginChange`），不需要云密码。

- 参数：`code`（必填，非空字符串，自动 trim）、`account_index`（可选）
- 返回：`{verified: true, account_index, relogin_required, email?, email_pattern?, code_length?, ...刷新后的密码状态字段}`（刷新后的状态包含 `login_email_pattern`；返回 `account.emailVerified` 时 `relogin_required` 为 `false`，返回 `account.emailVerifiedLogin` 时为 `true`，并从其 `sent_code` 的 `auth.sentCodeTypeEmailCode` 中提取 `email_pattern`/`code_length`；最后刷新状态失败时带 `state_refresh_error`）
- 说明：调用 `account.verifyEmail(MTP_emailVerifyPurposeLoginChange(), MTP_emailVerificationCode(MTP_string(code)))`，成功后重新拉取 `account.getPassword` 返回密码状态；`account.emailVerifiedLogin` 也按成功处理并带 `relogin_required: true`。
- 错误：`code is required and must be a non-empty string.`、`Email confirmation code is incorrect.`（由 `CODE_INVALID` 映射）、`Verify login email failed: <错误类型>`（如 `EMAIL_HASH_EXPIRED`、`EMAIL_VERIFY_EXPIRED`、`FLOOD_WAIT_<n>`）、`Verifying login email timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。

### 5.249 `get_message_replies`

读取任意会话中某条消息的回复串（`messages.getReplies`）。

- 参数：`chat`（必填）、`message_id`（必填）、`limit`（可选，1–100，默认 20）、`before_id`（可选分页游标，默认 0）、`account_index`（可选）
- 返回：`{chat_id, message_id, channel_post, messages, count, total, limit}`；广播频道帖子还会返回 `discussion_chat_id` 与 `discussion_root_id`。
- 说明：广播频道帖子先调 `messages.getDiscussionMessage` 找到关联讨论群，再在讨论群中读取回复；用户、普通群、超级群、非广播频道直接对 peer 调 `messages.getReplies`。返回的消息会写入本地缓存并按 `get_messages` 相同结构序列化（含 `reply_markup` 同步）。
- 错误：`chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Failed to load replies: <错误类型>`、`Discussion message was not found.`、`Discussion peer was not found.`、`Loading replies timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：频道 `500000000000001` 帖子 message_id 2 返回 `{channel_post: true, discussion_chat_id: "500000000000002", discussion_root_id: 2, count: 1, total: 1, messages: [{message_id: 4, text: "MCP comment from account 0", ...}]}`；讨论群 `500000000000002` 的 message_id 2 返回 `channel_post: false` 与同一条回复；未知会话返回 `Chat not found in the loaded chat list: 999999999`。

### 5.250 `resolve_username`

解析公开 `@username` 或 `t.me` 链接为会话/用户（`contacts.resolveUsername`），只读。

- 参数：`username`（必填；支持 `@name`、原始用户名或 t.me/telegram.me/telegram.dog 链接；后端也兼容 `chat` 别名）、`account_index`（可选）
- 返回：`{resolved: true, query, peer_id, chat_id, type, title, name, username, about, verified, premium, bot, is_self, ...}`；用户额外返回 `user_id`、`is_contact`、`phone`；频道/超级群额外返回 `broadcast`、`megagroup`、`forum`、`is_public`、`am_in`、`am_creator`、`members_count_known`、`members_count?`、`usernames`。
- 说明：调用 `contacts.resolveUsername`，并把返回的用户/会话写入本地缓存，后续按 `chat` 操作的工具即可找到该 peer。
- 错误：`username is required and must be a non-empty string.`、`Invalid username: <输入>`、`Failed to resolve username: <错误类型>`（如 `USERNAME_NOT_OCCUPIED`）、`Resolving username timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 5 解析 `@SpamBot` 返回机器人用户 `178220800` "Spam Info Bot"（`verified: true`）；账号 0 解析 `https://t.me/telegram` 返回频道 `500000000000003` "Telegram News"（`broadcast: true`、`is_public: true`、`usernames: ["telegram"]`）；不存在的用户名返回 `Failed to resolve username: USERNAME_NOT_OCCUPIED`；`!!!` 返回 `Invalid username: !!!`。

### 5.251 `get_chat_invite_info`

不加入即可预览邀请链接或 hash（`messages.checkChatInvite`），只读。

- 参数：`link`（必填；支持 `t.me/+hash`、`t.me/joinchat/hash`、`tg://join?invite=hash` 或原始 hash）、`account_index`（可选）
- 返回：`{checked: true, hash, already_member, ...}`；未加入时返回 `title, about, type (channel|group), channel, broadcast, megagroup, public, request_needed, verified, scam, fake, participants_count, subscription_required?, photo_id?, participants?`；已加入/peek 时返回 `chat_id, type, title, username, members_count?, about, verified, premium, bot, is_self, broadcast, megagroup, forum, is_public, am_in, am_creator`（peek 另有 `peek: true, expires`）。
- 错误：`link is required and must be a non-empty string.`、`Invalid invite link or hash: <输入>`、`Check invite link failed: <错误类型>`（如 `INVITE_HASH_EXPIRED`、`INVITE_HASH_INVALID`）、`Checking invite link timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 10 在频道 `500000000000001` 临时导出邀请链接（测完已删除）；账号 0 预览返回 `{title: "Test Discussion Channel 10", type: "channel", broadcast: true, channel: true, participants_count: 1, already_member: false}`；账号 10 返回 `{already_member: true, chat_id: "500000000000001", am_creator: true, members_count: 1}`；原始 hash 与 `+hash` 链接也可用；`https://t.me/+invalidhash123456` 返回 `Check invite link failed: INVITE_HASH_EXPIRED`；`@telegram` 返回 `Invalid invite link or hash: @telegram`。

### 5.252 `send_story_reaction`

给故事发反应（`stories.sendReaction`）。

- 参数：`chat`（必填，故事所属会话）、`story_id`（必填）、`emoji` 或 `custom_emoji_id`（二选一必填）、`add_to_recent`（可选 bool，默认 false）、`account_index`（可选）
- 返回：`{chat_id, story_id, reacted: true, add_to_recent, emoji?|custom_emoji_id?}`
- 说明：调用 `stories.sendReaction`，成功后应用返回的 updates，并在本地已缓存该故事时更新已发送反应；付费反应会被拒绝。
- 错误：`chat is required and must be a non-empty string.`、`story_id` 范围错误、`emoji or custom_emoji_id is required.`、`Provide either emoji or custom_emoji_id, not both.`、`emoji must be a non-empty string.`、`custom_emoji_id must be a positive integer or numeric string.`、`Paid reactions are not supported.`、`Chat not found in the loaded chat list: ...`、`Send story reaction failed: <错误类型>`（如 `STORIES_NEVER_CREATED`）、`Sending story reaction timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：验证了缺反应、同时传 emoji 与 custom_emoji_id、非法 custom_emoji_id 等参数错误；对频道 `500000000000001` 不存在的故事返回 `Send story reaction failed: STORIES_NEVER_CREATED`；成功路径未实测（当前无活跃故事/本周故事配额已耗尽）。

### 5.253 `get_chat_notify_settings`

读取单个会话的通知设置（`account.getNotifySettings`）。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`{chat_id, muted, mute_until, muted_forever, show_previews, silent, sound: {type: default|none|local|ringtone, title?/data?/id?}, stories_muted, stories_hide_sender, stories_sound?}`
- 说明：请求 `account.getNotifySettings(inputNotifyPeer(peer))` 并将结果写入本地 `NotifySettings` 缓存；`muted` 为 `mute_until > now`；未静音时 `mute_until` 返回 0；静音且 `mute_until >= 2147483647` 时 `muted_forever` 为 true；服务端未返回 sound 时默认为 `{type: "default"}`。
- 错误：`chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Failed to load notification settings: <错误类型>`、`Loading notification settings timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 10 频道 `500000000000001`、讨论群 `500000000000002` 与账号 5 @SpamBot 均返回 `{muted: false, mute_until: 0, muted_forever: false, show_previews: true, silent: false, sound: {type: "default"}, stories_muted: false, stories_hide_sender: false}`。

### 5.254 `resolve_phone`

把手机号解析为 Telegram 用户（`contacts.resolvePhone`），只读。

- 参数：`phone`（必填；国际格式，可带或不带 `+`，空格、横线、括号会被去除；后端也兼容 `query` 别名）、`account_index`（可选）
- 返回：`{resolved: true, query, normalized_phone, peer_id, chat_id, type, title, name, username, about, verified, premium, bot, is_self, user_id, is_contact, phone}`（peer 字段与 `resolve_username` 相同；`normalized_phone` 为实际发给 Telegram 的纯数字）
- 说明：仅保留数字并去掉空格/`-`/`(`/`)`/`+` 后发送给 `contacts.resolvePhone`；返回的用户/会话写入本地缓存。
- 错误：`phone is required and must be a non-empty string.`、`Invalid phone number: <输入>`、`Failed to resolve phone: <错误类型>`（如 `PHONE_NOT_OCCUPIED`、`PHONE_NUMBER_INVALID`）、`Phone number not found: <输入>`、`Resolving phone timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 5 解析 `+1 555-0100`、账号 0 解析 `15555550100` 均返回账号 10 用户 `1000000010` "Test User 10"（`normalized_phone: "15555550100"`；`phone` 因对方手机号隐私为空）；`abc`/`+` 返回 `Invalid phone number: ...`；`19999999999` 返回 `Failed to resolve phone: PHONE_NOT_OCCUPIED`；缺少 `phone` 返回必填错误。

### 5.255 `get_peer_settings`

读取单个会话的操作栏/动作设置（`messages.getPeerSettings`），只读。

- 参数：`chat`（必填）、`account_index`（可选）
- 返回：`{chat_id, report_spam, add_contact, block_contact, share_contact, need_contacts_exception, report_geo, autoarchived, invite_members, request_chat_broadcast, business_bot_paused, business_bot_can_reply, spam, ...可选字段}`；可选字段仅在存在时返回：`geo_distance`、`request_chat_title`、`request_chat_date`、`business_bot_id`、`business_bot_manage_url`、`charge_paid_message_stars`、`phone_country`、`registration_month`、`name_change_date`、`photo_change_date`、`bot_inviter_id`、`bot_owner_id`。
- 错误：`chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Failed to load peer settings: <错误类型>`、`Loading peer settings timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 5 @SpamBot 返回 `need_contacts_exception: true`，其余布尔标志为 false；账号 10 频道 `500000000000001` 全部布尔标志为 false；未知会话与缺参错误已测。

### 5.256 `check_username`

检查用户名是否可用（当前账号用 `account.checkUsername`，传 `chat` 时用 `channels.checkUsername`），只读。

- 参数：`username`（必填；`@name`、原始用户名或 `t.me/name` 链接）、`chat`（可选，频道/超级群；不传则检查当前账号用户名）、`account_index`（可选）
- 返回：`{checked: true, available, username, target: "account"|"channel", chat_id?}`
- 说明：传 `chat` 时调用 `channels.checkUsername`，否则调用 `account.checkUsername`；`available` 为服务端布尔值（true 表示可用）。服务端认为非法/保留的用户名（如 `USERNAME_INVALID`）以错误返回；已被占用的普通用户名返回 `available: false`。
- 错误：`username is required and must be a non-empty string.`、`Invalid username: <输入>`、`chat must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`chat must be a channel or supergroup.`、`Check username failed: <错误类型>`（如 `USERNAME_INVALID`、`CHAT_ADMIN_REQUIRED`）、`Checking username timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 5 `test_channel_username` 返回 `{available: true, target: "account"}`；`durov`/`spambot` 返回 `available: false`；`telegram`/`ab` 返回 `Check username failed: USERNAME_INVALID`；频道 `500000000000001`（账号 10）检查 `test_channel_username` 返回 `{available: true, target: "channel", chat_id: "500000000000001"}`；@SpamBot 返回 `chat must be a channel or supergroup.`；`!!!` 返回 `Invalid username: !!!`。

### 5.257 `get_web_page_preview`

预览 URL 或包含链接的文本（`messages.getWebPagePreview`），只读。

- 参数：`url`（必填；URL 或包含链接的消息文本；后端也兼容 `text` 别名）、`account_index`（可选）
- 返回：`{url, found, ...}`；找到预览时包含 `id, page_url, display_url, type?, site_name?, title?, description?, author?, duration?, has_large_media?, embed_url?, embed_type?, photo_id?/photo_width?/photo_height?, document_id?/file_name?/size?/mime?`；`webPagePending` 返回 `pending: true` + `date`；`webPageEmpty` 返回 `empty: true`；`webPageNotModified` 返回 `not_modified: true`。
- 错误：`url is required and must be a non-empty string.`、`Get web page preview failed: <错误类型>`、`Loading web page preview timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 5 `https://telegram.org` 返回 `{found: true, title: "Telegram – a new era of messaging", site_name: "Telegram", description: "Fast. Secure. Powerful.", display_url: "telegram.org", type: "article", photo_id: "5829059142767808698", photo_width: 256, photo_height: 256}`；账号 0 `https://example.com` 返回 `{found: false, empty: true, page_url: "https://example.com/"}`；`no link here` 返回 `{found: false}`；缺 `url` 返回必填错误。

### 5.258 `get_bot_info`

读取机器人信息（`bots.getBotInfo` + `users.getFullUser` 回退），只读。

- 参数：`chat`（必填，机器人私聊 id 或 `@username`）、`lang_code`（可选字符串，默认空）、`account_index`（可选）
- 返回：`{chat_id, user_id, title, name, username, verified, premium, bot: true, about, description, commands: [{command, description, ephemeral?}], count, menu_button: {type, text, url}, privacy_policy_url, has_preview_medias, description_photo_id?, description_document_id?, lang_code, bots_info_error?}`
- 说明：先请求 `users.getFullUser` 并把 `bot_info` 写入本地用户；再以 `f_bot` 和 `lang_code` 请求 `bots.getBotInfo`；普通用户账号调 `bots.getBotInfo` 会返回 `BOT_INVALID`，此时回退到 full user 的 bot_info（`about` 取用户信息，`description`/`commands`/`menu_button`/`privacy_policy_url`/媒体 id 取 bot_info）并带 `bots_info_error`。
- 错误：`chat is required and must be a non-empty string.`、`lang_code must be a string.`、`Chat not found in the loaded chat list: ...`、`Chat is not a bot: <chat>`、`Get bot info failed: <错误类型>`、`Loading bot info timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 5 @SpamBot 返回 description "Hello! I’m Telegram’s official Spam Info Bot..."、`commands: [{command: "start", description: "check your account’s status"}]`、`menu_button: {type: "default", text: "", url: ""}`、`bots_info_error: "BOT_INVALID"`；`lang_code: "zh-hans"` 也返回回退信息；chat `777000` 返回 `Chat is not a bot: 777000`；未知/缺少 chat 错误已测。

### 5.259 `get_channel_recommendations`

获取推荐/相似频道（`channels.getChannelRecommendations`），只读。

- 参数：`chat`（可选，频道/超级群；不传返回全局推荐）、`account_index`（可选）
- 返回：`{chat_id?, recommendations: [{chat_id, type, title, username, members_count?, about, verified, premium, broadcast, megagroup, forum, is_public, am_in, am_creator}], count, total}`
- 错误：`chat must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`chat must be a channel or supergroup.`、`Get channel recommendations failed: <错误类型>`（如 `PREMIUM_ACCOUNT_REQUIRED`）、`Loading channel recommendations timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 10 频道 `500000000000001` 与账号 0 全局均返回 `{count: 0, total: 0, recommendations: []}`（非 Premium 账号未报 Premium 错误）；@SpamBot 返回 `chat must be a channel or supergroup.`；非字符串 `chat` 与未知会话错误已测；非空推荐列表未实测。

### 5.260 `get_available_effects`

获取可用消息特效列表（`messages.getAvailableEffects`），只读。

- 参数：`hash`（可选整数，默认 0，缓存 hash）、`account_index`（可选）
- 返回：`{hash, effects: [{id, emoticon, premium_required, effect_sticker_id, static_icon_id?, effect_animation_id?}], count, not_modified?}`
- 说明：请求 `messages.getAvailableEffects(hash)`，把返回的特效文档写入本地缓存；`id` 即发送工具 `effect` 参数可用的值；`messages.availableEffectsNotModified` 返回 `not_modified: true`。
- 错误：`Get available effects failed: <错误类型>`、`Loading available effects timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 5 与账号 10 均返回 `count: 697` 个特效，首项为 `{id: "5107584321108051014", emoticon: "👍", premium_required: false, effect_sticker_id: "5181593617004757506", static_icon_id: "4988077362902991652", effect_animation_id: "5107584321108051014"}`；`hash: "abc"` 返回 `hash must be an integer`。

### 5.261 `send_story_to_chat`

把故事作为媒体发送到会话（`messages.sendMedia` + `inputMediaStory`），即故事提及/回复。

- 参数：`chat`（必填，目标会话）、`story_chat`（必填，故事所属会话 id 或 `@username`）、`story_id`（必填）、`caption`（可选，支持 `parse_mode`/`entities`）、`reply_to_id`、`silent`、`schedule_date`、`noforwards`、`invert_media`、`send_as`、`effect`、`account_index`
- 返回：`{chat_id, sent: true, kind: "story", story_chat_id, story_id, send_id?, message_id?, scheduled?, schedule_date?}`；12 秒内未确认时返回 `{chat_id, sent: false, queued: true, confirmed: false, kind: "story", story_chat_id, story_id, ...}`。
- 说明：从已加载会话列表解析两个会话，构建 `Api::SendAction` + `Api::PrepareSendMedia`，媒体为 `MTP_inputMediaStory(storyPeer->input(), story_id)`，支持富文本 caption 实体与全部通用发送选项；使用 `SendTracker`（`kind: "story"`）。
- 错误：`chat is required and must be a non-empty string.`、`story_chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Story chat not found in the loaded chat list: ...`、`caption must be a string.`、`caption is too long ...`、`Send failed: <错误类型>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22，账号 9/10）：缺 `story_chat` 返回 `story_chat is required and must be a non-empty string.`；`story_id=0` 返回 `story_id must be an integer in range 1..2147483647`；未知故事返回 `Send failed: STORIES_NEVER_CREATED`（频道故事）/`Send failed: STORY_ID_INVALID`（用户故事）；未知 `story_chat` 返回 `Story chat not found in the loaded chat list: 999999999`；用账号 9 临时发布联系人可见故事（`story_id=3`）调用返回 `Send failed: STORY_PUBLIC_MISSING`（联系人可见故事不能作为故事媒体发送），临时故事已删除；公开故事成功发送路径因账号 9 随后本周故事配额耗尽未实测。

### 5.262 `transcribe_voice`

语音/圆视频消息转文字（`messages.transcribeAudio`）。

- 参数：`chat`（必填）、`message_id`（必填，语音/圆视频消息 id）、`account_index`（可选）
- 返回：`{chat_id, message_id, pending, transcription_id, text, trial_remains_num?, trial_remains_until_date?}`
- 说明：`pending: true` 表示服务端仍在转写，可稍后再次调用查询结果；`transcription_id` 为十进制字符串；`trial_remains_num`/`trial_remains_until_date` 仅在服务端返回时附带。
- 错误：`chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Transcribe voice failed: <错误类型>`（如 `MSG_VOICE_TOO_LONG`）、`Transcribing voice message timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：在测试群发送 2 秒 OGG 语音消息（message_id 19）后调用返回 `Transcribe voice failed: PREMIUM_ACCOUNT_REQUIRED`（所有测试账号均非 Premium，成功转写路径未实测）；不存在消息返回 `Transcribe voice failed: MSG_ID_INVALID`；缺 `message_id` 返回 `message_id must be an integer in range 1..2147483647`。

### 5.263 `get_admined_public_channels`

列出当前账号拥有/管理的公开频道和超级群（`channels.getAdminedPublicChannels`），只读。

- 参数：`by_location`（可选 bool，默认 false，TL `by_location`）、`check_limit`（可选 bool，默认 false，TL `check_limit`）、`account_index`（可选）
- 返回：`{channels: [{chat_id, type, title, username, members_count?, about, verified, premium, broadcast, megagroup, forum, is_public, am_in, am_creator, usernames}], count, total}`
- 错误：`by_location must be a boolean`、`check_limit must be a boolean`、`Get admined public channels failed: <错误类型>`、`Loading admined public channels timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 0/5/10 无公开频道时返回 `{channels: [], count: 0, total: 0}`；创建临时公开频道并设置用户名 `test_channel_username` 后返回 `{channels: [{chat_id: "500000000000004", title: "Test Public Channel 10", username: "test_channel_username", usernames: ["test_channel_username"], members_count: 1, broadcast: true, megagroup: false, is_public: true, am_in: true, am_creator: true, ...}], count: 1, total: 1}`，临时频道已删除；`by_location: true, check_limit: true` 实测返回空列表（服务端行为）；`by_location: "yes"` 返回 `by_location must be a boolean`。

### 5.264 `report_messages`

向 Telegram 审核举报一条或多条消息（`messages.report`），写操作。

- 参数：`chat`（必填）、`message_ids`（必填，1–100 个正整数）、`option`（可选，base64 字符串；首次调用省略以获取选项列表，之后传回 `choose_option` 返回的 `option`）、`comment`（可选字符串）、`account_index`（可选）
- 返回：`{chat_id, message_ids, result, ...}`：`result: "choose_option"` 时含 `title` 与 `options: [{option (base64), text}]`；`result: "add_comment"` 时含 `optional` 与 `option (base64)`；`result: "reported"` 时含 `reported: true`。
- 错误：`chat is required and must be a non-empty string.`、`message_ids is required and must be an array of positive integers.`、`message_ids must contain between 1 and 100 ids.`、`message_ids must contain positive integers.`、`option must be a string.`、`comment must be a string.`、`comment is too long ...`、`Chat not found in the loaded chat list: ...`、`Report failed: <错误类型>`、`Reporting messages timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22）：按用户要求未做 report 相关实机调用，仅完成 mock 测试与编译检查。

### 5.265 `report_spam`

举报会话/用户或频道消息为垃圾信息。不传 `message_ids` 时调用 `messages.reportSpam(peer)`；传 `message_ids` 时要求 `chat` 为频道/超级群且提供 `sender`，调用 `channels.reportSpam(channel, sender, ids)`。

- 参数：`chat`（必填）、`sender`（可选，用户 id 或 `@username`，传 `message_ids` 时必填）、`message_ids`（可选，1–100 个正整数，频道消息举报）、`account_index`（可选）
- 返回：`{chat_id, mode, reported}`（`mode: "messages"` 或 `"channel"`）；频道模式另含 `sender_id` 与 `message_ids`。
- 错误：`chat is required and must be a non-empty string.`、`chat must be a channel or supergroup when message_ids are provided.`、`sender is required when message_ids are provided.`、`Sender chat not found in the loaded chat list: ...`、`sender must be a user.`、`Chat not found in the loaded chat list: ...`、`Report spam failed: <错误类型>`、`Reporting spam timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22）：按用户要求未做 report 相关实机调用，仅完成 mock 测试与编译检查。

### 5.266 `send_external_media`

通过远程 URL 发送图片或文档（`messages.sendMedia` + `inputMediaPhotoExternal` / `inputMediaDocumentExternal`）。

- 参数：`chat`（必填）、`url`（必填，http:// 或 https://）、`kind`（可选，`photo` 默认 / `document`）、`caption`（可选，支持 `parse_mode`/`entities`）、`spoiler`、`ttl_seconds`、`reply_to_id`、`silent`、`schedule_date`、`noforwards`、`invert_media`、`send_as`、`effect`、`account_index`
- 返回：`{chat_id, sent: true, kind, send_id?, message_id?, scheduled?, schedule_date?}`；12 秒未确认返回 `{chat_id, sent: false, queued: true, confirmed: false, kind, ...}`。
- 说明：使用 `SendTracker`（kind 为 `photo` / `document`）；`ttl_seconds > 0` 设置 TL `ttl_seconds` 标志；`spoiler` 写入媒体 flags。
- 错误：`chat is required and must be a non-empty string.`、`url is required and must be a non-empty string.`、`url must start with http:// or https://.`、`kind must be "photo" or "document".`、`caption must be a string.`、`caption is too long ...`、`Chat not found in the loaded chat list: ...`、`Send failed: <错误类型>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22，账号 10 测试群）：`https://telegram.org/img/t_logo.png` 作为 `kind: "photo"`（caption "MCP external photo"）和 `kind: "document"`（caption "MCP external doc" + `spoiler` + `noforwards`）均返回 `{sent: true, kind: ...}`，消息成功落地（message_id 14/15，`has_media: true`）；缺 `url`、`ftp://` URL、非法 `kind`（`video`/数字）返回对应校验错误；测试消息已删除。

### 5.267 `send_live_location`

发送实时位置（`messages.sendMedia` + `inputMediaGeoLive`）。

- 参数：`chat`、`latitude`（-90..90）、`longitude`（-180..180）必填；`period`（可选，60–86400 秒，默认 900）、`heading`（可选，0–359）、`proximity_notification_radius`（可选，0–100000 米）、`reply_to_id`、`silent`、`schedule_date`、`noforwards`、`send_as`、`effect`、`account_index`
- 返回：`{chat_id, sent: true, kind: "geo_live", period, heading?, proximity_notification_radius?, send_id?, message_id?, scheduled?, schedule_date?}`；12 秒未确认返回 `{chat_id, sent: false, queued: true, confirmed: false, kind: "geo_live", period, ...}`。
- 说明：使用 `SendTracker`（kind 为 `geo_live`）。
- 错误：`chat is required and must be a non-empty string.`、`latitude and longitude are required numbers.`、`Chat not found in the loaded chat list: ...`、`Send failed: <错误类型>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22，账号 10 测试群）：`latitude=55.7558, longitude=37.6173, period=60, heading=90, proximity_notification_radius=500, noforwards=true` 返回 `{sent: true, kind: "geo_live", period: 60, heading: 90, proximity_notification_radius: 500}`，消息成功落地（message_id 16，`get_media_info` 返回 `media.type: "location"`）；缺经纬度、`period=10`、`latitude=95` 返回对应校验错误。

### 5.268 `stop_live_location`

停止之前发送的实时位置（`messages.editMessage` + `inputMediaGeoLive(stopped=true)`）。

- 参数：`chat`、`message_id` 必填；`latitude`/`longitude`（可选，同时提供时作为 `inputGeoPoint`，否则发送空 `inputGeoPointEmpty`）、`account_index`（可选）
- 返回：`{chat_id, message_id, stopped: true}`
- 错误：`chat is required and must be a non-empty string.`、`message_id must be an integer in range 1..2147483647`、`latitude and longitude must be provided together as numbers.`、`Chat not found in the loaded chat list: ...`、`Stop live location failed: <错误类型>`、`Stopping live location timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22，账号 10 测试群）：对刚发送的实时位置消息（message_id 17/18）调用返回 `{chat_id, message_id, stopped: true}`，分别验证了传经纬度与不传经纬度（发送 `inputGeoPointEmpty`）两条路径；超时的旧消息（message_id 16）返回 `Stop live location failed: MESSAGE_EDIT_TIME_EXPIRED`；不存在消息返回 `MESSAGE_ID_INVALID`；缺/零 `message_id` 返回 `message_id must be an integer in range 1..2147483647`（修复了 `ParseInt` 缺省值导致 0 被接受并触发 `_type != 0` 崩溃的问题）；经纬度只传一个返回 `latitude and longitude must be provided together as numbers.`。

### 5.269 `set_chat_notify_settings`

更新单个会话的通知设置（`account.updateNotifySettings`）。先 `account.getNotifySettings` 读取当前设置并合并参数，再提交，最后重新读取并刷新本地缓存。

- 参数：`chat`（必填）、`show_previews?`（bool）、`silent?`（bool）、`mute_until?`（0..2147483647，Unix 时间戳；0=取消静音，2147483647=永久）、`sound?`（`"default"`/`"none"` 或对象 `{type: default|none|local|ringtone, title?, data?, id?}`）、`stories_muted?`、`stories_hide_sender?`、`stories_sound?`、`account_index?`
- 返回：`{updated: true, ...与 get_chat_notify_settings 相同的刷新后状态字段}`；刷新失败时返回 `{updated: true, chat_id, state_refresh_error}`
- 错误：`chat is required and must be a non-empty string.`、`sound must be "default", "none" or an object with type.`、`local sound requires a non-empty data string.`、`ringtone sound requires a positive id.`、`sound.type must be one of: default, none, local, ringtone.`、`Chat not found in the loaded chat list: ...`、`Failed to load notification settings: <TYPE>`、`Update notification settings failed: <TYPE>`、`Updating notification settings timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22，账号 10 测试群 `500000000000002`）：`set_chat_notify_settings(show_previews=false, mute_until=1797960000, sound="none", stories_muted=true, stories_hide_sender=true)` 返回 `{updated: true, muted: true, mute_until: 1797960000, show_previews: false, sound: {type: "none"}, stories_muted: true, stories_hide_sender: true, ...}`，随后 `get_chat_notify_settings` 一致；恢复默认（`show_previews=true, silent=false, mute_until=0, sound="default", stories_muted=false, stories_hide_sender=false`）后状态恢复。`silent=true` 实测服务端返回 `silent: false`（服务端未保留该字段）。校验错误 `sound.type must be one of: default, none, local, ringtone.`、`mute_until must be an integer`、`local sound requires a non-empty data string.` 已测；修复了校验路径在 `std::move(done)` 后调用空 `done` 导致崩溃的问题。

### 5.270 `get_faved_stickers`

列出收藏贴纸（`messages.getFavedStickers`），只读。

- 参数：`limit?`（1–200，默认 50）、`offset?`（默认 0）、`account_index?`
- 返回：`{stickers: [{index, document_id, emoji?, format?, width?, height?}], count, total, packs: [{emoticon, documents}], hash, offset, limit, not_modified?}`
- 错误：`limit must be an integer in range 1..200`、`offset must be an integer in range 0..1000000`、`Failed to load faved stickers: <TYPE>`、`Loading faved stickers timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：初始返回 `{stickers: [], count: 0, total: 0, packs: [], hash: "0"}`；收藏 `HotCherry` 贴纸（document_id `1391391008142393345`）后返回 1 条贴纸与 2 个 packs；取消收藏后恢复为空。

### 5.271 `get_recent_stickers`

列出最近使用的贴纸（`messages.getRecentStickers`），只读。

- 参数：`limit?`（1–200，默认 50）、`offset?`（默认 0）、`attached?`（bool，默认 false，TL `attached`）、`account_index?`
- 返回：`{stickers, dates?, count, total, packs, hash, offset, limit, attached, not_modified?}`
- 错误：`limit/offset/attached` 校验、`Failed to load recent stickers: <TYPE>`、`Loading recent stickers timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：初始返回 `{stickers: [], dates: [], count: 0, total: 0, packs: [], hash: "0", attached: false}`。

### 5.272 `fave_sticker`

收藏/取消收藏贴纸（`messages.faveSticker`）。

- 参数：`document_id`（必填，缓存中的贴纸文档 id）、`unfave?`（bool，默认 false）、`account_index?`
- 返回：`{updated: true, document_id, faved, toggled}`（取消收藏时刷新本地收藏列表）
- 错误：`document_id must be a positive integer or numeric string.`、`Document not found in local cache: <id>`、`Document is not a sticker: <id>`、`Fave sticker failed: <TYPE>`、`Faving sticker timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：`fave_sticker(document_id="1391391008142393345")` 返回 `{updated: true, faved: true, toggled: true}`，`get_faved_stickers` 可见该贴纸；`unfave: true` 后恢复为空。

### 5.273 `toggle_sticker_set`

安装/卸载/归档/取消归档贴纸包（`messages.toggleStickerSets`）。

- 参数：`set`（必填，短名或已缓存的数字 id）、`uninstall?`、`archive?`、`unarchive?`（三者最多一个为 true；全不传表示安装）、`account_index?`
- 返回：`{updated: true, set, action: "install"|"uninstall"|"archive"|"unarchive", toggled}`
- 错误：`set is required and must be a non-empty string.`、`Provide only one of uninstall, archive or unarchive.`、`Sticker set not found in local cache: <id>. Call get_sticker_set first.`、`Toggle sticker set failed: <TYPE>`、`Toggling sticker set timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：`toggle_sticker_set(set="HotCherry", archive=true)` 与 `unarchive=true` 均返回 `{updated: true, action: "archive"/"unarchive", toggled: true}`；同时传 archive+unarchive 返回 `Provide only one of uninstall, archive or unarchive.`；不存在集合返回 `Toggle sticker set failed: STICKERSET_INVALID`。

### 5.274 `save_gif`

保存/取消保存 GIF（`messages.saveGif`）。

- 参数：`document_id`（必填，缓存中的 GIF 文档 id）、`unsave?`（bool，默认 false）、`account_index?`
- 返回：`{updated: true, document_id, saved, toggled}`
- 错误：`document_id must be a positive integer or numeric string.`、`Document not found in local cache: <id>`、`Document is not a GIF: <id>`、`Save GIF failed: <TYPE>`、`Saving GIF timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：对 @gif 发出的动画（document_id `5849514791638402784`）`save_gif` 返回 `{updated: true, saved: true, toggled: true}`，`get_saved_gifs` 可见；`unsave: true` 后恢复为空；非 GIF 文档返回 `Document is not a GIF: 1`。

### 5.275 `get_inline_bot_results`

查询内联机器人结果（`messages.getInlineBotResults`），只读。

- 参数：`bot`（必填，`@username` 或已缓存会话 id；未缓存时按用户名解析）、`query?`（字符串，可为空）、`offset?`（字符串，分页）、`chat?`（可选上下文会话，默认当前账号）、`account_index?`
- 返回：`{bot_id, bot_username, query, offset, chat_id?, query_id, gallery, cache_time, next_offset?, switch_pm?: {text, start_param}, switch_webview?: {text, url}, results: [{id, type, title?, description?, url?, thumb?, content?, photo_id?, document_id?, send_message: {type, message?, ...}}], count, users}`
- 错误：`bot is required and must be a non-empty string.`、`query is required and must be a string.`、`offset must be a string.`、`Chat not found in the loaded chat list: ...`、`Bot not found in the loaded chat list: ...`、`Chat is not a bot: <bot>`、`Failed to resolve username: <TYPE>`、`Get inline bot results failed: <TYPE>`、`Loading inline bot results timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`get_inline_bot_results(bot="@gif", query="hello")` 解析到 bot `140267078` (@gif)，返回 50 条结果（`query_id: "7933501941256135180"`、`next_offset: "50"`、`gallery: true`，首项 `type: "gif"`、`document_id: "5849514791638402784"`、`send_message.type: "media_auto"`）；缺 `bot`、`query` 非字符串错误已测。

### 5.276 `send_inline_bot_result`

发送内联机器人结果到会话（`messages.sendInlineBotResult`）。

- 参数：`chat`、`query_id`、`result_id` 必填（后两者来自 `get_inline_bot_results`）；`reply_to_id?`、`silent?`、`schedule_date?`、`hide_via?`、`send_as?`、`account_index?`
- 返回：`{chat_id, sent: true, kind: "inline", query_id, result_id, send_id?, message_id?, scheduled?, schedule_date?}`；12 秒未确认返回 queued 变体。
- 错误：`chat is required and must be a non-empty string.`、`query_id must be a positive integer or numeric string.`、`result_id is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Send failed: <TYPE>`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22，账号 10）：用上述 `query_id` 与首个 `result_id` 调用返回 `{sent: true, kind: "inline", query_id: "7933501941256135180", result_id: "gif5849514791638402784"}`，测试群落地为动画消息（message_id 31，已删除）。

### 5.277 `get_left_channels`

列出已退出的频道/超级群（`channels.getLeftChannels`），只读。

- 参数：`offset?`（默认 0）、`account_index?`
- 返回：`{channels: [...], count, total, offset, takeout: true, finish_error?}`
- 说明：按 tdesktop 导出流程建立临时 takeout 会话：在导出 DC（`ShiftDcId(0, kExportDcShift)`）调用 `account.initTakeoutSession(message_megagroups|message_channels)` 取得 `takeout_id`，再用 `invokeWithTakeout` 包裹 `channels.getLeftChannels(offset)`，结束后调用 `invokeWithTakeout(account.finishTakeoutSession(success))`；请求失败或超时也会补发 `finishTakeoutSession(flags=0)` 结束会话。成功响应带 `takeout: true`；finish 失败时附带 `finish_error`。
- 错误：`offset` 校验、`Get left channels failed: <TYPE>`（如 `TAKEOUT_INIT_DELAY_86400`：同一账号 24 小时内只能初始化一次 takeout 会话，服务端返回剩余秒数）、`Loading left channels timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-23，v0.56.0）：账号 0 返回 `{channels: [], count: 0, total: 0, offset: 0, takeout: true}`（takeout 流程成功）；账号 10 因近期已初始化过 takeout 会话返回 `Get left channels failed: TAKEOUT_INIT_DELAY_86357`（约 24 小时冷却，冷却结束前无法再次初始化）。之后账号 10 冷却到期：第 1 次调用成功（`takeout: true` 空列表），紧接着第 2 次立即重试又返回 `Get left channels failed: TAKEOUT_INIT_DELAY_85486`，说明每次成功初始化 takeout 后同一账号会重新进入约 24 小时冷却。随后账号 0 也成功调用一次（控制台 live 验证，之后同样进入约 24 小时冷却）。

### 5.278 `get_contact_statuses`

批量读取联系人在线状态（`contacts.getStatuses`），只读。

- 参数：`account_index?`
- 返回：`{statuses: [{user_id, name?, username?, status: "online"|"offline"|"recently"|"last_week"|"last_month"|"empty", expires?, was_online?, by_me?}], count}`
- 错误：`Get contact statuses failed: <TYPE>`、`Loading contact statuses timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 2 个联系人 `contact-2`（user_id 1000000012，`offline`，`was_online`）与 `contact-1`（1000000011，`offline`）。

### 5.279 `get_top_reactions`

获取热门反应（`messages.getTopReactions`），只读。

- 参数：`limit?`（1–100，默认 100）、`account_index?`
- 返回：`{reactions: [{type: "emoji"|"custom_emoji"|"paid"|"empty", emoji?, custom_emoji_id?}], count, hash, not_modified?}`
- 错误：`limit` 校验、`Get top reactions failed: <TYPE>`、`Loading top reactions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`limit=20` 返回 20 个热门反应（❤/👍/👎/🔥/🥰...），`hash: "2129208310029305052"`。

### 5.280 `get_recent_reactions`

获取最近使用的反应（`messages.getRecentReactions`），只读。

- 参数：`limit?`（1–100，默认 100）、`account_index?`
- 返回：`{reactions: [{type, emoji?, custom_emoji_id?}], count, hash, not_modified?}`
- 错误：`limit` 校验、`Get recent reactions failed: <TYPE>`、`Loading recent reactions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：初始返回 `{reactions: [], count: 0, hash: "0"}`。

### 5.281 `set_default_reaction`

设置默认反应（`messages.setDefaultReaction`）。

- 参数：`emoji?` 或 `custom_emoji_id?` 二选一（不能同时传）、`account_index?`
- 返回：`{updated: true, emoji?/custom_emoji_id?, toggled}`
- 错误：`Provide either emoji or custom_emoji_id, not both.`、`emoji or custom_emoji_id is required.`、`emoji must be a non-empty string.`、`custom_emoji_id must be a positive integer or numeric string.`、`Set default reaction failed: <TYPE>`、`Setting default reaction timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：`emoji="👍"` 返回 `{updated: true, emoji: "👍", toggled: true}`；同时传 emoji+custom_emoji_id、都缺返回对应错误。

### 5.282 `clear_recent_reactions`

清空最近使用的反应（`messages.clearRecentReactions`）。

- 参数：`account_index?`
- 返回：`{cleared: true, toggled}`
- 错误：`Clear recent reactions failed: <TYPE>`、`Clearing recent reactions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：返回 `{cleared: true, toggled: true}`，随后 `get_recent_reactions` 为空。

### 5.283 `get_reactions_notify_settings`

读取反应通知设置（`account.getReactionsNotifySettings`），只读。

- 参数：`account_index?`
- 返回：`{messages_notify_from: "contacts"|"all"|"none", stories_notify_from, poll_votes_notify_from, show_previews, sound: {type, title?, data?, id?}}`
- 错误：`Get reactions notify settings failed: <TYPE>`、`Loading reactions notify settings timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{messages_notify_from: "contacts", stories_notify_from: "contacts", poll_votes_notify_from: "contacts", show_previews: true, sound: {type: "local", title: "default", data: "default"}}`。

### 5.284 `set_reactions_notify_settings`

更新反应通知设置（`account.setReactionsNotifySettings`）。先读取当前设置并合并参数后提交。

- 参数：`messages_notify_from?`、`stories_notify_from?`、`poll_votes_notify_from?`（`contacts`/`all`/`none`）、`show_previews?`（bool）、`sound?`（`"default"`/`"none"` 或对象）、`account_index?`
- 返回：`{updated: true, messages_notify_from, stories_notify_from, poll_votes_notify_from, show_previews, sound}`
- 错误：`messages_notify_from must be one of: contacts, all, none.`、`show_previews must be a boolean`、`sound` 校验、`Failed to load reactions notify settings: <TYPE>`、`Update reactions notify settings failed: <TYPE>`、`Updating reactions notify settings timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：设置 `messages_notify_from="all", show_previews=false, sound="none"` 返回更新后的设置并生效；恢复 `contacts/contacts/contacts/show_previews=true/sound="default"` 后恢复；非法值返回 `messages_notify_from must be one of: contacts, all, none.`。

### 5.285 `get_emoji_status`

读取当前账号或指定会话的 Emoji 状态与可用状态列表（`account.getDefaultEmojiStatuses` / `getRecentEmojiStatuses` / `getChannelDefaultEmojiStatuses` / `getCollectibleEmojiStatuses`），只读。

- 参数：`scope?`（`default` 默认 / `recent` / `channel_default` / `collectible`）、`chat?`（可选，省略读取当前账号）、`account_index?`
- 返回：`{scope, user_id?/chat_id?, has_status, document_id?, collectible_id?, title?, statuses: [{document_id?, collectible_id?, title?, slug?, pattern_document_id?, until?, empty?}], count, hash, not_modified?}`
- 错误：`scope must be one of: default, recent, channel_default, collectible.`、`chat must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Get emoji status failed: <TYPE>`、`Loading emoji statuses timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{user_id: "1000000010", has_status: false, count: 186, hash: "9681391884680236818", statuses: [{document_id: "5413694143601842851"}, ...]}`（修复了状态对象序列化为空的问题）；频道 `500000000000001` 返回 `chat_id` 与相同状态列表。

### 5.286 `set_emoji_status`

设置/清除账号或频道的 Emoji 状态（`account.updateEmojiStatus` / `channels.updateEmojiStatus`）。

- 参数：`document_id?`（省略或 0 表示清除）、`until?`（0..2147483647，0=永久）、`chat?`（可选频道/超级群，省略为当前账号）、`account_index?`
- 返回：`{updated: true, target: "account"|"channel", user_id?/chat_id?, document_id, until, cleared}`
- 错误：`document_id must be a non-negative integer or numeric string.`、`chat must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`chat must be a channel or supergroup.`、`Set emoji status failed: <TYPE>`（如 `PREMIUM_ACCOUNT_REQUIRED`）、`Setting emoji status timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：`document_id=0` 返回 `{updated: true, cleared: true, target: "account", user_id: "1000000010"}`；非法文档返回 `Set emoji status failed: DOCUMENT_INVALID`（账号与频道）；非频道会话返回 `chat must be a channel or supergroup.`；`document_id="abc"` 返回校验错误（成功设置需 Premium/有效状态文档，未实测）。

### 5.287 `get_search_results_calendar`

获取会话搜索结果日历分段（`messages.getSearchResultsCalendar`），只读。

- 参数：`chat`（必填）、`filter?`（同 `search_messages`，默认 all）、`offset_id?`、`offset_date?`、`account_index?`
- 返回：`{chat_id, filter, offset_id, offset_date, inexact, count, min_date, min_msg_id, offset_id_offset?, periods: [{date, min_msg_id, max_msg_id, count}], messages, messages_count}`
- 错误：`chat is required and must be a non-empty string.`、`Unsupported filter: ...`、`Chat not found in the loaded chat list: ...`、`Get search results calendar failed: <TYPE>`、`Loading search results calendar timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10 测试群）：`filter="all"` 返回 `Get search results calendar failed: FILTER_NOT_SUPPORTED`（服务端不支持空过滤器）；`filter="photo"` 返回 `{count: 5, min_date: 1797892891, min_msg_id: 6, periods: [{date: 1797868800, min_msg_id: 20, max_msg_id: 28, count: 5}], messages: [message_id 20], messages_count: 1}`；非法 filter 返回 `Unsupported filter: bogus...`。

### 5.288 `get_search_results_positions`

获取会话搜索结果位置列表（`messages.getSearchResultsPositions`），只读。

- 参数：`chat`（必填）、`filter?`、`offset_id?`、`limit?`（1–100，默认 100）、`account_index?`
- 返回：`{chat_id, filter, offset_id, limit, count, positions: [{msg_id, date, offset}], positions_count}`
- 错误：`chat`/`filter`/`limit` 校验、`Unsupported filter: ...`、`Chat not found in the loaded chat list: ...`、`Get search results positions failed: <TYPE>`、`Loading search results positions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10 测试群）：`filter="all", limit=5` 返回 `count: 16`、16 条 `positions: [{msg_id, date, offset}]`（`positions_count: 16`）。

### 5.289 `get_message_edit_data`

检查消息是否可编辑以及 caption 是否可编辑（`messages.getMessageEditData`），只读。

- 参数：`chat`、`message_id`（必填）、`account_index?`
- 返回：`{chat_id, message_id, caption}`
- 错误：`chat is required and must be a non-empty string.`、`message_id must be an integer in range 1..2147483647`、`Chat not found in the loaded chat list: ...`、`Get message edit data failed: <TYPE>`、`Loading message edit data timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10 测试群）：对测试消息（message_id 30）返回 `{caption: false}`；缺 `message_id` 返回范围错误。

### 5.290 `get_outbox_read_date`

读取私聊中自己发出消息的已读时间（`messages.getOutboxReadDate`），只读。

- 参数：`chat`、`message_id`（必填）、`account_index?`
- 返回：`{chat_id, message_id, date}`
- 错误：`chat`/`message_id` 校验、`Chat not found in the loaded chat list: ...`、`Get outbox read date failed: <TYPE>`（如 `USER_PRIVACY_RESTRICTED`、`MESSAGE_TOO_OLD`）、`Loading outbox read date timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：对旧私聊消息返回 `Get outbox read date failed: MESSAGE_TOO_OLD`；对群消息返回 `PEER_ID_INVALID`（仅支持私聊）。

### 5.291 `get_admined_bots`

列出当前账号创建/管理的机器人（`bots.getAdminedBots`），只读。

- 参数：`account_index?`
- 返回：`{bots: [{user_id, name, username, phone, is_contact, bot, verified, premium, is_self}], count}`
- 错误：`Get admined bots failed: <TYPE>`、`Loading admined bots timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{bots: [], count: 0}`。

### 5.292 `get_chats_to_send_story`

列出可发布故事的频道/会话（`stories.getChatsToSend`），只读。

- 参数：`account_index?`
- 返回：`{channels: [...], count, total}`
- 错误：`Get story chats failed: <TYPE>`、`Loading story chats timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 2 个频道/群（`Test Discussion Group 10`、`Test Discussion Channel 10`，`count: 2`）。

### 5.293 `report_reaction`

举报群/频道内某条消息上的反应（`messages.reportReaction`）。

- 参数：`chat`、`message_id`、`sender`（必填，反应作者用户 id 或 `@username`）、`account_index?`
- 返回：`{chat_id, message_id, sender_id, reported}`
- 错误：`chat is required and must be a non-empty string.`、`message_id must be an integer in range 1..2147483647`、`sender is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Sender chat not found in the loaded chat list: ...`、`Report reaction failed: <TYPE>`、`Reporting reaction timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实机验证：按要求不测试 report 相关（仅 mock 与编译验证）。

### 5.294 `search_sticker_sets`

按名称搜索贴纸包（`messages.searchStickerSets`），只读。

- 参数：`query`（必填非空）、`exclude_featured?`（bool，默认 false，TL `exclude_featured`）、`limit?`（1–200，默认 50）、`offset?`（默认 0）、`stickers_per_set?`（0–200，默认 0；`covers` 始终返回）、`account_index?`
- 返回：`{query, exclude_featured, sets: [{set_id, access_hash, title, short_name, count, installed, archived, official, masks, emoji, creator, special, not_loaded, install_date?, stickers_loaded, stickers?, covers, featured, unread}], count, total, hash, offset, limit, stickers_per_set, not_modified?}`
- 错误：`query is required and must be a non-empty string.`、`exclude_featured must be a boolean`、`limit/offset/stickers_per_set` 校验、`Search sticker sets failed: <TYPE>`、`Searching sticker sets timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`search_sticker_sets(query="Hot", limit=5, stickers_per_set=1)` 返回 5 个贴纸包（首项 `Hot_grandpa`，含 `covers` 5 个、`not_loaded: true`、`hash: "4731436694479710172"`）；`query="cats", exclude_featured=true, limit=3` 返回 3 个包；空/缺 `query` 返回 `query is required and must be a non-empty string.`。

### 5.295 `get_featured_stickers`

列出官方推荐贴纸包（`messages.getFeaturedStickers`），只读；同时刷新本地推荐贴纸缓存。

- 参数：`limit?`（1–200，默认 50）、`offset?`（默认 0）、`stickers_per_set?`（0–200，默认 0）、`account_index?`
- 返回：`{sets: [...同 search_sticker_sets 的 set 结构...], count, total, count_total, hash, premium, unread: [set_id 字符串], offset, limit, stickers_per_set, not_modified?}`
- 错误：`limit/offset/stickers_per_set` 校验、`Get featured stickers failed: <TYPE>`、`Loading featured stickers timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`limit=3, stickers_per_set=1` 返回 `{count: 3, count_total: 232, premium: true, hash: "15423874357095666506", sets: [UtyaDuck, HotCherry, ...], unread: []}`，`offset=2` 分页返回后续贴纸包；本地推荐贴纸缓存同步刷新。

### 5.296 `save_recent_sticker`

把贴纸加入/移出“最近使用”（`messages.saveRecentSticker`）。

- 参数：`document_id`（必填，缓存中的贴纸文档 id）、`unsave?`（bool，默认 false）、`attached?`（bool，默认 false，TL `attached`）、`account_index?`
- 返回：`{updated: true, document_id, recent, attached, toggled}`（`unsave=true` 成功后会同步从本地最近贴纸集合移除）
- 错误：`document_id must be a positive integer or numeric string.`、`Document not found in local cache: <id>`、`Document is not a sticker: <id>`、`Save recent sticker failed: <TYPE>`、`Saving recent sticker timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：`save_recent_sticker(document_id="1391391008142393345")` 返回 `{updated: true, recent: true, toggled: true}`，`get_recent_stickers` 返回该贴纸（`dates` 含时间戳）；`unsave: true` 后恢复为空；非贴纸文档返回 `Document is not a sticker: 1`；`document_id="abc"` 返回校验错误。

### 5.297 `get_my_stickers`

列出当前账号创建/拥有的贴纸包（`messages.getMyStickers`），只读。

- 参数：`offset_id?`（贴纸包 id，默认 0）、`limit?`（1–100，默认 30）、`stickers_per_set?`（0–200，默认 0）、`account_index?`
- 返回：`{sets: [...同 search_sticker_sets 的 set 结构...], count, total, offset_id, limit, stickers_per_set}`
- 错误：`offset_id must be a non-negative integer or numeric string.`、`limit/stickers_per_set` 校验、`Get my stickers failed: <TYPE>`、`Loading my stickers timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{sets: [], count: 0, total: 0, offset_id: "0", limit: 5, stickers_per_set: 1}`（账号未创建贴纸包）。

### 5.298 `read_featured_stickers`

把推荐贴纸包标记为已读（`messages.readFeaturedStickers`）。

- 参数：`ids`（必填，1–200 个贴纸包 id 字符串/整数，来自 `get_featured_stickers` 的 `unread`）、`account_index?`
- 返回：`{updated: true, count, toggled}`
- 错误：`ids is required and must be a non-empty array of set ids.`、`ids must contain between 1 and 200 ids.`、`ids must contain positive integer set ids.`、`Read featured stickers failed: <TYPE>`、`Reading featured stickers timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：取 `get_featured_stickers` 返回的前两个 unread id 调用返回 `{updated: true, count: 2, toggled: true}`，随后 unread 数量 228→226。

### 5.299 `get_featured_emoji_stickers`

列出推荐 Emoji 贴纸包（`messages.getFeaturedEmojiStickers`），只读，同时刷新本地 Emoji 推荐缓存。

- 参数：`limit?`（1–200，默认 50）、`offset?`、`stickers_per_set?`（0–200，默认 0）、`account_index?`
- 返回：`{kind: "emoji", sets, count, total, count_total, hash, premium, unread, offset, limit, stickers_per_set, not_modified?}`
- 错误：分页参数校验、`Get featured emoji stickers failed: <TYPE>`、`Loading featured emoji stickers timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`limit=3` 返回 `{kind: "emoji", count: 3, count_total: 99, premium: false, hash: "3698952422842285701", sets: [DuckEmoji, CrayonsEmoji, ...]}`。

### 5.300 `search_emoji_sticker_sets`

按名称搜索 Emoji 贴纸包（`messages.searchEmojiStickerSets`），只读。

- 参数：`query`（必填非空）、`exclude_featured?`、`limit?`、`offset?`、`stickers_per_set?`、`account_index?`
- 返回：`{kind: "emoji", query, exclude_featured, sets, count, total, hash, offset, limit, stickers_per_set, not_modified?}`
- 错误：`query is required and must be a non-empty string.`、`Search emoji sticker sets failed: <TYPE>`、`Searching emoji sticker sets timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`query="smile", limit=3` 返回空列表（`count: 0, total: 0`）。

### 5.301 `get_groups_for_discussion`

列出可绑定为频道讨论群的群组（`channels.getGroupsForDiscussion`），只读。

- 参数：`account_index?`
- 返回：`{channels: [...], count, total}`
- 错误：`Get groups for discussion failed: <TYPE>`、`Loading discussion groups timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 2 个群（`Test Group 10` 与 `Test Discussion Group 10`）。

### 5.302 `get_pinned_stories`

读取会话置顶故事（`stories.getPinnedStories`），只读。

- 参数：`chat`（必填）、`offset_id?`、`limit?`（1–100，默认 20）、`account_index?`
- 返回：`{chat_id, kind: "pinned", stories: [...同 SerializeStory...], count, total, pinned_to_top?, offset_id, limit}`
- 错误：`chat`/`offset_id`/`limit` 校验、`Chat not found in the loaded chat list: ...`、`Get pinned stories failed: <TYPE>`、`Loading pinned stories timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：频道 `500000000000001` 返回 `{kind: "pinned", stories: [], count: 0, total: 0}`。

### 5.303 `get_archived_stories`

读取会话归档故事（`stories.getStoriesArchive`），只读。

- 参数：`chat`（必填）、`offset_id?`、`limit?`（1–100，默认 20）、`account_index?`
- 返回：`{chat_id, kind: "archived", stories, count, total, pinned_to_top?, offset_id, limit}`
- 错误：`Get archived stories failed: <TYPE>`、`Loading archived stories timed out.`；其余同 `get_pinned_stories`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：频道 `500000000000001` 返回 `{kind: "archived", stories: [], count: 0, total: 0}`；mcp-http 实测私聊返回 `PEER_ID_INVALID`、群/频道返回 `CHAT_ADMIN_REQUIRED`、Saved Messages 正常 0 条。
- 说明：Telegram 服务端限制——对私聊调用返回 `PEER_ID_INVALID`；对群组/频道调用通常需要管理员权限，否则返回 `CHAT_ADMIN_REQUIRED`；对 Saved Messages 可正常返回（通常为空）。

### 5.304 `get_messages_reactions`

一次批量刷新并返回多条消息的反应（`messages.getMessagesReactions`），只读。

- 参数：`chat`（必填）、`message_ids`（必填，1–100 个消息 id）、`account_index?`
- 返回：`{chat_id, message_ids, results: [{message_id, reactions?: [{emoji?, custom_emoji_id?, count, my}], count?, missing?}], count}`
- 错误：`chat`/`message_ids` 校验、`Chat not found in the loaded chat list: ...`、`Get messages reactions failed: <TYPE>`、`Getting messages reactions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10 测试群）：`message_ids=[9, 20]` 首次未缓存时自动补拉后返回 `{count: 2, results: [{message_id: 9, reactions: [], count: 0}, {message_id: 20, reactions: [], count: 0}]}`（不再返回 missing）。

### 5.305 `get_available_reactions`

列出全局可用反应（`messages.getAvailableReactions`），只读。

- 参数：`hash?`（int，默认 0）、`account_index?`
- 返回：`{reactions: [{reaction, title, premium, inactive, static_icon_id, appear_animation_id, select_animation_id, activate_animation_id, effect_animation_id, around_animation_id?, center_icon_id?}], count, hash, not_modified?}`
- 错误：`hash` 校验、`Get available reactions failed: <TYPE>`、`Loading available reactions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 74 个反应（❤/👍/...，含标题与动画 document id），`hash: 1046478762`。

### 5.306 `get_default_tag_reactions`

读取已保存标签的默认反应（`messages.getDefaultTagReactions`），只读。

- 参数：`account_index?`
- 返回：`{reactions: [{type, emoji?, custom_emoji_id?}], count, hash, not_modified?}`
- 错误：`Get default tag reactions failed: <TYPE>`、`Loading default tag reactions timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 16 个自定义 Emoji 反应，`hash: "16378426256629824157"`。

### 5.307 `get_authorization_ttl`

查看账号登录会话 TTL（天）（`account.getAuthorizations`），只读。

- 参数：`account_index?`
- 返回：`{authorization_ttl_days, count}`
- 错误：`Get authorization TTL failed: <TYPE>`、`Loading authorization TTL timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22）：账号 10 返回 `{authorization_ttl_days: 183, count: 2}`；账号 0 返回 `{authorization_ttl_days: 183, count: 6}`。

### 5.308 `set_authorization_ttl`

设置账号登录会话有效期（`account.setAuthorizationTTL`）。

- 参数：`days`（必填，1–365；客户端常用 7/30/90/180/365）、`account_index?`
- 返回：`{updated: true, authorization_ttl_days, toggled}`
- 错误：`days must be an integer in range 1..365`、`Set authorization TTL failed: <TYPE>`、`Setting authorization TTL timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22）：账号 0 `days=30` 返回 `{updated: true, authorization_ttl_days: 30, toggled: true}`，读回 30，恢复 `183` 成功；账号 10 因新会话限制返回 `Set authorization TTL failed: FRESH_RESET_AUTHORISATION_FORBIDDEN`；`days=0`/缺参返回范围错误。

### 5.309 `change_authorization_settings`

修改单个登录会话的授权设置（`account.changeAuthorizationSettings`）。

- 参数：`hash?`（默认 `0` 表示当前会话；其他会话用 `get_active_sessions` 返回的 hash）、`calls_disabled?`、`encrypted_requests_disabled?`、`confirmed?`、`account_index?`
- 返回：`{updated: true, hash, calls_disabled?, encrypted_requests_disabled?, confirmed?, toggled}`
- 错误：`hash must be a non-negative integer or numeric string.`、布尔参数校验、`Change authorization settings failed: <TYPE>`、`Changing authorization settings timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。
- 实测（2026-12-22，账号 10）：当前会话 `hash="0", calls_disabled=true` 返回 `{updated: true, hash: "0", calls_disabled: true, toggled: true}`，`get_active_sessions` 显示 `calls_disabled: true`；恢复 `false` 后该字段消失；`hash="abc"` 返回校验错误；无字段调用返回 `toggled: true`。

### 5.310 `update_personal_channel`

设置资料页展示的个人频道（`account.updatePersonalChannel`）。

- 参数：`chat`（必填，频道/超级群）、`account_index?`
- 返回：`{updated: true, chat_id, title, toggled}`
- 错误：`chat is required and must be a non-empty string.`、`chat must be a channel or supergroup.`、`Chat not found in the loaded chat list: ...`、`Update personal channel failed: <TYPE>`、`Updating personal channel timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：非频道用户返回 `chat must be a channel or supergroup.`；缺 `chat` 返回校验错误（成功设置未实测，避免改动资料页）。

### 5.311 `get_contact_sign_up_notification`

读取联系人注册通知开关（`account.getContactSignUpNotification`），只读。

- 参数：`account_index?`
- 返回：`{enabled}`
- 错误：`Get contact sign up notification failed: <TYPE>`、`Loading contact sign up notification timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{enabled: false}`。

### 5.312 `set_contact_sign_up_notification`

设置联系人注册通知（`account.setContactSignUpNotification`）。

- 参数：`silent`（必填 bool）、`account_index?`
- 返回：`{updated: true, silent, toggled}`
- 错误：`silent is required and must be a boolean.`、`Set contact sign up notification failed: <TYPE>`、`Setting contact sign up notification timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：`silent=true` 返回 `{updated: true, silent: true, toggled: true}`，读回 `{enabled: true}`；恢复 `false` 后读回 `{enabled: false}`；缺 `silent` 返回校验错误。

### 5.313 `get_saved_ringtones`

列出已保存铃声（`account.getSavedRingtones`），只读。

- 参数：`account_index?`
- 返回：`{ringtones: [{document_id, file_name, mime_type, size, duration_ms?}], count, hash, not_modified?}`
- 错误：`Get saved ringtones failed: <TYPE>`、`Loading saved ringtones timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：初始返回 `{ringtones: [], count: 0, hash: "0"}`。

### 5.314 `save_ringtone`

保存/取消保存铃声（`account.saveRingtone`）。

- 参数：`document_id`（必填，缓存中的音频文档）、`unsave?`（bool，默认 false）、`account_index?`
- 返回：`{updated: true, document_id, saved, converted, converted_document?}`
- 错误：`document_id` 校验、`Document not found in local cache: <id>`、`Save ringtone failed: <TYPE>`、`Saving ringtone timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：发送 1 秒 MP3 音频（document_id `4996813622735800525`）后返回 `{updated: true, saved: true, converted: false}`，`get_saved_ringtones` 可见；`unsave=true` 后恢复为空；非铃声文档返回 `Save ringtone failed: RINGTONE_INVALID`；测试音频消息已删除。

### 5.315 `get_saved_dialogs`

列出已保存消息会话（`messages.getSavedDialogs`），只读。

- 参数：`exclude_pinned?`、`limit?`（1–100，默认 50）、`offset_id?`、`offset_date?`、`account_index?`
- 返回：`{dialogs: [{chat_id, type?, title?, username?, pinned, top_message}], count, total, pinned_only: false, exclude_pinned, offset_id, offset_date, limit, not_modified?}`
- 错误：分页参数校验、`Get saved dialogs failed: <TYPE>`、`Loading saved dialogs timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{dialogs: [], count: 0, total: 0}`。

### 5.316 `get_pinned_saved_dialogs`

列出置顶的已保存消息会话（`messages.getPinnedSavedDialogs`），只读。

- 参数：`account_index?`
- 返回：`{dialogs, count, total, pinned_only: true, not_modified?}`
- 错误：`Get saved dialogs failed: <TYPE>`、`Loading saved dialogs timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{dialogs: [], count: 0, total: 0, pinned_only: true}`。

### 5.317 `get_saved_history`

读取已保存消息会话的历史（`messages.getSavedHistory`），只读。

- 参数：`chat`（必填）、`limit?`（1–100，默认 50）、`offset_id?`、`offset_date?`、`add_offset?`（-1000..1000）、`max_id?`、`min_id?`、`account_index?`
- 返回：`{chat_id, messages, count, total, offset_id, offset_date, add_offset, limit, max_id, min_id}`
- 错误：`chat`/分页校验、`Chat not found in the loaded chat list: ...`、`Get saved history failed: <TYPE>`、`Loading saved history timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：对 contact-1 返回 `{messages: [], count: 0, total: 0}`。

### 5.318 `toggle_saved_dialog_pin`

置顶/取消置顶已保存消息会话（`messages.toggleSavedDialogPin`）。

- 参数：`chat`（必填）、`pinned`（必填 bool）、`account_index?`
- 返回：`{updated: true, chat_id, pinned, toggled}`
- 错误：`chat`/`pinned` 校验、`Chat not found in the loaded chat list: ...`、`Toggle saved dialog pin failed: <TYPE>`、`Toggling saved dialog pin timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：对无已保存历史的 contact-1 `pinned=true` 返回 `Toggle saved dialog pin failed: PEER_HISTORY_EMPTY`；`pinned=false` 返回 `{updated: true, pinned: false, toggled: true}`；缺 `pinned` 返回校验错误。

### 5.319 `get_quick_replies`

列出快捷回复（`messages.getQuickReplies`），只读。

- 参数：`account_index?`
- 返回：`{quick_replies: [{shortcut_id, shortcut, top_message, count}], count, messages, messages_count, not_modified?}`
- 错误：`Get quick replies failed: <TYPE>`、`Loading quick replies timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{quick_replies: [], count: 0, messages: [], messages_count: 0}`。

### 5.320 `get_quick_reply_messages`

读取快捷回复的消息（`messages.getQuickReplyMessages`），只读。

- 参数：`shortcut_id`（必填 int）、`ids?`（1–100 个消息 id）、`limit?`（1–100，默认 50）、`offset?`、`account_index?`
- 返回：`{shortcut_id, messages, count, total, offset, limit}`
- 错误：`shortcut_id`/`ids`/分页校验、`Get quick reply messages failed: <TYPE>`、`Loading quick reply messages timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`shortcut_id=1` 返回空列表 `{messages: [], count: 0, total: 0}`。

### 5.321 `get_attach_menu_bots`

列出附件菜单机器人（`messages.getAttachMenuBots`），只读。

- 参数：`account_index?`
- 返回：`{bots: [{bot_id, short_name, inactive, has_settings, request_write_access, show_in_attach_menu, show_in_side_menu, side_menu_disclaimer_needed, peer_types?, icons}], count, users, hash, not_modified?}`
- 错误：`Get attach menu bots failed: <TYPE>`、`Loading attach menu bots timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{bots: [], count: 0, hash: "255", users: []}`。

### 5.322 `get_attach_menu_bot`

读取单个附件菜单机器人（`messages.getAttachMenuBot`），只读。

- 参数：`bot`（必填，用户 id 或 `@username`，未缓存自动按用户名解析）、`account_index?`
- 返回：`{bot: {...同 get_attach_menu_bots 的 bot 结构...}, users}`
- 错误：`bot is required and must be a non-empty string.`、`Bot not found in the loaded chat list: ...`、`Chat is not a bot: <bot>`、`Failed to resolve username: <TYPE>`、`Get attach menu bot failed: <TYPE>`、`Loading attach menu bot timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`bot="@gif"` 返回 `Get attach menu bot failed: BOT_INVALID`（该机器人无附件菜单）；非机器人返回 `Chat is not a bot: ...`。

### 5.323 `toggle_bot_in_attach_menu`

启用/禁用附件菜单机器人（`messages.toggleBotInAttachMenu`）。

- 参数：`bot`（必填）、`enabled`（必填 bool）、`write_allowed?`（bool，默认 false）、`account_index?`
- 返回：`{updated: true, bot_id, enabled, write_allowed, toggled}`
- 错误：`bot`/`enabled` 校验、`Chat is not a bot: ...`、`Toggle bot in attach menu failed: <TYPE>`、`Toggling bot in attach menu timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-22，账号 10）：非机器人返回 `Chat is not a bot: 1000000011`；缺 `enabled` 返回校验错误（成功开关未实测）。

### 5.324 `get_emoji_keywords`

读取某语言的 Emoji 关键词（`messages.getEmojiKeywords`），只读。

- 参数：`lang_code?`（默认 `en`）、`account_index?`
- 返回：`{lang_code, from_version, version, keywords: [{keyword, emoticons, deleted?}], count}`
- 错误：`lang_code must be a non-empty string.`、`Get emoji keywords failed: <TYPE>`、`Loading emoji keywords timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`lang_code="en"` 返回 4286 个关键词（`from_version: 0`，首项 `lion -> ["🦁"]`）。

### 5.325 `get_emoji_keywords_languages`

读取 Emoji 关键词语言列表（`messages.getEmojiKeywordsLanguages`），只读。

- 参数：`lang_codes?`（字符串数组，默认 `["en"]`）、`account_index?`
- 返回：`{languages: [{lang_code}], count}`
- 错误：`lang_codes must be a non-empty array of strings.`、`lang_codes must contain between 1 and 100 codes.`、`lang_codes must contain non-empty strings.`、`Get emoji keyword languages failed: <TYPE>`、`Loading emoji keyword languages timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：`lang_codes=["en", "zh-hans"]` 返回 `{languages: [{lang_code: "en"}, {lang_code: "zh-hans"}], count: 2}`。

### 5.326 `get_attached_stickers`

读取照片/文档附带的贴纸包（`messages.getAttachedStickers`），只读。

- 参数：`photo_id?` 或 `document_id?` 二选一（缓存中的 id）、`stickers_per_set?`（0–200，默认 0）、`account_index?`
- 返回：`{sets: [...], count, stickers_per_set}`
- 错误：`Provide either photo_id or document_id, not both.`、`photo_id or document_id is required.`、`Photo/Document not found in local cache: <id>`、`Get attached stickers failed: <TYPE>`、`Loading attached stickers timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：缺 id 返回 `photo_id or document_id is required.`；对测试群照片 `photo_id=5844588318581002468` 返回 `{sets: [], count: 0}`；`photo_id=1`/`document_id=1` 返回 `Get attached stickers failed: MEDIA_EMPTY`。

### 5.327 `get_suggested_dialog_filters`

读取服务端推荐的文件夹过滤（`messages.getSuggestedDialogFilters`），只读。

- 参数：`account_index?`
- 返回：`{filters: [{description, type: "filter"|"default"|"chatlist", id?, title?, emoticon?, color?, contacts?, non_contacts?, groups?, broadcasts?, bots?, exclude_muted?, exclude_read?, exclude_archived?, has_my_invites?, pinned_peers_count?, include_peers_count?, exclude_peers_count?}], count}`
- 错误：`Get suggested dialog filters failed: <TYPE>`、`Loading suggested dialog filters timed out.`；超时 12 秒。
- 工具注解：`annotations: { readOnlyHint: true }`。
- 实测（2026-12-22，账号 10）：返回 `{filters: [], count: 0}`。

### 5.328 `download_sticker`

把本地已缓存的贴纸 / 自定义 emoji 文档导出到本地文件（sidecar 组合工具，调用控制通道 `download_sticker` 命令）。`document_id` 可来自 `get_sticker_set`、`get_featured_stickers`、`get_featured_emoji_stickers`、`get_faved_stickers`、`get_recent_stickers`、`search_stickers` 或消息里的 custom emoji。

- 参数：`document_id`（必填，正整数或数字字符串）、`output_path`（必填，绝对路径或相对 sidecar 根目录；父目录自动创建）、`overwrite?`（默认 false）、`thumb?`（默认 false）、`account_index?`
- 说明：`thumb=false`（默认）导出贴纸原始文件（webp / tgs / webm），走 `DocumentData::save`（复用 `DownloadMediaData`，上限 50 MB、后端超时 45 秒、失败会清理未完成文件）；`thumb=true` 导出贴纸缩略图解码后的静态预览图（`DocumentData::createMediaView()` + `DocumentData::loadThumbnail`，默认 PNG，`output_path` 以 `.jpg`/`.jpeg` 结尾时写 JPEG 质量 92，后端超时 12 秒），便于列表里直接用 `<img>` 显示 TGS/WebM/WebP 贴纸。缩略图尺寸由服务端下发（常见 128×128 或 256×256），响应里的 `width`/`height` 为实际像素。
- 返回（`thumb=false`）：`{document_id, path, size, media_type: "document", format: "webp"|"tgs"|"webm", mime, width?, height?, file_name, emoji?, thumb: false}`
- 返回（`thumb=true`）：`{document_id, path, size, thumb: true, format: "png"|"jpg", mime: "image/png"|"image/jpeg", width, height, source_format?, emoji?}`
- 错误：`document_id` 校验（`document_id is required and must be a positive integer or numeric string.`）、`output_path` 校验（`output_path is required and must be a non-empty string.`、`output_path must be an absolute path.`、`output_path is a directory, not a file: ...`、`File already exists: ...`、`Output directory does not exist: ...`、`Failed to overwrite existing file: ...`）、`Sticker document not found in local cache: <id>`、`Media is too large to download (...)`、`Failed to download media.`、`Media download timed out.`、`Sticker has no thumbnail.`、`Sticker thumbnail is not available.`、`Failed to save sticker thumbnail.`、`Sticker thumbnail download timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（账号 10）：HotCherry tgs 贴纸、KittyMeme webp 贴纸、DuckEmoji 自定义 emoji 的原始文件与 PNG 缩略图（128×128），以及 tgs 贴纸的 JPEG 缩略图（128×128）均导出成功；未 `overwrite` 重复导出返回 `File already exists`；未知 id 返回 `Sticker document not found in local cache: 1`；`webm` 贴纸本地缓存中未找到（未实测）。

### 5.329 `get_archived_stickers`

列出已归档的贴纸包（`messages.getArchivedStickers`，只读）。

- 参数：`offset_id?`（非负整数或数字字符串，默认 0，上一页最后一个 set id）、`limit?`（1–100，默认 30）、`masks?`（默认 false；true 列出归档的 mask 贴纸包）、`stickers_per_set?`（0–200，默认 0）、`account_index?`
- 返回：`{sets: [...同 search_sticker_sets 的 set 结构，含 covers/featured/unread...], count, total, offset_id, limit, masks, stickers_per_set}`
- 错误：`offset_id must be a non-negative integer or numeric string.`、`limit`/`stickers_per_set`/`masks` 校验、`Get archived stickers failed: <TYPE>`、`Loading archived stickers timed out.`
- 工具注解：`annotations: { readOnlyHint: true, destructiveHint: false }`。

### 5.330 `get_old_featured_stickers`

列出旧版官方推荐贴纸包（`messages.getOldFeaturedStickers`，只读）。

- 参数：`limit?`（1–200，默认 50）、`offset?`（0–1000000，默认 0）、`stickers_per_set?`（0–200，默认 0）、`account_index?`
- 返回：`{sets, count, total, count_total, hash, premium, unread, offset, limit, stickers_per_set, not_modified?}`（与 `get_featured_stickers` 相同结构）
- 错误：`limit`/`offset`/`stickers_per_set` 校验、`Get old featured stickers failed: <TYPE>`、`Loading old featured stickers timed out.`
- 工具注解：`annotations: { readOnlyHint: true, destructiveHint: false }`。

### 5.331 `toggle_story_pinned`

把自己的故事置顶到个人资料或取消置顶（`stories.togglePinned`）。

- 参数：`story_id` 或 `story_ids`（1–100，二选一必填）、`pinned`（必填布尔；true 置顶、false 取消置顶）、`chat?`（可选频道/群 id 或 @username，默认自己）、`account_index?`
- 返回：`{updated: true, chat_id, pinned, story_ids: [服务端返回的变更 id], count}`
- 说明：成功后同步更新本地缓存故事对象的 `in_profile`。
- 错误：`story_id`/`story_ids` 校验、`pinned is required and must be a boolean.`、`chat must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`Toggle story pinned failed: <TYPE>`、`Toggle story pinned timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.332 `toggle_story_pinned_to_top`

把故事置顶到个人资料顶部或取消置顶（`stories.togglePinnedToTop`）。

- 参数：同 5.331（`story_id` 或 `story_ids`、`pinned` 必填、`chat?`、`account_index?`）
- 说明：服务端要求传入完整的置顶列表；后端从本地已保存故事相册（`kStoriesAlbumIdSaved`）的 `pinnedToTop` 计算：置顶时把请求 id 去重加入并按 id 降序排序，数量超过 `stories_pinned_to_top_count_max`（默认 3）时报错；取消时从现有列表移除请求 id。本地置顶列表尚未加载时先触发加载并最多等待 8 秒。成功后同步更新本地缓存故事的 `pinned_to_top`。
- 返回：`{updated: true, chat_id, pinned, story_ids: [请求的 id], pinned_to_top: [完整置顶列表], count}`
- 错误：同 5.331，另有 `Too many pinned-to-top stories (maximum is N).`、`Loading pinned stories timed out.`、`Toggle story pinned to top failed: <TYPE>`、`Toggle story pinned to top timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。

### 5.333 `get_stories_by_id`

按 story id 批量获取某个会话的故事（`stories.getStoriesByID`，经本地 `Stories::resolve` 解析）。

- 参数：`chat`（必填，会话 id 或 @username）、`story_id` 或 `story_ids`（1–100，二选一必填）、`fetch?`（默认 true；true 时对本地未缓存的故事向服务端解析，最多等待 8 秒）、`account_index?`
- 返回：`{chat_id, title, stories: [...同 get_story 的故事结构...], count, missing_ids: [未找到或已删除的 id], missing_count}`
- 错误：`chat is required and must be a non-empty string.`、`Chat not found in the loaded chat list: ...`、`story_id`/`story_ids`/`fetch` 校验、`Session was closed.`、`Story peer is not available.`
- 工具注解：`annotations: { readOnlyHint: true, destructiveHint: false }`。

### 5.334 `edit_close_friends`

整体替换密友列表（`contacts.editCloseFriends`）。

- 参数：`users`（必填数组，元素为用户 id、数字字符串或 @username，最多 1000 项；空数组清空密友列表）、`account_index?`
- 返回：`{updated: true, users: [{user_id, name, username}], count}`
- 说明：每个用户从已加载会话列表解析，必须是用户账号；成功后同步更新本地 `UserData` 的 close friend 标记。sidecar 会校验数组类型、元素类型与数量并去除字符串首尾空白。
- 错误：`users is required and must be an array.`、`users[i] must be a user id, @username or numeric string.`、`users must contain at most 1000 entries.`、`User not found in the loaded chat list: ...`、`Not a user account: ...`、`Edit close friends failed: <TYPE>`、`Editing close friends timed out.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: true }`。


### 5.335 `get_chat_summary`

sidecar 组合工具：一次调用返回会话信息与最新消息（先 `get_chat_info`，再 `get_messages`）。

- 参数：`chat`（必填，会话 id、@username 或联系人别名）、`limit?`（默认 10，范围 1–50，传给 `get_messages`）、`fetch?`（默认 true，是否向服务端拉取最新会话信息与消息）、`account_index?`
- 返回：`{chat_id, title, type, unread, muted, info: {...get_chat_info 完整结果...}, messages: [...], count, total}`
- 说明：只读；不新增控制通道命令，消息按最新在前（与 `get_messages` 一致）。`get_chat_info` 或 `get_messages` 失败时直接返回对应错误。
- 工具注解：`annotations: { readOnlyHint: true, destructiveHint: false }`。
- 实测（2026-12-23，账号 10，测试群 `Test Discussion Group 10`）：`get_chat_summary {chat:"500000000000002", limit:3}` 返回 `title:"Test Discussion Group 10"`、`type:"group"`、`unread:0`、`muted:false`、`count:3`、`total:3`、3 条 `messages` 与完整 `info`；`limit:0` 返回 `limit must be an integer in range 1..50.`。

### 5.336 `mark_chats_read`

sidecar 组合工具：批量标记会话已读（逐个调用 `mark_chat_read`）。

- 参数：`chats`（必填数组，1–100 个会话 id、@username、t.me 链接或联系人别名；元素去除首尾空白并解析联系人别名）、`account_index?`
- 返回：`{results: [{chat, ok, result|error}], count, marked_count, failed_count}`
- 说明：写操作（`readOnlyHint: false`），会改变账号已读状态；单个会话失败不中断后续会话，失败项记录 `ok: false` 与 `error`。不新增控制通道命令。
- 错误（参数校验）：`chats is required and must be a non-empty array.`、`chats must contain at most 100 entries.`、`chats[i] must be a non-empty string.`
- 工具注解：`annotations: { readOnlyHint: false, destructiveHint: false }`。
- 实测（2026-12-23，账号 10）：`mark_chats_read {chats:["500000000000002"]}` 返回 `marked_count:1`、`results:[{chat:"500000000000002", ok:true, result:{chat_id:"500000000000002", marked_read:true, unread_before:0}}]`；`{chats:["500000000000002","no_such_chat_zzz"]}` 返回 `marked_count:1, failed_count:1`，失败项 `ok:false`、`error:"Chat not found in the loaded chat list: no_such_chat_zzz"`。

---

## 6. 安全说明

- 控制通道默认关闭，只有设置 `TDESKTOP_MCP_PORT` 才监听。
- 控制通道只绑定 `127.0.0.1` 并校验 `Host`；sidecar 和 Telegram 之间建议始终配置强随机 `TDESKTOP_MCP_TOKEN`。
- Token 留空时日志会警告，此时任何本机进程都能调用控制通道。
- 只读与裁剪：设置 `TDESKTOP_MCP_READ_ONLY=1` 后只暴露 138 个只读工具（`annotations.readOnlyHint == true`），写/发送/下载/登录/账号管理类工具在 `tools/list` 中隐藏且 `tools/call` 直接拒绝；也可用 `TDESKTOP_MCP_ENABLE_TOOLS`（白名单，fail-closed）或 `TDESKTOP_MCP_DISABLE_TOOLS`（黑名单）精确控制暴露面，例如 `TDESKTOP_MCP_DISABLE_TOOLS=delete_account,logout_account,terminate_session,terminate_other_sessions`。
- `send_message`、`reply_to_message`、`send_contact`、`send_location`、`send_dice`、`send_poll`、`send_todo_list`、`send_existing_media`、`send_photo`、`send_document`、`send_voice`、`send_album`、`send_video`、`send_animation`、`send_audio`、`send_video_note`、`send_sticker`、`send_story`、`edit_story`、`delete_story`、`create_story_album`、`update_story_album`、`delete_story_album`、`reorder_story_albums`、`set_chat_discussion`、`unlink_chat_discussion`、`terminate_session`、`terminate_other_sessions`、`logout_account`、`delete_account`、`set_cloud_password`、`remove_cloud_password`、`set_cloud_password_email`、`confirm_cloud_password_email`、`send_login_email_code`、`verify_login_email`、`send_story_reaction`、`report_messages`、`report_spam`、`send_external_media`、`send_live_location`、`stop_live_location`、`set_chat_notify_settings`、`fave_sticker`、`toggle_sticker_set`、`save_gif`、`save_recent_sticker`、`read_featured_stickers`、`set_authorization_ttl`、`change_authorization_settings`、`update_personal_channel`、`set_contact_sign_up_notification`、`save_ringtone`、`toggle_saved_dialog_pin`、`toggle_bot_in_attach_menu`、`send_inline_bot_result`、`set_default_reaction`、`clear_recent_reactions`、`set_reactions_notify_settings`、`set_emoji_status`、`report_reaction`、`click_bot_button`、`mark_chat_unread`、`retract_vote`、`toggle_todo_item`、`edit_message_media`、`add_contact`、`delete_contact`、`import_contacts`、`delete_contacts`、`create_folder`、`update_folder`、`delete_folder`、`reorder_folders`、`add_chat_to_folder`、`remove_chat_from_folder`、`block_user`、`unblock_user`、`create_community`、`edit_community`、`delete_community`、`add_community_chat`、`remove_community_chat`、`set_community_collapsed`、`approve_community_request`、`decline_community_request`、`approve_all_community_requests`、`decline_all_community_requests`、`ban_community_participant`、`unban_community_participant`、`set_bot_commands`、`reset_bot_commands`、`edit_message`、`edit_caption`、`edit_scheduled_message`、`send_scheduled_now`、`delete_message`、`delete_messages_bulk`、`forward_message`、`forward_messages_bulk`、`vote_poll`、`close_poll`、`pin_chat`、`unpin_chat`、`set_draft`、`clear_draft`、`delete_scheduled_message`、`join_chat`、`leave_chat`、`create_channel`、`create_group`、`add_chat_members`、`remove_chat_member`、`edit_chat_info`、`export_invite_link`、`create_forum_topic`、`edit_forum_topic`、`close_forum_topic`、`reopen_forum_topic`、`pin_forum_topic`、`unpin_forum_topic`、`update_profile`、`update_username`、`update_birthday`、`set_profile_photo`、`remove_profile_photo`、`edit_invite_link`、`revoke_invite_link`、`delete_invite_link`、`delete_revoked_invite_links`、`set_chat_photo`、`remove_chat_photo`、`update_chat_settings`、`approve_join_request`、`decline_join_request`、`set_chat_available_reactions`、`delete_forum_topic`、`reorder_pinned_forum_topics`、`qr_login_start`、`qr_login_poll`、`qr_login_submit_password`、`qr_login_cancel`、`qr_login_accept`、`phone_login_start`、`phone_login_submit_code`、`phone_login_submit_password`、`phone_login_cancel`、`passkey_login_start`、`passkey_login_submit_assertion`、`passkey_login_submit_password`、`passkey_login_cancel`、`passkey_register_submit`、`passkey_delete`、`import_tdata_account` 等写工具以用户身份产生真实副作用，应保持 MCP 客户端侧人工审批。
- 扫码登录相关：`qr_login_start`/`qr_login_poll` 返回的 `token`/`qr_link` 等同于登录凭据，`qr_login_accept` 会授权其他设备以当前账号登录；这些 token 仅在返回值中出现，不写入 `control_audit.jsonl` 或事件日志。`qr_login_submit_password` 的密码只用于 SRP 校验，不持久化、不记录日志。
- `send_photo` / `send_document` / `send_voice` / `send_album` / `send_video` / `send_animation` / `send_audio` / `send_video_note` / `send_story` / `edit_message_media` 以及 `send_poll(photo)` 会读取并上传本机任意可读文件（无路径白名单，按之前要求已移除），`download_media` / `download_sticker` / `download_story_media` / `get_peer_photo` / `download_user_photo` 会写入本机任意指定路径（同样无路径白名单），请仅在受信任环境启用。
- 日志不记录消息正文和 Token；事件持久化文件 `control_events.jsonl` 包含消息内容，仅保存在 Telegram 工作目录中。
- Webhook 的 `TDESKTOP_MCP_WEBHOOK_TOKEN` 和 `TDESKTOP_MCP_WEBHOOK_SECRET` 只从环境变量读取，不写入日志；签名头为 `X-Telegram-Signature: sha256=<HMAC-SHA256(请求体, secret)>`。

---

## 7. 调试与验证

### 7.1 只验证 sidecar（无需 tdesktop 编译/运行）

```bash
cd <repo>
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"test","version":"0"}}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' \
  '{"jsonrpc":"2.0","id":3,"method":"ping"}' \
  | ./ThirdParty/python/Scripts/python.exe sidecar/telegram_mcp_server.py
```

`tools/call` 在 Telegram 未启动时会返回 `isError: true` 和无法连接控制通道的提示。

### 7.1.1 固化测试脚本

```bash
# 离线测试（mock 控制通道，无需启动 Telegram；覆盖 336 个工具 schema、
# structuredContent、富文本解析、新增工具、别名、资源模板、限流）
python sidecar/test_mock.py

# 真实实例回归测试（会发送真实消息、投票、相册、转发并下载媒体到临时目录；
# 不删除任何已有消息；需要实例运行并设置 TDESKTOP_MCP_LIVE_WRITE=1）
TDESKTOP_MCP_LIVE_WRITE=1 python sidecar/test_write.py
```

`test_write.py` 支持按段运行：`TDESKTOP_TEST_ONLY=forum,join_request` 只运行列出的段（绕过这些段各自的环境变量开关），`TDESKTOP_TEST_SKIP=default,admin_write` 跳过列出的段（两者同时设置时取 ONLY 与 SKIP 的差集）；段名：`default`、`create_channel`、`create_group`、`member`、`admin_read`、`admin_write`、`ttl`、`forum`、`join_request`、`join_channel`、`qr_login`、`folder_rules`、`user_photo`、`events`、`community_write`、`story_media`、`story_albums`，未知段名直接报错退出；未设置 `TDESKTOP_TEST_ONLY` 时保持原有行为（默认段 + 各段环境变量开关）。`test_write.py` 可用 `TDESKTOP_TEST_CHAT`（默认账号 0 的 Saved Messages）和 `TDESKTOP_TEST_POLL_CHAT`（默认列表中的 @SpamBot）指定测试会话；设置 `TDESKTOP_TEST_JOIN_CHANNEL`（如 `@telegram`）会额外执行 join → 列表校验 → leave 的频道加入/退出往返测试；设置 `TDESKTOP_TEST_CREATE_CHANNEL=1` 会执行新建频道、邀请链接加入、频道管理员成员列表与管理员日志测试（测试账号受限返回 `USER_RESTRICTED` 时打印 `[skip] test account is restricted ...` 并跳过，不算失败）；设置 `TDESKTOP_TEST_CREATE_GROUP=1` 会用账号 1 作为成员执行新建普通群测试（账号 0 本地缓存没有账号 1 时回退到账号 0 已缓存的用户；同样在 `USER_RESTRICTED` 时跳过）。管理员只读路径（`get_chat_settings` 管理员权限、`get_join_requests`、`get_channel_admin_log`、`get_chat_members(banned)`、`get_chat_boost_list`、`get_invite_links`、`get_invite_importers(link)`）会自动发现管理员夹具并执行；设置 `TDESKTOP_TEST_ADMIN_WRITE=1` 会额外执行管理员写操作（`edit_chat_info` 改标题并恢复、`export_invite_link` → `edit_invite_link` → `revoke_invite_link` → `delete_revoked_invite_links`/`delete_invite_link` 链接生命周期、`update_chat_settings` 慢速模式设置/恢复、无原头像时 `set_chat_photo`/`remove_chat_photo`），频繁执行可能触发 Telegram 频道编辑限流（`FLOOD_WAIT`，此时请求会超时，测试套件会打印 `[PAUSED]` 并以退出码 3 暂停、跳过后续用例，不会继续重试或等待限流窗口）；设置 `TDESKTOP_TEST_FORUM_TOGGLE=1`（可独立于 `TDESKTOP_TEST_ADMIN_WRITE=1` 运行；管理员夹具已是论坛群时跳过）会把管理员超级群临时转换为论坛群、测试论坛话题创建/编辑/关闭/重开/置顶/按 id 查询、第二个话题置顶排序与 `delete_forum_topic` 删除后在 `finally` 中关闭论坛模式；设置 `TDESKTOP_TEST_JOIN_REQUEST=1`（可独立于 `TDESKTOP_TEST_ADMIN_WRITE=1` 运行）会临时开启管理员群的 `request_to_join` 并导出 `request_needed` 邀请链接，用账号 1 通过该链接申请加入、管理员 `get_join_requests` 查看后依次测试 `approve_join_request`（加入成员列表）与重新申请后的 `decline_join_request`，结束时退出、恢复 `request_to_join` 并删除测试链接。新增可选段（均需对应环境变量为 `1`，或用 `TDESKTOP_TEST_ONLY` 指定）：`folder_rules`（`TDESKTOP_TEST_FOLDER_RULES=1`，文件夹 `rules`/`pinned_chats`/`exclude_chats`/12 字符标题上限，账号由 `TDESKTOP_TEST_FOLDER_ACCOUNT` 覆盖，默认 10）、`user_photo`（`TDESKTOP_TEST_USER_PHOTO=1`，`get_user_photos` + `download_user_photo` 带/不带 `user`、父目录创建、已存在/非法 id/未缓存错误，账号 `TDESKTOP_TEST_USER_PHOTO_ACCOUNT` 默认 0，用户 `TDESKTOP_TEST_USER_PHOTO_USER` 默认自己）、`events`（`TDESKTOP_TEST_EVENTS=1`，新建超级群触发 `chat_title_changed`/`member_changed`/`admin_changed` 并清理，账号 `TDESKTOP_TEST_EVENTS_ACCOUNT` 默认 10）、`community_write`（`TDESKTOP_TEST_COMMUNITY_WRITE=1`，社区创建/关联（含隐藏）/折叠/审批空列表/参与者查询/封禁解封/重复关联错误/取消关联与刷新，账号 `TDESKTOP_TEST_COMMUNITY_ACCOUNT` 默认 10）、`story_media`（`TDESKTOP_TEST_STORY_MEDIA=1`，`send_story` 带 `media_areas`、`edit_story` 改 caption/privacy/清空 areas/加删 music、`get_story_views`/`get_story_reactions`，账号 `TDESKTOP_TEST_STORY_MEDIA_ACCOUNT` 默认 10；无配额时跳过）、`story_albums`（`TDESKTOP_TEST_STORY_ALBUMS=1`，故事相册创建/列表/相册故事/改名/`send_story(albums=...)`/新增第二相册/相册排序/故事增删与排序/删除与清理，账号 `TDESKTOP_TEST_STORY_ALBUM_ACCOUNT` 默认 auto，依次尝试有故事配额的账号，无配额时跳过）。管理员写测试还会覆盖 `update_chat_settings` 其余字段（`history_visible`、`request_to_join`、`allows_forwarding`、`default_restrictions`；`signatures` 与 `join_to_send` 在超级群上验证服务端限制错误）与 `set_chat_available_reactions` 设置/恢复，并断言对应管理员日志事件；设置 `TDESKTOP_TEST_TTL=1` 会额外测试 `ttl_period=86400` 的设置/日志/恢复（`messages.setHistoryTTL` 受 Telegram 频率限制，恢复请求可能因 `FLOOD_WAIT` 超时并由客户端在等待结束后自动重试）。默认回归创建的定时消息（`scheduled forward`、`scheduled album`）在断言存在后会通过 `delete_scheduled_message` 删除（只删本次测试新建的定时消息），避免累计占满 Telegram 的定时消息配额（每会话 100 条，超限返回 `SCHEDULE_TOO_MUCH`）；默认回归还会校验 `phone_login_*`/`passkey_login_*` 的参数与错误路径（缺 phone/非法 phone、缺 code、无待处理登录时的提交/重发/轮询、取消返回 `cancelled=false`）；默认回归还会校验 `qr_login_*` 的参数与错误路径（无待处理登录、空密码、非法 token/链接）以及 `import_tdata_account` 的错误路径（缺少 path、路径不存在、不是目录、不是 tdata 文件夹、`account_indexes` 非数组、`passcode` 非字符串）；设置 `TDESKTOP_TEST_TDATA_PATH`（指向一个真实 `tdata` 或包含 `tdata` 的工作目录，例如测试实例自己的目录）会调用 `import_tdata_account` 验证真实 tdata 解析，已登录账号应全部进入 `skipped`（`reason: duplicate`）；设置 `TDESKTOP_TEST_CONTACT_PHONE`（可选，真实手机号）会在 `TDESKTOP_TEST_SLOW=1` 下执行 `add_contact` → `delete_contact` 往返和 `import_contacts` → `delete_contacts` 批量往返（会真实修改该账号联系人）；设置 `TDESKTOP_TEST_STORY=1` 会在 `TDESKTOP_TEST_SLOW=1` 下真实发布一条 `privacy=contacts` 的照片故事，随后 `list_my_stories` → `edit_story` 改 caption → `edit_story` 隐私例外（非 Premium 账号返回 `PREMIUM_ACCOUNT_REQUIRED` 时 skip）→ `delete_story` 删除并校验列表中已移除；`TDESKTOP_TEST_STORY_ACCOUNT` 默认 `auto`（按 `2..44, 1, 0, 45` 顺序自动挑选还有故事配额的账号），也可指定单个账号索引或逗号分隔列表；账号返回 `STORY_SEND_FLOOD_WEEKLY`/`STORIES_TOO_MUCH` 时自动尝试下一个账号，全部无配额时打印 `[skip]` 而不判失败，且只清理 caption 以 `mcp ` 开头的测试故事；`TDESKTOP_TEST_SLOW=1` 还会测试带 `photo` 的 `send_poll`、带 `media`（视频）的 `send_poll`、带 `photo` + `solution_media` 的 Quiz（校验 `get_poll_results` 的 `attached_media`/`solution_media`）、`edit_message_media` 本地替换图片并更新 caption、`edit_message_media` 按 `photo_id` 复用已有照片、`edit_message_media` 编辑相册单条（本地替换 + 复用已有照片，校验相册分组保留）；默认回归新增 `send_poll(photo)` 缺文件与 `photo`/`media` 互斥、`send_story` 缺参/非媒体/非法 privacy/period、`edit_message_media` 缺参/多来源/未找到消息、`import_contacts`/`delete_contacts` 参数与未找到联系人、`list_my_stories`/`delete_story`/`edit_story` 参数错误路径校验；`TDESKTOP_TEST_SLOW=1` 还会用 PIL 生成 GIF 测试 `send_animation`，用 `ffmpeg` 生成 mp4/mp3/ogg 测试 `send_video`、`send_video_note`、`send_audio`、带 caption 的 `send_voice`，并测试场所 `send_location`（venue）和 `forward_message` 的 `silent`；默认回归新增 `send_video`/`send_animation`/`send_audio`/`send_video_note` 无效文件与缺参、`send_location` 场所缺地址、`add_contact`/`delete_contact` 参数与未找到用户的错误路径校验。设置 `TDESKTOP_TEST_QR_LOGIN=1` 会执行真实扫码登录流程：`qr_login_start` 取得 token → `qr_login_poll` 保持 `pending` → 账号 0 用原始 base64url token 调用 `qr_login_accept` → `qr_login_poll` 返回 `password_needed`（账号 0 开启了两步验证）→ 若设置了 `TDESKTOP_TEST_2FA_PASSWORD` 则调用 `qr_login_submit_password` 提交云密码，返回 `success` 且 `duplicate=true`（账号 0 已登录，临时会话被登出、临时账号被清理，账号数量不变）；未设置该环境变量时打印 `[skip] account 0 has 2FA enabled; set TDESKTOP_TEST_2FA_PASSWORD ...` 并取消。

> 说明：逐版本的详细实机验证记录（含真实测试环境数据）已拆分到私有留档，不随公开版发布；本公开版仅保留上面的通用测试命令与选项。使用提示：Telegram 对同一账号在同一超级群上的频道编辑类操作有共享限流（触发后约 10–15 分钟内同类请求返回 `FLOOD_WAIT_N`，新请求不会成功）；批量修改群头像/群名时请按账号分批（每账号每窗口不超过 10 个），遇到 `FLOOD_WAIT` 立即停止并等待限流窗口结束；回归测试建议用 `TDESKTOP_TEST_ONLY=<段>` 只跑需要的段。

### 7.2 验证控制通道（未编译前作为验收清单）

```bash
# 健康检查
curl -s http://127.0.0.1:8797/health

# 获取状态
curl -s -X POST http://127.0.0.1:8797/control \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TDESKTOP_MCP_TOKEN" \
  -d '{"command":"get_status","args":{}}'

# 列出会话
curl -s -X POST http://127.0.0.1:8797/control \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TDESKTOP_MCP_TOKEN" \
  -d '{"command":"list_chats","args":{"limit":10}}'

# 发送消息
curl -s -X POST http://127.0.0.1:8797/control \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TDESKTOP_MCP_TOKEN" \
  -d '{"command":"send_message","args":{"chat":"123456789","text":"hello"}}'
```

异常对照：

| 现象 | 原因/处理 |
|---|---|
| sidecar 返回 `Cannot reach Telegram Desktop control channel` | Telegram 未启动或未设置 `TDESKTOP_MCP_PORT`；或 `TDESKTOP_CONTROL_URL` 端口不匹配 |
| `Control channel HTTP 401` | 两边 `TDESKTOP_MCP_TOKEN` 不一致或未设置 |
| `Control channel HTTP 403` | `Host` 头不是 `127.0.0.1:<port>` / `localhost:<port>` |
| `Control channel HTTP 415` | 请求未使用 `Content-Type: application/json` |
| `Telegram Desktop is locked by passcode` | 客户端被本地密码锁住，需要先在窗口解锁 |
| `Active account is not logged in yet` | 刚启动尚未登录，或活跃槽位未登录；先 `list_accounts` 再指定 `account_index` |
| `Chat not found in the loaded chat list` | `chat` 不在主会话列表本地缓存中；先 `list_chats` 确认 id |
| `send_message` 返回 queued/confirmed=false | 12 秒内服务器未确认，消息可能稍后发出，到客户端界面核对 |

---

## 8. 已知限制与后续方向

- 写操作工具（`send_message`、`send_contact`、`send_location`、`send_dice`、`send_poll`、`send_todo_list`、`send_existing_media`、`send_photo`、`send_document`、`send_voice`、`edit_message`、`edit_scheduled_message`、`send_scheduled_now`、`delete_message`、`delete_messages_bulk`、`forward_message`、`mark_chat_read`、`mute_chat`、`pin_message`、`pin_chat`、`unpin_chat`、`set_draft`、`clear_draft`、`delete_scheduled_message` 等）会作用于真实账号数据，应在客户端侧保持人工确认。
- 支持文本/富文本、联系人名片、位置/场所（venue）、骰子、投票/Quiz（创建、投票、结果刷新、关闭、投票人列表、`photo`/`media` 附加图片/视频/文档、`solution_media` 解析媒体）、Todo 清单、自定义 emoji 实体、本地视频/动画/音频/圆视频上传、媒体 spoiler、联系人添加/删除（`add_contact`/`delete_contact`）、批量联系人（`import_contacts`/`delete_contacts`）、发布故事（`send_story`，支持隐私例外 `allow_users`/`exclude_users`、`music`、`albums`、`media_areas`）、查看/编辑/删除故事（`list_my_stories`/`edit_story`/`delete_story`，`edit_story` 支持隐私例外 `allow_users`/`exclude_users`、媒体替换 `file_path`、音乐/移除音乐、`media_areas`）、故事相册管理（`get_story_albums`/`get_story_album_stories`/`create_story_album`/`update_story_album`/`delete_story_album`/`reorder_story_albums`）、文件夹写操作（`create_folder`/`update_folder`/`delete_folder`/`reorder_folders`/`add_chat_to_folder`/`remove_chat_from_folder`）、屏蔽用户（`block_user`/`unblock_user`/`list_blocked`）、Communities 写操作（`create_community`/`edit_community`/`delete_community`/`add_community_chat`/`remove_community_chat`/`set_community_collapsed`/`get_community_peer_link_requests`/`approve_community_request`/`decline_community_request`/`approve_all_community_requests`/`decline_all_community_requests`/`ban_community_participant`/`unban_community_participant`/`get_community_participant_chats`）、Bot 命令设置（`get_bot_commands`/`set_bot_commands`/`reset_bot_commands`）、编辑消息媒体（`edit_message_media`，本地文件或复用已有媒体，支持相册单条）、切换活动账号（`switch_account`）、定时文本/媒体类消息、实时事件（新消息/离线补偿/编辑/删除/反应/已读回执/投票/置顶/成员/标题/管理员）+ webhook、发送状态追踪、搜索过滤（媒体类型/日期/发送者/范围）、反应用户列表、频道消息统计、用户头像列表、媒体元数据、媒体下载（图片/文档，上限 50 MB）、复用已有媒体（`message_id`/`document_id`/`photo_id`）、本地上传图片/文档/语音（OGG/OPUS）/视频/动画/音频/圆视频、媒体 spoiler、位置场所（venue）、相册发送（2–10 个文件，支持定时）、批量转发（1–100 条，支持 `silent`/`schedule_date`，保留相册分组）、消息/文本翻译、媒体 caption 编辑、归档会话/文件夹/故事只读列表、故事详情与故事媒体下载、故事浏览者/反应列表、Communities 只读列表与按社区查详情、`list_chats` 类型筛选（channel/group/user/bot）与频道详情字段、加入/退出频道与超级群（@username、t.me 链接、邀请链接）、新建普通群/频道、添加/移除群成员、编辑群/频道标题简介、导出邀请链接、群/频道设置、加入申请、邀请链接导入者、按链接读取消息、贴纸包列表/搜索/发送贴纸/贴纸包详情/已保存 GIF、消息浏览量、Boost 状态与列表、论坛话题读写与按 id 查询、个人资料修改（姓名/简介/用户名/生日/头像设置与移除）、邀请链接编辑/撤销/删除、群设置修改（慢速模式/历史可见性/加入方式/签名/转发/论坛模式/TTL/默认权限）、可用反应查询、群头像设置/移除、频道管理员日志与帖子评论、MCP resources/prompts/progress；不支持贴纸故事、投票/Todo 富文本与 Todo 附加媒体（MTProto `todoList`/`TodoListData` 无附加媒体字段）、论坛话题写操作、个人资料写操作中的更多字段（如个人简介链接等）。
- 实时事件：`get_events`/`wait_for_events` 覆盖 `new_message`（`newItemAdded`，`unread=true` 加入历史时触发）、`offline_message`（`sync_offline_events`）、`message_edited`（`messageUpdates(Edited)`）、`message_deleted`（`itemRemoved`，仅 regular 消息）、`reaction`（`itemDataChanges` 对比 reactions 签名变化）、`pinned_changed`（`itemDataChanges` 对比 `isPinned()`）、`poll_updated`（`pollUpdates` 对比投票签名）、`read_outbox`（`historyUpdates(OutboxRead)`）、`chat_title_changed`（`peerUpdates(Name)`）、`member_changed`（`peerUpdates(Members)`，首次加载仅记录基线）、`admin_changed`（`chatAdminChanges`/`chatMemberRankChanges`）；加载历史不会产生事件；离线期间收到的消息不会自动产生事件，可用 `sync_offline_events` 扫描未读会话补齐（已存在的 `new_message`/`offline_message` 事件会去重，同一进程内再次调用只补新消息）。缓冲区最多 2000 条并持久化到 `control_events.jsonl`（最多保留约 4000 行后压缩），重启后 `epoch` 变化但 `event_id` 继续递增，可用旧 `since_id` 补读已持久化事件；超出上限的旧事件会丢弃并累加 `dropped_count`。旧的 `wait_for_new_message`（单会话轮询）保留兼容。
- 发送状态：`send_message`、`send_contact`、`send_location`、`send_dice`、`send_poll`、`send_todo_list`、`send_existing_media`、`send_photo`、`send_document`、`send_voice`、`send_album`、`send_video`、`send_animation`、`send_audio`、`send_video_note` 都创建 `SendTracker` 记录并返回 `send_id`（捕获到本地回显时还带 `message_id`）；`get_send_status` 按 `send_id` 查询/刷新状态（最多保留最近 500 条，重启清空）。`send_message`/`send_contact`/`send_location`/`send_dice`/`send_poll`/`send_todo_list` 的失败文本统一为 `Send failed: <错误类型>`。
- 搜索过滤：`search_messages` 直接构造 `messages.search`（`filter`、`min_date`、`max_date`、`from`），`search_global_messages` 支持 `filter`、`min_date`、`max_date`、`scope`（all/channels/groups/users）。实测 Telegram 服务端会忽略“未来时间”的 `min_date`（`max_date` 正常生效）；`from` 仅支持群组、频道和 Saved Messages。
- 反应用户：`get_reaction_users` 通过 `messages.getMessageReactionsList` 获取，支持 `emoji`/`custom_emoji_id` 过滤与 `offset` 分页；实测在 Saved Messages 中可能被服务端返回 `MSG_ID_INVALID`，普通私聊/群组/频道正常。`poll_updated` 已通过 `vote_poll` / `close_poll` 实测触发（投票与关闭各产生一条事件）；`admin_changed`、`chat_title_changed`、`member_changed` 已通过账号 10 超级群的 `promote_chat_member`/`set_chat_member_rank`/`demote_chat_member`、`edit_chat_info` 与 `add_chat_members`/`remove_chat_member` 实测触发（控制通道的管理与成员增删操作在成功回调中主动推送事件，见 5.65 实测）。
- 定时消息：`get_scheduled_messages` 直接请求 `messages.getScheduledHistory`，空列表立即返回；`delete_scheduled_message` 直接发送 `messages.deleteScheduledMessages`；`edit_scheduled_message` 通过 `Api::EditTextMessage` 编辑文本；`send_scheduled_now` 通过 `messages.sendScheduledMessages` 立即发送；后三者通过 `WithScheduledItem` 定位定时消息（组件未加载时自动触发加载并最多等待 1.5 秒）。
- 媒体与文件：`get_media_info` 只读取本地缓存消息的元数据；`download_media` 支持图片与文档（上限 50 MB），文档走 `DocumentData::save`、图片走 `PhotoData::createMediaView()->wanted(Large)` + `PhotoMedia::saveToFile`，下载失败会清理未完成文件；`send_existing_media` 依赖本地已缓存的源消息或 document/photo id；`send_photo` / `send_document` / `send_voice` / `send_album` / `send_video` / `send_animation` / `send_audio` / `send_video_note` 通过 `ApiWrap::sendFiles` + `FileLoadTask` 上传，后端等待本地回显确认最长 12 秒（控制通道命令超时 60 秒），大文件上传可能返回 queued 或触发控制通道超时；`send_voice` 仅支持 OGG/OPUS；`send_photo` 对非图片文件会回退为文档发送；`send_album` 限制 2–10 个文件且不能混发图片/视频与文档/音频（音频按文档类处理）；`send_video`/`send_video_note` 接受 mp4/mov/m4v/webm（其他视频容器可能被转码）；`send_animation` 接受动画 GIF 或视频并作为 animation 发送；`send_audio` 接受 mp3/m4a/aac/ogg/oga/opus/flac 并作为音乐消息发送（可覆盖 `title`/`performer`）；`send_video_note` 通过 `ApiWrap::sendVoiceMessage`（内存字节 + `SendMediaType::Round`）发送圆视频，文件上限 100 MB；`send_photo`/`send_document`/`send_album`/`send_video`/`send_animation` 的 `spoiler` 会写入本地媒体 spoiler 标记。
- 投票/Todo：`send_poll` / `send_todo_list` 通过 `Api::Polls::create` / `Api::TodoLists::create` 真实发送并等待服务端确认；`vote_poll` / `get_poll_results` / `close_poll` / `get_poll_voters` 通过 `messages.sendVote` / `messages.getPollResults` / `messages.editMessage` / `messages.getPollVotes` 实现，投票/关闭后会 `applyUpdates` 并立即返回最新投票状态，`vote_poll` 的 `options` 支持选项下标或精确文本/编码；`get_poll_voters` 支持按选项过滤与 `offset` 分页，按选项过滤时服务端返回 `input_option` 条目并补全所过滤选项的 `option`/`option_index`/`option_text`；选项/标题/任务为纯文本，题目和选项数量由服务端最终校验；`send_poll` 支持 `solution_media`（仅 `quiz=true`，经 `PollMediaUploader` 上传写入 `PollData.solutionMedia`，`PollDataToInputMedia` 带 `f_solution_media`），`get_poll_results` 额外返回 `solution`、`attached_media`、`solution_media`；Todo 清单可能需要 Telegram Premium。自定义 emoji 实体由 `ParseMessageTags` 接受 `custom_emoji` + `custom_emoji_id`，实际可用性由 Telegram 服务端/账号权限校验。
- 批量转发与翻译：`forward_messages_bulk` 一次转发 1–100 条已缓存消息（支持 `silent` 与未来 `schedule_date`），回调返回转发后的消息 id，12 秒未确认返回 queued；包含相册全部消息时由 Telegram 保留分组（`get_messages` 等消息对象在属于相册时额外返回 `grouped_id`，实测转发后的相册条目 `grouped_id` 相同）；`translate_message` 使用 `messages.translateText`，消息模式要求消息已缓存，文本模式可翻译任意文本，均受 Telegram 限流与语言支持影响。
- 只读扩展：`list_archived_chats` 读取归档文件夹（`Data::Folder::kId`）的本地会话列表，`fetch=true` 时通过 `ApiWrap::requestDialogs` 主动拉取并最多等待 8 秒；`list_folders` / `get_folder_chats` 基于 `Data::ChatFilters`，`folder_id: 0` 返回主会话列表，自定义文件夹成员来自本地已加载会话与过滤器规则，`get_folder_chats(fetch=true)` 在主列表未加载时等待其加载（最多 8 秒）；`list_stories` 基于 `Data::Stories`，`fetch=true` 时调用 `Stories::loadMore` 并等待来源加载（最多 8 秒）；`get_story` / `download_story_media` 通过 `Stories::lookup` + `Stories::resolve` 获取/解析单条故事，下载复用 `DownloadMediaData`（文档走 `DocumentData::save`，图片走 `PhotoData::createMediaView()->wanted(Large)`），上限 50 MB、后端超时 45 秒；`get_story_views` / `get_story_reactions` 支持 `offset` 分页：前者直接请求 `stories.getStoryViewsList`，后者对频道/他人故事请求 `stories.getStoryReactionsList`，对当前账号自己的故事改用 `stories.getStoryViewsList(reactions_first=true)` 并筛选带反应/转发/repost 的条目（`getStoryReactionsList` 对 `inputPeerSelf` 返回 `PEER_ID_INVALID`）。
- 账号扫描（10 个测试账号 0..9）：均没有活跃故事、已加入社区或自定义文件夹；账号 8（4 个归档会话）和账号 9（2 个归档会话）验证了 `list_archived_chats` 非空返回；`list_archived_chats` 的归档/取消归档往返在账号 0 验证通过。上述 0..9 限制已由扫码登录的未受限普通账号 10（非 Premium）补齐：真实故事成功路径（`send_story` 带 `media_areas`/`music`、`edit_story`、`get_story`、`get_story_views`、`get_story_reactions`、`download_story_media`、`delete_story`）、自定义文件夹 `rules`/`pinned_chats`/`exclude_chats` 与 `get_folder_chats`、Communities 创建/关联/折叠/封禁/参与者查询/取消关联均已在真实实例验证（见第 7 节）；账号 0..9 仍仅验证了空列表与错误路径。
- 社区：`list_communities` 调用 `communities.getJoinedCommunities` 并处理返回的 chats，读取 `ChannelData::isCommunity()` 的频道；`about` 与 `linked_peers` 来自 FullPeer（`CommunityInfo::applyLinkedPeers`），默认返回缓存值，`refresh=true` 时对每个社区 `requestFullPeer` 并最多等待 8 秒；`community` 参数可按 chat id 或 @username 只返回指定社区详情（先匹配已加入列表，再回退 `FindPeer`），找不到返回 `Community not found: <value>`。账号 10 已实测 `create_community`、`edit_community`、`delete_community`、`add_community_chat`（含 `visible=false`）、`remove_community_chat`、`set_community_collapsed`、`get_community_peer_link_requests`（空）、`approve_all_community_requests`/`decline_all_community_requests`（空列表）、`get_community_participant_chats`（自己/他人）、`ban_community_participant`/`unban_community_participant`；已关联会话再次 `add_community_chat` 返回 `PEER_LINK_NOT_MODIFIED`，`remove_community_chat` 后约 1 秒刷新才从 `linked_peers` 消失。
- 媒体 caption 编辑：`edit_caption` 通过 `Api::EditCaption` 修改媒体消息或相册条目的 caption，支持富文本实体与空字符串移除 caption；纯文本消息或 `allowsEditCaption()` 为 false 的媒体返回 `Message has no editable media caption.`；服务端拒绝（无权限、消息过旧等）返回 `Edit failed: <ERROR_TYPE>`。
- 频道阅读与加入/退出：`list_chats` / `list_archived_chats` / `get_folder_chats` 支持 `type` 过滤（`all`/`user`/`bot`/`group`/`channel`），`get_chat_info` 对频道/超级群返回 `am_in`、`am_creator`、`has_admin_rights`、`can_post_messages`、`slowmode_seconds`、`adds_signature`、`signature_profiles`、`is_public`、`invite_link`、`usernames`、讨论群（`discussion_link_known`/`discussion_chat_id`/`discussion_title`）、`linked_community_id`、`restricted_count`/`kicked_count`/`pending_requests_count`；`join_chat` 支持公开用户名/t.me 链接/chat id/邀请链接（`t.me/+hash`、`t.me/joinchat/hash`、`tg://join?invite=hash`），`leave_chat` 支持频道/超级群（`channels.leaveChannel`）和普通群（`messages.deleteChatUser`）；`create_channel` 支持 broadcast/megagroup/forum 并尝试创建永久邀请链接，`create_group` 通过 `messages.createChat` 新建普通群并返回 `missing_invitees`；`add_chat_members` 普通群逐个 `messages.addChatUser`、超级群/频道按 100 人分批 `channels.inviteToChannel`；`remove_chat_member` 普通群用 `messages.deleteChatUser`（支持 `revoke_history`）、超级群/频道用 `channels.editBanned` + `KickedRestrictedRights`；`edit_chat_info` 标题用 `messages.editChatTitle`/`channels.editTitle`、简介用 `messages.editChatAbout`；`export_invite_link` 直接调用 `messages.exportChatInvite` 并解析 `chatInviteExported`；`get_chat_settings` 汇总 `defaultRestrictions`/`adminRights`/`slowmodeSeconds`/`messagesTTL`/`hiddenPreHistory`/`joinToWrite`/`requestToJoin` 等字段；`get_join_requests`/`get_invite_importers` 通过 `messages.getChatInviteImporters` 读取待审批申请与邀请链接导入者；`get_message_by_link` 复用 `Api::SingleMessageSearch` 解析 `t.me/...` 与 `tg://...` 链接并拉取消息；`get_channel_admin_log` 支持查询/管理员过滤/游标分页；`get_post_comments` 通过 `messages.getDiscussionMessage` + `messages.getReplies` 读取帖子评论。实测 `@telegram` join/leave 往返、已加入频道 `already_member`、无效用户名 `USERNAME_NOT_OCCUPIED`、广播频道 `get_messages` 读取（修复了 `lastMessage()` 为本地客户端消息 id 导致缓存扫描起点错误的问题）、非管理员管理员日志 `CHAT_ADMIN_REQUIRED`、未开启讨论群频道评论 `MSG_ID_INVALID` 均通过；账号 0–9 新建频道返回 `USER_RESTRICTED`，账号 10 已验证 `create_channel`/`create_group` 成功创建、邀请链接全套与加入、超级群管理员成员列表/管理员日志、`add_chat_members`/`remove_chat_member`/`edit_chat_info`、需审批 `request_sent` 与 `get_post_comments` 成功返回（详见第 7 节账号 10 实测记录）；普通群退出按要求未在真实实例验证（mock 与代码路径已覆盖）。
- 扫码登录：`qr_login_start` 通过 `Main::Domain::add` 临时添加无会话账号并复用其 `MTP::Instance` 发送 `auth.exportLoginToken`；支持 DC 迁移（`loginTokenMigrateTo` → `setMainDcId` + `auth.importLoginToken`，最多 3 次）、两步验证（`SESSION_PASSWORD_NEEDED` → `account.getPassword` + SRP `auth.checkPassword`）、重复账号检测（`duplicate=true` 时 `auth.logOut` 临时会话并移除临时账号）以及 `qr_login_accept`（`auth.acceptLoginToken`，返回新会话的 `authorization` 信息）。新账号成功登录会走 `createSession` + `writeMtpData`/`writeAccounts`/`Local::sync` 持久化。实测（2026-12-22）：`qr_login_start`/`qr_login_poll` 生成二维码并由用户手机扫码，返回 `password_needed` 后用 `qr_login_submit_password` 提交两步验证密码成功登录全新账号（`status: "success", duplicate: false, account_index: 10, user_id: "1000000010", user_name: "Test User 10"`），账号持久化并在重启实例后仍可用；重复账号/取消/错误路径由默认回归覆盖。
- tdata 账号导入（`import_tdata_account`）：读取源 `tdata` 的 `key_data`（open/passcode wrap）和每个账号的 MTP 授权文件（`dbiMtpAuthorization`），通过 `Main::Account` + `Storage::Domain::startAdded` + `setMtpAuthorization` 新增账号并写入当前 `tdata`，`verify=true` 时用 `users.getFullUser(inputUserSelf)` 校验授权，401 授权失败会回滚（`forcedLogOut` + `removeRedundantAccounts`）并记入 `failed`。仅导入 MTP 授权，不复制源账号本地缓存。实测（2026-12-21，`D:/path/to/tdata` 35 个单账号 tdata）：33 个新账号导入成功且 `verified=true`（index 12–44，`get_me` 返回姓名/手机号），2 个重复导入进入 `skipped`（`reason: duplicate`），重启实例后 45 个账号全部恢复登录；把 `key_datas` 换成其他 tdata 的导致解不开授权文件时返回错误且不新增账号（`No accounts imported from tdata: account 0: mtp authorization file is missing or unreadable`）；错误路径（缺 path、路径不存在、不是目录、不是 tdata、参数类型错误）由默认回归覆盖。多账号 UI 导入与损坏授权文件边界已实测（2 个账号的 `baseAB` 导入 1 账号实例，进度/结果正确、账号数 3；损坏授权文件不新增账号）；带本地密码的多账号 `tdata` 与 MCP 传入正确 `passcode` 的成功导入也已实测（2026-12-22，见 5.149）；运行时 401 授权失败回滚已用 `tdata_tamper.py` 实测。
- 消息读取依赖本地缓存 + 单页历史请求；`edit_message` / `delete_message` / `forward_message` / `get_message_context` / `get_messages_by_ids` / 反应 / 置顶等要求消息已在本地缓存；`search_messages` 单次最多返回 50 条；消息对象在属于相册时额外返回 `grouped_id`。
- `search_global_messages`、`get_chat_members`、`get_invite_links`、`get_common_chats`、`list_forum_topics`、`get_topic_messages`、`get_message_reads`、`get_call_history`、`get_channel_stats`、`get_message_stats`、`get_user_photos`、`set_draft`、`clear_draft` 均为实时 MTProto 请求（12 秒超时），受网络、权限和 Telegram 限流影响；`get_chat_members` 普通群只支持 `recent`/`admins`（实测 `search`/`bots` 返回 `filter ... is only supported for supergroups and channels.`），`banned`/`kicked`/`search` 仅超级群/频道；实测超级群 `recent`/`admins`/`search`/`bots` 正常，`banned` 在非管理员账号返回 `CHAT_ADMIN_REQUIRED`；实测广播频道（TeleHub）非管理员调用返回 `CHAT_ADMIN_REQUIRED`（频道成员列表仅管理员可读）；`get_message_reads` 私聊受隐私设置限制（返回 `available: false` + `reason`），群组需有查看成员权限；`get_channel_stats`、`get_invite_links`、`get_message_stats` 需要管理员权限；`get_message_stats` 主要支持广播频道帖子，超级群消息可能被服务端拒绝。
- `get_full_user` / `get_chat_info` 默认使用缓存字段，传 `fetch: true` 会先调用 `ApiWrap::requestFullPeer` 主动请求 FullPeer（最多等待 8 秒，超时返回当前缓存）；`get_user_status` / `list_contacts` / `search_contacts` 仍只使用已加载的缓存数据。
- `send_message` 通过 `MTPmessages_SendMessage` + `sendPreparedMessage` 发送，支持 `disable_web_page_preview` / `web_page_preview`，服务端拒绝时返回真实错误类型（`Send failed: <ERROR_TYPE>`）；`send_contact` 也改为 `MTP_inputMediaContact` + `sendPreparedMessage` 并返回真实错误类型；`send_location` / `send_poll` / `send_todo_list` 同样返回服务端错误类型。
- `get_me` / `get_full_user` 返回的 `phone` 为本地缓存值；`get_message_link` 对无私 username 的私聊无法生成链接。
- `chat` 解析在主会话列表、`peerByUsername` 和已加载 Peer（数字 ID 回退，含归档会话，需重新编译后生效）中查找；未知用户名/未缓存 Peer 解析不了。
- 一次请求只操作一个账号，通过 `account_index` 切换。
- 控制通道端口冲突时自动顺延尝试后续 20 个端口，并把实际端口写入工作目录的 `control_server.json`；sidecar 可用 `TDESKTOP_CONTROL_PORT_FILE` 自动发现端口（连接失败会重读端口文件重试一次）。设置 `TDESKTOP_CONTROL_PORT_FILE` 时联系人别名文件使用该端口文件同目录的 `contact_aliases.json`，实现多实例隔离；未设置时仍共用 `sidecar/contact_aliases.json`。
- sidecar 使用 `ThreadPoolExecutor` 并发处理请求（响应按 `id` 匹配，可乱序），等待型工具不会阻塞其他调用；可选的 webhook 后台线程通过 `TDESKTOP_MCP_WEBHOOK_URL` 推送事件（失败退避重试、事件类型过滤、HMAC 签名）；已支持 MCP resources（`telegram://accounts|chats|unread|events` 及模板 `telegram://chats/{account_index}`、`telegram://unread/{account_index}`、`telegram://events/{since_id}`，`events` 等可订阅更新）、prompts（`summarize_unread`/`draft_reply`/`export_chat`）、`notifications/progress`、`structuredContent`/`outputSchema` 与可选限流（`TDESKTOP_MCP_RATE_LIMIT`/`TDESKTOP_MCP_WRITE_RATE_LIMIT`）；控制通道每个命令写入工作目录 `control_audit.jsonl`（仅 `ts/command/ok/duration_ms`，不记录参数与正文；内存缓冲约 1 秒/64 KB 批量 flush，超过 5 MB 轮转）；工具 schema/描述改动只改 `sidecar/telegram_mcp_server.py` 即可。

- 空列表路径 / 非空待验证清单：以下只读路径目前只验证了空列表或错误路径，非空数据待补测：`approve_community_request`/`decline_community_request`（非空待审批列表；`approve_all_community_requests`/`decline_all_community_requests` 只测了空列表）、`get_community_peer_link_requests` 非空、`get_archived_stories` 非空、`get_chat_boost_list` 非空、`get_archived_stickers` 非空结果（2026-12-23 检查全部 46 个测试账号均无归档贴纸包）；已补实机非空/写路径：`get_join_requests` 非空（`join_request` 分段申请后列出账号 1 请求）与 `get_invite_importers` 非空（审批通过后导入者列表含账号 1）、`get_pinned_stories` 非空与 `toggle_story_pinned`/`toggle_story_pinned_to_top` 真实置顶/取消置顶（`tier12` 分段在 `send_story pinned=true` 后断言，2026-12-23 实机通过；取消置顶后 `get_stories_by_id` 本地 `pinned_to_top` 刷新延迟仍存在，服务端 `get_pinned_stories` 已不返回 `pinned_to_top`）；`get_stories_by_id` 命中已有故事、真实置顶/取消置顶已于 2026-12-23 在导入的账号 11（`D:\path\to\tdata`，index 11–45 共 35 个新账号均可发故事）上验证；`edit_close_friends` 真实写入已于 2026-12-23 用账号 10 验证（设置 `1000000011` 后清空）。
- 待验证/未实现：向频道发故事仍受 `BOOSTS_REQUIRED` 限制；贴纸故事在协议层（`scheme.h`）无 `inputMediaSticker` 构造器、tdesktop `SendStoryMedia` 不支持，暂不实现；投票故事经实机验证服务端不支持（`MEDIA_FILE_INVALID`），已回退移除。Communities 非空审批（`get_community_peer_link_requests` 等）需要其他账号在客户端提交关联社区请求，当前控制通道没有提交入口，无法实机构造非空数据（`list_communities` 当前为空）；`get_chat_boost_list` 非空需要 Premium 账号；`get_archived_stickers` 非空仍受现有 46 个账号均无归档贴纸包限制。

后续扩展：

- 故事贴纸等更高级故事类型（`send_story` 目前支持图片/视频、音乐、相册、媒体区域；投票故事服务端不支持，已移除）。
- 受限能力：付费媒体/Stars（`inputMediaPaidMedia`）、Giveaway、内联 WebView/Bot App、频道故事（需 boost）、Premium 多故事相册排序等。
- 待实机验证的成功路径：`transcribe_voice` 成功转写（需 Premium 账号，非 Premium 返回 `PREMIUM_ACCOUNT_REQUIRED`）、`send_story_to_chat` 公开故事（非 Premium 账号故事配额耗尽）、`set_emoji_status` 成功设置（需 Premium/有效状态文档，非法文档返回 `DOCUMENT_INVALID`）、`report_messages`/`report_spam`/`report_reaction` 真实举报（按要求未做）。
- 服务端限制：`get_left_channels` 已通过 takeout 会话实现，但 Telegram 限制同一账号每 24 小时只能初始化一次 takeout 会话，冷却期内返回 `TAKEOUT_INIT_DELAY_<秒数>`；`get_search_results_calendar` 的 `filter=all` 返回 `FILTER_NOT_SUPPORTED`（需指定具体过滤器，如 `photo`）；`send_reaction` 多表情在非 Premium 账号上仅保留最后一个反应；`set_authorization_ttl` 在新建会话账号上返回 `FRESH_RESET_AUTHORISATION_FORBIDDEN`（老会话账号可修改）；`toggle_saved_dialog_pin` 需要该会话已有已保存历史，否则返回 `PEER_HISTORY_EMPTY`；`get_attach_menu_bot` 对无附件菜单的机器人返回 `BOT_INVALID`。
- 真实频道故事（需 boost/Premium 才能向频道发故事）与非空社区关联审批请求（`approve_community_request`/`decline_community_request` 非空列表）的回归；Premium 账号的多故事相册内排序/多故事同时活跃的回归。
- 尚未验证的路径：普通群退出（按要求不退出测试群）、Communities 非空审批请求的 `approve_community_request`/`decline_community_request`、广播频道故事的反应/浏览者列表（`send_story` 到频道返回 `BOOSTS_REQUIRED`）、多故事相册内排序（非 Premium 账号同时只能有 1 条活跃故事，需 Premium 账号或归档故事）、`toggle_todo_item` 真实勾选（`send_todo_list` 在非 Premium 账号返回 `PREMIUM_ACCOUNT_REQUIRED`，需 Premium 账号）、终止真实其他活跃会话（测试账号 10 的另一个 iPhone 会话未登出；`terminate_other_sessions` 在新会话上返回 `FRESH_RESET_AUTHORISATION_FORBIDDEN`）。
- Todo 附加媒体：MTProto `todoList` 与 tdesktop `TodoListData` 均无附加媒体字段，当前协议层不可实现。

---

## 9. 增量开发与编译建议

tdesktop 是单体工程，旧构建日志显示链接一次 `Telegram.exe` 约 3–4 分钟（Debug 212 秒、Release 195 秒），但**日常工具迭代不再需要动 tdesktop**：

| 改动内容 | 需要做什么 | 耗时 |
|---|---|---|
| 工具描述/schema/参数校验/MCP 协议细节/新增组合逻辑 | 改 `sidecar/telegram_mcp_server.py`，重启 sidecar 即可 | 秒级 |
| 已有控制命令的返回结构微调 | 改 `control/control_api.cpp` 后增量编译 + 链接 | 单文件编译 + 一次链接 |
| 新增需要访问 tdesktop 内部数据的命令 | 改 `control/control_api.cpp`（也许 `control_server.cpp`）+ sidecar 加对应工具 + 增量编译 | 单文件编译 + 一次链接 |

tdesktop 侧优化要点：

1. 保留 `out` 目录，只做增量构建：
   ```powershell
   cmake --build <repo>\tdesktop\out --config Debug --target Telegram
   ```
2. 不要改 `Telegram/SourceFiles/stdafx.h`（PCH，改它全量重编）；不要改 `core/application.h` 等被 360+ 个源文件包含的头文件；桥接启动钩子已放在 `application.cpp` 内部。
3. 新增文件只在 `Telegram/CMakeLists.txt` 注册一次，后续改 `.cpp` 不触发重配置。
4. 要确认语法时可先用 Ninja 只编译对象文件目标，再在需要运行验证时执行完整链接。
