# TaoistWorld UE5 客户端工程（M0 骨架）

本目录是 M0 的最小 UE 5.9 C++ 游戏工程，不含玩法、输入映射、关卡资产、UI、NPC 或八字功能。M0 的空白默认地图是引擎自带 `/Engine/Maps/Entry`，仅用于 Windows Development 打包启动/退出冒烟；M1 才创建道观场景与主菜单/第一人称。

## 版本

- 引擎：UE 5.9.0（`D:\UE\UE_5.9`，CL 61469031）
- 工具链：Visual Studio 2022 17.14.47 / MSVC 14.44.35230 / Windows SDK 10.0.26100.0
- 项目：`TaoistWorld.uproject`，模块 `TaoistWorld`；`UTaoistWorldGameInstance` 仅提供 `-M0SmokeExit` 诊断开关

## 编译/打包（在项目根执行）

```powershell
# 仅编辑器目标
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\Build.bat" TaoistWorldEditor Win64 Development -Project="D:\NBxiangmu\client\Unreal\TaoistWorld\TaoistWorld.uproject" -WaitMutex -NoHotReload'

# Windows Development 包（输出到仓库外的临时/构建目录）
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="D:\NBxiangmu\client\Unreal\TaoistWorld\TaoistWorld.uproject" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory="D:\Dev\TaoistWorld-M0-Build" -map=/Engine/Maps/Entry -unattended -utf8output -nocompileeditor'
```

打包后运行（`-M0SmokeExit` 仅作启动初始化后退出诊断，不用于正式游戏启动）：

```powershell
& 'D:\Dev\TaoistWorld-M0-Build\Windows\TaoistWorld.exe' -M0SmokeExit -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes
```

真实 M0 构建日志、运行日志和版本信息见 `docs/verification/m0-*.log` 与 `docs/verification/m0-report.md`。本工程是 M0 工程基线，不是 M1 可玩场景；请勿将引擎空白地图运行记录描述成第一人称/殿堂/交互验收。
