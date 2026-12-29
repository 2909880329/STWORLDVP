# M1.1-R2 鼠标视角根因更正报告

**日期：2026-12-30（Asia/Shanghai）　状态：代码根因已定位并修正为候选版本，已重新编译/打包/自动回归；真实物理鼠标尚未由负责人实际确认，因此不宣称“已解决”。未开始 M2。**

## 0. 先更正上一轮的错误结论

- 负责人实机验收反馈：**M1.1 的鼠标上下反转仍然存在，实际没有改善。** 该反馈推翻 M1.1 报告与回复中“方向已修复”的结论；本报告保留 `m11-report.md` 原文并在文首追加“M1.1-R2 更正”，旧结论作废。
- 上一轮的错误不是“负号没加够”，而是**对原始 MouseY 的物理符号假设反了**：M1.1 的 `HandleLookPitch` 写 `-Value * 0.45`，当时以为 raw 正值为鼠标下移。实际引擎链路恰好相反：**物理鼠标上移 → MouseY 为正**。因此 M1.1 加负号后把上移变成 Pitch 减小（向下看），仍保持反转。上一轮所谓“normal_fps_look_down ok=1”的自测标签与阈值同样建立在错误假设上，只证明自测自洽，不能证明玩家手感。
- 上一轮报告中的灵敏度倍率口径也需更正：M1 的 `AddPitchInput`/`AddYawInput` 还乘了 `BaseGame.ini` 的 legacy scale（`InputYawScale=2.5`、`InputPitchScale=-2.5`）。M1 实际约 **0.07×2.5=0.175°/raw**；M1.1/R2 直接写 `ControlRotation`、绕过 legacy scale，实际约 **0.07×0.45=0.0315°/raw**（约旧版 0.18×，不是上一轮写的 0.45×）。R2 没有改灵敏度系数 0.45f，只修正负号与口径说明。

## 1. 根因检查：实际方向与完整调用链（UE 5.9 源码依据）

### 1.1 Slate 的 MouseY 方向：上移为正、下移为负

| 检查点 | 引擎源码事实 |
|---|---|
| 指针事件 `CursorDelta` 的定义 | `Engine/Source/Runtime/SlateCore/Public/Input/Events.h:762`（本次 `FSlateApplication::OnMouseMove` 使用的构造重载）：`CursorDelta = ScreenSpacePosition - LastScreenSpacePosition`。屏幕坐标 Y 向下增长，所以鼠标下移时 `CursorDelta.Y` 为正、上移为负。 |
| `FSceneViewport::OnMouseMove` 对垂直轴取反 | `Engine/Source/Runtime/Engine/Private/Slate/SceneViewport.cpp:932`：`MouseDelta.Y -= CursorDelta.Y`。于是**物理鼠标上移 → MouseDelta.Y 为正**；下移 → 为负。 |
| 传给输入系统 | `SceneViewport.cpp:386-390`：`MouseXArgs(..., EKeys::MouseX, MouseDelta.X, ...)`、`MouseYArgs(..., EKeys::MouseY, MouseDelta.Y, ...)` 送入 `ClientPtr->InputAxis(...)`，进入 PlayerController/UPlayerInput/Enhanced Input。 |

### 1.2 MappingContext 审计：鼠标没有额外 Negate，也没有重复映射

`EnsureInputAssets()` 在 `ATaoistWorldPlayerController` 构造后只创建一次映射上下文，`bMappingContextAdded` 防止重复 `AddMappingContext`。R2 在运行时枚举 `MappingContext->GetMappings()` 并打印全部条目（两个最终日志一致）：

| Action | Key | Modifier 数 | Modifier 类 |
|---|---|---:|---|
| `IA_M1_Forward` | W | 0 | — |
| `IA_M1_Forward` | S | 1 | `InputModifierNegate`（仅移动负向） |
| `IA_M1_Right` | D | 0 | — |
| `IA_M1_Right` | A | 1 | `InputModifierNegate`（仅移动负向） |
| `IA_M1_LookYaw` | MouseX | **0** | — |
| `IA_M1_LookPitch` | MouseY | **0** | — |
| `IA_M1_Jump` | SpaceBar | 0 | — |
| `IA_M1_Interact` | E | 0 | — |

