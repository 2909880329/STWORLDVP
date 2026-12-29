# TaoistWorld

**当前状态：M1.1 第一轮鼠标“修复”经负责人实机否定；现为 M1.1-R2 根因更正候选，编译/打包/两路自动冒烟通过，但真实物理鼠标尚未由负责人确认。不宣称鼠标反转已解决，不申请进入 M2。** 最新新包在 `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld.exe`（不要再用旧的错误包 `D:\Dev\TaoistWorld-M11-Build`）。仍没有道长对话、上香、正式神像/供桌/香炉、藏经阁陈设、八字 UI、数据库或 LLM。

## M1.1-R2 根因更正

- 负责人实机反馈：M1.1 鼠标上下**仍然反转、没有改善**；上一轮报告根据代码负号宣称“已修复”的结论**错误并已作废**（`docs/verification/m11-report.md` 已加“M1.1-R2 更正”横幅，原文留档）。
- **真实根因**（UE 5.9 源码 + 运行期日志核对，详 [M1.1-R2 报告](docs/verification/m11r2-report.md)）：
  1. `FPointerEvent::CursorDelta = Screen - Last`，屏幕 Y 向下；`FSceneViewport::OnMouseMove` 做 `MouseDelta.Y -= CursorDelta.Y` ⇒ **物理鼠标上移 = MouseY 正，下移 = 负**。
  2. Runtime mapping audit：8 条映射，`LookYaw` 只 1 条 MouseX、`LookPitch` 只 1 条 MouseY，**两者 modifier 数都是 0**；只有 S/A 移动有 `InputModifierNegate`，鼠标没有额外 Negate 或重复映射。
  3. 原始 M1 用 `AddPitchInput(Value)`，引擎 `BaseGame.ini` 的 `InputPitchScale=-2.5`（运行日志实测 `legacy_pitch_scale=-2.50`）把正 MouseY 翻成负 Pitch → 反转。
  4. 上一轮 M1.1 改为 `ApplyLookDelta(0, -Value * 0.45)`，绕开了 legacy scale，却仍凭错误假设保留了负号 → 正 MouseY 仍然变负 Pitch，**还是反转**。上一轮自动测试把“负 pitch”误标成正常，只是自测自洽，不是实机通过。
- **R2 修改：** `PitchDelta = RawMouseY * MouseLookSensitivity * (bInvertMouseY ? -1 : 1)`；默认 `bInvertMouseY=false`（正常 FPS：上移看上、下移看下），正 MouseY → 正 PitchDelta → `ApplyLookDelta` 中 `Clamp(Pitch+delta,-85,+85)` → `SetControlRotation`。不再调用 `AddPitchInput/AddYawInput`。X 轴 Yaw 依旧右为正、左为负，不被反转选项影响。
- **可配置反转：** `UPROPERTY(EditAnywhere,BlueprintReadWrite,Config,Category="Input|Mouse Look") bool bInvertMouseY=false`；`UCLASS(Config=Game)`；`Config/DefaultGame.ini` 显式 `[/Script/TaoistWorld.TaoistWorldPlayerController] bInvertMouseY=False`。可改 ini 为 True 或启动加 `-InvertMouseY`；`-NoInvertMouseY` 强制 false。运行时日志 `LOOK_CONFIG bInvertMouseY=0 ...`。
- **逐事件日志（`-M1LookDiag` 或 `-M1SmokeExit` 时开启）：** `TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=… bInvertMouseY=… sensitivity=0.450 processed_pitch_delta=… pitch_before=… pitch_after=… applied_pitch_delta=… direction=UP/DOWN/NONE clamped=…`。`raw_mouse_y` 是 Enhanced Input 交给 handler 的值（含引擎 0.07 轴缩放；注入 40 时为 2.800），`processed_pitch_delta` 是我们倍率后的限位前增量，`pitch_after` 是最终 ControlRotation.Pitch，`direction` 按实际前后差判定。
- **灵敏度口径更正：** M1 实际为 `0.07×2.5=0.175°/raw`（legacy scale），M1.1/R2 为 `0.07×0.45=0.0315°/raw`（约旧版 **0.18×**，不是上一轮写的 0.45×）。常量 `MouseLookSensitivity=0.45f` 未变，若方向确认后嫌慢/快可调。

## 最新实际测试结果（自动；真实鼠标确认仍待）

最终新包 `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld.exe`（49 文件约 650.63 MB，UE 5.9.0 Development）：

