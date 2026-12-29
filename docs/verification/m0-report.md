# M0 工程基线阶段报告

**日期：2026-12-29（Asia/Shanghai）　状态：M0 任务完成，等待负责人确认后才进入 M1**

依据已批准计划及 `docs/planning/gate-decision-m0-start.md`。本阶段只建立工程基线：**没有主菜单、第一人称探索、道观/殿堂/藏经阁场景、道长对话、八字 API/UI、数据库或 LLM 代码**。

## 1. 任务完成情况

### M0-01 仓库与治理基线

- 本地 Git `main` 与 GitHub 公开仓库 `https://github.com/2909880329/STWORLDVP` 对齐；首基线 `76ce1116`；repo-local 提交身份为 GitHub noreply（不改全局配置）；许可证未由负责人选定，**未添加 LICENSE**。见 `docs/planning/d15-repository-record.md`。
- 补齐 `.github/pull_request_template.md`、`.github/ISSUE_TEMPLATE/task.md` 与 `docs/engineering/development-workflow.md`；沿用 `.gitignore`、`.gitattributes`、`.editorconfig`。
- `server/pyproject.toml` 固定 M0 依赖，`server/requirements.lock` 为当前 `.venv` 完整锁定（`pip check` 无冲突）；PoC 阶段锁文件保留为历史快照。
- M0 门禁与继续范围：`docs/planning/gate-decision-m0-start.md`。

### M0-02 UE5 Windows 工程骨架、编译、打包与启动/退出

| 检查 | 实际结果 |
|---|---|
| 工程位置 | `client/Unreal/TaoistWorld/TaoistWorld.uproject`（TaoistWorld Runtime 模块，C++；无玩法代码） |
| 引擎 | UE **5.9.0**，CL 61469031，`D:\UE\UE_5.9`（版本证据见 `env-01-toolchain.md`） |
| 编辑器目标编译 | `Build.bat TaoistWorldEditor Win64 Development …`，**退出码 0，`Result: Succeeded`**，实际编译模块/`UTaoistWorldGameInstance` 并链接 `UnrealEditor-TaoistWorld.dll`（约 73.31 s）；日志 `m0-ue-editor-build.log` |
| Windows Development 打包 | `RunUAT.bat BuildCookRun -project=… -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive … -map=/Engine/Maps/Entry -unattended -utf8output -nocompileeditor`，**退出码 0，`BUILD SUCCESSFUL`**，`BuildCookRun time: 350.42 s`；日志 `m0-ue-package.log` |
| 打包产物 | `D:\Dev\TaoistWorld-M0-Build`（仓库外），41 个文件约 0.64 GB；启动器 `Windows\TaoistWorld.exe` 文件版本 `++UE5+Release-5.9-CL-61469031` |
| 打包客户端启动/退出（null RHI） | 运行 `TaoistWorld.exe -M0SmokeExit -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes`，**退出码 0**；日志含 `TAOISTWORLD_M0_SMOKE_STARTED`、`TAOISTWORLD_M0_SMOKE_EXIT_REQUEST`、`LogExit: Exiting.`；`m0-ue-packaged-smoke.log` |
| 打包客户端启动/退出（正常 DX12 渲染） | 无 `-nullrhi` 再次运行 `-M0SmokeExit …`，**退出码 0**，同样到达游戏初始化、请求退出并 `LogExit: Exiting.`；`m0-ue-packaged-smoke-gpu.log`、汇总 `m0-ue-packaged-result.txt` |

**M0 工程内容诚实说明**：`UTaoistWorldGameInstance` 只含一个默认关闭的诊断开关 `-M0SmokeExit`：带该参数启动时写两条日志并在约 0.5 秒后请求正常退出，用于打包启动/退出冒烟；正常启动不带该参数时无此行为。默认地图暂时使用引擎自带空白 `/Engine/Maps/Entry`；没有自建关卡、主菜单、玩家角色、输入映射或任何美术/玩法内容。这不满足、也不声称满足 MVP-01/02 等玩法验收。

**已知非阻断现象**：空引擎地图启动时日志出现 `LogEnhancedInput` 的 `Null player input` 错误（无有效 PlayerInput，因 M0 尚未建玩家/输入系统）；进程随后仍正常初始化、退出 0，无残留进程。这只登记为引擎空白基线启动噪声，M1 引入自己的玩家/输入后重新评估，不将 M0 日志说成“零错误”。

### M0-03 后端骨架与测试

