# 阶段 0 筹备交付物验证报告

**验证日期：2026-12-29（计划批准后更新门禁边界检查）　范围：筹备文档、文档工具、范围守卫（不是产品验收）**

## 1. 结论

本轮筹备及 M1 范围交付物已按可复跑命令验证：**17 项自动化检查全部通过（17 passed，0 failed，0 errors，0 skipped，耗时 0.139 秒，退出码 0）**；完整逐项输出见 [prep-tests.raw.txt](prep-tests.raw.txt)。正式计划 DOCX 可由仓库内 Markdown 源重新生成，并成功导出为 22 页 PDF；已人工/图像检查封面、目录、主要任务表、风险表、确认表和末页，页眉页脚、页码、表格续页均正常。

**重要边界**：这些测试只证明筹备交付物真实存在、内容一致、任务估算加总一致、需求映射齐全、来源文件未被改动，并在负责人批准后确认仅新增了 PoC 四柱领域代码、未提前创建 UE/API/数据库/LLM 或游戏实现。它们**不是** UE 自动化、八字排盘、AI 对话、账号隔离或任何 MVP-01～14 的测试结果。PoC 的真实排盘测试在 `server/tests`，另见 [PoC 验证报告](poc-01-report.md)；本报告不为其背书。本轮未运行 UE、后端 API 或 LLM。

## 2. 实际运行的检查与结果

| 检查 | 实际命令/方式 | 真实结果 |
|---|---|---|
| 环境审计脚本 | `powershell -NoProfile -ExecutionPolicy Bypass -File tools\env_audit.ps1 -OutputDirectory docs\verification` | 成功写出 `environment-audit.json` 与 `environment-audit.md`；生成时间 `2026-12-29T19:44:55+08:00`（JSON 内记录）；脚本未安装软件、未调用模型或运行历法计算 |
| 正式 Word 生成 | 本机 DSH 随附 Python 3.12.14 + python-docx 1.2.0：`python -X utf8 tools\render_plan_docx.py` | 退出码 0；`blocks=132 tables=19 headings=39 content_width_twips=9978` |
| Word → PDF | 通过当前会话的 office `document_convert`（文档渲染后端为 LibreOffice）导出 | 1,392,471 字节，22 页；元数据标题/作者正确。导出器报告仅 Courier 字体替代，图片检查未发现截断、重叠或页码异常；DOCX 为可编辑主交付，PDF 为阅读预览 |
| 自动化筹备/边界检查 | `python -X utf8 -m unittest discover -s tests -v`（工作目录 `D:\NBxiangmu`） | `Ran 17 tests in 0.139s / OK`，退出码 0；逐项输出已原样保存为 `prep-tests.raw.txt` |

### 2.1 自动化检查覆盖（17 项）

| 测试组 | 数量 | 已证事实 |
|---|---:|---|
| SourceDocumentTests | 3 | 原件副本 SHA-256 和字节数等于清单；正文 110 个顶层段落、7 张表、无媒体/批注/修订插入删除/独立页眉页脚；抽取覆盖 P001–P110 与 TABLE 1–7 且关键原句存在 |
| RequirementsTraceTests | 3 | 58 个需求 ID 唯一且完整出现；MVP-01～14 逐项映射一次；八个接口路径、八个数据对象与关键禁止项被保留，状态均未冒称通过 |
| PlanTests | 5 | D-01～D-16、R-01～R-15 完整；37 个任务估算逐组与阶段汇总一致，合计 52–83、基准 66；Markdown 的 39 个标题和全部表单元格都出现在 DOCX；DOCX ZIP 完整、PDF 有效；关键不可变规则和当前环境结论保留 |
| EnvironmentAuditTests | 3 | 报告有时间、机器/工具实测字段和缺失项；CPU/内存/GPU 等与计划一致；不包含用户目录、MachineId 或 API 密钥字段；Markdown 与 JSON 同步 |
| ScopeGuardTests | 3 | M1 允许的 C++ 骨架/UMG/灰盒/交互源码与 PoC 文件存在；客户端仍无 `.umap/.uasset`、无后续系统目录；最终 headless+DX12 冒烟 `M1_SMOKE_OK move=1 collision=1 interaction=1` 且无 Error/Fatal，三张真实截图存在；OpenAPI 仅 `/health`，无 DB/LLM 导入；原 PoC 任务书/执行报告及 ENV 证据真实存在；必要交付文件均非空 |