| 项目 | 结果 |
|---|---|
| 编辑器编译 | 退出码 0，`Result: Succeeded`，14.05 s：[m11r2-ue-editor-build.log](docs/verification/m11r2-ue-editor-build.log) |
| Windows Development 打包 | 退出码 0，`BUILD SUCCESSFUL`，143.63 s，UAT ExitCode=0：[m11r2-ue-package.log](docs/verification/m11r2-ue-package.log) |
| DX12 自动冒烟 | 退出码 0；Error/Fatal/Assertion=0：[m11r2-ue-smoke-gpu.log](docs/verification/m11r2-ue-smoke-gpu.log) |
| headless 自动冒烟 | 退出码 0；Error/Fatal/Assertion=0：[m11r2-ue-smoke.log](docs/verification/m11r2-ue-smoke.log) |
| 默认配置/映射审计 | 两路均 `LOOK_CONFIG bInvertMouseY=0 sensitivity=0.450 ... legacy_pitch_scale=-2.50`；`LOOK_MAPPING_AUDIT total=8 yaw_entries=1 pitch_entries=1 yaw_modifier_count=0 pitch_modifier_count=0` |
| 模拟 MouseY 上移 raw +40 | handler raw 2.800 → `processed_pitch_delta=+1.260` → pitch 0→**+1.260** direction=UP `normal_fps_look_up ok=1` |
| 模拟 MouseY 下移 raw −40 | handler raw −2.800 → `processed_pitch_delta=-1.260` → pitch 0→**−1.260** direction=DOWN `normal_fps_look_down ok=1` |
| `bInvertMouseY=1` 同一 +40 | `processed_pitch_delta=-1.260` → pitch **−1.260** direction=DOWN `inverted_ok=1` |
| 限位/ X 轴 | raw ±6000 → Pitch **+85.00/−85.00** ok=1；MouseX ±40 → Yaw **±1.26°** ok=1 |
| 回归 | W 位移、实墙碰撞、E 键 prompt/toast、Space 跳跃/落地（对背景卡顿改为轮询检测）、菜单→进入世界均通过 |
| 最终汇总 | `TAOISTWORLD_M11R2_SMOKE_OK move=1 collision=1 interaction=1 mouse_x_right=1 mouse_x_left=1 mouse_y_up=1 mouse_y_down=1 invert_option=1 pitch_clamp=1 jump=1 ekey=1`；[m11r2-ue-results.txt](docs/verification/m11r2-ue-results.txt) |

- **真实鼠标还没有被本轮验证。** 桌面控制 `systemInput=false`，`cua.getApp` 请求 TaoistWorld 窗口两次均 `APP_ACCESS_TIMED_OUT`（未获授权；没有向你的 TaoistWorld 发送输入、没有杀你的进程）。上面的鼠标输入是 `InputKey(CreateSimulated(...))` 辅助证据，**不能当真实鼠标验收**；上一轮就是在这个坑里误判，R2 不再据此宣称解决。
- **请负责人实机确认：** 运行 `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld.exe -M1LookDiag`（正常玩可省参数），进入测试世界，缓慢真实鼠标上移/下移，日志在 `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld\Saved\Logs\TaoistWorld.log`。期望新日志中物理上移 `raw_mouse_y`、`processed_pitch_delta` 为正且 `direction=UP`；下移为负且 `direction=DOWN`。把结果/几行日志发回；若仍与预期相反，继续排查而非再次猜号。**负责人确认前不宣称反转已解决、不申请进入 M2。**
- R2 新截图：`docs/verification/m11r2-screenshots/`（室外 start/walk/entrance、殿内 forward/roof/toward-door、主菜单）；R2 亮度统计 `docs/verification/m11r2-light-metrics.json` 显示与 M1.1 基本一致（殿内正向 `<8/255`=0%、均值107.88；屋顶向上 `<8`=3.42%、`>235`=0.51%）。本轮未改 `TaoistWorldYard.*` 的光照/场景，M1.1 光照/曝光/可读性结论仍适用。
- 一键 R2 检查：`tools/check_m11r2.py`，结果 `docs/verification/m11r2-local-check.log`。旧 `tools/check_m11.py`、`check_m1.py`、`check_m0.py`、旧日志/截图（含 M11 第一轮错误但真实的历史测试）保留；`tests/test_m11_deliverables.py` 中旧的“负号源码断言”按 R2 根因更正，旧日志历史检查保留；新增 `tests/test_m11r2_deliverables.py`。

## 历史/未改事项

- 计划：[审批记录](docs/planning/approval-record.md)、[计划 Word](docs/planning/MVP开发实施计划_v0.1_待确认.docx)/[PDF](docs/planning/MVP开发实施计划_v0.1_待确认.pdf)；门禁索引：[gate-status.md](docs/verification/gate-status.md)。
- 证据：[M1.1-R2 报告](docs/verification/m11r2-report.md)、[M1.1 历史报告（含更正横幅）](docs/verification/m11-report.md)、[M1 报告](docs/verification/m1-report.md)、[M0 报告](docs/verification/m0-report.md)、[ENV-01](docs/verification/env-01-toolchain.md)、[PoC-01](docs/verification/poc-01-report.md)。
- 仍为灰盒实时照明，无正式美术/烘焙/音频/FPS/显存/Shipping/CI；许可证未定无 LICENSE。**未改 `server/`、光照/场景、主菜单/HUD/角色/GameMode/交互基类；没有 M2 内容。**