汇总日志：`TAOISTWORLD_M11R2_LOOK_MAPPING_AUDIT total=8 yaw_entries=1 pitch_entries=1 yaw_modifier_count=0 pitch_modifier_count=0`。结论：**LookYaw 只有 1 条 MouseX 映射、LookPitch 只有 1 条 MouseY 映射，均没有任何 Negate Modifier / 重复映射**；两个 Negate 只作用于 S/A 移动。本轮没有新增或修改 MappingContext 的按键、Modifier、Trigger。

### 1.3 为什么旧版反转：M1 与 M1.1 的两层符号错误

1. **原始 M1：** `HandleLookPitch -> AddPitchInput(Value.Get<float>())`。`APlayerController::AddPitchInput`（`Engine/Source/Runtime/Engine/Private/PlayerController.cpp:6093`）在 `bEnableLegacyInputScales` 为真时乘 `InputPitchScale_DEPRECATED`。本机引擎 `BaseGame.ini` 的 `[/Script/Engine.PlayerController]` 为 `InputYawScale=2.5`、**`InputPitchScale=-2.5`**。运行期日志也确认 `legacy_scales_enabled=1 legacy_yaw_scale=2.50 legacy_pitch_scale=-2.50`。因此物理上移产生的正 MouseY 被 legacy 负 scale 翻成负 Pitch，画面向下 → 反转。
2. **上一轮 M1.1：** 为绕开 legacy 的异常缩放，改为直接 `ApplyLookDelta`/`SetControlRotation`，这个方向是对的思路，但代码写成 `ApplyLookDelta(0.0f, -Value.Get<float>() * MouseLookSensitivity)`，错误地又手动加了一次负号。**从物理上移到最终相机：正 MouseY → 负 PitchDelta → 向下看**，所以负责人仍看到反转，且倍率更低。

### 1.4 正确公式与当前调用链（默认正常 FPS）

`FInputActionValue Value` 进入 `ATaoistWorldPlayerController::HandleLookPitch` 时，引擎已按 MouseY 轴属性缩放：注入设备增量 `+40` 时，handler 的 `raw_mouse_y` 日志是 `+2.800`（40×0.07）。代码不再自己假设物理符号，而采用引擎已确认的物理含义：

```cpp
const float RawMouseY = Value.Get<float>();                     // 上移为正、下移为负
const float InversionSign = bInvertMouseY ? -1.0f : 1.0f;      // 默认正常：+1
const float PitchDeltaDegrees = RawMouseY * MouseLookSensitivity * InversionSign;
ApplyLookDelta(0.0f, PitchDeltaDegrees);
```

`ApplyLookDelta`：`View = GetControlRotation()` → Yaw 归一化 → `View.Pitch = Clamp(NormalizeAxis(View.Pitch) + PitchDeltaDegrees, -85, +85)` → `Roll=0` → `SetControlRotation(View)`。它**不再调用** `AddPitchInput/AddYawInput`。UE 正 Pitch 朝上（`RotationTranslationMatrix.h:73-75` 的前向 Z=SP），故默认 `bInvertMouseY=false` 时：**鼠标上移 → 正 PitchDelta → ControlRotation.Pitch 增大（UP）；鼠标下移 → 负 → DOWN**。

最终相机读取的完整链：`FSceneViewport::ProcessAccumulatedPointerInput → InputAxis(MouseYArgs) → EnhancedPlayerInput/UEnhancedInputComponent 的 IA_M1_LookPitch Triggered 绑定 → HandleLookPitch → ApplyLookDelta → SetControlRotation(ControlRotation)`；下一 tick `APlayerController::UpdateRotation` 调 `PlayerCameraManager::ProcessViewRotation` 加 `RotationInput`（本路径为 0）并限制到默认 `ViewPitchMin/Max=±89.9°`（我们的 ±85° 更紧），`ATaoistWorldFirstPersonCharacter` 的 `UCameraComponent` 用 `bUsePawnControlRotation=true` 读取控制器旋转，最终画面俯仰跟随 `ControlRotation.Pitch`。渲染后 R2 实测 `pitch_after` 与设置值一致，未发生被 `UpdateRotation` 覆盖回去。

### 1.5 可配置 `bInvertMouseY` 选项

- `ATaoistWorldPlayerController` 改为 `UCLASS(Config=Game)`，新增：
  ```cpp
  UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category="Input|Mouse Look")
  bool bInvertMouseY = false;
  ```
- `client/Unreal/TaoistWorld/Config/DefaultGame.ini` 显式写入：
  ```ini
  [/Script/TaoistWorld.TaoistWorldPlayerController]
  bInvertMouseY=False
  ```
