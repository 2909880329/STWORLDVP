# M1.1 整改阶段报告

> **M1.1-R2 更正（2026-12-30）：本报告关于鼠标 Y 方向的“已修复”结论已被负责人实机否定（实际仍反转）。根因是旧 M1 的 legacy InputPitchScale=-2.5 与 M1.1 写死的负号叠加了错误假设；源码见 `m11r2-report.md`。本报告保留作历史上报与自动证据记录，鼠标方向以 `m11r2-report.md` 的 R2 候选及负责人实机确认为准，未进入 M2。**

**日期：2026-12-30（Asia/Shanghai）　状态：M1.1 四项已发现问题完成实现、编译、打包与自动回归；等待负责人与 ChatGPT 重新审核。未开始 M2。**

依据：负责人在审阅 M1 并实机运行后指出的鼠标视角、光照、灰盒可读性问题及整改授权（“只修复 M1 已发现问题，不开始 M2”）。基线是 M1 提交 `7a9110e8f073eddcf1955958b50ecef458ac4ace`；整改不改变菜单/输入/交互的既有架构，只修改 4 个 M1 源文件并补充证据、测试与文档。

## 1. 鼠标视角修复

**改动文件：** `client/Unreal/TaoistWorld/Source/TaoistWorld/M1/TaoistWorldPlayerController.h/.cpp`。

- 旧问题：`HandleLookPitch` 直接把原始 `MouseY` 交给 `AddPitchInput`；UE 原始 `MouseY` 正向随鼠标向下增长，原式产生反向俯仰。旧版也没有额外的软件灵敏度倍率，平台鼠标轴默认灵敏度 0.07°/raw。
- 修复：`HandleLookPitch` 改为 `ApplyLookDelta(0.0f, -Value.Get<float>() * MouseLookSensitivity)`；即**鼠标下移→pitch 减小（向下看），上移→pitch 增大（向上看）**。`HandleLookYaw` 保持正向 `ApplyLookDelta(Value.Get<float>() * MouseLookSensitivity, 0.0f)`，鼠标右移→yaw 增大（向右转），左移→yaw 减小。X 方向没有被反转或改坏。
- 灵敏度：`static constexpr float MouseLookSensitivity = 0.45f;` 乘在 Enhanced Input 已给出的 MouseX/MouseY 轴值上。结合引擎 `BaseInput.ini` 默认 MouseX/MouseY `Sensitivity=0.07`：旧 M1 为 **0.07°/raw**；M1.1 为 **0.0315°/raw**，即相对旧版 **0.45×（下降 55%）**。改常量即可调，不用改结构。
- 限位：`ApplyLookDelta` 对 `GetControlRotation()` 做 `FMath::Clamp(Pitch+Delta, -MaxLookPitchDegrees, +MaxLookPitchDegrees)`，`MaxLookPitchDegrees=85.0`，`View.Roll=0.0`，Yaw 用 `FRotator::NormalizeAxis` 归一化。不再通过 `AddPitchInput`/`AddYawInput` 累积无限俯仰。

**实际运行验证（打包后的最终 exe；同一套断言在正常 DX12 与 `-nullrhi` 两个日志均通过）：**

| 输入注入 | 观测 | 预期与判定 |
|---|---|---|
| `MouseX` raw **+40**（右） | Yaw `0.00 → +1.26°` | `+1.26° ok=1` |
| `MouseX` raw **−40**（左） | Yaw `0.00 → −1.26°` | `−1.26° ok=1`（`normal_fps_look_left`） |
| `MouseY` raw **+40**（下） | Pitch `0.00 → −1.26°` | `−1.26° ok=1`（`normal_fps_look_down`） |
| `MouseY` raw **−40**（上） | Pitch `0.00 → +1.26°` | `+1.26° ok=1`（`normal_fps_look_up`） |
| `MouseY` raw **−6000**（极端向上） | Pitch 夹紧到 **+85.00°** | `limit=85 ok=1` |
| `MouseY` raw **+6000**（极端向下） | Pitch 夹紧到 **−85.00°** | `limit=85 ok=1`；`combined_clamp_ok=1` |

