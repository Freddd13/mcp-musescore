# Codex 安装与使用

## 从另一台电脑开始

随包的 piano-engraving 和 piano-midi-expression 各带一份可离线阅读的案例。打开“视图 → AI 连接”，点“配置 Codex”或“更新连接”，再在 Codex 中重新连接 MuseScore。配置时校验两份文件，在当前用户的 .agents/skills 下为缺少的技能创建独立副本。原有个人技能优先保留。配置文件备份留在 Codex 用户目录。检查连接时读取 portableGuide、edition 和 packageError 可区分随包资料、已安装的个人技能及缺件。源码版仍可沿用完整研究库。

0.133／MCP2.4起，可以在软件中独立启停、设置Codex启动并查看连接进程，步骤见[管理连接](CONNECTION_CONTROL.md)。更新连接路径时保留已有关闭状态。

## 读取MuseScore原生图片（0.141／MCP2.6）

打开要讨论的谱段，在“AI 连接”点“配置 Codex”并重新连接。在Codex说：“读取当前选段的音符和MuseScore原生谱图。”程序按当前排版提供PNG，连音组、延音和人工位置一起保留。

先用`get_score_identity`确认谱，再用`read_arrangement_context`取得`contextId`。`get_score_image(context_id, image_index=0)`返回图片和音符像素位置；用`nextImage`继续较长范围。引用共用同一读取版本。改谱后重新读取，继续比较和采用。

`undo`撤销最近修改，`redo`恢复刚撤销的一步。旧`show_score`用于音符示意，`get_score`用于LilyPond音符文本。

## 确认当前谱与标题（MuseScore 0.140／MCP 2.5）

1. 在乐谱标签页选中要讨论的总谱或分谱，打开“视图 → AI 连接”。
2. 第一次使用或升级后点“配置 Codex”，再到Codex重新连接。新包使用`bin/tools/mcp/2.7.2/MuseScoreMCP.exe`；程序会复制当前包的实际位置。
3. 多个程序窗口同时打开时，列表显示谱面标题、文件名、总谱／分谱、进程和版本。选一行，点“使用选中的窗口”。
4. 点“检查连接”，再在Codex说：“确认当前窗口、谱面标题、作品信息标题、文件名和选区。”

`get_score_identity`直接读取当前标签页。谱面标题、作品信息和文件名分别返回；默认显示谱面可见标题。尚未保存的修改、另存后的路径及分谱所属总谱也会返回。连接跟随所选程序窗口，切换该窗口中的标签页后再次读取即可。

编配使用`read_arrangement_context`读取选段；`get_score_data`保留结构音符入口；`get_score`提供LilyPond音符文本。现有`show_score`显示音符示意图，0.141起用get_score_image读取MuseScore原生选段图及相同版本的音符引用。

已有Codex关闭状态会保留，可在窗口勾选“允许 Codex 启动 MuseScore MCP”。查看进程及停止某条连接，见[管理连接](CONNECTION_CONTROL.md)。

## 使用完整程序包

0.63 起从 MuseScore 的“视图 → AI 连接”点“配置 Codex”，再点“检查连接”。打开多个窗口时选择谱名。在Codex重新连接MuseScore后，可以直接说“读取当前谱名和选区”。

程序包包含 `bin/tools/mcp/2.7.2/MuseScoreMCP.exe` 和运行文件。用户直接使用 exe；开发环境的 Python 与虚拟环境留在本仓库。

Codex 使用本地 stdio 启动命令。手动配置可从程序窗口复制，示例如下，路径按安装位置调整：

```toml
[mcp_servers.musescore]
command = 'E:\programming\funcodes\muse3_dev\MuseScore\msvc.install_repair_current_x64\bin\tools\mcp\2.7.2\MuseScoreMCP.exe'
args = ['--stdio', '--application', 'E:\programming\funcodes\muse3_dev\MuseScore\msvc.install_repair_current_x64\bin\MuseScore3Evo.exe']
startup_timeout_sec = 20
tool_timeout_sec = 60
```

配置默认保存在 `~/.codex/config.toml`。程序修改 MuseScore 一项前会备份，保留其它设置。移动程序后再点“配置 Codex”更新路径。可用 `codex mcp list` 检查登记。

AI 连接受程序旁 `kumo.ini` 的 `features/enable_exp_feature` 控制。关闭后，MCP 仅提供开关状态查询。开启并重启程序后重新连接 Codex。

## 从源码运行与 0.62 及更早程序

下面保留开发者和旧程序的安装方法。新程序使用上面的完整程序包即可。

## 1. 安装 Python 服务、注册 MCP 与 skill

在本项目根目录运行（需要已安装 uv 和 Codex CLI）：

```powershell
pwsh -NoProfile -File .\scripts\install-codex.ps1 -WhatIf
pwsh -NoProfile -File .\scripts\install-codex.ps1
codex mcp get musescore
```

安装器使用 Python 3.13 的项目 `.venv`，自动安装 requirements，将服务注册为 `musescore`，并把 `skills/mcp-musescore` 复制到 `$HOME/.agents/skills/mcp-musescore`。已有同名 skill 先备份到项目 `.cache/skill-backups`，不删除文件。MCP 的同名配置会更新，因此已有自定义 `musescore` 配置时先保存它。用 `-SkipMcp`、`-SkipSkill` 或 `-SkipEnvironment` 跳过对应步骤；`-Scope Project` 改为项目 `.agents/skills`，MCP 仍注册到用户配置。安装 skill 本身不会自动连接 MuseScore。

也可手动注册：

