#!/usr/bin/env python3
"""Render the TaoistWorld plan Markdown into a formatted, review-ready DOCX.

The Markdown file is the editable source. This tool deliberately supports only
the constrained Markdown used by the plan (headings, paragraphs, bullet/number
lists, blockquotes, pipe tables and fenced code blocks) and fails loudly on
malformed table rows instead of silently dropping content.

Usage:
    python tools/render_plan_docx.py
    python tools/render_plan_docx.py --input SOURCE.md --output TARGET.docx
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "docs" / "planning" / "MVP开发实施计划_v0.1_待确认.md"
DEFAULT_OUTPUT = ROOT / "docs" / "planning" / "MVP开发实施计划_v0.1_待确认.docx"

BODY_FONT = "Microsoft YaHei"
MONO_FONT = "Consolas"
NAVY = "1F3A4D"
TEAL = "244B57"
GOLD = "B08D57"
INK = RGBColor(0x22, 0x2A, 0x30)
MUTED = RGBColor(0x5D, 0x6A, 0x73)
BODY_PT = 9.8
TABLE_PT = 8.1
GOLD_RGB = RGBColor(0x8F, 0x6B, 0x2D)
INLINE_CODE_COLOR = RGBColor(0x72, 0x36, 0x36)


def set_run_font(run, name=BODY_FONT, size=None, bold=None, color=None, italic=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    rfonts.set(qn("w:eastAsia"), BODY_FONT if name == MONO_FONT else name)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_formatted_text(paragraph, text, size=BODY_PT, color=INK, bold=False):
    """Render **bold** and `code` spans; all other text stays verbatim."""
    parts = re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, size=size, color=color, bold=True)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, MONO_FONT, max(size - 0.5, 6.5), False, INLINE_CODE_COLOR)
        else:
            run = paragraph.add_run(part)
            set_run_font(run, size=size, color=color, bold=bold)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_width(cell, twips):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(int(twips)))
    tc_w.set(qn("w:type"), "dxa")


def set_table_fixed(table, widths_twips):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.insert_element_before(
            layout,
            "w:tblCellMar",
            "w:tblLook",
            "w:tblCaption",
            "w:tblDescription",
        )
    layout.set(qn("w:type"), "fixed")
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths_twips)))
    tbl_w.set(qn("w:type"), "dxa")
    grid = tbl.tblGrid
    for grid_col, width in zip(grid.gridCol_lst, widths_twips):
        grid_col.set(qn("w:w"), str(int(width)))


def set_table_borders(table, color="C7D1D8", size="4"):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        child = OxmlElement(f"w:{edge}")
        child.set(qn("w:val"), "single")
        child.set(qn("w:sz"), size)
        child.set(qn("w:space"), "0")
        child.set(qn("w:color"), color)
        borders.append(child)
    existing = tbl_pr.find(qn("w:tblBorders"))
    if existing is not None:
        tbl_pr.remove(existing)
    tbl_pr.insert_element_before(
        borders,
        "w:shd",
        "w:tblLayout",
        "w:tblCellMar",
        "w:tblLook",
        "w:tblCaption",
        "w:tblDescription",
    )


def set_table_cell_margins(table, top=55, bottom=55, left=85, right=85):
    tbl_pr = table._tbl.tblPr
    margins = OxmlElement("w:tblCellMar")
    for edge, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{edge}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        margins.append(node)
    existing = tbl_pr.find(qn("w:tblCellMar"))
    if existing is not None:
        tbl_pr.remove(existing)
    tbl_pr.insert_element_before(
        margins,
        "w:tblLook",
        "w:tblCaption",
        "w:tblDescription",
    )


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def set_row_cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    cant.set(qn("w:val"), "true")
    tr_pr.append(cant)


def apply_table_cell_spacing(paragraph):
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing = 1.12
    fmt.widow_control = True


def set_paragraph_bottom_border(paragraph, color=GOLD, size="8", space="4"):
    p_pr = paragraph._p.get_or_add_pPr()
    existing = p_pr.find(qn("w:pBdr"))
    if existing is not None:
        p_pr.remove(existing)
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), space)
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    p_pr.insert_element_before(
        p_bdr,
        "w:shd",
        "w:tabs",
        "w:suppressAutoHyphens",
        "w:kinsoku",
        "w:wordWrap",
        "w:overflowPunct",
        "w:topLinePunct",
        "w:autoSpaceDE",
        "w:autoSpaceDN",
        "w:bidi",
        "w:adjustRightInd",
        "w:snapToGrid",
        "w:spacing",
        "w:ind",
        "w:contextualSpacing",
        "w:mirrorIndents",
        "w:suppressOverlap",
        "w:jc",
        "w:textDirection",
        "w:textAlignment",
        "w:textboxTightWrap",
        "w:outlineLvl",
        "w:divId",
        "w:cnfStyle",
        "w:rPr",
        "w:sectPr",
        "w:pPrChange",
    )


def add_quote_style(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    for tag in ("w:shd", "w:pBdr"):
        existing = p_pr.find(qn(tag))
        if existing is not None:
            p_pr.remove(existing)
    p_bdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "18")
    left.set(qn("w:space"), "8")
    left.set(qn("w:color"), GOLD)
    p_bdr.append(left)
    p_pr.insert_element_before(
        p_bdr,
        "w:shd",
        "w:tabs",
        "w:suppressAutoHyphens",
        "w:kinsoku",
        "w:wordWrap",
        "w:overflowPunct",
        "w:topLinePunct",
        "w:autoSpaceDE",
        "w:autoSpaceDN",
        "w:bidi",
        "w:adjustRightInd",
        "w:snapToGrid",
        "w:spacing",
        "w:ind",
        "w:contextualSpacing",
        "w:mirrorIndents",
        "w:suppressOverlap",
        "w:jc",
        "w:textDirection",
        "w:textAlignment",
        "w:textboxTightWrap",
        "w:outlineLvl",
        "w:divId",
        "w:cnfStyle",
        "w:rPr",
        "w:sectPr",
        "w:pPrChange",
    )
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F7F2E8")
    p_pr.insert_element_before(
        shd,
        "w:tabs",
        "w:suppressAutoHyphens",
        "w:kinsoku",
        "w:wordWrap",
        "w:overflowPunct",
        "w:topLinePunct",
        "w:autoSpaceDE",
        "w:autoSpaceDN",
        "w:bidi",
        "w:adjustRightInd",
        "w:snapToGrid",
        "w:spacing",
        "w:ind",
        "w:contextualSpacing",
        "w:mirrorIndents",
        "w:suppressOverlap",
        "w:jc",
        "w:textDirection",
        "w:textAlignment",
        "w:textboxTightWrap",
        "w:outlineLvl",
        "w:divId",
        "w:cnfStyle",
        "w:rPr",
        "w:sectPr",
        "w:pPrChange",
    )


def add_field(paragraph, instruction, placeholder="1", size=8, color=MUTED):
    run = paragraph.add_run()
    set_run_font(run, size=size, color=color)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction_node = OxmlElement("w:instrText")
    instruction_node.set(qn("xml:space"), "preserve")
    instruction_node.text = f" {instruction} "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder_node = OxmlElement("w:t")
    placeholder_node.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instruction_node)
    run._r.append(separate)
    run._r.append(placeholder_node)
    run._r.append(end)


def visual_width(value):
    return sum(2 if ord(char) > 127 else 1 for char in value)


def split_table_row(line):
    if not (line.startswith("|") and line.endswith("|")):
        raise ValueError(f"Table row must start and end with '|': {line[:80]}")
    cells = [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line.strip()[1:-1])]
    return cells


def parse_blocks(markdown_text):
    lines = markdown_text.splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i >= len(lines):
                raise ValueError("Unterminated fenced code block")
            blocks.append(("code", code_lines))
            i += 1
            continue
        if line.startswith("|"):
            if i + 1 >= len(lines) or not re.match(r"^\|(?:\s*:?-+:?\s*\|)+$", lines[i + 1]):
                raise ValueError(f"Missing/invalid table separator after: {line[:80]}")
            header = split_table_row(line)
            separator = split_table_row(lines[i + 1])
            if len(header) != len(separator):
                raise ValueError("Header/separator column count mismatch")
            rows = []
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                row = split_table_row(lines[i])
                if len(row) != len(header):
                    raise ValueError(
                        f"Table column count mismatch ({len(row)} != {len(header)}): {lines[i][:100]}"
                    )
                rows.append(row)
                i += 1
            blocks.append(("table", [header] + rows))
            continue
        if line.startswith("> "):
            quote_lines = []
            while i < len(lines) and lines[i].startswith("> "):
                quote_lines.append(lines[i][2:].strip())
                i += 1
            blocks.append(("quote", " ".join(quote_lines)))
            continue
        heading = re.match(r"^(#{2,4})\s+(.+)$", line)
        if heading:
            blocks.append(("heading", (len(heading.group(1)), heading.group(2).strip())))
            i += 1
            continue
        bullet = re.match(r"^-\s+(.+)$", line)
        if bullet:
            blocks.append(("bullet", bullet.group(1).strip()))
            i += 1
            continue
        numbered = re.match(r"^(\d+)\.\s+(.+)$", line)
        if numbered:
            blocks.append(("number", (numbered.group(1), numbered.group(2).strip())))
            i += 1
            continue
        paragraph_lines = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip():
            nxt = lines[i]
            if (
                nxt.startswith(("#", "|", "> ", "- ", "```"))
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            paragraph_lines.append(nxt.strip())
            i += 1
        blocks.append(("paragraph", " ".join(paragraph_lines)))
    return blocks


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.05)
    section.bottom_margin = Cm(1.75)
    section.left_margin = Cm(1.7)
    section.right_margin = Cm(1.7)
    section.header_distance = Cm(0.8)
    section.footer_distance = Cm(0.75)
    section.different_first_page_header_footer = True

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(BODY_PT)
    normal.font.color.rgb = INK
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.paragraph_format.line_spacing = 1.34
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.widow_control = True

    for style_name, size, color, before, after in (
        ("Heading 1", 16, RGBColor(0x1F, 0x3A, 0x4D), 2, 8),
        ("Heading 2", 11.8, RGBColor(0x24, 0x4B, 0x57), 10, 5),
        ("Heading 3", 10.3, RGBColor(0x2C, 0x46, 0x4C), 8, 3),
    ):
        style = styles[style_name]
        style.font.name = BODY_FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.italic = False
        style.font.color.rgb = color
        style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), BODY_FONT)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.line_spacing = 1.18

    props = doc.core_properties
    props.title = "TaoistWorld 最小 MVP 开发实施计划"
    props.subject = "阶段 0 筹备交付：需求分析、环境审计、架构建议、任务与 PoC（v0.1 待确认）"
    props.author = "TaoistWorld 项目开发组"
    props.last_modified_by = "TaoistWorld 项目开发组"
    props.category = "MVP 开发实施计划"
    props.comments = "评审稿。未经负责人确认，不视为已批准基线或开发授权。"
    props.keywords = "TaoistWorld, MVP, UE5, Bazi, FastAPI, PoC, 实施计划"
    props.created = datetime(2026, 12, 29, 19, 45, 0)
    props.modified = datetime(2026, 12, 29, 19, 45, 0)
    props.revision = 1
    props.language = "zh-CN"


def add_cover(doc, content_width):
    section = doc.sections[0]
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(58)
    spacer.paragraph_format.space_after = Pt(0)

    tag = doc.add_paragraph()
    tag.paragraph_format.space_after = Pt(10)
    run = tag.add_run("TAOIST WORLD  /  阶段 0 · 筹备交付")
    set_run_font(run, size=9.3, bold=True, color=GOLD_RGB)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(20)
    p.paragraph_format.line_spacing = 1.08
    run = p.add_run("最小 MVP\n开发实施计划")
    set_run_font(run, size=31, bold=True, color=RGBColor(0x1F, 0x3A, 0x4D))
    set_paragraph_bottom_border(p, color=GOLD, size="20", space="14")

    sub = doc.add_paragraph()
    sub.paragraph_format.space_before = Pt(7)
    sub.paragraph_format.space_after = Pt(56)
    run = sub.add_run("FIRST-PLAYABLE LOOP  ·  PLAN FOR REVIEW")
    set_run_font(run, MONO_FONT, 8.2, False, MUTED)

    meta = doc.add_table(rows=6, cols=2)
    meta.alignment = WD_TABLE_ALIGNMENT.LEFT
    meta.autofit = False
    widths = [int(32 / 176 * content_width), int(144 / 176 * content_width)]
    set_table_fixed(meta, widths)
    meta_data = [
        ("文档编号", "TW-PLAN-MVP-001"),
        ("版　　本", "v0.1 · 评审稿"),
        ("文档状态", "待负责人确认（非开发授权）"),
        ("编制日期", "2026-12-29"),
        ("依据", "《TaoistWorld 最小 MVP 开发书 v1.0》"),
        ("项目路径", "D:\\NBxiangmu"),
    ]
    for row, (label, value) in zip(meta.rows, meta_data):
        row.cells[0].width = Cm(3.2)
        row.cells[1].width = Cm(14.4)
        p0 = row.cells[0].paragraphs[0]
        apply_table_cell_spacing(p0)
        r0 = p0.add_run(label)
        set_run_font(r0, size=8.5, bold=True, color=MUTED)
        p1 = row.cells[1].paragraphs[0]
        apply_table_cell_spacing(p1)
        r1 = p1.add_run(value)
        set_run_font(r1, size=9.2, color=INK)
        for cell in row.cells:
            set_cell_width(cell, widths[0] if cell is row.cells[0] else widths[1])
            tc_pr = cell._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            for edge in ("top", "left", "bottom", "right"):
                b = OxmlElement(f"w:{edge}")
                b.set(qn("w:val"), "nil")
                borders.append(b)
            tc_pr.append(borders)

    gap = doc.add_paragraph()
    gap.paragraph_format.space_before = Pt(0)
    gap.paragraph_format.space_after = Pt(0)
    gap.paragraph_format.line_spacing = Pt(10)

    note = doc.add_table(rows=1, cols=1)
    note.alignment = WD_TABLE_ALIGNMENT.LEFT
    note.autofit = False
    set_table_fixed(note, [content_width])
    cell = note.cell(0, 0)
    set_cell_width(cell, content_width)
    set_cell_shading(cell, "F7F2E8")
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = OxmlElement("w:tcBorders")
    for edge in ("top", "bottom", "right"):
        b = OxmlElement(f"w:{edge}")
        b.set(qn("w:val"), "nil")
        tc_borders.append(b)
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "24")
    left.set(qn("w:color"), GOLD)
    tc_borders.append(left)
    tc_pr.append(tc_borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(7)
    r = p.add_run("阅读提示　")
    set_run_font(r, size=8.8, bold=True, color=GOLD_RGB)
    r = p.add_run("本文件是阶段 0 的计划交付，不是已批准基线，也不是完成声明。计划确认前不安装缺失工具链、不编写游戏功能代码、不调用付费模型 API。")
    set_run_font(r, size=8.8, color=INK)
    doc.add_page_break()


def add_header_footer(section, content_width):
    header = section.header
    hp = header.paragraphs[0]
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(17.6), WD_TAB_ALIGNMENT.RIGHT)
    hp.paragraph_format.space_after = Pt(2)
    r = hp.add_run("TaoistWorld  /  MVP 开发实施计划")
    set_run_font(r, size=8, color=MUTED)
    r = hp.add_run("\t\tTW-PLAN-MVP-001  ·  v0.1 待确认")
    set_run_font(r, size=8, color=MUTED)
    set_paragraph_bottom_border(hp, color="C7D1D8", size="4", space="3")

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.paragraph_format.tab_stops.add_tab_stop(Cm(17.6), WD_TAB_ALIGNMENT.RIGHT)
    fp.paragraph_format.space_before = Pt(2)
    r = fp.add_run("评审稿  ·  未经确认不得作为开发承诺")
    set_run_font(r, size=7.8, color=MUTED)
    r = fp.add_run("\t\t第 ")
    set_run_font(r, size=8, color=MUTED)
    add_field(fp, "PAGE")
    r = fp.add_run(" 页 / 共 ")
    set_run_font(r, size=8, color=MUTED)
    add_field(fp, "NUMPAGES")
    r = fp.add_run(" 页")
    set_run_font(r, size=8, color=MUTED)


def add_toc(doc, blocks):
    heading = doc.add_paragraph()
    heading.paragraph_format.space_before = Pt(20)
    heading.paragraph_format.space_after = Pt(18)
    r = heading.add_run("目  录")
    set_run_font(r, size=21, bold=True, color=RGBColor(0x1F, 0x3A, 0x4D))
    r = heading.add_run("   /   CONTENTS")
    set_run_font(r, MONO_FONT, 8.2, False, GOLD_RGB)
    set_paragraph_bottom_border(heading, color=GOLD, size="10", space="8")

    toc_items = [data[1] for kind, data in blocks if kind == "heading" and data[0] == 2]
    if not toc_items:
        raise ValueError("No level-2 headings found for the table of contents")
    for title in toc_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.left_indent = Cm(0.1)
        p.paragraph_format.line_spacing = 1.2
        r = p.add_run(title)
        set_run_font(r, size=10.0, color=INK)
    tip = doc.add_paragraph()
    tip.paragraph_format.space_before = Pt(20)
    r = tip.add_run("说明：本目录按标题列出章节导航；正文含可追踪的任务编号、决策编号和测试映射。")
    set_run_font(r, size=8.2, color=MUTED)
    doc.add_page_break()


def add_heading(doc, level, text, first_h2):
    paragraph = doc.add_heading(level=level)
    if level == 2 and first_h2:
        paragraph.paragraph_format.page_break_before = True
    if level == 2:
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(10)
        run = paragraph.add_run(text)
        set_run_font(
            run,
            size=16.5 if level == 2 else 11.8,
            bold=True,
            italic=False,
            color=RGBColor(0x1F, 0x3A, 0x4D),
        )
        set_paragraph_bottom_border(paragraph, color=GOLD, size="10", space="5")
    else:
        run = paragraph.add_run(text)
        set_run_font(
            run,
            size=11.8 if level == 3 else 10.3,
            bold=True,
            italic=False,
            color=RGBColor(0x24, 0x4B, 0x57) if level == 3 else RGBColor(0x2C, 0x46, 0x4C),
        )
    return paragraph


def add_paragraph(doc, text):
    p = doc.add_paragraph()
    add_formatted_text(p, text)
    return p


def add_list_item(doc, text, marker):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.72)
    p.paragraph_format.first_line_indent = Cm(-0.46)
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.28
    r = p.add_run(marker + " ")
    set_run_font(r, size=BODY_PT, bold=(marker != "•"), color=GOLD_RGB if marker == "•" else INK)
    add_formatted_text(p, text)
    return p


def add_quote(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.25)
    p.paragraph_format.right_indent = Cm(0.1)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.33
    add_quote_style(p)
    add_formatted_text(p, text, size=9.4)
    return p


def add_code_block(doc, lines, content_width):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_fixed(table, [content_width])
    set_row_cant_split(table.rows[0])
    set_table_borders(table, color="D8DEE2", size="4")
    set_table_cell_margins(table, top=100, bottom=100, left=130, right=110)
    cell = table.cell(0, 0)
    set_cell_width(cell, content_width)
    set_cell_shading(cell, "F3F5F6")
    first = True
    for line in lines:
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        apply_table_cell_spacing(p)
        p.paragraph_format.line_spacing = 1.05
        run = p.add_run(line if line else " ")
        set_run_font(run, MONO_FONT, 7.05, False, RGBColor(0x2E, 0x3D, 0x45))
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.line_spacing = Pt(4)


def add_markdown_table(doc, rows, content_width):
    header, body = rows[0], rows[1:]
    ncols = len(header)
    numeric_col = []
    for c in range(ncols):
        numeric_col.append(
            all(re.fullmatch(r"\d+(?:\.\d+)?(?:–\d+(?:\.\d+)?)?|—", row[c]) for row in body if c < len(row))
        )
    weights = []
    for c in range(ncols):
        widest = max(visual_width(re.sub(r"[`*]", "", row[c])) for row in rows)
        weight = max(7, min(48, widest))
        if numeric_col[c]:
            weight = max(weight, 15)
            weight = min(weight, 16)
        weights.append(weight)
    total = sum(weights)
    twips = [max(900, int(content_width * w / total)) for w in weights]
    difference = content_width - sum(twips)
    twips[-1] += difference

    table = doc.add_table(rows=len(rows), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_fixed(table, twips)
    set_table_borders(table)
    set_table_cell_margins(table)
    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx]
        set_row_cant_split(row)
        if r_idx == 0:
            set_repeat_table_header(row)
        for c_idx, value in enumerate(row_data):
            cell = row.cells[c_idx]
            set_cell_width(cell, twips[c_idx])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER if r_idx == 0 else WD_CELL_VERTICAL_ALIGNMENT.TOP
            if r_idx == 0:
                set_cell_shading(cell, NAVY)
            elif r_idx % 2 == 0:
                set_cell_shading(cell, "F4F7F9")
            p = cell.paragraphs[0]
            apply_table_cell_spacing(p)
            add_formatted_text(
                p,
                value,
                size=TABLE_PT,
                color=RGBColor(0xFF, 0xFF, 0xFF) if r_idx == 0 else INK,
                bold=(r_idx == 0),
            )
    after = doc.add_paragraph()
    after.paragraph_format.space_before = Pt(0)
    after.paragraph_format.space_after = Pt(3)
    after.paragraph_format.line_spacing = Pt(3)
    return table


def build(markdown_path, output_path):
    markdown_text = markdown_path.read_text(encoding="utf-8")
    blocks = parse_blocks(markdown_text)
    first_h2 = next((i for i, (k, _) in enumerate(blocks) if k == "heading" and _[0] == 2), None)
    if first_h2 is None:
        raise ValueError("Plan has no level-2 headings")
    body_blocks = blocks[first_h2:]

    doc = Document()
    configure_document(doc)
    section = doc.sections[0]
    content_width = int((section.page_width - section.left_margin - section.right_margin) / 635)  # EMU -> twips
    # A4 with 1.7 cm side margins is ~9978 twips. Keep a sanity check only.
    if not (9000 <= content_width <= 10500):
        raise ValueError(f"Unexpected content width in twips: {content_width}")
    add_cover(doc, content_width)
    add_toc(doc, body_blocks)
    add_header_footer(section, content_width)

    first_h2_done = False
    for kind, data in body_blocks:
        if kind == "heading":
            level, text = data
            if level == 2:
                add_heading(doc, level, text, first_h2_done)
                first_h2_done = True
            else:
                add_heading(doc, level, text, first_h2_done)
        elif kind == "paragraph":
            add_paragraph(doc, data)
        elif kind == "bullet":
            add_list_item(doc, data, "•")
        elif kind == "number":
            add_list_item(doc, data[1], data[0] + ".")
        elif kind == "quote":
            add_quote(doc, data)
        elif kind == "code":
            add_code_block(doc, data, content_width)
        elif kind == "table":
            add_markdown_table(doc, data, content_width)
        else:
            raise ValueError(f"Unhandled block kind: {kind}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    print(f"Wrote {output_path}")
    print(f"  blocks={len(body_blocks)} tables={sum(1 for k, _ in body_blocks if k == 'table')} headings={sum(1 for k, _ in body_blocks if k == 'heading')}")
    print(f"  content_width_twips={content_width}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build(args.input.resolve(), args.output.resolve())


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
