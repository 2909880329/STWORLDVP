# M1 可走动场景阶段报告

**日期：2026-12-29（Asia/Shanghai）　状态：M1 工程任务实现完成、自动冒烟通过；等待负责人确认 M1 门禁后才进入 M2**

依据已批准计划及负责人“继续”的授权，范围仅为 M1-01～M1-04。**M1 没有实现 M2+ 的殿堂陈设、道长对话、上香、八字表单/API/报告、数据库或 LLM。**

## 1. 交付与验收证据

### M1-01 主菜单、进入测试世界、退出与基础画质

- `client/Unreal/TaoistWorld/Source/TaoistWorld/UI/TaoistWorldMainMenuWidget.*`：C++ 原生 UMG（`UUserWidget` + WidgetTree），无 Blueprint 资产；默认地图仍是引擎 `/Engine/Maps/Entry`，整个 M1 不新增 `.umap/.uasset`。
- 启动后先停在主菜单（`TAOISTWORLD_M1_MENU_CREATED ok=1`）：标题/范围说明、操作提示、**进入测试世界**、**画质：中 · 点击切换**、**退出游戏**。三个按钮绑定 `OnClicked`；进入调用 `StartGameplayFromMenu()`，退出调用 `FPlatformMisc::RequestExit(false)`，画质按钮按低/中/高/极高循环，使用 `UGameUserSettings::SetOverallScalabilityLevel/ApplySettings/SaveSettings`。
- 实际打包版以 2560×1440 渲染并在主菜单停下，截图为 `m1-screenshots/m1-menu.png`（中文字体正常、按钮可见，背景为同一灰盒场景压暗）；画质标签在运行日志中为“画质：中  ·  点击切换”。
- **自动化的边界**：冒烟脚本直接调用与“进入测试世界”按钮同一的 `StartGameplayFromMenu()`（不是模拟系统鼠标点击），因此按钮的 OnClicked 接线、实际鼠标点击、画质按钮点击/持久化和退出按钮属于代码已实现但尚待负责人实机点按确认的手动项；不宣称“鼠标点击自动化已通过”。

### M1-02 第一人称移动、视角、跳跃、交互与碰撞

- `M1/TaoistWorldFirstPersonCharacter.*`：ACharacter，胶囊半径 34 cm、半高 90 cm；第一人称相机挂胶囊、相对眼高 64 cm；`bUseControllerRotationYaw=true`、相机 `bUsePawnControlRotation=true`；步行速度 420 cm/s、跳跃初速 430 cm/s、空中控制 0.25、最大台阶 35 cm。
- `M1/TaoistWorldPlayerController.*`：Enhanced Input C++ 运行时动作与映射上下文（无输入资产）——W/S→前后、A/D→右左（S/A 用 `UInputModifierNegate`）、MouseX/MouseY→Yaw/Pitch、Space→Jump（Started/Completed）、E→Interact（Started）。`TAOISTWORLD_M1_INPUT_BOUND component=EnhancedInputComponent actions=6`、`TAOISTWORLD_M1_INPUT_CONTEXT_ADDED ok=1`。菜单阶段 `UIOnly`，进入后 `GameOnly` 并隐藏鼠标。
- **实跑 W 移动**：打包客户端用 `FInputKeyEventArgs::CreateSimulated(W, IE_Pressed/IE_Released)` 注入 Enhanced Input，从 `(-700.0,0.0,98.2)` 走到 `(978.8,0.0,98.1)`（null RHI）/`(975.0,0.0,98.2)`（DX12），水平位移 **1678.8 / 1675.0 cm**，`ok=1`；到达三清殿门洞附近（入口目标 X≈1000）。该路径是平地直走，不将脚本移动说成人工探索。
- **碰撞实跑**：传送到 `(850,-300,100)` 面向实墙按住 W 1.15 秒；DX12 最终 `(995.8,-300,92.2)`、位移 145.8 cm 后被阻挡（墙前表面 X≈1030，胶囊半径 34 → 中心应停在约 X≈996），`ok=1`；null RHI `(996.0,-300,92.2)` `ok=1`。证实墙/地板碰撞生效，不是无碰撞穿模。
- **未自动实测项**：真实 OS 鼠标自由环视、Space 跳跃的实际手感、后退/横移人工体验没有在脚本中逐项注入；输入绑定代码、动作数量、上下文和 W 事件链路已实证。M1 门禁的人工作业：打开打包程序实际点按钮、用鼠标环视、按空格/AD/S/E 核对交互与退出手感。

### M1-03 前院、路径、边界与基础光照

- `World/TaoistWorldYard.*` + `M1/TaoistWorldGameMode.*`：UE 5.9 C++ GameMode 在引擎空白地图中运行时生成 **34 个带碰撞的立方块**（`blocks=34`），不修改引擎模板或引入外部资产。组成：
  - 前院地面（X −1000…1050，Y ±750，顶面 Z=0）与三清殿空壳地面；
  - 后墙、左右围墙、入口两侧挡墙围合；**12 块石板**沿 Y=0 从起点铺到门洞；两根灯笼柱地标；
  - 三清殿空壳：前墙含 **220 cm 宽、360 cm 高敞开门洞**、侧墙、后墙、屋顶、门廊柱和门楣牌；门洞可步行通过收集碰撞，空壳内部无任何陈设。M2 才做殿堂陈设/道长/上香，不把空壳说成 MVP-03 通过；
  - 基础光照：一个可移动方向光作主光（强度 7）+ 一个无阴影前向补光（强度 2）让门廊和空壳内可读；不依赖天空大气/实时天光捕获。