- `server/src/taoistworld/main.py`：`create_app()` 工厂、仅包含一个 `GET /health` 业务端点；`GET /docs` 与 `/openapi.json` 可在开发/测试开关下使用，`docs_enabled=false` 时关闭。
- `config.py`：默认本地回环配置 + `TAOISTWORLD_` 环境变量覆盖；对未知前缀键、非法环境/端口/日志级别/布尔值即失败。`.env.example` 无密钥。默认 `127.0.0.1:8000`，不提供公开生产部署。
- `logging_setup.py` + `middleware.py`：结构化 JSON 日志，允许字段为 `event/request_id/method/path/status_code/duration_ms/error_type`；不记录查询串、请求头、请求体、令牌或出生资料。支持 `X-Request-ID` 合法透传/非法替换（8–64 位安全字符，否则 32 位 hex）。
- `errors.py`：统一错误信封 `{"error":{"code","message","request_id"}}`；404/405、422 校验错误（不回显输入值）、未处理 500（通用消息，不泄露内部细节）。默认捕获范围仅本应用路由，未声称生产级安全审计完成。
- `api/health.py`：`GET /health` → `{"status":"ok","service":"taoistworld-api","version":"0.1.0","environment":"…"}`；无业务状态/数据库依赖。
- M0-04 契约目录：`docs/architecture/contracts/m0-health.openapi.json`（由 `tools/export_health_contract.py` 从应用导出，OpenAPI 3.1.0，唯一路径 `/health`）；数据字典入口 `docs/architecture/data-dictionary/README.md`，未建表/未迁移（M6 才做）。
- 本地 API 实跑：项目 venv 启动 Uvicorn 绑定 `127.0.0.1:8765`（仓库外/临时进程，用后已停止），`curl.exe` 实调 `/health` 得 HTTP 200；`/missing?token=not-logged` 得 404 JSON 信封；应用日志只记 `path:"/missing"`，不包含查询串 token。证据 `m0-api-smoke.txt` 与 `m0-api-run.log`。

### M0-04 验证与复跑

**实际自动化结果：`100 passed in 7.46s`，0 failed/error/skip，退出码 0。** 逐项原样输出 `docs/verification/m0-pytest.raw.txt`。其中：

- 原有 PoC-01 回归 74 项全部通过（四柱核心/独立向量/性质/边界，无回退）。
- M0 新增 26 项全部通过：19 项配置（默认值、覆盖、布尔真/假、8 类非法配置）；7 项 HTTP/可观测性（health 契约、request id、结构化日志脱敏、404/405 信封、422 校验不回显、500 通用错误与后续请求仍可用、OpenAPI 仅 `/health` 与可关闭）。
- 新依赖锁定：`fastapi==0.170.2`、`uvicorn==0.58.0`、`starlette==1.11.2`、`pydantic==2.14.4` 等；TestClient 后端使用当前推荐 `httpx2==2.18.4`（最初尝试 `httpx` 出现 Starlette 弃用警告，已移除 httpx/httpcore 并以 httpx2 重跑，最终 100 项 `passed` 无警告）。
- 一键本地检查：`tools/check_m0.py`（由项目 venv 执行）校验 M0 必需文件、真实编译/打包/启动/API 证据标记与范围守卫，再运行筹备检查和后端测试；**实跑退出码 0，筹备/范围检查 `17 tests OK`、后端+PoC 测试 `100 passed`**，输出见 `docs/verification/m0-local-check.log`。

## 2. 门禁判定与未做

- **M0 任务完成**；ENV-01、PoC-01 先前的通过与证据保持有效。M0 文档、源码与证据将随本轮提交推送至 GitHub，远端当前 `main` 与本地一致。
- **未进入 M1**：无主菜单、第一人称移动/输入、场景、殿堂/上香/藏经阁、NPC/对话 UI、八字 API/表单/结果页、数据库、LLM。以上属于后续阶段，未经确认不得开工。
- **M0 完成不等于 MVP-01～14 通过**；本轮没有更新任何 MVP 验收为“通过”。
- 剩余非阻断/后续事项：负责人明确许可证并最终确认 repo-local 身份；M1 引入自己的地图/玩家输入后消除空图 EnhancedInput 噪声；规划下一步 M1 任务与验收。

## 3. 复跑命令

```powershell
cd D:\NBxiangmu
# 一键检查：需项目 .venv
.\.venv\Scripts\python.exe -X utf8 .\tools\check_m0.py

# 后端 + PoC 全量测试（100 项）
cd D:\NBxiangmu\server
..\.venv\Scripts\python.exe -X utf8 -m pytest -v --durations=8

# 实时 API（只绑定回环；结束时 Ctrl+C）
..\.venv\Scripts\python.exe -X utf8 -m uvicorn taoistworld.main:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log
```

**请负责人确认 M0 工程基线结果；确认后下一步才进入 M1 可走动场景。**
