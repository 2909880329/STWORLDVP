# TaoistWorld UE5 客户端（M1.1-R2 鼠标根因更正候选，待负责人实机确认）

**当前状态：M1.1 第一轮“已修复鼠标”被负责人实机否定；R2 已按引擎源码根因更正并重编译、打包、两路自动冒烟通过；真实物理鼠标尚未由负责人确认，不宣称已解决，不进入 M2。** 光照/场景沿用 M1.1；本轮只改 `TaoistWorldPlayerController.h/.cpp` 的鼠标方向、配置、日志和 smoke 轮询，以及 `Config/DefaultGame.ini`。

## M1.1-R2 修改

- **真实方向（UE 5.9 源码）**：`FPointerEvent::CursorDelta = Screen - Last`（屏幕 Y 向下）→ `FSceneViewport::OnMouseMove` 做 `MouseDelta.Y -= CursorDelta.Y` → **物理鼠标上移 = MouseY 正；下移 = 负**。横轴 MouseX 右为正。
- **旧错误**：M1 走 `AddPitchInput(Value)`，但 `BaseGame.ini` 的 `[Engine.PlayerController] InputPitchScale=-2.5` 把正 MouseY 翻成负 Pitch（反转）；M1.1 改成直接 `ApplyLookDelta` 却仍手写 `-Value`，**仍然反转**。上一轮所谓“正常方向”的自动断言也是错误假设，已更正并留档。
- **R2 公式**：`RawMouseY = Value.Get<float>(); InversionSign = bInvertMouseY ? -1 : 1; PitchDeltaDegrees = RawMouseY * MouseLookSensitivity(0.45f) * InversionSign; ApplyLookDelta(0, PitchDeltaDegrees);`。默认 `bInvertMouseY=false` = 上移看上、下移看下。`ApplyLookDelta` 用 `Clamp(Pitch+delta,-85,+85)`、Yaw 归一化、Roll=0、`SetControlRotation`；不再调 `AddPitchInput/AddYawInput`。Yaw 永远不反转。
- **可配置选项**：`UCLASS(Config=Game)`，`UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category="Input|Mouse Look") bool bInvertMouseY=false;`；`Config/DefaultGame.ini`:
  ```ini
  [/Script/TaoistWorld.TaoistWorldPlayerController]
  bInvertMouseY=False
  ```
  可以改 ini 的 True，或启动加 `-InvertMouseY`；`-NoInvertMouseY` 强制 false（同时出现时后者优先）。`-M1LookDiag` 打开逐事件日志；`-M1SmokeExit` 自动打开并跑冒烟。
- **日志（关键）**：`TAOISTWORLD_M11R2_LOOK_CONFIG bInvertMouseY=0 sensitivity=0.450 ... legacy_scales_enabled=1 legacy_yaw_scale=2.50 legacy_pitch_scale=-2.50`；`LOOK_MAPPING_AUDIT total=8 yaw_entries=1 pitch_entries=1 yaw_modifier_count=0 pitch_modifier_count=0`（只有 S/A 有 `InputModifierNegate`，Mouse 无 modifier、无重复映射）。每次 MouseY：
  `TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=2.800 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=1.260 pitch_before=0.000 pitch_after=1.260 applied_pitch_delta=1.260 direction=UP clamped=0`
  `raw_mouse_y` 是 handler 收到的 Enhanced Input 值（含引擎 0.07 轴缩放；注入设备增量 +40 时为 2.800）；`processed_pitch_delta` 是倍率/反向后、限位前；`pitch_after` 是最终 ControlRotation.Pitch；`direction` 是实际前后比较。`bInvertMouseY=1` 同 +40 会显示 `processed_pitch_delta=-1.260 ... direction=DOWN`。实测 raw −40 为 `raw_mouse_y=-2.800 ... direction=DOWN`；±6000 → +85.00/−85.00 夹紧。
- **灵敏度口径更正**：旧 M1 实际 `0.07×2.5=0.175°/raw`；M1.1/R2 为 `0.07×0.45=0.0315°/raw`（约旧 **0.18×**，之前误写成 0.45×）。本轮不改 0.45f，如负责人方向确认后认为太慢/太快可调该常量。
- **测试辅助调整（不改正式移动/跳跃参数）**：`-M1SmokeExit` 的 Jump 改为轮询看到上升/落地（背景有另一个实例时旧固定 0.28s 会因卡顿误报）；W 行走到 X≥930 或超时才停止。正式 `MaxWalkSpeed/JumpZVelocity` 不变。
- **未改：** `TaoistWorldYard.*`（光照/场景）、MainMenu、HUD、Character、GameMode、Interactable、GameInstance、`Build.cs`、`Target.*`、`.uproject`、`DefaultEngine.ini`、`DefaultInput.ini`、`server/`；没有任何 M2 内容。
- **光照等 M1.1 结论保持：** SkyAtmosphere + real-time SkyLight 1.15 + Sun 4.0 + 点光 34/20/9/9 cd + Histogram 自动曝光（extend_luminance_range=0 时白点边界 0.03..4.5，bias0，speed3/2，bloom0.25）；141 灰盒块、门洞 220×360、无正式陈设。

## 运行与实测

- **新包（不要用旧 M11）：** `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld.exe`（49 文件约 650.63 MB，UE 5.9.0 Development，仓库外）。
- 人工：菜单点进入测试世界 → WASD / 鼠标环视 / Space / E；本轮请用**真实鼠标**缓慢上移、下移验证方向。可带 `-M1LookDiag` 启动；日志写到 `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld\Saved\Logs\TaoistWorld.log`，搜 `TAOISTWORLD_M11R2_MOUSE_Y_EVENT`。正常期望：物理上移 → raw 正、processed_pitch_delta 正、`direction=UP`；下移相反。请负责人确认并回传日志，确认前不宣称解决。
- 最终构建（实际）：编辑器编译 `Result: Succeeded`，14.05 s；UAT 打包 `BUILD SUCCESSFUL`，143.63 s，ExitCode=0；DX12 与 headless 自动冒烟均退出码 0、无 Error/Fatal/Assertion，均 `TAOISTWORLD_M11R2_SMOKE_OK move=1 collision=1 interaction=1 mouse_x_right=1 mouse_x_left=1 mouse_y_up=1 mouse_y_down=1 invert_option=1 pitch_clamp=1 jump=1 ekey=1`。日志/数值见 `docs/verification/m11r2-*`。
- **自动鼠标证据是模拟轴输入，不是物理鼠标实机验收**；本轮 CUA `APP_ACCESS_TIMED_OUT`，未获得窗口输入授权。详细根因、源码引用、日志样例见 `docs/verification/m11r2-report.md`。
- 重建副作用同前：UAT 会向 `Config/DefaultEngine.ini` 写回随机 AndroidFileServer 段，提交前已清除；若重建后 git 显示该文件变更，只丢弃该自动段，不要提交。

## 不在范围内

M2 的道长 NPC/对话/上香/正式神像/供桌、藏经阁/书架、八字 UI/API、数据库、账号/LLM 均未实现、未授权。已知问题：灰盒实时画面，无正式美术/烘焙/音频/性能基准/Shipping/CI/许可证决定。真实鼠标确认前不申请进入 M2。
