# TaoistWorld

**当前阶段：M0 工程基线任务已完成，等待负责人确认后才进入 M1。** 仓库中现在只有 M0 允许的最小 UE5 C++ 骨架、`GET /health` 后端骨架与确定性 PoC-01 四柱核心；**没有主菜单、第一人称探索、道观/殿堂/藏经阁场景、道长对话、八字 API/UI、数据库或 LLM 代码**。

## 当前状态

| 项目 | 状态 |
|---|---|
| 计划与门禁决定 | 计划 v0.1 已获“确认”；ENV-01/PoC-01 通过后负责人指示继续，记录见 [approval-record.md](docs/planning/approval-record.md) 与 [M0 启动门禁](docs/planning/gate-decision-m0-start.md) |
| ENV-01 工具链 | 通过：Python 3.12.10 `.venv`；VS Community 2022 17.14.47（Game/Desktop C++）；MSVC 19.44.35230；Windows SDK 10.0.26100.0；CMake 3.31.6；UE 5.9.0 在 `D:\UE\UE_5.9`。见 [ENV-01 记录](docs/verification/env-01-toolchain.md) |
| PoC-01 四柱核心 | 技术验证通过：74 项通过；2,412 个节令核对。见 [PoC 验证报告](docs/verification/poc-01-report.md) |
| **M0 工程基线** | **任务完成、待确认**：100 项自动化测试通过（PoC 74 + M0 配置/API 26）；UE 编辑器目标编译、Windows Development 打包、打包客户端启动并干净退出（退出码 0）；实际回环 API `/health` 200、404 JSON 错误信封。见 [M0 阶段报告](docs/verification/m0-report.md) |
| GitHub | 已推送到公开仓库 [2909880329/STWORLDVP](https://github.com/2909880329/STWORLDVP)；首个基线 `76ce1116`；提交身份使用 GitHub noreply 的 repo-local 配置；许可证未选定，**未添加 LICENSE**。见 [D-15 记录](docs/planning/d15-repository-record.md) |
| M1+ | **未开始**：需负责人确认 M0 结果后再进入 M1 可走动场景 |

完整门禁索引：[gate-status.md](docs/verification/gate-status.md)。

## M0 实际交付

- **UE 客户端骨架**：`client/Unreal/TaoistWorld/TaoistWorld.uproject`（一个 Runtime 模块 + 最小 `UTaoistWorldGameInstance` 诊断退出开关。默认地图为引擎自带空白 `/Engine/Maps/Entry`，不是游戏关卡；M0 无玩法/输入/资产）。编译 `Result: Succeeded`；`BuildCookRun` 输出 `BUILD SUCCESSFUL`（约 350 s）；打包客户端 `D:\Dev\TaoistWorld-M0-Build\Windows\TaoistWorld.exe` 两次实跑退出码 0（含 null RHI 与正常 DX12）。详见 [UE 客户端说明](client/Unreal/TaoistWorld/README.md) 与 [M0 报告](docs/verification/m0-report.md)。
- **后端 M0 骨架**：`server/src/taoistworld/` 下提供 FastAPI `create_app()`、唯一业务端点 `GET /health`、分层环境配置与 `.env.example`、字段白名单 JSON 日志、请求 ID、统一错误信封（404/405/422/500）。契约 [m0-health.openapi.json](docs/architecture/contracts/m0-health.openapi.json)；无业务路由、数据库、认证或 LLM。
- **测试与脚本**：`server/tests/` 新增 26 项配置/API/日志/错误测试，均通过；一键检查 [tools/check_m0.py](tools/check_m0.py) 实跑成功（[m0-local-check.log](docs/verification/m0-local-check.log)）；原样全量测试输出 [m0-pytest.raw.txt](docs/verification/m0-pytest.raw.txt)（`100 passed in 7.46s`）；真实 API 回环证据 [m0-api-smoke.txt](docs/verification/m0-api-smoke.txt)。
- **数据/契约治理**：已建立 [contracts/](docs/architecture/contracts/README.md) 与 [data-dictionary/](docs/architecture/data-dictionary/README.md) 入口，未超出 M0 建表或冻结业务接口。
- 已知非阻断现象：M0 空白引擎地图启动日志有 `LogEnhancedInput ... Null player input`（因尚无玩家/输入系统），进程仍正常退出 0；不作为输入/玩法验收，M1 自己创建玩家和地图后再评估。

## 需要负责人确认

1. **M0 门禁**：确认以上工程基线结果，授权进入 M1“可走动场景”。M1 才做主菜单、第一人称移动/视角/碰撞、小型道观灰盒与通用交互提示；不提前做对话/八字/持久化。
2. **D-15 收尾**：确认或修改当前 repo-local 提交身份，明确许可证（可暂不添加开源许可证、保留所有权利）；这不阻断 M0 结果审阅，但须保持透明。

## 复跑

```powershell
cd D:\NBxiangmu
# 一键 M0 检查（autotests + 真实编译/打包/启动/API 证据标记）
.\.venv\Scripts\python.exe -X utf8 .\tools\check_m0.py

# 后端 + PoC 全量测试（100 项；当前结果 100 passed in 7.46s）
cd D:\NBxiangmu\server
..\.venv\Scripts\python.exe -X utf8 -m pytest -v --durations=8

# 本地 API（只绑定回环）
..\.venv\Scripts\python.exe -X utf8 -m uvicorn taoistworld.main:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log
```

UE 编译/打包/运行命令见 [client/Unreal/TaoistWorld/README.md](client/Unreal/TaoistWorld/README.md) 与 [M0 阶段报告](docs/verification/m0-report.md)；环境/依赖锁定：[server/requirements.lock](server/requirements.lock)、[server/README.md](server/README.md)。

## 历史交付索引

- 计划：[《MVP 开发实施计划 v0.1》Word](docs/planning/MVP开发实施计划_v0.1_待确认.docx) / [PDF](docs/planning/MVP开发实施计划_v0.1_待确认.pdf) / [Markdown](docs/planning/MVP开发实施计划_v0.1_待确认.md)；[需求分析与追踪矩阵](docs/requirements/需求分析与追踪矩阵.md)。
- 证据：[ENV-01](docs/verification/env-01-toolchain.md)、[PoC-01](docs/verification/poc-01-report.md)、[M0](docs/verification/m0-report.md)、[阶段 0 筹备验证](docs/verification/prep-test-report.md)、[初始环境快照](docs/verification/environment-audit.json)、[来源文档清单](docs/verification/source-document-manifest.json)。
- 以上筹备/环境/PoC/M0 证据均**不等于** MVP-01～14 玩法验收通过；未开始 M1+。
