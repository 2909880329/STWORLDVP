# M0 启动门禁记录

**日期：2026-12-29（Asia/Shanghai）**

| 门禁 | 证据/决定 | 结论 |
|---|---|---|
| ENV-01 | `docs/verification/env-01-toolchain.md`：Python/VS/MSVC/SDK/CMake 与 UE 5.9.0；`env-01-ue-build.log` 显示 `Result: Succeeded`；`env-01-ue-commandlet-smoke.log` 显示 `ENV01_SMOKE_OK`、`result 0` | 通过 |
| PoC-01 | `docs/verification/poc-01-report.md`：74 项测试通过；2,412 节令核对；三项参数建议见报告 §5 | 技术验证通过 |
| 规则参数 | 负责人看到报告和参数说明后明确指示“继续啊……文档让你干嘛接着干啊”；按推荐值采用 `1900–2100`、±120 秒安全窗口、未知时间日柱两候选作为后续工作基线（M4 正式规则书确认） | M0 启动接受；M4 前正式冻结 |
| D-15 | 仓库 `https://github.com/2909880329/STWORLDVP` 公开；首个基线已推送 `76ce1116`，后续文档提交 `23c6d74` 已校验；提交身份暂用 GitHub noreply 的 repo-local 配置；许可证未选定且不添加 LICENSE | 允许开始 M0；许可证/身份可后续确认 |

**范围**：只执行计划 M0-01～M0-04：仓库规范、UE5 工程骨架与 Windows Development 打包启动/退出冒烟、FastAPI 健康检查/配置/脱敏日志/错误基础、自动测试与阶段证据。**不含 M1+**：不做主菜单/第一人称探索、不做殿堂/藏经阁、不做对话、不做八字 API/UI、不做数据库或 LLM。M0 完成后提交证据，待负责人确认才进入 M1。