- 运行日志 `blocks=34 guide_sign=1`，自动行进 1675–1679 cm 到入口且未掉出场景；截图为实际打包运行画面 `m1-screenshots/m1-courtyard-approach.png`（石板路、门洞、牌匾、灯笼柱可见）与 `m1-hall-approach.png`（入口空壳内景，仍为灰盒）。截图由打包运行的 `FScreenshotRequest` 捕获并含 UMG HUD。
- 已知限制：所有物体都是低细节灰盒、纯色材质与简单方向光；没有天空/阴影氛围/贴图/模型/音频；无三维手/手持物、无导航网格/碰撞体之外美术优化。M2 可优化或替换占位，不将 M1 称为美术成品。

### M1-04 通用交互检测/提示、测试与证据

- `World/TaoistWorldInteractable.*`：`ATaoistWorldInteractableActor` 是通用可交互基类/灰盒导览牌（可由后续阶段继承）；带提示文本、响应文本、交互 ID、OnInteract。控制器每帧用第一人称相机向 Visibility 通道做 **450 cm** 单线追踪，忽略自身；焦点改变时更新 HUD 提示；E 触发 `Interact` 并显示四秒响应 toast。
- `UI/TaoistWorldHudWidget.*`：C++ UMG HUD：中心准星 `+`、底部交互提示 `TextBlock`、临时 toast。冒烟瞄准导览牌后日志：`FOCUS id=M1_GuideSign` → `INTERACT_PROMPT id=M1_GuideSign` → `INTERACT id=M1_GuideSign`，`SMOKE_INTERACTION ok=1 id=M1_GuideSign prompt_empty=0 toast_empty=0`。`m1-courtyard-approach.png` 还可见沿路出现过的响应提示（测试场景占位：沿石板路前行到三清殿入口，并非正式剧情/道长对话）。没有任务/NPC/上香/存档系统。
- 证据文件：
  - `m1-ue-editor-build.log`：最终代码编辑器目标编译退出码 0、`Result: Succeeded`。
  - `m1-ue-package.log`：最终代码 BuildCookRun 退出码 0、`BUILD SUCCESSFUL`、`BuildCookRun time: 167.35 s`、`AutomationTool exiting with ExitCode=0`。
  - `m1-ue-smoke.log`（null RHI）与 `m1-ue-smoke-gpu.log`（DX12 渲染）：均 `TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1`，均有菜单创建/进入世界/交互 prompt 和 toast/到达入口/撞墙/`LogExit: Exiting.`；最终两份日志扫描 `Error:`=0、`Fatal error`=0。可读汇总 `m1-ue-results.txt`。
  - `m1-screenshots/` 三张真实运行截图为 2560×1440 PNG；hash/大小见 `m1-ue-results.txt`。截图仅作画面证据，玩法数据仍以真实运行日志为准。
  - 一键检查 `tools/check_m1.py` **实跑退出码 0**（输出 `m1-local-check.log`）：证据/范围/源码检查通过；筹备+M1 范围测试 `Ran 17 tests in 0.151s / OK`；后端+PoC 回归 `100 passed in 7.13s`（无失败/跳过）。M1 只改客户端与文档，后端 `/health` 契约及 100 项回归保持通过。

## 2. 复跑命令

```powershell
# 一键 M1 检查（源码/范围/真实日志与截图标记 + 筹备/后端回归；需项目 .venv）
cd D:\NBxiangmu
.\.venv\Scripts\python.exe -X utf8 .\tools\check_m1.py

# 打包程序交互启动（人工测试：主菜单 → 进入测试世界；WASD/鼠标/空格/E；画质按钮/退出）
& 'D:\Dev\TaoistWorld-M1-Build\Windows\TaoistWorld.exe'

# 打包程序自动冒烟（约 8 秒后自行退出；不要与人工启动同时运行）
& 'D:\Dev\TaoistWorld-M1-Build\Windows\TaoistWorld.exe' -M1SmokeExit -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes
```

UE 编辑器编译/UAT 打包命令保持 M0 README 的方式，仅将工程目录相同；具体输出在 `m1-ue-*.log`。**注意**：本机 UAT 会在 `Config/DefaultEngine.ini` 末尾自动写入 AndroidFileServer 随机 SecurityToken 段落；该自动生成段落已从提交的配置中移除，不是项目配置/密钥。

## 3. 已知问题、未做与 M1 门禁

- 自动冒烟核心通过：菜单创建并进入世界、Enhanced Input 的 W 位移、墙体碰撞、入口可达、导览牌焦点/提示/响应、正常退出 0。最终渲染冒烟无引擎 Error。
- 需负责人亲自确认的手动项：真实鼠标点击进入/退出/画质切换、鼠标环视方向与灵敏度、空格跳跃、A/S/D 及连续操作手感、画质持久化；当前不将这些写为“人工已验证通过”。
- **未开始 M2+**：没有上香/香炉、道长 NPC/对话 UI/台词、藏经阁/书架、八字业务表单、报告/收藏、数据库、账号/会话、LLM。M1 的 `ATaoistWorldInteractableActor` 只为后续阶段预留通用通道，不代表 M2 功能。
- **状态：M1 代码与自动验证完成，停在 M1 门禁。** 请负责人确认是否接受 M1 并授权进入 M2（以开发书为准：代表性殿堂/入口引导陈设与后续阶段范围）；并请方便时明确 D-15 许可证及提交身份。
