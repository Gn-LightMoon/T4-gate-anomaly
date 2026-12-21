# -*- coding: utf-8 -*-
"""Build the formatted course-design report from docs/课程设计汇报稿.md.

输出：../报告/T4第8组_课程设计汇报报告.docx
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "报告" / "T4第8组_课程设计汇报报告.docx"

IMG_RE = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")


def set_font(run, name="宋体", size=10.5, bold=False, color=None, italic=False):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def shade(cell, fill):
    props = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    props.append(shd)


def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    r._r.extend([begin, instr, end]); set_font(r, "宋体", 9, color=(110, 120, 130))


def add_md_table(doc, table_lines):
    rows = [[v.strip() for v in row.strip().strip("|").split("|")] for row in table_lines]
    rows = [r for r in rows if not all(set(x) <= set("-:") for x in r)]
    if not rows:
        return
    table = doc.add_table(rows=1, cols=len(rows[0]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, val in enumerate(rows[0]):
        c = table.rows[0].cells[i]; c.text = val; shade(c, "18374E")
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for run in c.paragraphs[0].runs:
            set_font(run, "宋体", 9, True, (255, 255, 255))
    for row in rows[1:]:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            if i >= len(cells):
                continue
            cells[i].text = val
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cells[i].paragraphs:
                for run in p.runs:
                    set_font(run, "宋体", 9)
    doc.add_paragraph()


def resolve_image(rel: str) -> Path:
    for base in (ROOT, ROOT.parent):
        p = (base / rel).resolve()
        if p.exists():
            return p
    raise FileNotFoundError(rel)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.4); sec.right_margin = Cm(2.2)
    add_page_number(sec)
    normal = doc.styles["Normal"]
    normal.font.name = "宋体"; normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(5)
    for style_name, size in (("Heading 1", 14), ("Heading 2", 11)):
        st = doc.styles[style_name]
        st.font.name = "黑体"; st._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        st.font.size = Pt(size); st.font.bold = True; st.font.color.rgb = RGBColor(24, 55, 78)

    # 答题纸头
    for text, size, bold in (("深圳技术大学考试答题纸", 20, True),
                             ("（以论文、报告等形式考核专用）", 11, False),
                             ("二○二六 ～ 二○二七 学年度第 1 学期", 11, False)):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        set_font(p.add_run(text), "宋体", size, bold)

    # 信息表
    info = [
        ("课程编号", "IB00318", "课程名称", "深度学习方法与应用"),
        ("主讲教师", "彭小江", "评分", ""),
        ("学号", "202400205086（其余组员学号待补）", "姓名", "简俊腾、华科特、罗绍岭、韩朴、覃昀哲"),
        ("专业年级", "24 人工智能 2 班", "", ""),
        ("教师评语", "", "", ""),
        ("题目", "", "", ""),
    ]
    table = doc.add_table(rows=0, cols=4)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for label, v1, label2, v2 in info:
        cells = table.add_row().cells
        cells[0].text = label; cells[1].text = v1; cells[2].text = label2; cells[3].text = v2
        for c in cells:
            for r in c.paragraphs[0].runs:
                set_font(r, "宋体", 9)
    # 合并教师评语 / 题目 的值单元格
    row_comment = table.rows[4]; row_title = table.rows[5]
    row_comment.cells[1].merge(row_comment.cells[3])
    row_title.cells[1].merge(row_title.cells[3])
    row_title.cells[1].text = "基于视频的人体时序动作分析与门禁异常识别"
    for r in row_title.cells[1].paragraphs[0].runs:
        set_font(r, "宋体", 9, True)
    doc.add_paragraph()

    lines = (ROOT / "docs" / "课程设计汇报稿.md").read_text(encoding="utf-8").splitlines()
    table_lines: list[str] = []
    code_lines: list[str] = []
    in_code = False
    first_h1 = True

    def flush_table():
        nonlocal table_lines
        if table_lines:
            add_md_table(doc, table_lines)
            table_lines = []

    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()
        if in_code:
            if stripped.startswith("```"):
                in_code = False
                for cl in code_lines:
                    p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.5)
                    p.paragraph_format.space_after = Pt(1)
                    set_font(p.add_run(cl), "宋体", 9)
                code_lines = []
            else:
                code_lines.append(line)
            continue
        if stripped.startswith("```"):
            flush_table(); in_code = True; continue
        if stripped.startswith("|"):
            table_lines.append(stripped); continue
        flush_table()
        if not stripped:
            continue
        if stripped.startswith("# "):
            if first_h1:
                first_h1 = False
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_font(p.add_run(stripped[2:].strip()), "黑体", 16, True)
            continue
        img = IMG_RE.match(stripped)
        if img:
            caption, rel = img.group(1), img.group(2)
            try:
                path = resolve_image(rel)
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.add_run().add_picture(str(path), width=Cm(14.5))
            except FileNotFoundError:
                pass
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(8)
            for part in caption.split("\n"):
                set_font(p.add_run(part), "宋体", 9, False, (80, 90, 100))
            continue
        if stripped.startswith("### "):
            doc.add_heading(stripped[4:], level=2)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=1)
        elif stripped.startswith("**"):
            p = doc.add_paragraph()
            set_font(p.add_run(stripped.replace("**", "")), "宋体", 10.5, True)
        else:
            p = doc.add_paragraph(stripped)
            p.paragraph_format.first_line_indent = Cm(0.74)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    flush_table()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
