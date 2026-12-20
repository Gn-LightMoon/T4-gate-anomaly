"""Build the formatted course-design report from the maintained Markdown draft."""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "报告" / "T4第8组_课程设计汇报报告.docx"


def set_font(run, name="宋体", size=10.5, bold=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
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


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.4); sec.right_margin = Cm(2.2)
    add_page_number(sec)
    normal = doc.styles["Normal"]
    normal.font.name = "宋体"; normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(5)
    for style_name, size in (("Heading 1", 15), ("Heading 2", 12)):
        st = doc.styles[style_name]
        st.font.name = "黑体"; st._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        st.font.size = Pt(size); st.font.bold = True; st.font.color.rgb = RGBColor(24, 55, 78)

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("深圳技术大学课程设计汇报报告"); set_font(r, "黑体", 18, True, (24, 55, 78))
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("基于视频的人体时序动作分析与门禁异常识别"); set_font(r, "黑体", 16, True)
    doc.add_paragraph()
    for label, val in [("课程名称", "深度学习原理与应用（IB00318）"), ("小组", "第8组"), ("组员", "简俊腾、华科特、罗绍岭、韩朴、覃昀哲"), ("学号", "202400205086；其余组员学号待补"), ("班级", "人工智能2班")]:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(f"{label}：{val}"), "宋体", 11)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("课程设计汇报稿"), "宋体", 10, color=(105, 115, 125))
    doc.add_page_break()

    lines = (ROOT / "docs" / "课程设计汇报稿.md").read_text(encoding="utf-8").splitlines()
    skip_until = True
    table_lines = []
    for raw in lines:
        line = raw.strip()
        if not line or line == "# 基于视频的人体时序动作分析与门禁异常识别":
            continue
        if line.startswith("|"):
            table_lines.append(line)
            continue
        if table_lines:
            rows = [[v.strip() for v in row.strip("|").split("|")] for row in table_lines]
            rows = [row for row in rows if not all(set(x) <= set("-:") for x in row)]
            if rows:
                table = doc.add_table(rows=1, cols=len(rows[0])); table.style = "Table Grid"
                table.autofit = True
                for i, val in enumerate(rows[0]):
                    c = table.rows[0].cells[i]; c.text = val; shade(c, "18374E")
                    c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    for run in c.paragraphs[0].runs: set_font(run, "宋体", 9, True, (255, 255, 255))
                for row in rows[1:]:
                    cells = table.add_row().cells
                    for i, val in enumerate(row):
                        cells[i].text = val; cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                        for p in cells[i].paragraphs:
                            for run in p.runs: set_font(run, "宋体", 9)
                doc.add_paragraph()
            table_lines.clear()
        if line.startswith("### "):
            doc.add_heading(line[4:], level=2)
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=1)
        elif line.startswith("```"):
            continue
        elif line.startswith("**关键词：**"):
            p = doc.add_paragraph(); set_font(p.add_run(line.replace("**", "")), "宋体", 10.5, True)
        elif line.startswith("**") and line.endswith("**"):
            p = doc.add_paragraph(); set_font(p.add_run(line.strip("*")), "宋体", 10.5, True)
        else:
            p = doc.add_paragraph(line)
            p.paragraph_format.first_line_indent = Cm(0.74)
    if table_lines:
        rows = [[v.strip() for v in row.strip("|").split("|")] for row in table_lines]
        rows = [row for row in rows if not all(set(x) <= set("-:") for x in row)]
        table = doc.add_table(rows=1, cols=len(rows[0])); table.style = "Table Grid"
        for i, val in enumerate(rows[0]): table.rows[0].cells[i].text = val
        for row in rows[1:]:
            for i, val in enumerate(row): table.add_row().cells[i].text = val
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
