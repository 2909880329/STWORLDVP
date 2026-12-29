# TaoistWorld

**当前阶段：M1 可走动灰盒已完成实现与自动冒烟，等待负责人确认 M1 门禁后才进入 M2。** 现在可以运行 Windows 打包版：主菜单 → 第一人称前院灰盒 → 沿石板路走到三清殿空壳入口 → 准星对准导览牌按 E 看到提示/响应。没有道长对话、上香、藏经阁陈设、八字 UI、数据库或 LLM。

## 当前状态

| 项目 | 状态 |
|---|---|
| 计划与审批 | v0.1 已获“确认”；负责人逐次指示“继续”，当前已从 M0 推进到 M1。见 [审批记录](docs/planning/approval-record.md)、[M0 门禁](docs/planning/gate-decision-m0-start.md) |
| ENV-01 / PoC-01 | 通过；工具链与确定性四柱验证证据见 [ENV-01](docs/verification/env-01-toolchain.md)、[PoC-01](docs/verification/poc-01-report.md) |
| **M1 可走动场景** | **实现完成、自动冒烟通过、待负责人确认**：C++ 原生 UMG 主菜单（进入/画质/退出）、Enhanced Input 第一人称控制、34 块运行时灰盒前院/路径/围墙/三清殿空壳/门洞、射线焦点/HUD 提示/E 交互、双方向光照。真实打包版 DX12 与 null RHI 均运行/退出码 0，日志 `TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1`；见 [M1 报告](docs/verification/m1-report.md) |
| GitHub | 公开仓库 [2909880329/STWORLDVP](https://github.com/2909880329/STWORLDVP)；M0 最新基线 `58dbf11`，M1 交付提交见远端当前 `main`；许可证未定，**无 LICENSE** |
| M2+ | **未开始**：需确认 M1 门禁后才进入下一阶段 |

门禁索引：[gate-status.md](docs/verification/gate-status.md)。

## M1 实际交付

- **打包运行入口（仓库外产物）**：`D:\Dev\TaoistWorld-M1-Build\Windows\TaoistWorld.exe`。人工操作：主菜单鼠标点按钮，世界中 WASD 移动、鼠标环视、Space 跳跃、E 对导览牌交互。生产源码/说明见 [客户端 README](client/Unreal/TaoistWorld/README.md)。
- **真实截图（游戏内捕获，含 UI）**：
  - [主菜单](docs/verification/m1-screenshots/m1-menu.png)
  - [庭院入场：石板路/门洞/牌匾/灯笼柱](docs/verification/m1-screenshots/m1-courtyard-approach.png)
  - [入口空壳内部](docs/verification/m1-screenshots/m1-hall-approach.png)
- **自动验证结果**：最终编辑器编译退出码 0 `Result: Succeeded`；BuildCookRun `BUILD SUCCESSFUL`（167.35 s，退出码 0）；打包版 headless 与 DX12 均退出码 0；W 注入经 Enhanced Input 使角色由 X=−700 前进至 X≈975–979（1675–1679 cm）；朝实墙继续 W 停在 X≈996（位移约 146 cm）；相机瞄准导览牌得到 `id=M1_GuideSign`、非空 prompt 与 toast。最终两份冒烟日志 `Error:`=0、`Fatal error`=0。材料：[m1-ue-smoke-gpu.log](docs/verification/m1-ue-smoke-gpu.log)、[m1-ue-smoke.log](docs/verification/m1-ue-smoke.log)、[m1-ue-results.txt](docs/verification/m1-ue-results.txt)。
- **已知自动覆盖边界**：真实人工鼠标点菜单/画质/退出、鼠标环视方向与灵敏度、Space 跳跃手感、A/S/D 连续体验、画质持久化没有由自动冒烟完全覆盖，需负责人实机确认。场景为低细节灰盒、空壳殿堂、无天空/音频/正式陈设，不冒称美术成品或 MVP-03/04 通过。
- **未提前做 M2+**：无道长 NPC/对话、香炉/上香、藏经阁/书架/书架交互、八字表单/API/报告、数据库、账号/LLM。

## 最近门禁与复跑

- 负责人人工验收入口：启动上述 `TaoistWorld.exe`，按主菜单提示试进入/画质/退出，进入后试 WASD、鼠标、Space、E 与走到门洞。详细待确认项见 [M1 报告 §3](docs/verification/m1-report.md)。
- 一键 M1 检查（源码/证据标记/范围守卫 + 筹备/后端回归）：`tools/check_m1.py`，结果 `docs/verification/m1-local-check.log`（本轮实跑）。
- 后端/PoC 全量测试：`cd server; ..\.venv\Scripts\python.exe -X utf8 -m pytest -v --durations=8`；M0 已验证 `100 passed`，M1 只改客户端，最终回归结果见 M1 报告。
- 自动冒烟与编译/打包命令、AndroidFileServer 自动配置副作用说明见 [客户端 README](client/Unreal/TaoistWorld/README.md) 与 [M1 报告](docs/verification/m1-report.md)。

## 历史交付索引

- 计划：[《MVP 开发实施计划 v0.1》Word](docs/planning/MVP开发实施计划_v0.1_待确认.docx) / [PDF](docs/planning/MVP开发实施计划_v0.1_待确认.pdf) / [Markdown](docs/planning/MVP开发实施计划_v0.1_待确认.md)；[需求分析与追踪矩阵](docs/requirements/需求分析与追踪矩阵.md)。
- 证据：[M0 阶段报告](docs/verification/m0-report.md)（100 项后端/PoC 测试、`/health` API、UE 最小编译/打包/启动基线）；[ENV-01](docs/verification/env-01-toolchain.md)、[PoC-01](docs/verification/poc-01-report.md)、[阶段 0 筹备验证](docs/verification/prep-test-report.md)。
- 以上证据均不等于完整 MVP-01～14 通过；M1 的 MVP-01/02 以负责人门禁确认为准，M2+ 未开始。