四个方向与上下限位日志均为 `ok=1`；`TAOISTWORLD_M11_SMOKE_OK ... mouse_x=1 mouse_y=1 mouse_x_left=1 mouse_y_up=1 pitch_clamp=1 ...`。证据：`m11-ue-smoke-gpu.log` 与 `m11-ue-smoke.log`。这是**通过 `APlayerController::InputKey(FInputKeyEventArgs::CreateSimulated(...))` 注入真实 Enhanced Input 轴事件**的打包程序运行验证，不是 OS 物理鼠标移动，也不是人工试手感；请负责人仍按后文实际使用确认。

## 2. 光照与曝光重设计

**改动文件：** `client/Unreal/TaoistWorld/Source/TaoistWorld/World/TaoistWorldYard.h/.cpp`。所有光照对象在 `ATaoistWorldYard` 构造函数建立/参数化，在运行时场景中生效，未修改 GameMode/Character/Controller 架构或任何资产。

- **天空与环境光：** 新增 `USkyAtmosphereComponent SkyAtmosphere`；新增 `USkyLightComponent SkyLight`，`bRealTimeCapture=true`、`bLowerHemisphereIsBlack=false`、强度 `1.15`、冷白色。渲染画面可见天空渐变，天空光给建筑背光面提供环境亮度，不再以纯黑色背景充当天空。没有添加天气/昼夜循环/自定义天空穹顶。
- **主方向光重新调整：** `SunLight` 可移动，`bAtmosphereSunLight=true`，rotation `(-34.0, -18.0, 0.0)`，强度 `4.0`（M1 旧为 7.0），暖色 `(1.0, 0.92, 0.80)`。太阳方向与天空大气一致并投下方向阴影。
- **室内补光：** 新增 `UPointLightComponent` 点光，使用 `ELightUnits::Candelas`、`SetCastShadows(false)`、可移动、注册进运行时根组件：
  - 殿内主补光：位置 `(1350, 0, 408)`，暖色 `(1.0,0.82,0.63)`，**34 cd**，衰减半径 **1500 cm**，源半径 90；
  - 殿内远补光：位置 `(1680, 0, 430)`，暖色 `(1.0,0.84,0.68)`，**20 cd**，衰减半径 **1200 cm**，源半径 80；
  - 两盏灯笼柱各一盏暖点光：位置灯笼灯罩 `z=228` 附近，暖橙 `(1.0,0.52,0.20)`，**9 cd**，衰减半径 **720 cm**，源半径 24。
  - 全部由有界数值驱动，没有无限提高强度；旧 M1 的无阴影整场均匀补光方向光已移除。
- **自动曝光：** 新增 `UPostProcessComponent ExposurePostProcess`（`bUnbound=true`、Priority 1、BlendWeight 1）设置：
  - `AutoExposureMethod=AEM_Histogram`，`AutoExposureMinBrightness=0.03`，`AutoExposureMaxBrightness=4.5`，`AutoExposureBias=0.0`，`AutoExposureSpeedUp=3.0`，`AutoExposureSpeedDown=2.0`，`BloomIntensity=0.25`（压低旧亮光溢出）。
  - 运行时日志确认 `auto_exposure=1 extend_luminance_range=0 method=Histogram`；**因为本项目 `ExtendDefaultLuminanceRange=0`，这两项是白点亮度边界，不是 EV**；曾在中间迭代用负数 EV 发现该 cvar 为 0，已改为合法的 `0.03…4.5` 并重新编译/打包/复跑（最终日志 `exposure_min=0.0 exposure_max=4.5`）。速度与边界都有限，不靠全局无限增加值。

**实测证据：** 场景对象 `blocks=141 point_lights=4`；两路最终运行均 `Error:`=0、`Fatal error`=0、`Assertion failed`=0、退出码 0。亮度对比见 `m11-light-comparison.md` 与 `m11-light-metrics.json`（完整 3×4 网格与 SHA）。关键值：旧 M1 殿前 `<8/255` 占 **12.05%**、P10=0；新 M1.1 入口视图 `<8/255` 占 **0.448%**、P10=40.14；新殿内正向 **<8/255 占 0.00%**、均值 106.36；抬头看屋顶视角均值 105.33、<8/255 2.72%、>235/255 1.25%（剩余暗角/高光局部，非大片纯黑）。**没有通过无限提亮处理**：新室外均值 116.24 比旧 153.78 更低且色彩/阴影更有层次，室内主要靠天空环境+有界补光+曝光边界。

## 3. 灰盒场景可读性改进（明确不是 M2 正式陈设）

