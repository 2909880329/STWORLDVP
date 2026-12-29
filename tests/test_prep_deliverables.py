"""Checks for the planning package and approved ENV-01/PoC-01 guardrails.

These tests use only the Python standard library. They verify provenance of the
requirements document and internal consistency of the plan. Product-code tests
for the deterministic Bazi PoC live in server/tests. These checks do not run
Unreal Engine, an API, a database or a language model.
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
import zipfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PLAN_MD = DOCS / "planning" / "MVP开发实施计划_v0.1_待确认.md"
PLAN_DOCX = DOCS / "planning" / "MVP开发实施计划_v0.1_待确认.docx"
PLAN_PDF = DOCS / "planning" / "MVP开发实施计划_v0.1_待确认.pdf"
TRACE_MD = DOCS / "requirements" / "需求分析与追踪矩阵.md"
POC_MD = DOCS / "planning" / "PoC-01_确定性八字排盘核心.md"
SOURCE_DOCX = DOCS / "requirements" / "source" / "TaoistWorld_03_最小MVP开发书_v1.0.docx"
SOURCE_EXTRACT = DOCS / "requirements" / "extracted" / "source_verbatim.txt"
SOURCE_MANIFEST = DOCS / "verification" / "source-document-manifest.json"
AUDIT_JSON = DOCS / "verification" / "environment-audit.json"
AUDIT_MD = DOCS / "verification" / "environment-audit.md"
ENV_REPORT = DOCS / "verification" / "env-01-toolchain.md"
POC_REPORT = DOCS / "verification" / "poc-01-report.md"
POC_RAW = DOCS / "verification" / "poc-01-pytest.raw.txt"
POC_SRC = ROOT / "server" / "src" / "taoistworld" / "domain" / "bazi"
M0_REPORT = DOCS / "verification" / "m0-report.md"
M0_OPENAPI = DOCS / "architecture" / "contracts" / "m0-health.openapi.json"
M1_REPORT = DOCS / "verification" / "m1-report.md"
M1_SCREENSHOTS = DOCS / "verification" / "m1-screenshots"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
W_NS = {"w": W[1:-1]}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def readable_markdown_cell(value: str) -> str:
    value = value.replace("\\|", "|")
    value = re.sub(r"\*\*(.*?)\*\*", r"\1", value)
    return value.replace("`", "")


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def plain_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    paragraphs = []
    for paragraph in root.iter(W + "p"):
        pieces = []
        for node in paragraph.iter():
            if node.tag == W + "t":
                pieces.append(node.text or "")
            elif node.tag == W + "tab":
                pieces.append("\t")
            elif node.tag in (W + "br", W + "cr"):
                pieces.append("\n")
        paragraphs.append("".join(pieces))
    return "\n".join(paragraphs)


def split_pipe_row(line: str) -> list[str]:
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line.strip()[1:-1])]


class SourceDocumentTests(unittest.TestCase):
    def test_copy_matches_original_hash_and_size(self):
        manifest = json.loads(read(SOURCE_MANIFEST))
        actual = hashlib.sha256(SOURCE_DOCX.read_bytes()).hexdigest().upper()
        self.assertEqual(actual, manifest["source_sha256"])
        self.assertEqual(actual, "5FF90A20E16CEF4E5F2A3B5B1B11F6923B19330820123DE4D21AEE67170C7109")
        self.assertEqual(SOURCE_DOCX.stat().st_size, manifest["source_byte_size"])

    def test_docx_has_expected_body_structure_and_no_hidden_revisions(self):
        with zipfile.ZipFile(SOURCE_DOCX) as archive:
            self.assertIsNone(archive.testzip())
            names = archive.namelist()
            xml = archive.read("word/document.xml")
            root = ET.fromstring(xml)
        body = root.find(W + "body")
        self.assertIsNotNone(body)
        self.assertEqual(len(body.findall(W + "p")), 110)
        self.assertEqual(len(body.findall(W + "tbl")), 7)
        self.assertEqual(len(root.findall(".//" + W + "sectPr")), 1)
        self.assertFalse(any(name.startswith("word/media/") for name in names))
        self.assertFalse(any(name.startswith("word/header") or name.startswith("word/footer") for name in names))
        self.assertNotIn(b"<w:ins ", xml)
        self.assertNotIn(b"<w:del ", xml)
        self.assertNotIn(b"<w:commentReference", xml)

    def test_extraction_is_complete_and_ordered(self):
        lines = read(SOURCE_EXTRACT).splitlines()
        paragraphs = [int(n) for n in re.findall(r"^\[P(\d{3})\]", "\n".join(lines), flags=re.MULTILINE)]
        tables = [int(n) for n in re.findall(r"^===== TABLE (\d+) ", "\n".join(lines), flags=re.MULTILINE)]
        ends = [int(n) for n in re.findall(r"^===== END TABLE (\d+) ", "\n".join(lines), flags=re.MULTILINE)]
        self.assertEqual(paragraphs, list(range(1, 111)))
        self.assertEqual(tables, list(range(1, 8)))
        self.assertEqual(ends, list(range(1, 8)))
        text = "\n".join(lines)
        for term in (
            "最小 MVP 开发书",
            "默认子初换日 23:00",
            "药王殿健康象意必须声明不代替医学诊断",
            "实际藏书数量为 0",
            "以上是接口草案，不是已实现 API",
            "不得因模型自称“完成”就跳过测试",
            "MVP-14",
        ):
            self.assertIn(term, text)


class RequirementsTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read(TRACE_MD)

    def test_requirement_ids_are_unique_and_substantial(self):
        ids = re.findall(r"^\| (REQ-[A-Z0-9-]+) \|", self.text, flags=re.MULTILINE)
        self.assertGreaterEqual(len(ids), 45)
        self.assertEqual(len(ids), len(set(ids)), "Duplicate requirement ID in traceability register")
        for required in ("REQ-AI-02", "REQ-BZ-05", "REQ-BZ-06", "REQ-DATA-10", "REQ-LIB-02", "REQ-SEC-01"):
            self.assertIn(required, ids)

    def test_all_fourteen_acceptance_items_are_mapped_once(self):
        rows = re.findall(r"^\| (MVP-\d{2}) \|", self.text, flags=re.MULTILINE)
        self.assertEqual(rows, [f"MVP-{i:02d}" for i in range(1, 15)])
        self.assertIn("均为 `未执行（计划阶段）`", self.text)
        self.assertIn("本轮不声称任何一项通过", self.text)

    def test_core_objects_endpoints_and_guardrails_are_present(self):
        for token in (
            "PlayerProfile", "WorldState", "NPCProfile", "Conversation", "BaziInput",
            "BaziChart", "BaziReport", "AuditLog", "/health", "/player/session",
            "/world/state", "/world/events", "/bazi/chart", "/bazi/chart/{id}",
            "/npc/chat", "/npc/profile/{id}",
        ):
            self.assertIn(token, self.text)
        for phrase in ("不得自算四柱", "不得伪造古籍", "独立可信历法", "未执行"):
            self.assertIn(phrase, self.text)


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.md = read(PLAN_MD)
        cls.docx_text = normalize_space(plain_docx_text(PLAN_DOCX))

    def test_sixteen_decisions_and_fifteen_risks_are_complete(self):
        decisions = re.findall(r"^\| (D-\d{2}) \|", self.md, flags=re.MULTILINE)
        risks = re.findall(r"^\| (R-\d{2}) \|", self.md, flags=re.MULTILINE)
        self.assertEqual(decisions, [f"D-{i:02d}" for i in range(1, 17)])
        self.assertEqual(risks, [f"R-{i:02d}" for i in range(1, 16)])
        for token in ("待确认", "建议", "不调用任何付费模型 API", "未执行任何排盘测试"):
            self.assertIn(token, self.md)

    def test_task_dependency_estimates_and_summary_are_consistent(self):
        tasks: dict[str, tuple[int, Decimal, Decimal]] = {}
        groups: dict[str, list[Decimal]] = defaultdict(lambda: [Decimal(0), Decimal(0)])
        task_row = re.compile(r"^\| ((?:ENV|POC)-\d{2}|M\d-\d{2}) \|")
        for line in self.md.splitlines():
            match = task_row.match(line)
            if not match:
                continue
            cells = split_pipe_row(line)
            self.assertEqual(len(cells), 4, line)
            estimate = re.fullmatch(r"(\d+(?:\.\d+)?)–(\d+(?:\.\d+)?)", cells[-1])
            self.assertIsNotNone(estimate, f"Bad estimate format for {match.group(1)}: {cells[-1]}")
            low, high = Decimal(estimate.group(1)), Decimal(estimate.group(2))
            group = "P" if match.group(1).startswith(("ENV-", "POC-")) else match.group(1)[:2]
            tasks[match.group(1)] = (len(tasks), low, high)
            groups[group][0] += low
            groups[group][1] += high
        self.assertEqual(len(tasks), 37)
        self.assertIn("ENV-01", tasks)
        self.assertIn("POC-01", tasks)
        self.assertIn("M7-04", tasks)

        summary = {}
        for line in self.md.splitlines():
            if not line.startswith("|"):
                continue
            cells = split_pipe_row(line)
            if len(cells) != 4:
                continue
            key = "P" if cells[0].startswith("P 环境") else cells[0].split(" ", 1)[0]
            if key == "P" or re.fullmatch(r"M[0-7]", key):
                try:
                    summary[key] = tuple(Decimal(value) for value in cells[1:4])
                except Exception:
                    continue
        self.assertEqual(set(summary), {"P", "M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7"})
        for group, (low, high) in groups.items():
            with self.subTest(group=group):
                self.assertEqual(summary[group][0], low)
                self.assertEqual(summary[group][2], high)
        total_low = sum(value[0] for value in summary.values())
        total_base = sum(value[1] for value in summary.values())
        total_high = sum(value[2] for value in summary.values())
        self.assertEqual((total_low, total_base, total_high), (Decimal(52), Decimal(66), Decimal(83)))
        self.assertIn("| **合计** | **52** | **66** | **83** |", self.md)

    def test_docx_contains_all_headings_and_table_cells(self):
        headings_found = 0
        for line in self.md.splitlines():
            heading = re.match(r"^#{2,4}\s+(.+)$", line)
            if heading:
                headings_found += 1
                self.assertIn(normalize_space(heading.group(1)), self.docx_text)
        self.assertEqual(headings_found, 39)

        cells_checked = 0
        for line in self.md.splitlines():
            if not line.startswith("|"):
                continue
            cells = split_pipe_row(line)
            if all(re.fullmatch(r":?-+:?", cell.replace(" ", "")) for cell in cells):
                continue
            for cell in cells:
                plain = normalize_space(readable_markdown_cell(cell))
                self.assertTrue(plain)
                self.assertIn(plain, self.docx_text, f"Markdown cell not found in DOCX: {plain[:100]}")
                cells_checked += 1
        self.assertGreater(cells_checked, 250)

    def test_docx_is_valid_and_pdf_is_present(self):
        with zipfile.ZipFile(PLAN_DOCX) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn("word/document.xml", archive.namelist())
        pdf = PLAN_PDF.read_bytes()
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertGreater(len(pdf), 500_000)

    def test_plan_explicitly_preserves_non_negotiable_rules(self):
        for phrase in (
            "LLM 不得猜干支",
            "不伪造道教古籍",
            "没有独立核对的测试向量就不通过",
            "每阶段结束提交真实测试",
            "不调用任何付费模型 API",
            "当前**不具备直接开工 M0 的完整工具链**",
        ):
            self.assertIn(phrase, self.md)


class EnvironmentAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(read(AUDIT_JSON))
        cls.raw = read(AUDIT_JSON)

    def test_report_is_a_dated_machine_readable_snapshot(self):
        self.assertEqual(self.report["schema_version"], "1.0")
        self.assertTrue(self.report["generated_at"].startswith("2026-12-29T"))
        self.assertEqual(self.report["generated_by"], "tools/env_audit.ps1")
        self.assertIn("No product build", self.report["scope"])

    def test_hardware_and_observed_tools_match_the_plan(self):
        system = self.report["system"]
        self.assertEqual(system["cpu"]["physical_cores"], 6)
        self.assertEqual(system["cpu"]["logical_processors"], 12)
        self.assertEqual(system["memory_gib"], 31.8)
        gpu = self.report["gpus"][0]
        self.assertEqual(gpu["name"], "NVIDIA GeForce RTX 4060")
        self.assertEqual(gpu["vram_mib"], 8188)
        tool = self.report["toolchain"]
        self.assertEqual(tool["unreal_engine"]["status"], "missing")
        self.assertEqual(tool["visual_studio"]["status"], "missing")
        self.assertEqual(tool["windows_sdk"]["status"], "missing")
        self.assertEqual(tool["python_on_path"]["status"], "unusable")
        self.assertEqual(tool["python_on_path"]["exit_code"], 9009)
        self.assertEqual(tool["git"]["status"], "available")
        self.assertTrue(tool["git"]["version"].startswith("git version 2.56.1"))
        self.assertFalse(tool["git"]["user_name_configured"])
        self.assertFalse(tool["git"]["workspace_is_git_repository"])
        self.assertFalse(tool["project_venv"]["exists"])
        self.assertEqual(tool["unreal_engine"]["local_cache_version_dirs"], ["5.3", "5.8"])
        self.assertIn("Epic Games Launcher", [a["display_name"] for a in self.report["installed_applications"]])

    def test_audit_does_not_store_secrets_or_user_profile_paths(self):
        self.assertNotIn("C:\\\\Users\\\\", self.raw)
        self.assertNotIn("MachineId", self.raw)
        self.assertNotIn("API_KEY", self.raw)
        self.assertNotIn("python-docx", self.raw)
        markdown = read(AUDIT_MD)
        self.assertIn("Unreal Engine 5 | **missing**", markdown)
        self.assertIn("No installation, model call, calendar calculation", markdown)


class ScopeGuardTests(unittest.TestCase):
    def test_m1_scope_has_walkable_greybox_but_no_later_systems_or_business_apis(self):
        project = ROOT / "client" / "Unreal" / "TaoistWorld"
        expected_source_files = {
            "README.md", "TaoistWorld.uproject",
            "Config/DefaultEngine.ini", "Config/DefaultGame.ini", "Config/DefaultInput.ini",
            "Source/TaoistWorld.Target.cs", "Source/TaoistWorldEditor.Target.cs",
            "Source/TaoistWorld/TaoistWorld.Build.cs", "Source/TaoistWorld/TaoistWorld.cpp",
            "Source/TaoistWorld/TaoistWorld.h", "Source/TaoistWorld/TaoistWorldGameInstance.cpp",
            "Source/TaoistWorld/TaoistWorldGameInstance.h",
            "Source/TaoistWorld/M1/TaoistWorldFirstPersonCharacter.cpp",
            "Source/TaoistWorld/M1/TaoistWorldFirstPersonCharacter.h",
            "Source/TaoistWorld/M1/TaoistWorldGameMode.cpp", "Source/TaoistWorld/M1/TaoistWorldGameMode.h",
            "Source/TaoistWorld/M1/TaoistWorldPlayerController.cpp", "Source/TaoistWorld/M1/TaoistWorldPlayerController.h",
            "Source/TaoistWorld/UI/TaoistWorldHudWidget.cpp", "Source/TaoistWorld/UI/TaoistWorldHudWidget.h",
            "Source/TaoistWorld/UI/TaoistWorldMainMenuWidget.cpp", "Source/TaoistWorld/UI/TaoistWorldMainMenuWidget.h",
            "Source/TaoistWorld/World/TaoistWorldInteractable.cpp", "Source/TaoistWorld/World/TaoistWorldInteractable.h",
            "Source/TaoistWorld/World/TaoistWorldYard.cpp", "Source/TaoistWorld/World/TaoistWorldYard.h",
        }
        actual_source = {
            str(p.relative_to(project)).replace("\\", "/")
            for p in project.rglob("*")
            if p.is_file() and not any(part in {"Binaries", "Build", "DerivedDataCache", "Intermediate", "Saved", "Content"} for part in p.relative_to(project).parts)
        }
        self.assertEqual(actual_source, expected_source_files)
        # M1 is a runtime greybox: no authored .umap/.uasset or database files.
        for folder in (ROOT / "client" / "Unreal" / "TaoistWorld" / "Source", ROOT / "client" / "Unreal" / "TaoistWorld" / "Config"):
            self.assertFalse(any(p.suffix.lower() in {".umap", ".uasset", ".sqlite", ".db"} for p in folder.rglob("*") if p.is_file()))
        self.assertFalse((project / "Content").exists() and any(p.is_file() for p in (project / "Content").rglob("*")))
        # No later-phase system source or content was added in M1.
        source_names = "\n".join(p.name.lower() for p in (project / "Source").rglob("*") if p.is_file())
        for forbidden_name in ("dialogue", "incense", "bazi", "savegame", "inventory", "database"):
            self.assertNotIn(forbidden_name, source_names)
        for marker in ("GlobalDefaultGameMode=/Script/TaoistWorld.TaoistWorldGameMode", "DefaultInputComponentClass=/Script/EnhancedInput.EnhancedInputComponent"):
            self.assertIn(marker, (project / "Config" / ("DefaultInput.ini" if "DefaultInputComponentClass" in marker else "DefaultEngine.ini")).read_text(encoding="utf-8"))
        for name in ("TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1",):
            for log_name in ("m1-ue-smoke.log", "m1-ue-smoke-gpu.log"):
                text = (DOCS / "verification" / log_name).read_text(encoding="utf-8")
                self.assertIn(name, text)
                self.assertIn("TAOISTWORLD_M1_INPUT_BOUND component=EnhancedInputComponent actions=6", text)
                self.assertIn("TAOISTWORLD_M1_INPUT_CONTEXT_ADDED ok=1", text)
                self.assertNotIn("Error:", text)
                self.assertNotIn("Fatal error", text)
        for name in ("m1-menu.png", "m1-courtyard-approach.png", "m1-hall-approach.png"):
            self.assertTrue((M1_SCREENSHOTS / name).is_file())
            self.assertGreater((M1_SCREENSHOTS / name).stat().st_size, 100000)

        # Approved PoC files remain under the domain package.
        for name in ("core.py", "terms.py", "models.py", "constants.py", "__init__.py"):
            self.assertTrue((POC_SRC / name).is_file(), name)
        forbidden_markers = (
            "import sqlalchemy", "from sqlalchemy", "import alembic", "from alembic",
            "import openai", "import anthropic", "import httpx", "import requests", "import sqlite3",
        )
        production_text = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "server" / "src" / "taoistworld").rglob("*.py"))
        for marker in forbidden_markers:
            self.assertNotIn(marker, production_text)
        schema = json.loads(read(M0_OPENAPI))
        self.assertEqual(set(schema["paths"]), {"/health"})
        self.assertIn("GET /health", "\n".join(
            path.read_text(encoding="utf-8") for path in (ROOT / "server" / "src" / "taoistworld" / "api").glob("*.py")
        ).replace('@router.get("', "GET ").replace('"', ""))

    def test_original_poc_spec_is_preserved_and_execution_is_recorded(self):
        text = read(POC_MD)
        for phrase in ("未执行", "未生成、未核实", "全部满足才通过", "任何情况下不得用 LLM 猜算或伪造向量绕过"):
            self.assertIn(phrase, text)
        self.assertIn("3–4 人日", text)
        self.assertNotIn("PoC-01 通过。", text)
        self.assertIn("poc-01-report.md", text)
        report = read(POC_REPORT)
        for phrase in ("技术验证通过", "74 passed in 6.36s", "ENV-01 已通过", "未知时间时，普通日期的日柱也为两候选"):
            self.assertIn(phrase, report)
        self.assertIn("74 passed in 6.36s", read(POC_RAW))
        env = read(ENV_REPORT)
        for phrase in (
            "状态：通过", "ENV-01 通过", "Visual Studio Community 2022 17.14.47", "Python 3.12.10",
            "D:\\UE\\UE_5.9", "Result: Succeeded", "ENV01_SMOKE_OK", "退出码 0",
        ):
            self.assertIn(phrase, env)
        assert "ENV-01 仍未通过" not in env

    def test_required_planning_artifacts_exist_and_are_nonempty(self):
        for path in (PLAN_MD, PLAN_DOCX, PLAN_PDF, TRACE_MD, POC_MD, SOURCE_EXTRACT, M0_REPORT, M0_OPENAPI, M1_REPORT):
            with self.subTest(path=path.name):
                self.assertTrue(path.is_file())
                self.assertGreater(path.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
