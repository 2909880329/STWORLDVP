#!/usr/bin/env python3
"""One-command M1.1 rectification evidence check.

Run with the project virtual environment:
    .venv\\Scripts\\python.exe -X utf8 tools\\check_m11.py

This validates the final M1.1 saved logs/screenshots/metrics and source scope
and then runs the existing planning tests plus backend/PoC regression tests.
It never launches Unreal Engine or changes project files.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = ROOT / "docs" / "verification"
SHOTS = VERIFICATION / "m11-screenshots"
SOURCE = ROOT / "client" / "Unreal" / "TaoistWorld" / "Source" / "TaoistWorld"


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
        SOURCE / "M1" / "TaoistWorldPlayerController.h",
        SOURCE / "M1" / "TaoistWorldPlayerController.cpp",
        SOURCE / "World" / "TaoistWorldYard.h",
        SOURCE / "World" / "TaoistWorldYard.cpp",
        VERIFICATION / "m11-report.md",
        VERIFICATION / "m11-light-comparison.md",
        VERIFICATION / "m11-ue-results.txt",
        VERIFICATION / "m11-light-metrics.json",
        VERIFICATION / "m11-light-before-after.png",
        VERIFICATION / "m11-interior-contact-sheet.png",
    ]
    for path in required:
        require(path.is_file() and path.stat().st_size > 0, f"M1.1 artifact exists: {path.relative_to(ROOT)}")
    for name in (
        "m11-menu.png",
        "m11-exterior-start.png",
        "m11-exterior-walk.png",
        "m11-exterior-entrance.png",
        "m11-interior-forward.png",
        "m11-interior-roof.png",
        "m11-interior-toward-door.png",
    ):
        path = SHOTS / name
        require(path.is_file() and path.stat().st_size > 100000 and path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n",
                f"M1.1 real PNG screenshot exists: {name}")

    editor_log = (VERIFICATION / "m11-ue-editor-build.log").read_text(encoding="utf-8")
    require("Result: Succeeded" in editor_log, "最终 M1.1 编辑器目标编译 Result: Succeeded")
    package_log = (VERIFICATION / "m11-ue-package.log").read_text(encoding="utf-8")
    require("BUILD SUCCESSFUL" in package_log, "最终 M1.1 Windows Development 打包 BUILD SUCCESSFUL")
    require("AutomationTool exiting with ExitCode=0" in package_log, "最终 M1.1 UAT 退出码 0")

    common_markers = [
        "TAOISTWORLD_M1_LOOK_CONFIG sensitivity=0.45 max_abs_pitch=85.0 pitch_sign=-1 yaw_sign=+1",
        "TAOISTWORLD_M1_INPUT_BOUND component=EnhancedInputComponent actions=6",
        "TAOISTWORLD_M1_INPUT_CONTEXT_ADDED ok=1",
        "TAOISTWORLD_M1_1_LIGHTING blocks=141 point_lights=4 exposure_min=0.0 exposure_max=4.5 exposure_bias=0.0",
        "TAOISTWORLD_M11_EXPOSURE_CVARS auto_exposure=1 extend_luminance_range=0 method=Histogram speed_up=3.0 speed_down=2.0 bloom=0.25",
        "TAOISTWORLD_M11_MOUSE_X raw=+40 engine_axis_scale=0.07 sensitivity=0.45 yaw_before=0.00 yaw_after=1.26 expected=+1.26 ok=1",
        "TAOISTWORLD_M11_MOUSE_X_LEFT raw=-40 yaw_before=0.00 yaw_after=-1.26 expected=-1.26 normal_fps_look_left ok=1",
        "TAOISTWORLD_M11_MOUSE_Y raw=+40 engine_axis_scale=0.07 sensitivity=0.45 pitch_before=0.00 pitch_after=-1.26 expected=-1.26 normal_fps_look_down ok=1",
        "TAOISTWORLD_M11_MOUSE_Y_UP raw=-40 pitch_before=0.00 pitch_after=1.26 expected=+1.26 normal_fps_look_up ok=1",
        "TAOISTWORLD_M11_MOUSE_Y_UPPER_CLAMP raw=-6000 pitch=85.00 limit=85 ok=1",
        "TAOISTWORLD_M11_MOUSE_Y_LOWER_CLAMP raw=+6000 pitch=-85.00 limit=85 ok=1 combined_clamp_ok=1",
        "TAOISTWORLD_M11_JUMP_RISE",
        "TAOISTWORLD_M11_JUMP_LAND",
        "TAOISTWORLD_M1_SMOKE_INTERACTION ok=1 id=M1_GuideSign prompt_empty=0 toast_empty=0",
        "TAOISTWORLD_M11_EKEY key=E focus=M1_GuideSign toast_empty=0 ok=1",
        "TAOISTWORLD_M1_SMOKE_MOVE_END",
        "TAOISTWORLD_M1_SMOKE_COLLISION",
        "TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1",
        "TAOISTWORLD_M11_SMOKE_OK move=1 collision=1 interaction=1 mouse_x=1 mouse_y=1 mouse_x_left=1 mouse_y_up=1 pitch_clamp=1 jump=1 ekey=1",
        "LogExit: Exiting.",
    ]
    for name in ("m11-ue-smoke.log", "m11-ue-smoke-gpu.log"):
        text = (VERIFICATION / name).read_text(encoding="utf-8")
        for marker in common_markers:
            require(marker in text, f"{name} 含证据: {marker}")
        require("Error:" not in text and "Fatal error" not in text and "Assertion failed" not in text,
                f"{name} 最终运行无 Error/Fatal/Assertion")

    metrics = json.loads((VERIFICATION / "m11-light-metrics.json").read_text(encoding="utf-8"))
    before = metrics["before_M1"]
    after = metrics["after_M11"]
    old_hall = before["m1-hall-approach"]
    new_entrance = after["m11-exterior-entrance"]
    new_inside = after["m11-interior-forward"]
    require(old_hall["pct_below_8"] > 10.0, "修改前 M1 殿前视图暗像素 >10% 基线存在")
    require(new_entrance["pct_below_8"] < 2.0, "M1.1 入口视图近黑像素 <2%")
    require(new_inside["pct_below_8"] < 1.0, "M1.1 殿内正向视图近黑像素 <1%")
    require(max(item["pct_above_235"] for item in after.values()) < 1.5, "所有 M1.1 截图高光过曝像素 <1.5%")
    require(all(item["mean_luma_code"] > 60.0 for key, item in after.items() if key != "m11-menu"),
            "所有 M1.1 场景截图平均亮度 >60/255，无整体过暗")

    schema = json.loads((ROOT / "docs/architecture/contracts/m0-health.openapi.json").read_text(encoding="utf-8"))
    require(set(schema["paths"]) == {"/health"}, "M1.1 未新增业务 API，契约仍只有 /health")
    source_names = "\n".join(p.name.lower() for p in SOURCE.rglob("*") if p.is_file())
    require(not any(name in source_names for name in ("dialogue", "incense", "bazi", "savegame", "inventory", "database")),
            "M1.1 未新增对话/上香/八字/存档/物品栏/数据库源码")

    run("筹备/M1.1 范围测试", [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-q"], ROOT)
    run("后端 + PoC 回归", [sys.executable, "-X", "utf8", "-m", "pytest", "-q"], ROOT / "server")
    print("[PASS] M1.1 local checks completed")


if __name__ == "__main__":
    main()
