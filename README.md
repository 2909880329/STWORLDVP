# TaoistWorld

**当前阶段：ENV-01 通过、PoC-01 技术验证通过；负责人确认门禁并落实 D-15 前不开始 M0。** 仓库中仍没有 TaoistWorld 的 UE 游戏工程、HTTP API、数据库或 AI 调用。

## 当前门禁状态

| 项目 | 状态 |
|---|---|
| 计划与决策 | 负责人在本对话回复“确认”：D-01～D-16 按推荐项；记录见 [approval-record.md](docs/planning/approval-record.md) |
| **PoC-01 四柱核心** | **技术验证通过**：`74 passed in 6.36s`，0 failed/error/skip；仅限四柱切片，见 [PoC 验证报告](docs/verification/poc-01-report.md) 与 [原样 pytest 日志](docs/verification/poc-01-pytest.raw.txt) |
| **ENV-01 工具链** | **通过**：Python 3.12.10 `.venv`；VS Community 2022 17.14.47（Game/Desktop C++ 工作负载）；MSVC 19.44.35230；Windows SDK 10.0.26100.0；CMake 3.31.6；**UE 5.9.0（CL 61469031）在 `D:\UE\UE_5.9`**。实际编译 `EnvSmokeEditor` 成功，UnrealEditor-Cmd 运行临时工程 commandlet 返回 0。见 [ENV-01 记录](docs/verification/env-01-toolchain.md) |
| D-15 | **远端基线已建立**：本地 Git 仓库与 GitHub 公开仓库已推送对齐（首个基线 `76ce1116`，后续文档提交见远端当前 `main`）；提交身份暂用 GitHub noreply 本地配置，许可证仍待负责人选定（未添加 LICENSE） |
| M0 | **未开始**：等待负责人确认 ENV/PoC 门禁与三项规则参数，并最终确认 D-15 身份/许可证 |

汇总证据索引见 [gate-status.md](docs/verification/gate-status.md)。

## 请负责人确认/提供

1. **PoC 证据落地三项规则参数**：候选支持年份 **1900–2100**；节气临界 **±120 秒安全窗口**；按已批准的 23:00 换日，**未知时间时普通日期的日柱也为两候选**。完整理由见 PoC 报告第 5 节。
2. **D-15 最终确认**：仓库已公开并推送（见 [仓库配置记录](docs/planning/d15-repository-record.md)）。请确认或修改提交显示名/邮箱，以及许可证选择（可暂不添加开源许可证、保留所有权利）。在确认前不开始 M0。

## 关键文件

| 文件 | 用途 |
|---|---|
| [PoC-01 验证报告](docs/verification/poc-01-report.md) | 真实测试、规则行为、独立核对、限制与门禁确认项 |
| [ENV-01 工具链记录](docs/verification/env-01-toolchain.md) / [安装后环境审计](docs/verification/environment-after-env01.json) | 已装版本、C++ smoke、UE 工程编译与 commandlet 干净退出证据 |
| [UE 编译日志](docs/verification/env-01-ue-build.log) / [UE 运行 smoke 日志](docs/verification/env-01-ue-commandlet-smoke.log) | `Result: Succeeded` / `ENV01_SMOKE_OK` 与退出码 0 |
| [八字四柱规则与支持范围](docs/architecture/bazi-rule-scope.md) / [ADR-001 历法后端](docs/architecture/ADR-001-bazi-calendar-backend.md) | 已实现口径、版本、安全窗口与选型理由 |
| [节令交叉审计](docs/verification/poc-01-term-audit.json) | 1900–2100 共 2,412 个节令：最大差异 54.169249 秒、平均 15.584338 秒 |
| [《MVP 开发实施计划 v0.1》（Word）](docs/planning/MVP开发实施计划_v0.1_待确认.docx) / [PDF](docs/planning/MVP开发实施计划_v0.1_待确认.pdf) / [Markdown](docs/planning/MVP开发实施计划_v0.1_待确认.md) | 已批准的总体计划（保留提交评审版本；状态更新以审批记录和验证报告为准） |
| [需求分析与追踪矩阵](docs/requirements/需求分析与追踪矩阵.md) / [原始开发书副本及抽取](docs/requirements/) | 需求、缺口、MVP-01～14 映射；原件 SHA-256 未变 |

## 已实现内容与边界

- `server/src/taoistworld/domain/bazi/` 是唯一新增产品代码：纯确定性的四柱领域核心。`server/tests/` 为独立期望向量、性质测试及核对器；无 HTTP/DB/LLM 代码。
- `lunar-python==1.5.1`（MIT）为生产候选；`sxtwl==2.0.7` 仅作测试核对器，其许可证文本不完整，不进入生产依赖/分发。
- 60 条独立期望向量（44 条可计算、16 条预期拒绝）+ 12 个性质/边界测试 + 2 个来源隔离检查，共 74 项。
- 只支持四柱；不含藏干、十神、五行、大运、农历、真太阳时、HTTP API、数据库、LLM。
- ENV-01 的临时 UE 验证工程放在仓库外 `D:\Dev\ENV01-Smoke`，从官方 `TP_Blank` 模板复制并加入诊断 commandlet，不是 TaoistWorld 客户端工程，不代表 M0 已开始。
- 当前机器 C 盘可用空间约 11 GiB；UE、项目和后续缓存均在 D 盘（约 248 GiB 可用）。

## 复跑

在项目根目录 `D:\NBxiangmu`：

```powershell
# PoC 测试（项目自有 .venv；Python 3.12.10）
cd D:\NBxiangmu\server
..\.venv\Scripts\python.exe -X utf8 -m pytest -v --durations=8
..\.venv\Scripts\python.exe -X utf8 tests\audit_term_agreement.py

# 计划/准备材料与门禁范围检查（17 项；使用已安装的 Python 3.12 标准库）
cd D:\NBxiangmu
& 'D:\Dev\Python312\python.exe' -X utf8 -m unittest discover -s tests -v

# 安装后环境快照（只读探测）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\env_audit.ps1 -OutputDirectory .\docs\verification -BaseName environment-after-env01

# 临时 UE 验证工程重新编译与可退出 smoke（不属于 TaoistWorld 客户端）
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\Build.bat" EnvSmokeEditor Win64 Development -Project="D:\Dev\ENV01-Smoke\EnvSmoke.uproject" -WaitMutex -NoHotReload'
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "D:\Dev\ENV01-Smoke\EnvSmoke.uproject" -run=EnvSmoke -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes'
```

PoC 包锁见 [server/requirements-poc.lock](server/requirements-poc.lock)，服务端说明见 [server/README.md](server/README.md)。

## 历史筹备交付

阶段 0 的 [验证报告](docs/verification/prep-test-report.md)、[原样日志](docs/verification/prep-tests.raw.txt)、[环境初始快照](docs/verification/environment-audit.json) 与 [源文档清单](docs/verification/source-document-manifest.json) 保留供追溯；不替代 ENV-01/PoC-01 的实际证据，也不证明任何 MVP-01～14 验收项通过。
