# TaoistWorld Environment Audit

Generated: `2026-12-29T19:44:55+08:00` by `tools/env_audit.ps1`. This is a point-in-time probe, not a product-acceptance result.

## System

| Item | Observed |
|---|---|
| OS | Microsoft Windows 11 专业版 10.0.26300 (build 26300), 64 位 |
| CPU | 12th Gen Intel(R) Core(TM) i5-12490F; 6 cores / 12 logical processors |
| RAM | 31.8 GiB |
| GPU | NVIDIA GeForce RTX 4060; 8188 MiB VRAM; driver 621.47 |
| Disk C | 16.7 GiB free, 82.4 GiB used |
| Disk D | 287.9 GiB free, 533.4 GiB used |

## Toolchain findings

| Component | Status | Evidence |
|---|---|---|
| Unreal Engine 5 | **missing** | No editor executable on PATH or in common install roots; only local cache directory names: 5.3, 5.8. Epic Games Launcher: 0.136.1. |
| Visual Studio | **missing** | vswhere present: False; instances: 0; cl on PATH: False; msbuild on PATH: False. |
| Windows SDK | **missing** | Include versions: (none). |
| Python on PATH | **unusable** | Kind: WindowsApps alias; exit code: 9009; output: ``. |
| Git | **available** | git version 2.56.1.windows.2; user.name set: False; user.email set: False; workspace is a Git repository: False. |
| .NET | runtimes only | SDKs: (none); runtime entries: 4. |
| Node.js | observed | v26.15.0; not the recommended backend runtime. |

The JSON report is the full machine-readable evidence. Missing items mean not found by the declared checks; they do not prove absence from every unsearched location.

## Not verified

- UE5 editor/build/package compatibility
- GPU performance in a UE5 scene
- Bazi calendar library accuracy and license
- LLM provider, cost and response quality

No installation, model call, calendar calculation, GPU benchmark or application setting was performed by this audit.