仍全部由运行时 100cm 引擎 Cube + `BasicShapeMaterial` 参数化 MID 组成（`blocks` 从 34 到 **141**）；**无 `.umap/.uasset`、无美术/模型/贴图/音效导入**。`ATaoistWorldYard::AddBlock` 新增可选 `bCollision=true` 参数；装饰面多数显式 `bCollision=false`（`NoCollision`），原有地板/墙体/屋顶/门洞/12 石板/门廊结构尺寸与碰撞本体保留（两盏旧灯笼重做为层级灯笼，增加其组件碰撞）。门洞尺寸仍为 **220 cm 宽 × 360 cm 高**。

- **地面/墙面/屋顶层次：** 庭院地面加 24 块齐平双色石板铺装（仅视觉）；12 块石板路改为深浅交替；围墙加压顶石/墙脚深色石基/浅色腰线；殿前墙加墙裙/木柱；殿内加 12 块双色地砖、两侧木色墙裙与腰线、红色梁与深色木椽/屋架；屋顶檐口、前檐与后缘加木色包边和脊线，避免整块纯黑扁盒。
- **门洞/入口辨识度：** 保留原门洞几何，新增双色木门套（两门柱 + 门楣，**不增加碰撞**、不缩窄物理门洞）、金色门楣框/门额深底金面牌匾；门廊双柱加石质柱础与金色柱头、门廊门槛金线；入口从庭院远处有明确被框住的门洞/牌匾焦点。
- **灯笼柱：** 每盏改用 9 块层级造型：宽石基座 → 窄座台 → 木色灯柱 → 束腰托 → 暖橙色灯罩 → 上束腰 → 宽檐盖 → 收分顶盖 → 金色顶饰；灯罩位置新增暖点光。是灰盒示意性灯笼，不是正式美术道具。
- **殿内空间可辨但不越界：** 殿内为空壳，仍**无神像、供桌、香炉、功德箱、道长 NPC、对话、书架、经书或上香交互**。后墙只有一个空白木框背板（明确留空，不含任何神像/文字/神龛），以层次帮助辨认尺度与进深；三张实际殿内截图见 `m11-screenshots/m11-interior-*.png` 与拼版 `m11-interior-contact-sheet.png`。
- 保留主菜单 `UTaoistWorldMainMenuWidget`、HUD `UTaoistWorldHudWidget`、角色 `ATaoistWorldFirstPersonCharacter`、GameMode、可交互 Actor、GameInstance、输入绑定与配置**原样不改**。

## 4. 最终构建与测试（实际结果）

| 项目 | 实际结果 / 证据 |
|---|---|
| UE 编辑器目标编译 | `Build.bat TaoistWorldEditor Win64 Development …`：退出码 0，`Result: Succeeded`，11.29 s；`docs/verification/m11-ue-editor-build.log`（2509 B，SHA-256 `cf871b98…e99723`） |
| Windows Development 打包 | `RunUAT BuildCookRun -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory=D:\Dev\TaoistWorld-M11-Build -map=/Engine/Maps/Entry -unattended -utf8output -nocompileeditor -nodebuginfo`：退出码 0，`BUILD SUCCESSFUL`，**BuildCookRun time 168.07 s**，`AutomationTool exiting with ExitCode=0 (Success)`；日志 `docs/verification/m11-ue-package.log`（87978 B，SHA-256 `943953bb…e4ee`） |
| 新打包程序 | **`D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe`**（仓库外，47 个文件约 650.53 MB，UE 5.9.0 Development；launcher SHA-256 `F3F69DFF…69CFB`，payload exe SHA-256 `1359E6E5…27D6CC`）。启动时不带 `-M1SmokeExit` 即正常进入主菜单。 |
| 最终 DX12 冒烟 | `TaoistWorld.exe -M1SmokeExit -M1ScreenshotDir=… -unattended -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes`：**实际进程退出码 0**；`Error:`=0、`Fatal error`=0、`Assertion failed`=0；`docs/verification/m11-ue-smoke-gpu.log`（98290 B，SHA-256 `f63862b6…81cec`） |
| 最终 headless 冒烟 | 同参数加 `-nullrhi`、不截图：**退出码 0**；同 Error/Fatal/Assertion=0；`docs/verification/m11-ue-smoke.log`（68385 B，SHA-256 `3de80183…1c0be`） |
| 鼠标四方向/限位 | 两路日志四行 `MOUSE_X / MOUSE_X_LEFT / MOUSE_Y / MOUSE_Y_UP` 均 `ok=1`；上下限 `pitch=±85.00 combined_clamp_ok=1`；详见 §1 |
| Jump 回归（另加） | 两路注入 Space：DX12 Z 98.2→161.5（上升 63.3）并落回 98.2 `landed=1 ok=1`；nullrhi 98.2→180.1（上升 82.0）并落回 98.2；两路均 `ok=1` |
| E 键回归（新增真实按键注入） | `InputKey(E, IE_Pressed/Released)` 经 Enhanced Input：`focus=M1_GuideSign toast_empty=0 ok=1`（两路）；此前直接调用 `TryInteract()` 的旧回归也仍 `prompt_empty=0 toast_empty=0 ok=1` |
| WASD/W 位移回归 | DX12 起点 `(-700,0,98.2)` → `(976.2,0,98.2)`，`distance=1676.2 ok=1`；nullrhi → `(978.9,0,98.1)`，`distance=1678.9 ok=1`；方向仍朝门洞 |
| 实墙碰撞回归 | DX12 最后 `(996.0,-300,92.2)`、`delta=146.0 ok=1`；nullrhi `(996.0,-300,92.2)`、`delta=146.0 ok=1`（半径34，理论上约 X=1030−34=996） |
| 其他原回归 | `TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1` 仍在两路日志出现；所有原 M1 菜单创建、进入世界、交互 prompt、退出标记仍存在 |
| 筹备/范围自动化 | `tools/check_m11.py` 校验最终日志/截图/指标/范围并实跑 unittest + pytest（最终输出 `docs/verification/m11-local-check.log`，退出码 0）；旧 `tools/check_m1.py`、`tests/test_prep_deliverables.py` 保留；新 `tests/test_m11_deliverables.py` 只新增检查，不删除任何旧测试 |
| 退出/清理 | 两次最终冒烟均退出 0，结束为 `LogExit: Exiting.`；无残留 `TaoistWorld` 进程 |

