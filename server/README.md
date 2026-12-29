# TaoistWorld 服务端（M0 基线 + PoC-01）

**当前包含 M0-03 的 FastAPI 骨架（唯一业务端点 `GET /health`）和 PoC-01 确定性四柱领域核心。** 没有玩家/世界/对话/八字业务 API、数据库、迁移、认证、LLM 调用或真实账号数据；M1 未开始。

## 目录

```text
server/
├─ .env.example                    M0 环境变量样例（无密钥）
├─ pyproject.toml                  依赖与 pytest 配置
├─ requirements.lock               当前 M0 .venv 完整锁定
├─ requirements-poc.lock           批准 PoC 时的历史锁定
├─ src/taoistworld/
│  ├─ main.py                      create_app()/uvicorn 入口
│  ├─ config.py                    Settings.from_env 校验/失败即报错
│  ├─ logging_setup.py             JSON formatter（允许字段白名单）
│  ├─ middleware.py                X-Request-ID + 请求日志
│  ├─ errors.py                    统一错误信封 + 404/405/422/500
│  ├─ api/health.py                唯一端点 GET /health
│  └─ domain/bazi/                 PoC-01 四柱纯领域核心
└─ tests/                          PoC 独立向量/性质测试 + M0 配置/API 测试
```

M0 契约与数据字典入口：`docs/architecture/contracts/`、`docs/architecture/data-dictionary/`。完整结果见 `docs/verification/m0-report.md`。

## 启动本地 API

在项目根 `D:\NBxiangmu` 使用项目自己的 `.venv`（不要依赖系统 PATH 的 `python` 占位）：

```powershell
cd D:\NBxiangmu\server
..\.venv\Scripts\python.exe -X utf8 -m uvicorn taoistworld.main:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log
```

另开终端验证：`curl.exe -i http://127.0.0.1:8000/health`。服务只用本机回环；`--no-access-log` 避免 Uvicorn 自带访问日志记录查询串，业务请求日志由应用 JSON logger 输出。当前没有业务数据 API，`/docs` 只展示 `/health`。

可选配置见 `.env.example`（环境变量名 `TAOISTWORLD_ENV/HOST/PORT/LOG_LEVEL/DOCS_ENABLED`）；非法配置启动/创建应用时立即抛 `ConfigError`。默认 `development`、`127.0.0.1:8000`、`INFO`、docs 开。

## 测试

```powershell
cd D:\NBxiangmu\server
..\.venv\Scripts\python.exe -X utf8 -m pytest -v --durations=8
..\.venv\Scripts\python.exe -X utf8 tests\audit_term_agreement.py

# 项目根一键 M0 检查（自动测试 + 真实 M0 编译/打包/启动/API 证据标记）
cd D:\NBxiangmu
.\.venv\Scripts\python.exe -X utf8 .\tools\check_m0.py
```

M0 最近实际结果：`100 passed in 7.46s`（PoC 74 + M0 配置/API 26，0 failed/error/skip；日志 `docs/verification/m0-pytest.raw.txt`）。本地 API 回环实测 `/health` 200、未知路径 404 JSON，见 `docs/verification/m0-api-smoke.txt` 与 `m0-api-run.log`。

## 边界提醒

- `lunar-python==1.5.1`（MIT）为生产候选；`sxtwl==2.0.7` 仅开发期核对器，许可文本不完整，不进入生产依赖/分发。
- M0 只承诺 `GET /health`、环境配置、日志/错误基线与连接配置；不承诺 DB、真实用户、登录、世界、对话、八字 UI/接口或费用功能。
- 所有应用日志字段白名单、不含查询串/请求头/请求体和密钥；`X-Request-ID` 响应头可用于追踪。未知业务/未处理异常不会向客户端泄露内部细节。
- M1+ 功能不在本目录；M0 完成后需负责人确认。许可证未选定前不添加 `LICENSE`。
