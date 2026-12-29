# ENV-01 / PoC-01 门禁状态

**更新时间：2026-12-29（Asia/Shanghai）　总体结论：ENV-01 通过、PoC-01 技术验证通过；M0 尚未开始，等待负责人确认并落实 D-15。**

| 门禁项 | 状态 | 可复核证据 |
|---|---|---|
| 负责人确认计划 v0.1、D-01～D-16 按推荐项 | 已确认 | `docs/planning/approval-record.md` |
| PoC-01 确定性四柱最小验证 | **技术验证通过**（仅四柱切片） | `docs/verification/poc-01-report.md`；`poc-01-pytest.raw.txt`：`74 passed in 6.36s`；2,412 个节令审计 `poc-01-term-audit.json` |
| PoC 证据落地参数：支持范围 1900–2100、±120 秒安全窗口、未知时间日柱两候选 | **待负责人随门禁确认** | `docs/verification/poc-01-report.md` §5 |
| ENV-01：Python 3.12 独立 `.venv` | 通过 | `.venv\Scripts\python.exe --version` 为 3.12.10；`.venv` 中 74 项测试通过；`pip check` 正常 |
| ENV-01：VS 2022 17.14.47 / MSVC / Windows SDK / CMake | 通过 | `env-01-toolchain.md`；`env-01-msvc-version-build.log`；`env-01-vs-components.txt`；两个 C++ 工作负载与 CMake 3.31.6 实查 |
| ENV-01：Unreal Engine 5.9.0 安装、识别、实际 C++ 编译与启动 | **通过** | `D:\UE\UE_5.9`，Build.version 5.9.0 CL 61469031；`env-01-ue-build.log`（UBT `Result: Succeeded`）；`env-01-ue-commandlet-smoke.log`（`ENV01_SMOKE_OK`，退出码 0） |
| D-15：Git 本地仓库、GitHub 远端、提交身份、许可证 | **远端基线已建立；身份/许可证待负责人最终确认** | `docs/planning/d15-repository-record.md`：公开仓库 `STWORLDVP`，首个基线 `76ce1116` 已推送，远端当前 `main` 与本地一致；许可证明细未添加 LICENSE |
| M0 游戏/后端工程 | **未开始，符合门禁要求** | `client/` 仍只有 README；`server/` 只有已批准 PoC 领域模块和测试，无 HTTP/DB/LLM |

## 当前只待负责人

- 审阅并确认 ENV-01、PoC-01 门禁，以及 PoC 落地的三项规则参数（`1900–2100`、±120 秒安全窗口、未知时间普通日期日柱两候选）。
- 最终确认 D-15：确认/修改当前 repo-local 的 GitHub noreply 提交身份，并明确许可证（可暂不添加开源许可证、保留所有权利）。远端已配置并推送，不伪造 Issue/PR。

UE 安装验证是通过负责人在 Epic Games Launcher 手动安装以及之后的本机命令行构建/启动证据完成的；桌面自动化访问 Epic Launcher 的授权请求曾超时，最终未用于安装操作。负责人告知安装完成后，实际引擎位于 `D:\UE\UE_5.9`。
