#!/usr/bin/env python3
"""One-command M0 local verification (pure static/evidence + automated tests).

Run with the project virtual environment:
    .venv\\Scripts\\python.exe tools\\check_m0.py

This does NOT add game functionality and does not launch Unreal Editor. It
runs the automated tests and checks that real M0 build/run evidence exists.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = ROOT / "docs" / "verification"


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
        ROOT / "server" / "src" / "taoistworld" / "main.py",
        ROOT / "server" / "src" / "taoistworld" / "api" / "health.py",
        ROOT / "server" / ".env.example",
        ROOT / "server" / "requirements.lock",
        ROOT / "client" / "Unreal" / "TaoistWorld" / "TaoistWorld.uproject",
        ROOT / "docs" / "architecture" / "contracts" / "m0-health.openapi.json",
        ROOT / "docs" / "architecture" / "data-dictionary" / "README.md",
        ROOT / "docs" / "verification" / "m0-report.md",
    ]
    for path in required:
        require(path.is_file() and path.stat().st_size > 0, f"M0 artifact exists: {path.relative_to(ROOT)}")

    log_specs = [
        ("docs/verification/m0-ue-editor-build.log", "Result: Succeeded", "编辑器目标编译成功"),
        ("docs/verification/m0-ue-package.log", "BUILD SUCCESSFUL", "Windows Development 打包成功"),
        ("docs/verification/m0-ue-package.log", "AutomationTool exiting with ExitCode=0", "UAT 退出码 0 证据"),
        ("docs/verification/m0-ue-packaged-smoke.log", "TAOISTWORLD_M0_SMOKE_STARTED", "打包客户端到达游戏初始化"),
        ("docs/verification/m0-ue-packaged-smoke.log", "TAOISTWORLD_M0_SMOKE_EXIT_REQUEST", "打包客户端请求正常退出"),
        ("docs/verification/m0-ue-packaged-smoke.log", "LogExit: Exiting.", "打包客户端退出日志"),
        ("docs/verification/m0-api-smoke.txt", "health_status=200", "真实回环 /health 200"),
        ("docs/verification/m0-ue-packaged-result.txt", "packaged_run_exit=0", "打包客户端实际退出码 0"),
    ]
    for relative, marker, message in log_specs:
        text = (ROOT / relative).read_text(encoding="utf-8")
        require(marker in text, f"{message} ({relative})")

    # Scope guard: M0 must not expose any business API or game feature module.
    schema = __import__("json").loads((ROOT / "docs/architecture/contracts/m0-health.openapi.json").read_text(encoding="utf-8"))
    require(set(schema["paths"]) == {"/health"}, "M0 OpenAPI 仅包含 /health")
    client_source = ROOT / "client" / "Unreal" / "TaoistWorld" / "Source" / "TaoistWorld"
    require(not any("firstperson" in p.name.lower() or "bazi" in p.name.lower() for p in client_source.glob("*")), "M0 客户端未提前实现 M1+ 模块")

    run("筹备/范围检查", [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-q"], ROOT)
    run("后端 + PoC 自动化测试", [sys.executable, "-X", "utf8", "-m", "pytest", "-q"], ROOT / "server")
    print("[PASS] M0 local checks completed")


if __name__ == "__main__":
    main()
