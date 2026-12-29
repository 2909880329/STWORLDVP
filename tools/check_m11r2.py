#!/usr/bin/env python3
"""One-command M1.1-R2 mouse-look correction evidence and regression check.

Run with the project virtual environment:
    .venv\\Scripts\\python.exe -X utf8 tools\\check_m11r2.py

Validates the final R2 source/config/log evidence and runs the repository's
unittest + backend/PoC regression tests. It never launches Unreal Engine.
Real physical mouse movement must still be confirmed by the owner.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = ROOT / "docs" / "verification"
SOURCE = ROOT / "client" / "Unreal" / "TaoistWorld"
CONTROLLER = SOURCE / "Source" / "TaoistWorld" / "M1" / "TaoistWorldPlayerController.cpp"
HEADER = SOURCE / "Source" / "TaoistWorld" / "M1" / "TaoistWorldPlayerController.h"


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
    for path in (
        VERIFICATION / "m11r2-report.md",
        VERIFICATION / "m11r2-ue-results.txt",
        VERIFICATION / "m11r2-ue-editor-build.log",
        VERIFICATION / "m11r2-ue-package.log",
        VERIFICATION / "m11r2-ue-smoke-gpu.log",
        VERIFICATION / "m11r2-ue-smoke.log",
        VERIFICATION / "m11r2-light-metrics.json",
    ):
        require(path.is_file() and path.stat().st_size > 0, f"R2 artifact exists: {path.relative_to(ROOT)}")
    for name in (
        "m11-menu.png", "m11-exterior-start.png", "m11-exterior-walk.png", "m11-exterior-entrance.png",
        "m11-interior-forward.png", "m11-interior-roof.png", "m11-interior-toward-door.png",
    ):
        path = VERIFICATION / "m11r2-screenshots" / name
        require(path.is_file() and path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and path.stat().st_size > 100000,
                f"最终 R2 截图存在: {name}")

    header = HEADER.read_text(encoding="utf-8")
    cpp = CONTROLLER.read_text(encoding="utf-8")
    default_game = (SOURCE / "Config" / "DefaultGame.ini").read_text(encoding="utf-8")
    require("UCLASS(Config=Game)" in header, "PlayerController 可读配置")
    require("bool bInvertMouseY = false;" in header, "bInvertMouseY 默认 false（正常 FPS 习惯）")
    require("bInvertMouseY=False" in default_game and "[/Script/TaoistWorld.TaoistWorldPlayerController]" in default_game,
            "DefaultGame.ini 配置 bInvertMouseY=False")
    require("const float InversionSign = bInvertMouseY ? -1.0f : 1.0f;" in cpp, "反转选项只乘垂直轴")
    require("const float PitchDeltaDegrees = RawMouseY * MouseLookSensitivity * InversionSign;" in cpp,
            "默认正号：正 MouseY（物理上移）得到正 pitch delta")
    require("ApplyLookDelta(0.0f, PitchDeltaDegrees);" in cpp, "HandleLookPitch 调用 ApplyLookDelta")
    require("ApplyLookDelta(0.0f, -Value.Get<float>() * MouseLookSensitivity);" not in cpp,
            "旧的写死负号调用已移除")

    editor_log = (VERIFICATION / "m11r2-ue-editor-build.log").read_text(encoding="utf-8")
    require("Result: Succeeded" in editor_log, "最终 R2 编辑器编译 Result: Succeeded")
    package_log = (VERIFICATION / "m11r2-ue-package.log").read_text(encoding="utf-8")
    require("BUILD SUCCESSFUL" in package_log and "AutomationTool exiting with ExitCode=0" in package_log,
            "最终 R2 打包 BUILD SUCCESSFUL / UAT ExitCode=0")

    common = [
        "TAOISTWORLD_M11R2_LOOK_MAPPING_AUDIT total=8 yaw_entries=1 pitch_entries=1 yaw_modifier_count=0 pitch_modifier_count=0",
        "TAOISTWORLD_M11R2_MAPPING action=IA_M1_LookYaw key=MouseX modifiers=0 modifier_classes=[] trigger_count=0",
        "TAOISTWORLD_M11R2_MAPPING action=IA_M1_LookPitch key=MouseY modifiers=0 modifier_classes=[] trigger_count=0",
        "TAOISTWORLD_M11R2_LOOK_CONFIG bInvertMouseY=0 sensitivity=0.450 max_abs_pitch=85.0 legacy_scales_enabled=1 legacy_yaw_scale=2.50 legacy_pitch_scale=-2.50 look_log=0",
        "TAOISTWORLD_M11R2_MOUSE_X raw=+40 engine_axis_scale=0.07 sensitivity=0.450 yaw_before=0.00 yaw_after=1.26 expected=+1.26 ok=1",
        "TAOISTWORLD_M11R2_MOUSE_X_LEFT raw=-40 yaw_before=0.00 yaw_after=-1.26 expected=-1.26 normal_fps_look_left ok=1",
        "TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=2.800 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=1.260 pitch_before=0.000 pitch_after=1.260 applied_pitch_delta=1.260 direction=UP clamped=0",
        "TAOISTWORLD_M11R2_MOUSE_Y_UP_INPUT raw_mouse_y=+40 engine_axis_scale=0.07 sensitivity=0.450 pitch_before=0.00 pitch_after=1.26 expected=+1.26 direction=UP normal_fps_look_up ok=1",
        "TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=2.800 bInvertMouseY=1 sensitivity=0.450 processed_pitch_delta=-1.260 pitch_before=0.000 pitch_after=-1.260 applied_pitch_delta=-1.260 direction=DOWN clamped=0",
        "TAOISTWORLD_M11R2_MOUSE_Y_INVERT_OPTION raw_mouse_y=+40 bInvertMouseY=1 pitch_before=0.00 pitch_after=-1.26 expected=-1.26 direction=DOWN inverted_ok=1",
        "TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=-2.800 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=-1.260 pitch_before=0.000 pitch_after=-1.260 applied_pitch_delta=-1.260 direction=DOWN clamped=0",
        "TAOISTWORLD_M11R2_MOUSE_Y_DOWN_INPUT raw_mouse_y=-40 pitch_before=0.00 pitch_after=-1.26 expected=-1.26 direction=DOWN normal_fps_look_down ok=1",
        "TAOISTWORLD_M11R2_MOUSE_Y_UPPER_CLAMP raw=+6000 pitch=85.00 limit=85 ok=1",
        "TAOISTWORLD_M11R2_MOUSE_Y_LOWER_CLAMP raw=-6000 pitch=-85.00 limit=85 ok=1 combined_clamp_ok=1",
        "TAOISTWORLD_M11R2_JUMP_INPUT pressed on_ground=1",
        "TAOISTWORLD_M11R2_JUMP_RISE",
        "TAOISTWORLD_M11R2_JUMP_LAND",
        "TAOISTWORLD_M11R2_EKEY key=E focus=M1_GuideSign toast_empty=0 ok=1",
        "TAOISTWORLD_M1_SMOKE_INTERACTION ok=1 id=M1_GuideSign prompt_empty=0 toast_empty=0",
        "TAOISTWORLD_M1_SMOKE_MOVE_END",
        "TAOISTWORLD_M1_SMOKE_COLLISION",
        "TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1",
        "TAOISTWORLD_M11R2_SMOKE_OK move=1 collision=1 interaction=1 mouse_x_right=1 mouse_x_left=1 mouse_y_up=1 mouse_y_down=1 invert_option=1 pitch_clamp=1 jump=1 ekey=1",
        "LogExit: Exiting.",
    ]
    for name in ("m11r2-ue-smoke-gpu.log", "m11r2-ue-smoke.log"):
        text = (VERIFICATION / name).read_text(encoding="utf-8")
        for marker in common:
            require(marker in text, f"{name} 含证据: {marker}")
        require("Error:" not in text and "Fatal error" not in text and "Assertion failed" not in text,
                f"{name} 无 Error/Fatal/Assertion")

    report = (VERIFICATION / "m11r2-report.md").read_text(encoding="utf-8")
    require("APP_ACCESS_TIMED_OUT" in report and "尚未由负责人实际确认" in report,
            "报告诚实标注：真实物理鼠标验证尚未完成，模拟仅辅助")
    require((VERIFICATION / "m11-report.md").is_file() and "M1.1-R2 更正" in (VERIFICATION / "m11-report.md").read_text(encoding="utf-8"),
            "旧 M1.1 报告保留并添加 R2 更正声明")

    run("筹备/M1.1-R2 范围测试", [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-q"], ROOT)
    run("后端 + PoC 回归", [sys.executable, "-X", "utf8", "-m", "pytest", "-q"], ROOT / "server")
    print("[PASS] M1.1-R2 local checks completed")


if __name__ == "__main__":
    main()
