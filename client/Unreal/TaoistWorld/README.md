# TaoistWorld UE5 客户端（M1 可走动灰盒）

**当前阶段：M1 实现完成、打包实跑冒烟通过、待负责人确认 M1 门禁。** 这是 M1 的最小第一人称可走动场景，不是完整游戏：没有道长对话、上香、藏经阁陈设、八字 UI、存档、账号或 LLM。

## 已实现范围

- 主菜单（C++ 原生 UMG，无 Blueprint 资产）：**进入测试世界**、**画质：低/中/高/极高循环**、**退出游戏**。
- 第一人称角色：W/S/A/D 移动、鼠标环视、Space 跳跃、E 交互；胶囊碰撞、地板/墙体阻挡；步行 420 cm/s、跳跃初速 430 cm/s。
- 运行时生成的前院灰盒：围墙、12 块石板路、两根灯笼柱、三清殿空壳（220×360 cm 敞开门洞、门廊柱、门楣牌、屋顶）。**34 个立方块**，没有新增 `.umap/.uasset` 或外部美术资产；默认地图仍是引擎 `/Engine/Maps/Entry`。
- 基础光照：可移动方向主光 + 无阴影前向补光（不使用天空大气/实时天光）。
- 通用交互基类 `ATaoistWorldInteractableActor` + 导览牌：第一人称相机 Visibility 单线追踪（450 cm）→ HUD 提示 → E 触发响应 toast；供 M2 正式交互功能继承，不代表 M2 已做。
- HUD：准星 `+`、提示、临时 toast。
- 自动冒烟开关（默认关闭）：`-M1SmokeExit` 依次过菜单→进入世界→交互→自动 W 走到入口→撞墙检查→退出；`-M1ScreenshotDir=<绝对目录>` 同时让游戏内部截图。不会读取真实用户数据，也不修改存档数据（只画质按钮会调用 user settings 保存）。

## 操作（人工）

启动 `D:\Dev\TaoistWorld-M1-Build\Windows\TaoistWorld.exe`（不带诊断参数）：

- 主菜单：鼠标点 **进入测试世界**；**画质** 按钮循环四档；**退出游戏** 退出。
- 世界中：**WASD** 移动、**鼠标** 环视、**Space** 跳跃、**E** 对导览牌等可交互物体交互。
- Esc 暂停/返回菜单尚未实现（计划后续阶段）；请用窗口关闭或启动菜单的退出。
- 当前是平地上的直走到达入口；不要将此说成完整探索/多殿堂/对话体验。

## 工程结构与关键类

```text
Source/TaoistWorld/
├─ M1/TaoistWorldGameMode.*          启动：运行时生成庭院 → 初始化 PC
├─ M1/TaoistWorldFirstPersonCharacter.*  ACharacter + 第一人称相机/移动参数
├─ M1/TaoistWorldPlayerController.*  Enhanced Input、菜单/世界切换、追踪、HUD、诊断冒烟
├─ UI/TaoistWorldMainMenuWidget.*    C++ 原生 UMG 主菜单
├─ UI/TaoistWorldHudWidget.*         C++ 原生 UMG 准星/提示/toast
├─ World/TaoistWorldYard.*           运行时灰盒几何/光照/导览牌
├─ World/TaoistWorldInteractable.*   通用交互基类（M1 导览牌）
└─ TaoistWorldGameInstance.*         M0 的 -M0SmokeExit 诊断保留；与 M1 冒烟不冲突
Config/
├─ DefaultEngine.ini                 GameMode=GlobalDefaultGameMode，默认 Entry 地图
├─ DefaultInput.ini                  Enhanced PlayerInput/InputComponent
└─ DefaultGame.ini                   项目元数据
```

依赖模块：`Core/CoreUObject/Engine/InputCore/EnhancedInput/UMG/Slate/SlateCore`；插件 `EnhancedInput` 在 `TaoistWorld.uproject` 中启用。

## 编译与打包

```powershell
# 编辑器目标
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\Build.bat" TaoistWorldEditor Win64 Development -Project="D:\NBxiangmu\client\Unreal\TaoistWorld\TaoistWorld.uproject" -WaitMutex -NoHotReload'

# Windows Development 包（产物在仓库外；最终 M1 构建约 167 s）
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="D:\NBxiangmu\client\Unreal\TaoistWorld\TaoistWorld.uproject" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory="D:\Dev\TaoistWorld-M1-Build" -map=/Engine/Maps/Entry -unattended -utf8output -nocompileeditor -nodebuginfo'
```

**已知构建副作用**：UAT/编辑器会自动向 `Config/DefaultEngine.ini` 追加 AndroidFileServer 段落（含随机 `SecurityToken`）。这不是项目代码/密钥，已从仓库配置移除；重新构建后若 `git status` 显示该文件变更，请只丢弃该自动生成段落，不要提交它。

## 自动冒烟复跑

```powershell
# 最终无头逻辑验证（约 8 秒自动退出；退出码 0）
& 'D:\Dev\TaoistWorld-M1-Build\Windows\TaoistWorld.exe' -M1SmokeExit -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes

# 正常 DX12 渲染路径 + 游戏内截图（输出到仓库外或指定目录）
& 'D:\Dev\TaoistWorld-M1-Build\Windows\TaoistWorld.exe' -M1SmokeExit -M1ScreenshotDir='D:\NBxiangmu\docs\verification\m1-screenshots' -unattended -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes
```

冒烟日志应含 `TAOISTWORLD_M1_MENU_CREATED ok=1 blocks=34 guide_sign=1`、`TAOISTWORLD_M1_ENTER_WORLD active=1`、`TAOISTWORLD_M1_SMOKE_INTERACTION ok=1 id=M1_GuideSign prompt_empty=0 toast_empty=0`、`TAOISTWORLD_M1_SMOKE_MOVE_END ... ok=1`、`TAOISTWORLD_M1_SMOKE_COLLISION ... ok=1` 和 `TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1`。完整证据/边界/人工待验项见 `docs/verification/m1-report.md`，原样运行日志为 `docs/verification/m1-ue-smoke*.log` 与 `m1-ue-*.log`，截图为 `docs/verification/m1-screenshots/`。

**自动覆盖边界**：脚本真实走过 Enhanced Input 的 W 键链路并验证位移、墙碰撞、射线焦点/提示/toast、菜单→世界交接和退出码 0；没有自动化真实鼠标点击、自由鼠标环视、Space 跳跃手感或画质持久化，需负责人 M1 门禁人工点按确认。脚本使用 `-unattended`/`-nullrhi` 是为了无头 CI 式诊断，不代表正常桌面游玩只支持无头；正常 DX12 截图路径也已实跑退出 0。

## 不在 M1 内

道长 NPC/对话/台词、上香/香炉/功德、藏经阁与书架、八字输入/排盘 API/报告/收藏、账号/会话/数据库/SQLite/Alembic、LLM/付费调用、真实出生资料、存档。任何把这些说成已实现/验收通过都属于超出证据。