**测试文件**：`tests/test_prep_deliverables.py`。该测试只用 Python 标准库；本机用已安装的 `D:\Dev\Python312\python.exe`（Python 3.12.10）执行。系统 PATH 的 `python` 仍是旧 WindowsApps 占位，项目统一使用显式解释器；PoC/M0 后端测试另用项目 `.venv`，文档工具生成本轮此前使用 DSH 随附 Python + python-docx，不构成产品依赖。

### 2.2 文档生成与渲染审计

- 生成源为 [MVP 开发实施计划 v0.1 Markdown](../planning/MVP开发实施计划_v0.1_待确认.md)，格式支持范围与失败即报错规则写在 `tools/render_plan_docx.py` 文件头；不静默丢表格内容。 
- 实际检查的 PDF 页包括 1–8、11–13、15、17–22 的版面；最终风险章增加“风险复核与升级规则”后仍为 22 页。目录为按二级标题的章节导航，不含自动页码；正文页码使用 PAGE/NUMPAGES 域，由导出器实际更新为“第 X 页 / 共 22 页”。 
- 限制：Word 在不同 Office 版本/字体下的分页可能略有差异；PDF 的代码字体由导出器以 Courier 替代。以内容、结构校验与重新打开 DOCX 为准，不把预览 PDF 分页当验收标准。

## 3. 关键交付物校验值

| 文件（相对项目根） | 字节数 | SHA-256 |
|---|---:|---|
| `docs/planning/MVP开发实施计划_v0.1_待确认.md` | 52,131 | `a0588f412bf46c75ef8acb86db9aa2bd0848e5cfd48f8775c6a592f15e66df51` |
| `docs/planning/MVP开发实施计划_v0.1_待确认.docx` | 76,872 | `880d1870db899cc53f43cf9f6a4a7b75837b57d20f9e41a2da915b9641abdfbf` |
| `docs/planning/MVP开发实施计划_v0.1_待确认.pdf` | 1,392,471 | `3913ace584ae006fba88fce4ae422745e25755508bfcdf933b94c959425bc72e` |
| `docs/planning/PoC-01_确定性八字排盘核心.md` | 10,343 | `b629c40b9e7f0c7e4be90954d685bc7f8ecfc3ee61a8c2404d5dac91bdafd2f2` |
| `docs/requirements/需求分析与追踪矩阵.md` | 23,499 | `eb04a720c0ed056f1c120e0c46c3c51150116fcc6a4cde71eea0108fd8cb7916` |
| `docs/verification/environment-audit.json` | 10,021 | `5ac43deb6a68e6d968a54d277da9fcfdfb0f2c26f2efc36c7115bbfbf80ba2cb` |
| `docs/verification/prep-tests.raw.txt` | 2,740 | `bb8c3b8c5b6a2d3a3fbf4e46869867eeb61f153360f6a3bc2b0bc60e75eb4934` |

校验值对应本轮最终交付。如果之后修改来源并重建，重新运行测试并重新生成本报告；不得只改 Word 而让 Markdown、PDF 和校验值失配。

## 4. 复跑说明

在项目根目录执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\env_audit.ps1 -OutputDirectory .\docs\verification -BaseName environment-after-env01

# 本节检查只用标准库，可用已安装的 Python 3.12 运行
$py = 'D:\Dev\Python312\python.exe'
& $py -X utf8 .\tools\render_plan_docx.py
& $py -X utf8 -m unittest discover -s tests -v
```

重新导出 PDF：可用 Microsoft Word“另存为 PDF”，或经当前对话环境的 office 文档转换工具；本仓库没有把 DSH 内部工具硬编码成产品依赖。重跑环境审计会更新其时间戳，并使报告中的原校验值变化；这属于证据刷新，不是产品测试通过。