**新增/修改的测试以验证声明：** 原 M1 的 `m1-ue-smoke*.log`、`m1-screenshots`、`m1-report.md` 不改写；M1.1 的新证据在 `m11-*`。`tools/check_m11.py` 本次实跑退出码 0：`Ran 22 tests in 0.073s / OK`（原 17 项筹备/M1 检查 + 新增 5 项 M1.1 检查），后端/PoC `100 passed in 7.17s`，完整输出 `docs/verification/m11-local-check.log`。原 `tools/check_m1.py` 也回归通过（`Ran 22 tests in 0.169s`、`100 passed in 7.12s`，输出 `m11-legacy-check.log`），`tools/check_m0.py` 亦通过（22 tests / 100 passed），证明旧测试/旧证据未被删除或替换。

## 5. 截图索引（最终 DX12 实际运行画面，2560×1440，FScreenshotRequest 含 UI）

| 文件（`docs/verification/m11-screenshots/`） | 内容/用途 |
|---|---|
| `m11-menu.png` | 新光照下的主菜单（未改 UI）：标题、范围、进入/画质/退出，深色面板后可见新场景 |
| `m11-exterior-start.png` | 出生点的室外全景：天空、庭院铺地、围墙压顶/墙裙、两盏新灯笼柱、远处殿堂门廊 |
| `m11-exterior-walk.png` | 室外行走中：石板路/铺地/灯笼/门洞可读性；与旧 `m1-courtyard-approach.png` 对应 |
| `m11-exterior-entrance.png` | 到殿前：门廊/门套/牌匾/入口、屋顶檐口；与旧 `m1-hall-approach.png` 对应 |
| `m11-interior-forward.png` | **殿内正向**（站立 `(1170,0,105)` 看后墙）：地砖、墙裙、梁/木椽、空背板框可见，无纯黑大面积 |
| `m11-interior-roof.png` | **殿内抬头**（pitch≈30°看屋顶/木椽/檐下）：屋顶背光面仍有暗角和局部高光，但结构可辨（非黑块覆盖） |
| `m11-interior-toward-door.png` | **殿内回望门洞**：室内到室外亮度过渡可见、门洞框界清楚 |
| `../m11-light-before-after.png` | 2×2 前后对比拼版：旧庭院 vs 新室外行走；旧殿前 vs 新入口 |
| `../m11-interior-contact-sheet.png` | 3 张殿内截图横向拼版，供快速审阅室内光照 |

