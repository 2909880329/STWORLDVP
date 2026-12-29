#!/usr/bin/env python3
"""One-command M1 evidence and regression check.

Run with the project virtual environment:
    .venv\\Scripts\\python.exe tools\\check_m1.py

It validates final M1 artifacts/evidence markers and scope, then iterates the
existing standard-library planning checks and backend/PoC regression tests.
It does not launch Unreal Engine; exact build/run commands are in m1-report.md.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = ROOT / "docs" / "verification"
M1_SOURCE = ROOT / "client" / "Unreal" / "TaoistWorld" / "Source" / "TaoistWorld"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"[FAIL] {message}")
    print(f"[OK] {message}")


def run(label: str, command: list[str], cwd: Path) -> None:
    print(f"[RUN] {label}: {' '.join(command)}")
    completed = subprocess.run(command, cwd=str(cwd), check=False)
    if completed.returncode != 0:
        raise SystemExit(f"[FAIL] {label} exited {completed.returncode}")
    print(f"[OK] {label} exited 0")


def main() -> None:
    required = [
        M1_SOURCE / "M1" / "TaoistWorldGameMode.cpp",
        M1_SOURCE / "M1" / "TaoistWorldFirstPersonCharacter.cpp",
        M1_SOURCE / "M1" / "TaoistWorldPlayerController.cpp",
        M1_SOURCE / "UI" / "TaoistWorldMainMenuWidget.cpp",
        M1_SOURCE / "UI" / "TaoistWorldHudWidget.cpp",
        M1_SOURCE / "World" / "TaoistWorldYard.cpp",
        M1_SOURCE / "World" / "TaoistWorldInteractable.cpp",
        ROOT / "docs" / "verification" / "m1-report.md",
        ROOT / "docs" / "verification" / "m1-ue-results.txt",
    ]
    for path in required:
        require(path.is_file() and path.stat().st_size > 0, f"M1 artifact exists: {path.relative_to(ROOT)}")
    for name in ("m1-menu.png", "m1-courtyard-approach.png", "m1-hall-approach.png"):
        path = VERIFICATION / "m1-screenshots" / name
        require(path.is_file() and path.stat().st_size > 100000, f"M1 rendered screenshot exists: {name}")

    editor_log = (VERIFICATION / "m1-ue-editor-build.log").read_text(encoding="utf-8")
    require("Result: Succeeded" in editor_log, "最终 M1 编辑器目标编译 Result: Succeeded")
    package_log = (VERIFICATION / "m1-ue-package.log").read_text(encoding="utf-8")
    require("BUILD SUCCESSFUL" in package_log, "最终 M1 Windows Development 打包 BUILD SUCCESSFUL")
    require("AutomationTool exiting with ExitCode=0" in package_log, "最终 M1 UAT 退出码 0")

    marker_specs = [
        "TAOISTWORLD_M1_INPUT_BOUND component=EnhancedInputComponent actions=6",
        "TAOISTWORLD_M1_INPUT_CONTEXT_ADDED ok=1",
        "TAOISTWORLD_M1_MENU_CREATED ok=1 blocks=34 guide_sign=1",
        "TAOISTWORLD_M1_ENTER_WORLD active=1",
        "TAOISTWORLD_M1_SMOKE_INTERACTION ok=1 id=M1_GuideSign prompt_empty=0 toast_empty=0",
        "TAOISTWORLD_M1_SMOKE_MOVE_END",
        "TAOISTWORLD_M1_SMOKE_COLLISION",
        "TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1",
        "LogExit: Exiting.",
    ]
    for name in ("m1-ue-smoke.log", "m1-ue-smoke-gpu.log"):
        text = (VERIFICATION / name).read_text(encoding="utf-8")
        for marker in marker_specs:
            require(marker in text, f"{name} 含证据标记: {marker}")
        require("Error:" not in text and "Fatal error" not in text, f"{name} 最终运行无 Error/Fatal")
    require("ok=1" in (VERIFICATION / "m1-ue-smoke-gpu.log").read_text(encoding="utf-8").split("TAOISTWORLD_M1_SMOKE_MOVE_END")[-1].splitlines()[0], "DX12 行走距离检查 ok=1")
    require("ok=1" in (VERIFICATION / "m1-ue-smoke-gpu.log").read_text(encoding="utf-8").split("TAOISTWORLD_M1_SMOKE_COLLISION")[-1].splitlines()[0], "DX12 墙体碰撞检查 ok=1")

    schema = json.loads((ROOT / "docs/architecture/contracts/m0-health.openapi.json").read_text(encoding="utf-8"))
    require(set(schema["paths"]) == {"/health"}, "M1 未新增业务 API，契约仍只有 /health")
    require(not any((M1_SOURCE / name).exists() for name in ("M2", "M3")), "M1 源码未新增 M2/M3 目录")
    source_names = "\n".join(p.name.lower() for p in (M1_SOURCE).rglob("*") if p.is_file())
    require(not any(name in source_names for name in ("dialogue", "incense", "bazi", "savegame", "inventory", "database")), "M1 未提前实现对话/上香/八字/存档/物品栏/数据库")

    run("筹备/M1 范围测试", [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-q"], ROOT)
    run("后端 + PoC 回归", [sys.executable, "-X", "utf8", "-m", "pytest", "-q"], ROOT / "server")
    print("[PASS] M1 local checks completed")


if __name__ == "__main__":
    main()