- 启动时日志确认读到的默认值：`TAOISTWORLD_M11R2_LOOK_CONFIG bInvertMouseY=0 ...`。**默认 false = 正常 FPS 方向（上移看上）**；设为 True 或启动参数 `-InvertMouseY` 则变成反转（上移看下）；`-NoInvertMouseY` 可强制关闭（两参数同时出现时后者优先）。X 轴 Yaw 始终不反转。
- 运行时可临时测试：在 `DefaultGame.ini` 改 `True`（或给 exe 加 `-InvertMouseY`）；未带 `-M1LookDiag` 时正常游玩不会输出逐事件诊断日志。

## 2. 新增日志：Raw MouseY → PitchDelta → 最终方向

`HandleLookPitch` 在 `bLookInputDiagnostics=true`（`-M1LookDiag` 或 `-M1SmokeExit`）时，每处理一个 MouseY 事件输出：

```text
TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=<handler输入> bInvertMouseY=<0/1> sensitivity=0.450 processed_pitch_delta=<度> pitch_before=<度> pitch_after=<度> applied_pitch_delta=<度> direction=<UP/DOWN/NONE> clamped=<0/1>
```

`raw_mouse_y` 是 **Enhanced Input 递到 handler 的轴值**（在本引擎中已经包含 0.07 的轴属性缩放，所以注入 40 时它是 2.800），**不是**未缩放的 Windows 计数。`processed_pitch_delta` 是 `raw*sensitivity*InversionSign`（**限位前**），`pitch_after` 是限位后的最终 `ControlRotation.Pitch`，`direction` 按 `pitch_after - pitch_before` 的符号标 `UP/DOWN/NONE`。两路最终日志均有以下完整行：

```text
# 正常：注入设备增量 +40（等价鼠标上移）→ handler raw 2.800 → pitch +1.260 = UP
TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=2.800 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=1.260 pitch_before=0.000 pitch_after=1.260 applied_pitch_delta=1.260 direction=UP clamped=0

# 打开 bInvertMouseY：同一 +40 → pitch -1.260 = DOWN
TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=2.800 bInvertMouseY=1 sensitivity=0.450 processed_pitch_delta=-1.260 pitch_before=0.000 pitch_after=-1.260 applied_pitch_delta=-1.260 direction=DOWN clamped=0

# 正常：注入 -40（等价鼠标下移）→ handler raw -2.800 → pitch -1.260 = DOWN
TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=-2.800 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=-1.260 pitch_before=0.000 pitch_after=-1.260 applied_pitch_delta=-1.260 direction=DOWN clamped=0

# 极端上移 +6000 → raw 420 → PitchDelta +189 → 夹紧 +85（UP, clamped=1）
TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=420.000 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=189.000 pitch_before=0.000 pitch_after=85.000 applied_pitch_delta=85.000 direction=UP clamped=1
# 极端下移 -6000 → raw -420 → PitchDelta -189 → 夹紧 -85（DOWN, clamped=1）
TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=-420.000 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=-189.000 pitch_before=0.000 pitch_after=-85.000 applied_pitch_delta=-85.000 direction=DOWN clamped=1
```

## 3. 验证状态：自动通过 ≠ 实际鼠标确认

### 3.1 已实际运行（最终打包程序；自动/模拟证据）

| 项目 | 最后结果（DX12 与 headless 两路日志均通过） |
|---|---|
| 构建 | 编辑器 `Result: Succeeded`（14.05 s）；Windows Development 打包 `BUILD SUCCESSFUL`（143.63 s，UAT ExitCode=0）；产物 **`D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld.exe`** |
| 日志扫描 | 两路日志 `Error:`=0、`Fatal error`=0、`Assertion failed`=0；两路实际进程退出码 0；`LogExit: Exiting.` |
| 默认配置日志 | `LOOK_CONFIG bInvertMouseY=0 ...`；`LOOK_MAPPING_AUDIT total=8 yaw_entries=1 pitch_entries=1 yaw_modifier_count=0 pitch_modifier_count=0` |
| 模拟垂直输入（辅助） | raw +40 → `pitch_after=+1.26` direction=UP `normal_fps_look_up ok=1`；raw −40 → `pitch_after=-1.26` direction=DOWN `normal_fps_look_down ok=1`；`processed_pitch_delta` 分别 `+1.260/-1.260` |
| `bInvertMouseY` 选项 | raw +40 且 `bInvertMouseY=1` → `pitch_after=-1.26`，direction=DOWN，`inverted_ok=1`；日志确认 True/False 都真实生效并恢复 False |
| 俯仰限位 | raw +6000 → Pitch **+85.00** ok=1；raw −6000 → **−85.00** ok=1；`combined_clamp_ok=1` |
| X 轴保持 | raw +40 → Yaw **+1.26°**；raw −40 → **−1.26°**（normal_fps_look_left）均 ok=1 |
| 回归 | W 位移、实墙碰撞、E 键触发导览牌（prompt/toast）、Space 起跳/落地、菜单→进入世界均通过，详见 `m11r2-ue-results.txt` |
| 最终汇总 | `TAOISTWORLD_M11R2_SMOKE_OK move=1 collision=1 interaction=1 mouse_x_right=1 mouse_x_left=1 mouse_y_up=1 mouse_y_down=1 invert_option=1 pitch_clamp=1 jump=1 ekey=1` |

