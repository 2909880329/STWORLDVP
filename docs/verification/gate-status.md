# ENV-01 / PoC-01 / M0 门禁状态

**更新时间：2026-12-29（Asia/Shanghai）　总体结论：ENV-01 通过、PoC-01 技术验证通过、M0 工程基线任务完成；等待负责人确认 M0 后再进入 M1。**

| 门禁项 | 状态 | 可复核证据 |
|---|---|---|
| 负责人确认计划 v0.1、D-01～D-16 按推荐项；随后指示继续 | 已确认 | `docs/planning/approval-record.md`、`docs/planning/gate-decision-m0-start.md` |
| PoC-01 确定性四柱最小验证 | **技术验证通过**（仅四柱切片） | `docs/verification/poc-01-report.md`；`poc-01-pytest.raw.txt`：`74 passed in 6.36s`；2,412 个节令审计 `poc-01-term-audit.json` |
| PoC 落地参数 `1900–2100`、±120 秒安全窗口、未知时间日柱两候选 | **M0 启动按推荐项采用**；M4 正式规则书时最终冻结 | `gate-decision-m0-start.md`、`bazi-rule-scope.md` |
| ENV-01：Python 3.12 独立 `.venv`、VS 2022 17.14.47、MSVC、Windows SDK、CMake | 通过 | `env-01-toolchain.md`、`env-01-vs-components.txt`、`pip check` |
| ENV-01：UE 5.9.0 安装、实际 C++ 编译与启动 | 通过 | `D:\UE\UE_5.9`；`env-01-ue-build.log`；`env-01-ue-commandlet-smoke.log`（`ENV01_SMOKE_OK`，退出码 0） |
| **M0-01 仓库/治理** | 完成 | 公开 GitHub 仓库、本地/远端基线、PR/Issue 模板、流程/门禁记录、依赖锁定；许可证未选定，不加 LICENSE |
| **M0-02 UE5 工程骨架/Windows Development 打包启动退出** | **完成，待负责人确认** | [m0-report.md](m0-report.md)；`m0-ue-editor-build.log`（`Result: Succeeded`）；`m0-ue-package.log`（`BUILD SUCCESSFUL`，ExitCode=0）；`m0-ue-packaged-smoke.log`/`m0-ue-packaged-smoke-gpu.log`（退出码 0，含 smoke 启动/退出标记） |
| **M0-03/04 FastAPI 骨架/配置/日志/错误/测试/本地检查** | **完成，待负责人确认** | `GET /health`、统一错误信封、OpenAPI 契约、[m0-report.md](m0-report.md)；`m0-pytest.raw.txt` 100 passed；`m0-api-smoke.txt`；`m0-local-check.log` |
| D-15 身份/许可证收尾 | **待负责人最终确认**（不阻断 M0 结果审阅） | 身份暂用 GitHub noreply 的 repo-local 配置；许可证未选定，无 LICENSE；见 `docs/planning/d15-repository-record.md` |
| M1+ 可玩功能 | **未开始，符合门禁要求** | 无主菜单/输入/关卡/交互/对话/八字业务 API/DB/LLM；`client/Unreal/TaoistWorld` 仅 M0 骨架 |

## 当前只待负责人

- 审阅 [M0 报告](m0-report.md) 并确认是否授权进入 **M1 可走动场景**（主菜单、第一人称控制/碰撞、前院灰盒、通用交互提示）。M1 也不提前实现对话/八字/持久化。
- 最终确认 D-15 的提交身份与许可证（可暂不添加开源许可证、保留所有权利）。
