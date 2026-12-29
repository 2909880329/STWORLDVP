# ENV-01 / PoC-01 / M0 / M1 / M1.1 门禁状态

**更新时间：2026-12-30（Asia/Shanghai）　总体结论：ENV-01、PoC-01、M0 已完成；M1 已实现并进入 M1.1 整改。M1.1 整改（鼠标视角、光照、灰盒可读性）已完成实现、编译、打包、两路自动冒烟和回归，等待负责人与 ChatGPT 重新审核；未开始 M2。**

| 门禁/任务 | 状态 | 可复核证据 |
|---|---|---|
| 计划 v0.1、D-01～D-16；历代“继续”/M1.1 整改授权 | 已确认 | `docs/planning/approval-record.md`、`docs/planning/gate-decision-m0-start.md` |
| ENV-01 工具链/UE 5.9 | 通过 | `env-01-toolchain.md`、`env-01-ue-build.log`、`env-01-ue-commandlet-smoke.log` |
| PoC-01 四柱核心 | 技术验证通过 | `poc-01-report.md`：74 passed；2,412 节令；`bazi-rule-scope.md` |
| M0 工程基线 | 完成 | `m0-report.md`：100 passed；`/health`、配置/日志/错误契约；UE M0 编译/打包/启动退出 |
| **M1 可走动场景** | 已完成并实机运行，随后按反馈整改 | `m1-report.md`（`7a9110e`）；`m1-ue-smoke*.log`、`m1-screenshots/` |
| **M1.1 鼠标 Y 轴/灵敏度/俯仰限位** | **实现并自动回归通过，待人工重测手感** | `M1/TaoistWorldPlayerController.h/.cpp`：`MouseLookSensitivity=0.45`、`MaxLookPitchDegrees=85`；两路最终日志四方向全部 `ok=1`：X→yaw ±1.26°（左/右），Y→pitch −1.26°（下）/+1.26°（上），极端±6000→±85.00°夹紧；详见 `m11-report.md` §1；有效灵敏度 0.0315°/raw（旧 0.07°/raw） |
| **M1.1 天空/SkyLight/主光/室内补光/曝光** | **实现并实跑通过，待审核/人工观感** | `World/TaoistWorldYard.h/.cpp`：SkyAtmosphere、bRealTimeCapture SkyLight 1.15、SunLight 4.0(-34,-18)、内补光34/20cd、灯笼2×9cd（无阴影点光）、Histogram 自动曝光白点边界 0.03..4.5/bias0/speed3,2/bloom.25（extend_luminance_range=0 实测）；两路 `blocks=141 point_lights=4`、`auto_exposure=1`；`m11-light-comparison.md`/`m11-light-metrics.json` |
| **M1.1 灰盒可读性/灯笼/入口** | **实现，低于正式美术标准，非 M2 陈设** | `TaoistWorldYard.cpp`：141 块（旧34）、24铺地、墙裙/腰线/压顶/檐口/木梁椽/12地砖/门套/牌匾/两盏9部件灯笼；无新资产；截图 `m11-exterior-*.png`、`m11-interior-*.png` |
| **M1.1 编译/打包/冒烟/回归** | **全部实际完成，退出码 0** | `m11-ue-editor-build.log`（Result Succeeded，11.29 s）；`m11-ue-package.log`（BUILD SUCCESSFUL，168.07 s，UAT ExitCode=0）；`m11-ue-smoke-gpu.log`、`m11-ue-smoke.log`（均退出 0、Error/Fatal/Assertion=0、`TAOISTWORLD_M11_SMOKE_OK ...`）；`m11-ue-results.txt`；`m11-local-check.log` |
| M1.1 亮度对比实测 | 改善已量化 | 旧 M1 殿前 `<8/255` 12.05%、P10=0；新入口 0.448%、P10=40.14；新殿内正向 `<8/255` 0.00%、均值106.36；屋顶抬头均值105.33、仍有2.72%暗角/1.25%高光；新室外116.24（旧153.78，不是无限提亮）；`m11-light-metrics.json` |
| D-15 身份/许可证 | 待负责人最终确认（不阻断审核） | 身份暂用 GitHub noreply repo-local；未定许可证、无 LICENSE |
| **M2+** | **未开始且无授权** | 无道长/对话/上香/正式陈设/八字UI/DB/LLM；OpenAPI 仍只有 `/health`；`server/` 未修改 |

## 当前只待负责人

1. 用新包 `D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe`（正常启动，不带诊断参数）实机试：鼠标上下左右方向与灵敏度 0.45× 是否合意；室外/入口/殿内光照、屋顶背光面与亮度过渡在真实显示器上是否自然；实际点按主菜单/画质/退出、Space/E/WASD 手感。
2. 审阅 [M1.1 报告](m11-report.md)、[光照前后对比](m11-light-comparison.md) 并交 ChatGPT 重新审核；**通过前不开始 M2**。
3. 方便时确认 D-15 提交身份与许可证（可暂不添加开源许可证、保留所有权利）。
