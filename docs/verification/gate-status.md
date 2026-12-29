# ENV-01 / PoC-01 / M0 / M1 / M1.1 / M1.1-R2 门禁状态

**更新时间：2026-12-30（Asia/Shanghai）　总体结论：ENV-01、PoC-01、M0 已完成；M1/M1.1 的场景与光照已实现，M1.1 第一轮鼠标“修复”经负责人实机否定；M1.1-R2 鼠标根因更正已编译、打包并通过两路自动冒烟，但真实物理鼠标方向尚未由负责人重新确认。暂不进入 M2。**

| 门禁/任务 | 状态 | 可复核证据 |
|---|---|---|
| 计划 v0.1、D-01～D-16；M0/M1/M1.1 授权 | 已确认 | `docs/planning/approval-record.md`、`docs/planning/gate-decision-m0-start.md` |
| ENV-01 / PoC-01 / M0 | 通过/完成 | `env-01-toolchain.md`、`poc-01-report.md`、`m0-report.md` |
| **M1.1 场景光照/灰盒可读性** | 已实现、自动与亮度对比通过；本轮未改，继续有效 | `m11-report.md`、`m11-light-comparison.md`、`m11r2-light-metrics.json`（R2 截图仍正常：殿内正向 `<8/255`=0%、均值107.88；屋顶向上 `<8`=3.42%、`>235`=0.51%） |
| **M1.1 第一轮鼠标方向** | **失败：负责人实机确认仍反转，上一轮“已修复”结论作废** | 负责人反馈；`m11-report.md` 顶部“M1.1-R2 更正”；旧自动测试错误假设了物理符号，被本轮源码核对推翻 |
| **M1.1-R2 鼠标根因更正** | **实现、重编译、重打包、自动回归通过；真实物理鼠标待负责人确认；不宣称已解决** | 根因：`FSceneViewport.cpp:932 MouseDelta.Y -= CursorDelta.Y` ⇒ 上移为正；runtime audit：MouseX/MouseY 各1条映射且0 modifier，仅 S/A 有 Negate；旧 M1 `AddPitchInput` × `InputPitchScale=-2.5` 反转；旧 M1.1 手写负号仍反转。R2：`PitchDelta=RawMouseY*0.45*(bInvertMouseY?-1:1)` 默认 false 正号，`ApplyLookDelta→Clamp ±85→SetControlRotation`。两路日志 `raw_mouse_y=2.800→processed_pitch_delta=+1.260→pitch_after=+1.260 direction=UP ok=1`；`raw -2.800→-1.260→DOWN`；`bInvertMouseY=1→-1.260 inverted_ok=1`；±6000→±85。见 `m11r2-report.md`、`m11r2-ue-smoke*.log` |
| **M1.1-R2 bInvertMouseY 选项** | 已实现并自动验证 True/False 两方向；默认正常 | `TaoistWorldPlayerController.h` `UCLASS(Config=Game)`/UPROPERTY(Config) `bInvertMouseY=false`；`Config/DefaultGame.ini` `bInvertMouseY=False`；命令行 `-InvertMouseY/-NoInvertMouseY`；运行日志 `LOOK_CONFIG bInvertMouseY=0`；smoke 切换 True 后同 +40 得 `processed_pitch_delta=-1.260` direction=DOWN `inverted_ok=1`，随后恢复 False |
| **M1.1-R2 构建/自动回归** | 通过 | `m11r2-ue-editor-build.log`（Result Succeeded 14.05s）、`m11r2-ue-package.log`（BUILD SUCCESSFUL 143.63s UAT ExitCode=0）、`m11r2-ue-smoke-gpu.log`/`m11r2-ue-smoke.log`（exit 0、Error/Fatal/Assertion=0）；`M11R2_SMOKE_OK ... mouse_x_right=1 mouse_x_left=1 mouse_y_up=1 mouse_y_down=1 invert_option=1 pitch_clamp=1 jump=1 ekey=1`；`m11r2-local-check.log` |
| **真实物理鼠标上/下验证** | **尚未由负责人实际确认（候选）** | CUA `systemInput=false`；`cua.getApp` 访问 TaoistWorld 两次 `APP_ACCESS_TIMED_OUT`，未获得窗口输入授权、未发送输入；自动 `InputKey(CreateSimulated)` 只是辅助。需负责人运行新包 `-M1LookDiag` 真实上/下移动并回传 `TAOISTWORLD_M11R2_MOUSE_Y_EVENT` 日志 |
| D-15 身份/许可证 | 待负责人最终确认 | 无 LICENSE；GitHub noreply 的 repo-local 身份 |
| **M2+** | **未开始且无授权** | 无道长/对话/上香/正式陈设/八字UI/DB/LLM；OpenAPI 仍只有 `/health`；`server/` 未改 |

## 当前只待负责人

1. 使用 **新包** `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld.exe`（不要再用旧 `TaoistWorld-M11-Build`）；真实鼠标上移/下移，确认正常 FPS 方向（可加 `-M1LookDiag` 并在 `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld\Saved\Logs\TaoistWorld.log` 查看 `MOUSE_Y_EVENT`）。**负责人确认前，鼠标反转问题不算已解决；不申请 M2。**
2. 方便时确认 D-15 提交身份与许可证。
