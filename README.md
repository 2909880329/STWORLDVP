# TaoistWorld

**当前阶段：M1.1 整改完成（只修复 M1 已发现问题），等待负责人与 ChatGPT 重新审核；未开始 M2。** 最新可运行包为 `D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe`：主菜单 → 第一人称道观前院灰盒 → 沿石板路到三清殿空壳入口 → 准星对准导览牌按 E；现已重做天空/SkyLight/主光/室内补光/曝光，修正鼠标 Y 方向并降低灵敏度。没有道长对话、上香、正式神像/供桌/香炉、藏经阁陈设、八字 UI、数据库或 LLM。

## 当前状态

| 项目 | 状态 |
|---|---|
| 计划与审批 | v0.1 已获“确认”；负责人后续授权 M0→M1，并在实机验收指出问题后**只授权 M1.1 整改**。见 [审批记录](docs/planning/approval-record.md)、[M0 门禁](docs/planning/gate-decision-m0-start.md) |
| ENV-01 / PoC-01 | 通过；工具链与确定性四柱验证证据：[ENV-01](docs/verification/env-01-toolchain.md)、[PoC-01](docs/verification/poc-01-report.md) |
| M1 可走动场景 | 原实现与证据保留：[M1 报告](docs/verification/m1-report.md)（`7a9110e`，34 块几何/双光/无天空） |
| **M1.1 整改** | **已实现并完成编译、DX12/headless 打包版自动回归；待重新审核**：[M1.1 报告](docs/verification/m11-report.md)、[光照前后对比](docs/verification/m11-light-comparison.md)。最终日志 `TAOISTWORLD_M11_SMOKE_OK move=1 collision=1 interaction=1 mouse_x=1 mouse_y=1 mouse_x_left=1 mouse_y_up=1 pitch_clamp=1 jump=1 ekey=1`，两路退出码 0、`Error:`/`Fatal error`=0 |
| GitHub | 公开仓库 [2909880329/STWORLDVP](https://github.com/2909880329/STWORLDVP)；M1.1 之前最新基线 `7a9110e`（M1）；本轮提交见远端当前 `main`。许可证未定，**无 LICENSE** |
| M2+ | **未开始，也无授权** |

门禁索引：[gate-status.md](docs/verification/gate-status.md)。

## M1.1 已修复

1. **第一人称鼠标视角**
   - 方向修正：鼠标下移看向下（raw MouseY +40 → pitch **−1.26°**）、上移看向上（raw −40 → **+1.26°**）；鼠标右移 yaw **+1.26°**、左移 **−1.26°**。四个方向均由打包版内注入真实 Enhanced Input 轴事件验证通过（非 OS 物理鼠标）。
   - 灵敏度：`MouseLookSensitivity=0.45`；在 UE 默认鼠标轴 0.07°/raw 之上乘 0.45 → **0.0315°/raw**（旧 M1 的 0.45×，降低 55%）。改常量可调。
   - 俯仰：夹紧 **±85°**（raw 极端输入实测 +85.00°/−85.00°），不无限翻转。
2. **光照/曝光重设计**
   - `USkyAtmosphereComponent` 可见天空 + `USkyLightComponent` `bRealTimeCapture=true`、强度 1.15；主方向光重设 `(-34°,-18°)`、强度 4.0、参与大气；两盏冷/暖室内点补光（34 cd、20 cd）与两盏灯笼点光（各 9 cd），均 `SetCastShadows(false)`。
   - 全局 `UPostProcessComponent` Histogram 自动曝光：`ExtendDefaultLuminanceRange=0` 实测下白点亮度**有界 0.03…4.5**（不是 EV）、`Bias=0`、速度 3/2、Bloom 0.25；不靠无限调亮。
   - 屏幕亮度实测：旧 M1 殿前 `<8/255` 占 **12.05%**、P10=0；新入口视图 **0.448%**、P10=40.14；新殿内正向 **<8/255 占 0.00%**、均值 106.36/255；抬头看屋顶视角均值 105.33、仍有约 2.72% 的极暗像素（<8/255）与约 1.25% 高光（>235/255），非整片黑。详见 [光照对比](docs/verification/m11-light-comparison.md)、[m11-light-metrics.json](docs/verification/m11-light-metrics.json)。
3. **灰盒可读性（仍不是 M2 正式陈设）**
   - 运行时 141 个引擎 Cube 块（旧 34）：24 块庭院铺地、墙脚/腰线/压顶、双色石板路、门洞木门套+深底金面牌匾、门廊柱础/柱头、墙裙、殿内 12 块地砖、木梁/椽子/屋架檐口；两盏旧灯笼改为各 9 部件层级灯笼（石基、束腰、暖橙灯罩、檐盖、顶饰）。无新增 `.uasset/.umap`；殿内仍**无神像/供桌/香炉/道长/书架**，只有空背板框帮助辨认尺度。
   - 主菜单、HUD、角色、GameMode、可交互 Actor、输入绑定与配置保留原样；门洞仍 220×360 cm；装饰大多 `NoCollision` 不阻挡原碰撞，W 位移与实撞墙回归通过。
4. **回归测试新增：** `tools/check_m11.py`、`tests/test_m11_deliverables.py`；原 M0/M1 检查、旧 M1 日志/截图与 `tests/test_prep_deliverables.py` 全部保留。还注入验证了 Space 起跳/落地（Z 98.2→180.1→98.2，nullrhi；DX12→161.5→98.2）和 E 键真实映射（`focus=M1_GuideSign toast_empty=0 ok=1`）；W 位移 1676–1679 cm、撞墙停 X≈996。

## 交付与证据

- **新打包程序（仓库外）**：`D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe`（47 文件约 650.53 MB，UE 5.9.0 Development；launcher SHA-256 `F3F69DFF…69CFB`，payload exe SHA-256 `1359E6E5…27D6CC`）。人工启动时**不要带** `-M1SmokeExit`；操作仍为菜单点击进入/画质/退出，WASD 移动、鼠标环视、Space 跳跃、E 交互。
- **编译/打包日志**：[m11-ue-editor-build.log](docs/verification/m11-ue-editor-build.log)（`Result: Succeeded`，11.29 s）、[m11-ue-package.log](docs/verification/m11-ue-package.log)（`BUILD SUCCESSFUL`，168.07 s，UAT ExitCode=0）。
- **两路最终冒烟**：[m11-ue-smoke-gpu.log](docs/verification/m11-ue-smoke-gpu.log)（DX12，退出码 0）、[m11-ue-smoke.log](docs/verification/m11-ue-smoke.log)（headless，退出码 0）；均无 Error/Fatal/Assertion；汇总见 [m11-ue-results.txt](docs/verification/m11-ue-results.txt)。
- **截图（2560×1440，最终打包版自己抓取）**：室外 [起点](docs/verification/m11-screenshots/m11-exterior-start.png)、[行走](docs/verification/m11-screenshots/m11-exterior-walk.png)、[入口](docs/verification/m11-screenshots/m11-exterior-entrance.png)；殿内 [正向看后墙](docs/verification/m11-screenshots/m11-interior-forward.png)、[抬头看屋顶](docs/verification/m11-screenshots/m11-interior-roof.png)、[回望门洞](docs/verification/m11-screenshots/m11-interior-toward-door.png)；[主菜单](docs/verification/m11-screenshots/m11-menu.png)。
- **前后对比**：[光照前后四图拼版](docs/verification/m11-light-before-after.png)（左旧 M1 / 右新 M1.1：庭院、殿前），[殿内三图拼版](docs/verification/m11-interior-contact-sheet.png)；旧图仍为 M1 提交里的原截图。
- **一键自检**：`tools/check_m11.py`，最终输出见 `docs/verification/m11-local-check.log`（本轮实跑）。原 `check_m1.py`、`check_m0.py` 保留可用。

## 仍需负责人实机确认 / 边界

- 自动注入鼠标轴/按键/空格与程序内断言**不等于**人工手感验收。请双击新 `TaoistWorld.exe` 实际试：上下左右看的方向与灵敏度（0.45× 固定常量，如需更慢/更快实机再调）、行走/Space/E/画质/退出、室外天空与殿内亮度在真实显示器上是否舒服。
- 已知：仍是低细节灰盒实时照明，无天空/光照烘焙/正式美术/音效；殿内抬头视角仍有少量暗角与局部高光；无 FPS/显存/多 GPU/Shipping/CI；`-M1SmokeExit`/截图开关仍在开发构建代码里；画质按钮、鼠标环视真实手感等 M1 未人工项仍应人工确认。完整清单见 [M1.1 报告 §6](docs/verification/m11-report.md)。
- UAT/编辑器会在 `Config/DefaultEngine.ini` 末尾回写随机 AndroidFileServer 配置段，提交前已再次移除；重新构建后请丢弃该自动段。D-15 许可证与提交身份仍待确认。
- **只做到 M1.1 修复，停在重新审核门禁；没有启动 M2。**

## 历史交付索引

- 计划：[《MVP 开发实施计划 v0.1》Word](docs/planning/MVP开发实施计划_v0.1_待确认.docx) / [PDF](docs/planning/MVP开发实施计划_v0.1_待确认.pdf) / [Markdown](docs/planning/MVP开发实施计划_v0.1_待确认.md)；[需求分析与追踪矩阵](docs/requirements/需求分析与追踪矩阵.md)。
- 证据：[M1.1 报告](docs/verification/m11-report.md)、[M1 报告](docs/verification/m1-report.md)、[M0 报告](docs/verification/m0-report.md)、[ENV-01](docs/verification/env-01-toolchain.md)、[PoC-01](docs/verification/poc-01-report.md)、[阶段 0 筹备验证](docs/verification/prep-test-report.md)。
- 以上证据均不等于完整 MVP-01～14 通过，也未代替负责人/ChatGPT 的重新审核。
