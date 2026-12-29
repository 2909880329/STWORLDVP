# TaoistWorld UE5 客户端（M1.1 整改版，待重新审核）

**当前阶段：M1.1 只修复 M1 已发现问题——鼠标视角、过暗光照、灰盒可读性；已完成最终编译、打包和自动回归，等待负责人/ChatGPT 重新审核。** 没有开始 M2：没有道长对话、上香、正式神像/供桌/香炉、藏经阁陈设、八字 UI、存档、账号或 LLM。

## M1.1 改动与 M1 保留

- **鼠标视角（`M1/TaoistWorldPlayerController.h/.cpp`）**
  - `HandleLookYaw`：`ApplyLookDelta(+raw * MouseLookSensitivity, 0)`：右移 yaw 增、左移减；`MouseLookSensitivity=0.45f`。
  - `HandleLookPitch`：`ApplyLookDelta(0, -raw * MouseLookSensitivity)`：raw MouseY 正=鼠标下移→pitch 负（向下看），raw 负→pitch 正（向上看），修正旧版反向。
  - `ApplyLookDelta`：Yaw 归一化、Pitch 用 `FMath::Clamp(..., -85.0f, +85.0f)`、Roll=0；不再用 `AddPitchInput`/`AddYawInput` 累积。
  - 引擎 MouseX/MouseY 默认轴倍率 0.07°/raw（`BaseInput.ini`）之上乘 0.45 → 0.0315°/raw；旧 M1 0.07°/raw。调手感改该常量即可。
- **光照/曝光（`World/TaoistWorldYard.h/.cpp`）**
  - 新增 `USkyAtmosphereComponent SkyAtmosphere` + `USkyLightComponent SkyLight`（`bRealTimeCapture=true`、不黑下半球、强度 1.15）；
  - `SunLight` 可移动、`bAtmosphereSunLight=true`、`(-34,-18,0)`、强度 4.0；旧无阴影全局补光方向光已移除。
  - `UPointLightComponent`×4：室内两盏暖补光 34 cd（1500 cm 半径）/20 cd（1200 cm 半径），灯笼各 9 cd（720 cm 半径）；`ELightUnits::Candelas`、`SetCastShadows(false)`。
  - `UPostProcessComponent`（`bUnbound=true`、Priority 1）Histogram 自动曝光：`AutoExposureMinBrightness=0.03`、`MaxBrightness=4.5`、`Bias=0`、`SpeedUp=3`、`SpeedDown=2`、`BloomIntensity=0.25`。项目 `r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=0`，所以 min/max 是**白点亮度边界不是 EV**。
  - 改照明组成/有界数值与曝光边界，不是无限提高强度；详 [M1.1 光照对比](../../../docs/verification/m11-light-comparison.md)。
- **场景可读性（仍只是灰盒，不是 M2 陈设）**
  - `ATaoistWorldYard::AddBlock(center,size,color,bCollision=true)` 支持不碰撞装饰；运行时共 **141 块**（M1 34 块）：24 块庭院暗纹铺地、墙脚石基+腰线+压顶、双色石板路、门套/门额牌匾（非碰撞）、门廊柱础柱头、殿内 12 块地砖、木墙裙、梁与椽、屋顶檐口脊线、空背板木框；两盏旧灯笼改为各 **9 件**层级灯笼（石基/束腰/灯罩/檐盖/顶饰）+暖点光。
  - 无新 `.uasset/.umap`、无正式美术；**没有神像/供桌/香炉/道长/书架/经书**；门洞仍 220×360 cm、原门洞碰撞和石板路保持。
- **未改：** 主菜单 `UTaoistWorldMainMenuWidget`、HUD `UTaoistWorldHudWidget`、角色 `ATaoistWorldFirstPersonCharacter`、`ATaoistWorldGameMode`、交互基类 `ATaoistWorldInteractableActor`、GameInstance、`Build.cs`、两个 `Target.cs`、`.uproject`、全部 `.ini`、服务端。Enhanced Input 仍 6 动作/7 绑定；WASD/Space/E 保留。
- **自动冒烟只新增：** `-M1SmokeExit` 仍默认关闭，进入世界后注入 MouseX ±40、MouseY ±40（以及 ±6000 极限）验证四方向/倍率/±85° 限位；输入 Space 起跳/落地；输入 E 按/放验证焦点+toast；随后保留 W 行走、实墙碰撞、直接 TryInteract 旧回归，并抓新室外/殿内截图。旧 M1 日志/截图仍保留，M1.1 证据在 `m11-*`。

## 运行（人工）

