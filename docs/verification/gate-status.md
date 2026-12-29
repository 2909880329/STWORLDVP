# ENV-01 / PoC-01 / M0 / M1 门禁状态

**更新时间：2026-12-29（Asia/Shanghai）　总体结论：ENV-01、PoC-01、M0 通过并已据负责人指示进入 M1；M1 实现与自动冒烟完成，等待负责人确认 M1 后再进入 M2。**

| 门禁项 | 状态 | 可复核证据 |
|---|---|---|
| 计划 v0.1、D-01～D-16；后续“继续”授权 | 已确认 | `docs/planning/approval-record.md`、`docs/planning/gate-decision-m0-start.md` |
| PoC-01 四柱领域核 | 技术验证通过 | `docs/verification/poc-01-report.md`：74 passed；2,412 节令；规则范围/参数见 `docs/architecture/bazi-rule-scope.md`（M4 前正式评审） |
| ENV-01 工具链/UE 5.9 | 通过 | `env-01-toolchain.md`、`env-01-ue-build.log`、`env-01-ue-commandlet-smoke.log` |
| M0 工程基线 | 完成并经指示推进 | [m0-report.md](m0-report.md)：100 passed；UE M0 编译/打包/启动退出；`GET /health`、配置/日志/错误契约；GitHub 基线 `58dbf11` |
| **M1-01 主菜单/进入/退出/基础画质** | **实现完成，自动进入交接；实际鼠标点按待人工确认** | `UI/TaoistWorldMainMenuWidget.*`；DX12 菜单截图 `m1-screenshots/m1-menu.png`；日志 `TAOISTWORLD_M1_MENU_CREATED ok=1`、`ENTER_WORLD active=1`。画质按钮 `UGameUserSettings` 四档循环；真实点击/持久化未自动注入 |
| **M1-02 第一人称移动/视角/跳跃/交互/碰撞** | **核心自动冒烟通过；鼠标/跳跃手感待人工确认** | `M1/TaoistWorldFirstPersonCharacter.*`、`M1/TaoistWorldPlayerController.*`；`INPUT_BOUND actions=6`、`CONTEXT_ADDED ok=1`；W 前进 1675–1679 cm、墙碰撞停 X≈996；见 `m1-report.md` 与 `m1-ue-smoke*.log` |
| **M1-03 前院/路径/围墙/空壳殿堂入口与光照** | **实现并实跑可达；灰盒，不是美术/完整殿堂验收** | `World/TaoistWorldYard.*`：34 碰撞块、12 石板、220×360 cm 门洞；截图 `m1-courtyard-approach.png`/`m1-hall-approach.png`；无 M2 陈设 |
| **M1-04 通用交互检测/提示/测试/证据** | **自动冒烟通过** | `World/TaoistWorldInteractable.*`、`UI/TaoistWorldHudWidget.*`；`FOCUS/INTERACT_PROMPT/INTERACT id=M1_GuideSign`、`prompt_empty=0 toast_empty=0`；最终 headless+DX12 `TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1`、退出码 0、日志无 Error/Fatal；`m1-ue-results.txt`、`m1-report.md` |
| D-15 身份/许可证收尾 | 待负责人最终确认（不阻断阶段推进） | 身份为 GitHub noreply 的 repo-local 配置；未见 LICENSE；`docs/planning/d15-repository-record.md` |
| M2+（正式殿堂陈设/道长对话/上香/藏经阁/八字 UI 等） | **未开始，符合门禁** | 无 M2 目录/资产/接口；OpenAPI 仍仅 `/health`；无 DB/LLM |

## 当前只待负责人

- 实机打开 `D:\Dev\TaoistWorld-M1-Build\Windows\TaoistWorld.exe`：鼠标点击主菜单进入、画质循环、退出；试鼠标环视/Space/A/S/D/E 与走到门洞的手感。审阅 [M1 报告](m1-report.md) 后**确认是否接受 M1 并授权进入 M2**。
- 方便时确认 D-15 的提交身份与许可证（可暂不添加开源许可证、保留所有权利）。