```powershell
codex mcp add musescore --env 'MCP_MUSESCORE_DIR=E:\programming\funcodes\mcp-musescore' -- E:\programming\funcodes\mcp-musescore\.venv\Scripts\python.exe E:\programming\funcodes\mcp-musescore\server.py
```

或在已有 `~/.codex/config.toml` 中加入此表（不要覆盖其他配置；路径按机器调整）：

```toml
[mcp_servers.musescore]
command = 'E:\programming\funcodes\mcp-musescore\.venv\Scripts\python.exe'
args = ['E:\programming\funcodes\mcp-musescore\server.py']
startup_timeout_sec = 20
tool_timeout_sec = 60
```

跨机器使用自己的 checkout 路径；`MCP_MUSESCORE_HOST`/`MCP_MUSESCORE_PORT` 可配置 Python 连接，默认 `127.0.0.1:8765`。端口改变时也要修改 QML 的 `port`。不要将 `ws://127.0.0.1:8765` 填作 MCP 的 HTTP 地址。

## 2. 在 MuseScore 3 Evolution 中启动插件

1. 把根目录 `musescore-mcp-websocket.qml` 复制到 MuseScore **编辑 → 偏好设置 → 常规 → 文件夹 → 插件** 指定的目录。建议使用该目录的 `mcp-musescore` 子目录，保留其他插件。
2. 在插件管理器启用插件，打开乐谱，从 **插件 → MuseScore API Server** 运行。只启用而没有运行时端口不会开启。启动插件不再重置乐谱选择。
3. Windows 需要同 Qt SDK 的 `qml/QtWebSockets` 模块和 `bin/Qt5WebSockets.dll`。本机 0.10/0.11 独立安装原有 QML 模块，但 DLL 缺失；本轮只添加了该 DLL，SDK Qt5Core 与安装 Qt5Core 的 SHA256 完全一致。其他机器应从构建该 MuseScore 的同版本、同架构、同编译器 SDK 部署，不能混用 Qt 6/不同 ABI。
4. 开启新 Codex 聊天，使新的 MCP 配置生效。执行 `ping_musescore`、`get_capabilities`、`get_score_data` 验证连接。服务由 Codex 自动启动，无需另外常驻运行 Python。

插件绑定本机回环地址。一个 MuseScore 插件实例占用 8765；重新运行出现占用时先关闭原插件/对应应用实例，避免同时运行两个桥接插件。

## 3. 使用 skill

在 Codex 输入：

```text
$mcp-musescore 分析当前钢琴谱第1–8小节的和声、左右手跨度与声部进行，先给建议。
$mcp-musescore 在当前选定位置写入四分音符C4，并读取乐谱核验。
$mcp-musescore 检查第9–16小节的休止、延音和声部，列出净书建议。
```

skill 支持自然语言自动匹配。`get_score_data` 提供原始 JSON，`get_score` 保留 LilyPond 阅读视图。小节从 1 开始，谱表/声部从 0 开始；自定义选区的末谱表包含在范围内，末 tick 不包含。写入失败且 `outcomeUnknown=true` 时先读谱，不能直接重复加音。批处理失败会返回完成数和失败下标；已完成动作仍保留，不是整体事务。

在 0.182.0 预览版选中几个音或一段小节，右键选“钉选这段给 AI”。在侧栏选择“给两版左手改写”，检查需要保留的内容。点“复制段落说明”后粘贴到 Codex。播放过程中也可以用 `read_pinned_passage` 取得当前窗口的钉选要求、原生图、原曲片段、MIDI 轨概况及音符。用返回的 `contextId` 提交一至三版，不需要再选一遍。

点“基于这版继续改”会把所选写法交给下一次读取。请在 Codex 提出新要求，提交相对原谱的完整新版。更换电脑时，从新目录的“视图 → AI 连接”更新连接并新开会话。检查工具列表包含 `read_pinned_passage`。

`list_score_staves` 查看全部谱表，`open_instrument_dialog` 打开乐器对话框。静音在混音器设置，钢琴插件在“音源与效果”设置。

## 4. 验证与故障定位

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
$env:MCP_MUSESCORE_DIR = (Get-Location).Path
& .\skills\mcp-musescore\scripts\check-mcp-musescore.ps1
```

检查脚本先编译/导入服务，再进行真实 WebSocket ping。没有运行插件时应报错；mock 测试通过不等于连接了真实软件。原生宿主测试可运行 `scripts/test-native-bridge.py --exe <MuseScore3Evo.exe> --score <测试谱.mscx>`；它使用隔离设置、offscreen 和静音模式，不改当前打开的谱，也不保存输入测试谱。

安装在项目外的 skill 脚本请设置 `MCP_MUSESCORE_DIR`；Windows 默认系统 Python 3.7 不适用，必须使用项目 `.venv`。

依据：[Codex MCP 官方文档](https://developers.openai.com/codex/mcp)、[Codex skills 官方文档](https://developers.openai.com/codex/skills)。

## 查看运行版本

在MuseScore的“AI连接”点“刷新连接列表”，展开“Codex连接”。MCP版本列显示每个实际进程的版本；旧连接仍在运行时，状态处提示重新连接。先在Codex的MCP设置关闭再开启musescore；当前对话仍缺少新工具时，退出并重新打开Codex，再继续原对话。

get_capabilities返回mcpClient.version，get_score_identity确认当前谱，get_score_image读取同次选段的原生PNG。配置位置和本机启动方式见[OpenAI官方MCP说明](https://developers.openai.com/codex/mcp/)。