- **新包：** `D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe`（仓库外；最终打包 47 文件约 650.53 MB；不要带诊断参数）。
- 主菜单：鼠标点 **进入测试世界**、**画质** 四档循环、**退出游戏**。
- 世界中：**WASD**、**鼠标** 环视（上下左右常规 FPS；灵敏度已降至旧 0.45×）、**Space** 跳跃、**E** 对导览牌交互。Esc 暂停/返回菜单仍未实现。
- 请负责人实际试手感与观感：自动注入轴事件/内部断言通过不等于人工验收；需真实显示器/物理鼠标确认。

## 文件关系

```text
Source/TaoistWorld/
├─ M1/TaoistWorldGameMode.*             启动：spawn 庭院 → PC->InitializeM1
├─ M1/TaoistWorldFirstPersonCharacter.* ACharacter+第一人称相机（未改）
├─ M1/TaoistWorldPlayerController.*    输入/菜单交接/射线交互/诊断冒烟（M1.1 改鼠标与冒烟）
├─ UI/TaoistWorldMainMenuWidget.*      原生 UMG 主菜单（未改）
├─ UI/TaoistWorldHudWidget.*           原生 UMG 准星/提示/toast（未改）
├─ World/TaoistWorldYard.*             运行时光照/几何/导览牌生成（M1.1 重设计）
├─ World/TaoistWorldInteractable.*     可交互 Actor（未改）
└─ TaoistWorldGameInstance.*           M0 -M0SmokeExit 保留
Config/DefaultEngine.ini               GameMode/Entry 地图；无 M1.1 项目配置改动
Config/DefaultInput.ini                EnhancedInput PlayerInput 类
Config/DefaultGame.ini                 项目元数据
```

引擎 UE 5.9.0 CL 61469031，Win64 Development；显式插件仅 `EnhancedInput`；模块依赖 `Core/CoreUObject/Engine/InputCore/EnhancedInput/UMG/Slate/SlateCore`；无第三方美术/模型 SDK、无网络 LLM 调用。

## 编译/打包/冒烟复跑（实际最终值）

```powershell
# 编辑器目标：最终退出码 0，Result: Succeeded（11.29 s）
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\Build.bat" TaoistWorldEditor Win64 Development -Project="D:\NBxiangmu\client\Unreal\TaoistWorld\TaoistWorld.uproject" -WaitMutex -NoHotReload'

# Windows Development 包：最终 BUILD SUCCESSFUL，BuildCookRun time: 168.07 s，退出码 0
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="D:\NBxiangmu\client\Unreal\TaoistWorld\TaoistWorld.uproject" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory="D:\Dev\TaoistWorld-M11-Build" -map=/Engine/Maps/Entry -unattended -utf8output -nocompileeditor -nodebuginfo'

# DX12 + 新截图：最终退出码 0
& 'D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe' -M1SmokeExit -M1ScreenshotDir='D:\NBxiangmu\docs\verification\m11-screenshots' -unattended -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes

# headless：最终退出码 0
& 'D:\Dev\TaoistWorld-M11-Build\Windows\TaoistWorld.exe' -M1SmokeExit -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes

# 一键 M1.1 证据/回归检查（项目根）
.\.venv\Scripts\python.exe -X utf8 .\tools\check_m11.py
```

最终日志需含 `TAOISTWORLD_M1_LOOK_CONFIG sensitivity=0.45 max_abs_pitch=85.0 pitch_sign=-1 yaw_sign=+1`、`TAOISTWORLD_M1_1_LIGHTING blocks=141 point_lights=4 exposure_min=0.0 exposure_max=4.5 exposure_bias=0.0`、四方向+限位 `ok=1`（详见 `docs/verification/m11-report.md` §1）、`TAOISTWORLD_M11_EKEY ... ok=1`、`TAOISTWORLD_M11_SMOKE_OK ... mouse_x=1 mouse_y=1 mouse_x_left=1 mouse_y_up=1 pitch_clamp=1 jump=1 ekey=1`、`LogExit: Exiting.`。原样日志/截图/数值在 `docs/verification/m11-ue-*.log`、`m11-screenshots/`、`m11-light-metrics.json`、`m11-ue-results.txt`。

**构建副作用（未变）**：UAT/编辑器会自动向 `Config/DefaultEngine.ini` 追加含随机 `SecurityToken` 的 AndroidFileServer 段；提交前已再次移除，不是项目密钥。重新构建后若 git 显示该文件更改，请只丢弃这段，不要提交。

## 不在 M1.1 内 / 已知限制

道长 NPC/对话、上香/香炉/功德、正式神像/供桌、藏经阁与书架、八字输入/API/报告、账号/会话/数据库/Alembic、LLM/付费、真实出生资料、存档——全部未实现、未授权，仍为 M2+ 讨论范围。M1.1 仍为低细节实时灰盒，没有正式美术/烘焙/音频/FPS/显存/多 GPU/Shipping/CI；屋顶抬头视角仍有少量暗角与局部高光，需人工最终试玩判断；完整已知问题见 `docs/verification/m11-report.md` §6。
