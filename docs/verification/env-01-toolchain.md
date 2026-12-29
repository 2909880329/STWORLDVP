# ENV-01 工具链安装与验证记录

**日期：2026-12-29（Asia/Shanghai）　状态：通过（工具链与构建/启动验证完成）　M0 仍未开始**
 
本记录对应已批准计划的 ENV-01。结论先行：**Python 3.12.10 独立环境、Visual Studio Community 2022 17.14.47、MSVC、Windows SDK、CMake 及 Unreal Engine 5.9.0 已实际安装；MSVC 本地编译、UE C++ 编辑器目标实际编译、UnrealEditor-Cmd 启动临时 UE 项目并干净退出（退出码 0）均已验证。ENV-01 通过。** M0 仍未开始：需负责人确认本门禁，并先落实 D-15（Git 仓库/提交身份/许可证/远端）。

## 1. 版本决策与官方依据

2026-12-29 读取 Epic 官方文档 [Hardware and Software Specifications for Unreal Engine](https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine) 与 [Setting Up Visual Studio Development Environment … 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine?application_version=5.9)。页面显示为 **Unreal Engine 5.9 Documentation**；兼容表写明：

- UE 5.9 支持 Visual Studio 2022 **17.14 或更高**（也支持 VS 2026 18.0+）；MSVC 最低 **14.44.35211** 或更高，推荐 14.50.35723 或更高，14.51 不支持；Windows SDK 最低 10.0.22621，推荐 **10.0.26100 或更新**。选择 VS 2022 17.14 系列是为避开 VS 2026 新版工具集与“不支持 14.51”的额外适配风险。
- 读取 Microsoft [Visual Studio 2026 release notes](https://learn.microsoft.com/en-us/visualstudio/releases/2026/release-notes)、[2022 release notes](https://learn.microsoft.com/en-us/visualstudio/releases/2022/release-notes)、[Visual Studio 命令行参数](https://learn.microsoft.com/en-us/visualstudio/install/use-command-line-parameters-to-install-visual-studio?view=vs-2022) 及工作负载组件目录核对可用版本和安装命令。
- **实际选用 UE 版本：UE 5.9.0 官方二进制稳定版，非预览版/非自编译源。** 负责人通过 Epic Games Launcher 安装到 `D:\UE\UE_5.9`（由负责人告知安装完成；桌面自动化访问 Launcher 此前授权超时，本安装由负责人完成）。

## 2. 已实际安装并核验

| 组件 | 实际版本与位置 | 证据与状态 |
|---|---|---|
| Python（系统级独立安装） | **Python 3.12.10**，`D:\Dev\Python312` | winget 校验官方包哈希后安装返回 0；`D:\Dev\Python312\python.exe --version` 实跑成功。系统 PATH 中旧 WindowsApps 占位仍在，项目一律使用显式解释器或 `.venv` |
| 项目虚拟环境 | `D:\NBxiangmu\.venv`（Python 3.12.10，pip 25.0.1） | `.venv\Scripts\python.exe --version` 成功；`server/requirements-poc.lock` 固定 9 个包（含 dev 核对器，见 PoC 报告）；`pip check` 输出 `No broken requirements found.` |
| Visual Studio | **Visual Studio Community 2022 17.14.47**（安装实例 `17.14.38010.16`），`D:\Dev\VS2022\Community` | winget 官方包哈希验证后安装成功；`vswhere -all -products *` 显示 `isComplete:true`、`isRebootRequired:false`、路径/版本一致 |
| 工作负载/组件 | **Game development with C++** (`Microsoft.VisualStudio.Workload.NativeGame`) 与 **Desktop development with C++** (`Microsoft.VisualStudio.Workload.NativeDesktop`)，及 `VC.Tools.x86.x64`、`Windows11SDK.26100`、`VC.ASAN`、`VC.DiagnosticTools`、`Component.Unreal.Ide`、`VC.CMake.Project`、vcpkg 等 | `vswhere -requires <id>` 与 VS 开发环境 `where cmake && cmake --version` 实查；记录在 `docs/verification/env-01-vs-components.txt`。CMake **3.31.6-msvc6** 可用 |
| MSVC 编译器 | `cl.exe` **19.44.35230**（`_MSC_VER=1944`，`_MSC_FULL_VER=194435230`，`_MSC_BUILD=0`）；工具集目录 `VC\Tools\MSVC\14.44.35207` | VS 开发者环境编译并运行 C++17 小工具退出码 0；另经 UE 5.9 UnrealBuildTool 实际构建确认其报告 `Using Visual Studio 14.44.35230 toolchain … and Windows 10.0.26100.0 SDK` |
| Windows SDK | Include 版本 **10.0.26100.0**；已安装 SDK 包显示 `10.1.26100.9457` | `C:\Program Files (x86)\Windows Kits\10\Include` 与卸载项实查；UE UBT 平台探测报告 `##PlatformValidate: Win64 VALID 10.0.26100.0`（日志亦列出未安装的 Android/iOS/Linux 等非本项目目标，属预期；Win64 为 VALID） |
| **Unreal Engine** | **UE 5.9.0**，`D:\UE\UE_5.9`（Engine 目录约 30.32 GiB，整体约 31.3 GiB） | `Engine\Build\Build.version`：Major 5 / Minor 9 / Patch 0 / Changelist 61469031 / Branch `++UE5+Release-5.9` / IsPromotedBuild 1；`Engine\Build\InstalledBuild.txt` 为 `UE_5.9`；`UnrealEditor-Cmd.exe` 文件版本 `++UE5+Release-5.9-CL-61469031`，公司 Epic Games, Inc. |
| 文档工具 | DSH 随附 Python 3.12.14 / python-docx 1.2.0 | 仅用于筹备材料生成，与项目 `.venv` 分离，不属产品环境 |

安装后机器资源快照（约 21:20）：C 盘约 **11.4 GiB** 可用（较紧），D 盘约 **247.8 GiB** 可用。UE 与项目均位于 D 盘，后续缓存/打包须继续留 D 盘，避免占用 C 盘。

## 3. 实际编译与运行验证

### 3.1 MSVC 本地 smoke

在 `tools/msvc_smoke/` 保留两个隔离探针 `version_probe.cpp`、`smoke.cpp`。在 VS Developer 环境使用 `cl /nologo /EHsc /std:c++17` 编译并运行，退出码 0：

- `TaoistWorld env smoke: MSVC OK`
- `MSVC_OK _MSC_VER=1944 _MSC_FULL_VER=194435230 _MSC_BUILD=0`

完整命令、退出码、stdout 与构建输出见 `docs/verification/env-01-msvc-version-build.log`；补装 Desktop C++ 工作负载后再次编译版本探针仍退出码 0。

### 3.2 临时 UE C++ 项目：实际编译成功的证据

为避免把 M0 工程提前写进仓库，从本机 UE 5.9 自带官方 `Templates\TP_Blank` 复制出一份**一次性验证工程**到 `D:\Dev\ENV01-Smoke`，只修改工程/模块名并加入诊断用命令小工具；**没有改动 `D:\NBxiangmu\client`，没有创建 TaoistWorld 游戏工程**。

- 首次构建命令：`D:\UE\UE_5.9\Engine\Build\BatchFiles\Build.bat EnvSmokeEditor Win64 Development -Project="D:\Dev\ENV01-Smoke\EnvSmoke.uproject" -WaitMutex -NoHotReload`
- **实际结果：`Result: Succeeded`，退出码 0。** UBT 报告 `Using Visual Studio 14.44.35230 toolchain (D:\Dev\VS2022\Community\VC\Tools\MSVC\14.44.35207) and Windows 10.0.26100.0 SDK`，完成共享 PCH、模块源文件编译与 DLL 链接，首次耗时约 56.86 秒；加入诊断 commandlet 后的第二次构建再次 `Result: Succeeded`（退出码 0，约 8.85 秒）。证据：`docs/verification/env-01-ue-build.log`。
- 构建期间 UBT 有一条 Fab/ToolsetRegistry 插件依赖警告（来自引擎自带插件，未阻止编译/链接）；未发现编译错误。仅 C++ 模块编译，不含游戏玩法/美术资产验证。

### 3.3 UnrealEditor-Cmd 运行与退出：退出码 0 的证据

临时工程不含任何游戏功能，只含 `UEnvSmokeCommandlet` 诊断命令：在 UE 完整启动、加载工程与 `UnrealEditor-EnvSmoke.dll` 后写一条日志并返回 0。执行：

```powershell
D:\UE\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe `
  D:\Dev\ENV01-Smoke\EnvSmoke.uproject -run=EnvSmoke `
  -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes
```

**实际结果：退出码 0。** 日志（`docs/verification/env-01-ue-commandlet-smoke.log`）包含：

- `LogInit: Executing Class /Script/EnvSmoke.EnvSmokeCommandlet`
- `LogTemp: Display: ENV01_SMOKE_OK: EnvSmoke commandlet loaded and exited cleanly.`
- `LogCore: Engine exit requested (reason: Commandlet EnvSmokeCommandlet_0 finished execution (result 0))`
- `LogExit: Exiting.`

这证明指定 UE 5.9 编辑器二进制实际启动、加载项目模块并干净退出，不只是查看文件版本。此前直接用 `UnrealEditor-Cmd.exe -version` 的探测（`env-01-unreal-version.log`）会进入编辑器启动流程而不自行退出；启动日志已显示 UBT 探测 Win64 VALID 和编辑器 Slate/LiveCoding 初始化，测试进程随后由本次测试主动终止（仅终止本次启动的进程）。正式可退出验证以上述 commandlet 为准。另有早期一次交互启动 smoke（`env-01-ue-editor-smoke.log`）到达资产注册表/插件初始化并显示 `Cmd: quit`，但该模式未在限定时间自行结束，进程由本次测试终止；它只作启动诊断，不作为干净退出证据。

## 4. 安装后审计与残留前置条件

- 复跑 `tools/env_audit.ps1 -BaseName environment-after-env01` 成功：`docs/verification/environment-after-env01.json/.md` 显示 **`unreal_engine.status = found`**、`detected_installations = ["D:\\UE\\UE_5.9"]`、`visual_studio=found`、`windows_sdk=found`、`project_venv.exists=true`。脚本已补充对嵌套安装目录（如 `D:\UE\UE_5.9`）的识别；初始安装前快照 `environment-audit.json/.md` 保留不动。
- `LauncherInstalled.dat` 在检查时不存在，本次以安装目录的真实 `Build.version`/`InstalledBuild.txt`/exe 文件版本、UBT 构建与编辑器实际启动作为验证依据，不以启动器清单缺失否认已安装引擎。
- **ENV-01 项**：Python 环境通过、MSVC/SDK 编译通过、UE 5.9 安装/启动/实际 UE C++ 编译通过 → **ENV-01 通过**。
- **仍未完成的 M0 前置 D-15**：当前工作区仍无 `.git`、无 Git 提交身份、无远端 URL、许可证未最终指定；需要负责人提供身份/许可证/仓库授权。**ENV-01 通过不等于 M0 自动开始。**

## 5. 复跑命令

```powershell
# 安装后环境快照（只读探测；更新时间戳）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\env_audit.ps1 -OutputDirectory .\docs\verification -BaseName environment-after-env01

# 临时 UE smoke 工程重编译（仅 ENV-01 验证，不属于 TaoistWorld 客户端）
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Build\BatchFiles\Build.bat" EnvSmokeEditor Win64 Development -Project="D:\Dev\ENV01-Smoke\EnvSmoke.uproject" -WaitMutex -NoHotReload'

# 可退出的编辑器/模块加载 smoke
cmd /d /s /c '"D:\UE\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "D:\Dev\ENV01-Smoke\EnvSmoke.uproject" -run=EnvSmoke -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput -NoLogTimes'
```

**最终结论：ENV-01 通过；PoC-01 通过；M0 未开始，等待负责人门禁确认并落实 D-15。**