完整大小与 SHA-256 见 `m11-ue-results.txt` 和 `m11-light-metrics.json`。自动截图为运行程序自己发出 `FScreenshotRequest` 抓取；不是人工修图/拼换。

## 6. 已知问题 / 仍需负责人操作 / 未做事项

**已实际验证（有最终打包程序日志/退出码/截图）：** 四方向鼠标轴经 Enhanced Input 的方向与数值倍率、±85° 限位；主菜单创建并进入世界；W 保持、朝向门洞行走、到达入口；实墙碰撞；E 按键从按下到释放重新触发导览牌提示/toast；Space 跳跃上升并落回；两个最终运行退出码 0 且日志无 Error/Fatal/Assertion；截图确实由最终 DX12 运行产生；亮度统计的前后差异。**仍未人工/端到端验证：** 真实物理鼠标在窗口实际移动时的手感/方向观感、灵敏度是否合意（0.45× 的量可据实机调）、鼠标轴向是否期望反转（现在为常规非反转）、1280×720/4K/高 DPI 等分辨率、长时间游玩、真实 GPU/CPU 帧率、其它显卡驱动。这些请负责人实机操作确认；不能把自动注入当人工验收。

**已知问题/风险（诚实保留）：**

- 自动冒烟仍是产品源码内的 `-M1SmokeExit`/`-M1ScreenshotDir` 开发诊断开关（与原 M1 相同，这次扩展了检查项）；正式发布前应隔离或条件编译。完整进程级模拟输入不是物理输入；模拟 W/E/Space 的成功不等于人工体验验收。
- 仍为灰盒/纯色几何、无正式模型/贴图/动画/音频；新增装饰只改善层次/识别度。殿内抬头视角 `m11-interior-roof.png` 仍有约 **2.72%** 像素 <8/255、约 **1.25%** >235/255，个别角落偏暗/局部高光；整体不是全黑，也未达专业美术/光照烘焙或性能/硬件验证水平。未做光照烘焙，全部实时。
- SkyAtmosphere + 实时捕获 SkyLight 增加 GPU 开销；本轮没有 FPS/帧时间/显存/不同硬件基准，未做 Shipping 构建。首次启动可能有着色器/PSO 编译等待（本轮最终运行未见失败，但未测全冷启动/多机）。
- 灵敏度是代码常量（0.45×），没有设置 UI/重绑定/反转选项；A/S/D、斜向、门洞穿过等仍只做代码保留与旧自动冒烟，不是全部人工重测。M1 的已知问题（画质按钮仅代码验证、旧说明文档 `client/README.md` 未更新、UAT 会回写随机 AndroidFileServer 段、未定许可证、D-15 身份待确认等）不属于本次整改，仍存在。UAT 回写的 AndroidFileServer 配置段在提交前再次移除，不应当提交随机 SecurityToken。
- **没有 M2 变更**：无道长、对话、上香、神像、供桌、香炉、书架、藏经阁、八字 UI/API、数据库、账号、LLM 或存档。`server/` 未改，OpenAPI 仍只有 `/health`。

## 7. 复跑命令（真实命令）

```powershell
# 编辑器编译（最终退出码 0）
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\Build.bat" TaoistWorldEditor Win64 Development -Project="D:\NBxiangmu\client\Unreal\TaoistWorld\TaoistWorld.uproject" -WaitMutex -NoHotReload'

# Windows Development 打包（最终退出码 0；仓库外产物）
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="D:\NBxiangmu\client\Unreal\TaoistWorld\TaoistWorld.uproject" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory="D:\Dev\TaoistWorld-M11-Build" -map=/Engine/Maps/Entry -unattended -utf8output -nocompileeditor -nodebuginfo'

# 正常 DX12 冒烟 + 新截图（退出码 0）
& 'D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe' -M1SmokeExit -M1ScreenshotDir='D:\NBxiangmu\docs\verification\m11-screenshots' -unattended -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes

# headless 冒烟（退出码 0）
& 'D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe' -M1SmokeExit -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes

# M1.1 一键校验（最终结果在 m11-local-check.log）
.\.venv\Scripts\python.exe -X utf8 .\tools\check_m11.py
```

**人工入口：** 直接双击/运行 `D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe`（不要带 `-M1SmokeExit`）。主菜单点进入，移动鼠标上下左右看方向/速度；进入前院看室外与灯笼；沿石板路进门看殿内光照与环境层次。完成后请反馈；**我停在 M1.1 重新审核门禁，不开始 M2。**
