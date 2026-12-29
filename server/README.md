# TaoistWorld 服务端：ENV-01 / PoC-01 成果

**当前只包含已批准的 PoC-01：确定性四柱领域核心及其测试。** 没有 FastAPI 应用、HTTP 路由、数据库、迁移、LLM 调用或游戏功能；未开始 M0。

```text
server/
├─ pyproject.toml                     Python 3.12 包/测试配置
├─ requirements-poc.lock              本轮 .venv 的完整包锁（含 dev 核对器）
├─ src/taoistworld/domain/bazi/
│  ├─ constants.py                    版本、候选范围、120 秒保护带、常数
│  ├─ models.py                       输入/输出模型、规范 JSON、SHA-256
│  ├─ terms.py                        唯一接触 lunar-python 的历法适配层
│  ├─ core.py                         calculate_four_pillars 纯领域实现
│  └─ __init__.py
└─ tests/
   ├─ reference_oracle.py             独立核对器（sxtwl，仅开发测试）
   ├─ vectors/four_pillars_vectors.json   60 条独立期望向量
   ├─ vectors/build_vectors.py        用核对器重建期望（不导入生产代码）
   ├─ test_four_pillars_vectors.py
   ├─ test_four_pillars_properties.py
   └─ audit_term_agreement.py         1900–2100 年节令交叉核对
```

## 运行

在项目根目录 `D:\NBxiangmu` 下使用项目自己的 `.venv\Scripts\python.exe`；不要依赖系统 PATH 上的 `python`（它仍可能是 WindowsApps 占位）。

```powershell
cd D:\NBxiangmu\server
..\.venv\Scripts\python.exe -X utf8 -m pytest -v --durations=8
..\.venv\Scripts\python.exe -X utf8 tests\audit_term_agreement.py
```

`pytest` 配置在 `pyproject.toml`，自动把 `src` 加入导入路径。期望结果、边界规则、真实测试输出及已知限制见 `docs/verification/poc-01-report.md`；计算口径见 `docs/architecture/bazi-rule-scope.md`。

## 边界提醒

- PoC 只计算四柱；不包含藏干、十神、五行、大运等，不把此接口冒充正式 HTTP API。
- `lunar-python==1.5.1`（MIT）是生产候选；`sxtwl==2.0.7` 只作开发期独立核对器，其许可证全文未随 sdist 提供，不进入生产依赖。
- 计算不访问网络/数据库/LLM/当前时钟；输出含版本和规范哈希，所有不确定项显式标记。
- ENV-01 与 PoC-01 已通过/技术验证通过，但 M0 尚未开始：等待负责人确认门禁参数并落实 D-15（Git 身份/许可证/远端）。M0 后端骨架、M3 对话、M4 完整首批字段、M6 持久化均须过门禁后另行实现。