**本地自动检查：** `tools/check_m11r2.py` 实跑退出码 0：`Ran 26 tests / OK`，后端/PoC `100 passed`；完整输出 `docs/verification/m11r2-local-check.log`。既有 `tools/check_m11.py`、`check_m1.py`、`check_m0.py` 也分别退出码 0（26 tests / 100 passed）；旧日志历史检查保留，仅修正了第一轮 `test_m11_deliverables.py` 中“期望负号”的过时源码断言。

> 重要：以上鼠标输入是 `InputKey(CreateSimulated(...))` 注入的**模拟**轴增量；它能证明代码的数学方向、阈值、日志链符合预期，**不能代替真实物理鼠标的体验确认**。上一轮就是被“模拟自洽”误导，本次不再用自动通过宣称问题已解决。

### 3.2 尚未由负责人实际确认的：真实物理鼠标

- **本轮我未能执行真实鼠标移动。** 桌面控制能力 `systemInput=false`；调用 `cua.getApp`/窗口访问 TaoistWorld 时两次得到 `APP_ACCESS_TIMED_OUT`（审批超时、未获窗口权限），按工具约束没有继续重试，也没有向任何正在运行的 TaoistWorld 窗口发送键鼠输入，也没有杀你的进程。
- 因此 **R2 方向修复是“已根据源码根因修正并通过模拟/构建验证的候选”，尚未由负责人实际鼠标确认，不宣称反转问题已解决、不申请进入 M2。**
- 请负责人用新包亲自做一次物理鼠标验证：运行 `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld.exe -M1LookDiag`（或在快捷方式目标后加 `-M1LookDiag`；正常游玩可省略该参数），点“进入测试世界”，真实鼠标缓慢上移、下移各几次。程序自动把日志写到 `D:\Dev\TaoistWorld-M11R2-Build\Windows\TaoistWorld\Saved\Logs\TaoistWorld.log`（新日志可能同时在 `TaoistWorld-backup-*.log`，请取最新一份）。
- 在新日志里搜 `TAOISTWORLD_M11R2_MOUSE_Y_EVENT`：**正常应看到鼠标上移对应 `raw_mouse_y` 为正、`processed_pitch_delta` 为正、`direction=UP`；下移对应三者为负/负/DOWN**。请把这几行（或日志文件）发回；如果实际相反，说明仍有环境/输入层因素，必须继续查而不是再改号猜。
- 如想在正常游玩前先确认选项：默认 `DefaultGame.ini` 的 `bInvertMouseY=False`；需要反转时在 ini 改 True 或加 `-InvertMouseY`。不推荐在看不清方向时切换此选项。

## 4. 本轮实际修改文件

| 文件 | 变更 |
|---|---|
| `client/Unreal/TaoistWorld/Source/TaoistWorld/M1/TaoistWorldPlayerController.h` | `UCLASS(Config=Game)`；`bInvertMouseY=false` UPROPERTY(Config)；新增 mapping 审计声明；重命名 smoke 字段记录 up/down/invert；新增 diag 开关 |
| `.../M1/TaoistWorldPlayerController.cpp` | 删除错误的 `-Value` 符号；`PitchDelta=RawMouseY*MouseLookSensitivity*(bInvertMouseY?-1:1)`；每事件诊断日志（raw/processed/before/after/direction/clamped）；运行时枚举映射并输出 modifier 审计；读配置/命令行 `-M1LookDiag/-InvertMouseY/-NoInvertMouseY`；更新 smoke 期望与 hitch 容忍轮询（不改正式移动/跳跃参数） |
| `client/Unreal/TaoistWorld/Config/DefaultGame.ini` | 新增 `[/Script/TaoistWorld.TaoistWorldPlayerController] bInvertMouseY=False` |
| `tests/test_m11_deliverables.py` | 上一轮旧的“期望负号”源码断言按根因更正；旧日志证据检查保留 |
| `tests/test_m11r2_deliverables.py`（新） | R2 源码/映射审计/配置/log/诚实边界检查 |
| `tools/check_m11r2.py`（新） | R2 一键证据/范围/回归检查（实际退出码 0，`m11r2-local-check.log`） |
| `docs/verification/m11r2-*`（新） | R2 报告、结果、最终编辑器/打包/两路冒烟日志、R2 截图 7 张、R2 亮度统计 |
| `README.md`、`client/Unreal/TaoistWorld/README.md`、`docs/verification/gate-status.md`、`docs/planning/approval-record.md` | 更新到 R2 事实；`docs/verification/m11-report.md` 顶部加“M1.1-R2 更正”，旧原文保留 |

**没有修改：** `TaoistWorldYard.*`（光照/场景保持 M1.1 状态）、MainMenu/HUD/Character/GameMode/Interactable/GameInstance、`Build.cs`、`Target.cs`、`.uproject`、`DefaultEngine.ini`、`DefaultInput.ini`、`server/`。无任何 M2 内容。

## 5. 构建、日志与截图

- 最终编辑器日志：`docs/verification/m11r2-ue-editor-build.log`（2091 B，SHA-256 `469b1884…c26e9385`）
- 最终打包日志：`docs/verification/m11r2-ue-package.log`（87655 B，SHA-256 `f4bc52e6…5260426`）
- 最终两路冒烟：`docs/verification/m11r2-ue-smoke-gpu.log`（101007 B，SHA-256 `aa397f33…f249ef`）、`m11r2-ue-smoke.log`（71212 B，SHA-256 `d601462a…843211f`）
- 汇总：`docs/verification/m11r2-ue-results.txt`；亮度统计：`docs/verification/m11r2-light-metrics.json`（场景光照代码未改，M1.1 的亮度结论仍适用；R2 新截图的 `interior-forward` `<8/255`=0%、均值 107.88；`interior-roof` `<8/255`=3.42%、`>235`=0.51%）
- 新包：`D:\Dev\TaoistWorld-M11R2-Build`（49 文件约 650.63 MB，仓库外）。**不要与旧包 `D:\Dev\TaoistWorld-M11-Build` 混用**：旧包仍含错误负号。给审核/上传的包应从新路径取；launcher `Windows\TaoistWorld.exe` SHA-256 `F3F69DFF…69CFB`（launcher 未变），payload `Windows\TaoistWorld\Binaries\Win64\TaoistWorld.exe` SHA-256 `AFFD267B…4E03B5`（变了）。
- R2 截图（2560×1440，正常 DX12 打包版自己抓取）：`docs/verification/m11r2-screenshots/`：`m11-exterior-start.png`、`m11-exterior-walk.png`、`m11-exterior-entrance.png`、`m11-interior-forward.png`、`m11-interior-roof.png`、`m11-interior-toward-door.png`、`m11-menu.png`。
- **实际物理鼠标证据：尚无**；见 §3.2。自动日志已足够验证代码方向，但不能替代负责人实际手感确认。没有请求进入 M2。

## 6. 已知问题/无需误读的边界

- **R2 尚未经真实鼠标确认**；上一轮“已修复”结论错误已更正；在负责人确认前，状态是“待实际复测的候选修复”。
- 灵敏度当前约 0.0315°/raw（旧 M1 实际约 0.175°/raw），如果负责人确认方向正确但觉得太慢/太快，可改 `MouseLookSensitivity` 常量（0.45f）后再打包；本轮没有擅自改数值，也没有做灵敏度手感验收。
- `bInvertMouseY` 以 `DefaultGame.ini` 为默认来源，命令行 `-InvertMouseY`/`-NoInvertMouseY` 覆盖；配置更改需重启。逐事件日志只在 `-M1LookDiag` 或自动冒烟时开启，正常游玩不刷屏。
- `-M1SmokeExit/-M1ScreenshotDir` 仍是开发诊断代码的一部分（历史已有）；本次仅让烟雾的跳跃/走位等待适应背景卡顿，不改变正式移动/跳跃参数。
- 其余 M1.1 已知限制仍在：灰盒实时照明、无正式美术/烘焙/音频/性能基准/Shipping/CI/许可证决定；无 M2。
