# -*- coding: utf-8 -*-
"""Build the ~8-minute defense deck with python-pptx.

输出：../报告/T4第8组_课程设计答辩.pptx
依赖：python-pptx, Pillow（运行时已自带）
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "报告" / "T4第8组_课程设计答辩.pptx"

NAVY = "102B3D"
TEAL = "19B4A5"
AQUA = "BCECE5"
ORANGE = "F1A84B"
INK = "18374E"
MUTED = "597080"
PALE = "EAF1F3"
WHITE = "F5F8FA"
RED = "D65D54"

FONT = "Microsoft YaHei"


def rgb(hex_: str) -> RGBColor:
    return RGBColor.from_string(hex_)


def set_font(run, size=18, color=INK, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    run.font.name = FONT
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = rpr.makeelement(qn("a:ea"), {})
        rpr.append(ea)
    ea.set("typeface", FONT)


def text(slide, s, left, top, width, height, size=18, color=INK, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.05):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    for i, line in enumerate(str(s).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        set_font(r, size, color, bold)
    return box


def rect(slide, left, top, width, height, fill=None, line=None, line_w=0.75, shape=MSO_SHAPE.RECTANGLE):
    shp = slide.shapes.add_shape(shape, Inches(left), Inches(top), Inches(width), Inches(height))
    if fill:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
    else:
        shp.fill.background()
    if line:
        shp.line.color.rgb = rgb(line)
        shp.line.width = Pt(line_w)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_image_fit(slide, path, left, top, width, height, border=None):
    with Image.open(path) as im:
        iw, ih = im.size
    box_ratio = width / height
    img_ratio = iw / ih
    if img_ratio > box_ratio:
        w = width
        h = width / img_ratio
    else:
        h = height
        w = height * img_ratio
    x = left + (width - w) / 2
    y = top + (height - h) / 2
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if border:
        pic.line.color.rgb = rgb(border)
        pic.line.width = Pt(0.75)
    return pic


def add_notes(slide, notes):
    slide.notes_slide.notes_text_frame.text = notes


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.blank = self.prs.slide_layouts[6]

    def slide(self, bg=WHITE):
        s = self.prs.slides.add_slide(self.blank)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(bg)
        return s

    def base(self, title, kicker="课程设计汇报 · T4"):
        s = self.slide()
        rect(s, 0, 0, 13.333, 0.12, fill=NAVY)
        text(s, kicker, 0.62, 0.28, 4.2, 0.3, size=11, color=TEAL, bold=True)
        text(s, title, 0.62, 0.62, 12.1, 0.72, size=26, color=NAVY, bold=True)
        rect(s, 0.62, 1.36, 12.09, 0.012, fill="D4E0E5")
        text(s, "T4 · 第8组", 0.62, 7.1, 4.0, 0.26, size=10, color=MUTED)
        idx = len(self.prs.slides)
        text(s, f"{idx:02d}", 12.0, 7.05, 0.7, 0.3, size=10, color=MUTED, align=PP_ALIGN.RIGHT)
        return s

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(path)


def build():
    d = Deck()
    A = ROOT / "docs" / "assets"

    # 1 封面
    s = d.slide(NAVY)
    add_image_fit(s, A / "E003_E004_76s.jpg", 6.4, 0.0, 6.93, 7.5)
    rect(s, 0, 0, 6.55, 7.5, fill=NAVY)
    text(s, "深度学习课程设计  /  第8组", 0.62, 0.62, 5.6, 0.34, 13, AQUA, True)
    text(s, "基于视频的人体时序动作分析\n与门禁异常识别", 0.62, 1.5, 5.75, 1.55, 27, WHITE, True, line_spacing=1.14)
    rect(s, 0.64, 3.48, 0.62, 0.055, fill=TEAL)
    text(s, "从玻璃反光过滤到事件级异常告警", 0.62, 3.78, 5.5, 0.42, 17, "C7D7DF")
    text(s, "简俊腾 · 华科特 · 罗绍岭 · 韩朴 · 覃昀哲", 0.62, 5.35, 5.7, 0.34, 12, "DCE6EB")
    text(s, "课程设计答辩", 0.62, 6.25, 4.0, 0.3, 12, "91A9B7")
    add_notes(s, "【约 30 秒】开场：我们研究一段 198 秒的校园门禁监控，识别俯身探入和翻越护栏两类异常进入。"
                 "开场后先介绍小组分工，再按任务、数据、方法、结果、演示和总结展开。封面照片来自本项目视频素材。")

    # 2 小组分工
    s = d.base("小组分工")
    team = [("简俊腾", "数据核实与标注规范、事件表与划分、报告统稿"),
            ("华科特", "检测跟踪、ROI、事件分割、骨架序列"),
            ("罗绍岭", "骨架时序模型、训练调参与消融"),
            ("韩朴", "LOAO 评估、指标与案例、复现包"),
            ("覃昀哲", "标注工具、规则与演示、PPT 与答辩")]
    for i, (name, duty) in enumerate(team):
        y = 1.72 + i * 0.72
        rect(s, 0.62, y, 7.5, 0.58, fill=(PALE if i % 2 == 0 else "FFFFFF"))
        text(s, name, 0.86, y + 0.1, 1.4, 0.38, 14, NAVY, True)
        text(s, duty, 2.35, y + 0.11, 5.6, 0.36, 12.5, INK)
    rect(s, 8.55, 1.72, 4.2, 3.5, fill=NAVY)
    text(s, "答辩分工", 8.85, 1.95, 3.6, 0.4, 17, AQUA, True)
    text(s, "简俊腾：实例与 LOAO 设计\n"
            "华科特：检测 / 遮罩 / 骨架\n"
            "罗绍岭：GRU 模型\n"
            "韩朴：指标与误差分析\n"
            "覃昀哲：规则与演示",
         8.85, 2.5, 3.75, 2.3, 12, WHITE, line_spacing=1.35)
    text(s, "每人主责一个模块，同时参与数据标注、报告与答辩准备。", 0.62, 5.62, 12.0, 0.34, 12.5, MUTED)
    add_notes(s, "【约 30 秒】分工：简俊腾负责数据与统稿，华科特负责检测、遮罩与骨架，罗绍岭负责骨架 GRU 模型，"
                 "韩朴负责 LOAO 评估，覃昀哲负责规则、演示与 PPT；每个人主责一个模块，也参与标注和报告。")

    # 3 任务
    s = d.base("门开不代表正常，关键是人怎样通过")
    text(s, "两类异常需要不同证据", 0.62, 1.62, 5.5, 0.36, 16, MUTED, True)
    rect(s, 0.62, 2.08, 5.85, 3.35, fill="E5F3F1")
    text(s, "01  俯身探入", 0.95, 2.32, 4.8, 0.44, 23, NAVY, True)
    text(s, "门已开启 · 3 条", 0.95, 2.9, 4.5, 0.36, 15, TEAL, True)
    text(s, "外侧遮挡人脸识别，内侧触发\n门向外打开，人俯身进入", 0.95, 3.36, 5.1, 0.86, 16, INK)
    text(s, "证据：骨架动作 + 通行轨迹", 0.95, 4.55, 4.9, 0.36, 14, MUTED)
    rect(s, 6.72, 2.08, 6.0, 3.35, fill="F8EDE0")
    text(s, "02  翻越护栏", 7.05, 2.32, 4.8, 0.44, 23, NAVY, True)
    text(s, "门未开启 · 4 条", 7.05, 2.9, 4.5, 0.36, 15, RED, True)
    text(s, "抬腿跨过闸机护栏\n手扶栏杆，直接进入", 7.05, 3.36, 5.1, 0.86, 16, INK)
    text(s, "证据：护栏越线 + 门状态（可选）", 7.05, 4.55, 5.2, 0.36, 14, MUTED)
    text(s, "门开是必要的场景信息，但不能单独作为放行结论。", 0.62, 5.82, 12.0, 0.44, 17, NAVY, True)
    add_notes(s, "【约 45 秒】任务定义：同一段视频里，俯身探入的 3 条都发生在门开着的时候，翻越护栏的 4 条门都没开。"
                 "所以门状态只对翻越有帮助，动作证据才是核心；门开着不能直接判正常。")

    # 3 数据
    s = d.base("一段 198 秒视频：6 个异常时点，7 条实例")
    stats = [("198 s", "整段时长"), ("4950 帧", "25 fps · 1920×1080"), ("7 条", "异常实例"), ("14 条", "正常事件")]
    for i, (v, lab) in enumerate(stats):
        x = 0.62 + i * 3.08
        rect(s, x, 1.62, 2.86, 1.08, fill=PALE)
        text(s, v, x + 0.2, 1.72, 2.5, 0.5, 24, NAVY, True)
        text(s, lab, x + 0.2, 2.2, 2.5, 0.3, 11, MUTED)
    # 时间轴
    x0, x1, y = 0.85, 12.3, 3.55
    rect(s, x0, y, x1 - x0, 0.04, fill="CCD9DF")
    pts = [(30, "00:30\n左·探入", TEAL), (55, "00:55\n左·探入", TEAL), (76, "01:16\n左·探入", TEAL),
           (76, "01:16\n右·翻越", ORANGE), (135, "02:15\n右·翻越", ORANGE), (153, "02:33\n右·翻越", ORANGE),
           (159, "02:39\n左·翻越", ORANGE)]
    for idx, (sec, lab, col) in enumerate(pts):
        px = x0 + (x1 - x0) * sec / 198.0
        rect(s, px - 0.07, y - 0.09, 0.14, 0.22, fill=col)
        row_y = y + 0.16 if idx not in (1, 3, 5) else y + 0.56
        text(s, lab, px - 0.55, row_y, 1.1, 0.55, 9.5, INK, False, PP_ALIGN.CENTER)
    text(s, "探入 3 条", 0.85, 4.72, 2.4, 0.36, 17, TEAL, True)
    text(s, "翻越 4 条", 3.15, 4.72, 2.4, 0.36, 17, "B9762A", True)
    text(s, "01:16 左右两侧并发，按两条实例计；正常事件按时间块 7 / 3 / 4 划分（训练 / 验证 / 测试）。",
         0.62, 5.35, 12.0, 0.36, 14, MUTED)
    text(s, "14 条正常事件由姿态候选（穿线检测）+ 抽帧拼图人工复核得到。", 0.62, 5.85, 12.0, 0.36, 14, MUTED)
    add_notes(s, "【约 45 秒】数据很小：只有一段视频，老师给出 6 个异常时间点，我们逐帧核实后拆成 7 条实例；"
                 "另外从整段姿态推理里得到 14 条正常通行候选并复核。正常事件按时间分块 7/3/4，异常按实例留一。")

    # 4 反光
    s = d.base("先去掉玻璃倒影，否则一个人会被跟踪成两个")
    add_image_fit(s, ROOT / "data" / "evidence" / "smoke_detect.jpg", 0.55, 1.55, 7.2, 4.05, border="D4E0E5")
    text(s, "第 750 帧（00:30）：原始 4 个框，左侧 2 个是玻璃倒影", 0.55, 5.68, 7.4, 0.36, 11.5, MUTED)
    rect(s, 8.0, 1.62, 0.06, 3.9, fill=TEAL)
    text(s, "第 750 帧案例", 8.3, 1.62, 4.0, 0.36, 15, TEAL, True)
    text(s, "4", 8.3, 2.02, 1.4, 0.8, 40, RED, True)
    text(s, "原始检测框", 9.0, 2.34, 2.6, 0.34, 14, MUTED)
    text(s, "2", 8.3, 2.95, 1.4, 0.8, 40, TEAL, True)
    text(s, "遮罩后真人框", 9.0, 3.27, 2.8, 0.34, 14, MUTED)
    text(s, "整段 495 帧推理：2110 → 1577 个框", 8.3, 4.05, 4.4, 0.36, 15, NAVY, True)
    text(s, "归一化多边形遮罩（左 x<0.40，右 x>0.86）\n先遮罩再跟踪，减少倒影轨迹与虚假多人。",
         8.3, 4.55, 4.4, 0.8, 13, INK)
    add_notes(s, "【约 40 秒】固定机位左侧是玻璃墙，会把闸机前的人整条反射成假人。检测器分不清，第 750 帧原始 4 个框，"
                 "两个是倒影；用归一化多边形遮罩后剩 2 个真人框。整段推理 495 帧累计 2110 个框，遮罩后 1577 个。"
                 "这是单帧案例与累计框数，不是准确率。")

    # 5 流程
    s = d.base("整条链路围绕“事件”组织，而不是逐帧孤立分类")
    labels = [("视频", "198 s"), ("检测", "YOLO11n 人体框"), ("过滤", "反光多边形"), ("事件", "跟踪 / 越线"),
              ("骨架", "17 点 × 32 帧"), ("判定", "GRU + 规则")]
    start, gap, bw, by = 0.62, 0.2, 1.95, 2.05
    for i, (name, sub) in enumerate(labels):
        x = start + i * (bw + gap)
        rect(s, x, by, bw, 1.2, fill=("DDF2EF" if i == 5 else "E8EEF1"))
        text(s, name, x + 0.1, by + 0.18, bw - 0.2, 0.42, 17, (TEAL if i == 5 else NAVY), True, PP_ALIGN.CENTER)
        text(s, sub, x + 0.05, by + 0.68, bw - 0.1, 0.34, 10.5, MUTED, False, PP_ALIGN.CENTER)
        if i < 5:
            text(s, "→", x + bw + 0.01, by + 0.36, gap - 0.02, 0.5, 18, TEAL, True, PP_ALIGN.CENTER)
    text(s, "输入", 0.62, 3.78, 0.9, 0.32, 13, MUTED, True)
    text(s, "events.csv · split.json · frame_predictions.jsonl", 1.6, 3.78, 10.5, 0.36, 15, NAVY, True)
    text(s, "输出", 0.62, 4.36, 0.9, 0.32, 13, MUTED, True)
    text(s, "事件分数 + 触发证据 + 告警", 1.6, 4.36, 10.5, 0.36, 15, TEAL, True)
    text(s, "每折只留 1 条异常实例做测试，其余 6 条异常 + 7 条正常训练；正常测试 4 条在每折都评。",
         0.62, 5.15, 12.0, 0.4, 14, INK)
    add_notes(s, "【约 45 秒】流程从左到右：检测、遮罩、跟踪和事件切分，把每个事件规范成 17 点 × 32 帧骨架序列，"
                 "最后 GRU 给分数、规则给证据。接口统一，模块可以独立替换。")

    # 6 模型与规则
    s = d.base("骨架时序模型给分数，规则给可解释证据")
    rect(s, 0.62, 1.62, 5.95, 3.9, fill=PALE)
    text(s, "骨架 GRU", 0.9, 1.8, 4.8, 0.42, 19, NAVY, True)
    text(s, "输入：32 帧 × 17 关键点 × (x, y, score) = 51 维\n归一化：髋中心平移、框高缩放、插值到 32 帧\n模型：2 层 GRU（hidden 64）+ 线性二分类头\n训练：6 条异常 + 7 条正常 / 折，120 轮\n阈值：固定 0.5（不在测试集上调）",
         0.9, 2.3, 5.4, 2.6, 13.5, INK, line_spacing=1.3)
    rect(s, 6.78, 1.62, 5.95, 3.9, fill="E8EEF1")
    text(s, "规则基线", 7.06, 1.8, 4.8, 0.42, 19, NAVY, True)
    text(s, "门未开 + 已通过 → 翻越 1.0\n（默认不信任门状态，需抽检达标）\n踝点越栏 + 停留 < 0.5 s → 0.9\n门开 + 通过 + 骨架分 ≥ 0.6 → 0.8×分数",
         7.06, 2.3, 5.4, 2.6, 13.5, INK, line_spacing=1.35)
    text(s, "所有实验保存于 results/；报告只给逐实例检出与误报条数，不报 accuracy / F1。",
         0.62, 5.78, 12.0, 0.36, 13.5, MUTED)
    add_notes(s, "【约 55 秒】骨架模型：每个事件 32 帧、17 个关键点的坐标和置信度，51 维输入；2 层 GRU 输出异常概率。"
                 "每折只用 6 条异常和 7 条正常训练，阈值固定 0.5。规则基线是三条可解释证据；门状态默认不信任，"
                 "因为还没做独立抽检。")

    # 7 结果
    s = d.base("7 折 LOAO：骨架检出 5/7，规则（门状态）4/7")
    add_image_fit(s, A / "results_chart.png", 0.5, 1.55, 7.0, 3.95)
    rows = [("方法", "异常检出", "正常误报"),
            ("规则（默认）", "0/7", "0/14"),
            ("规则（门状态）", "4/7", "0/14"),
            ("骨架 GRU", "5/7", "0/28"),
            ("骨架 ∪ 规则", "6/7", "0/28")]
    tbl = s.shapes.add_table(len(rows), 3, Inches(7.85), Inches(1.75), Inches(4.85), Inches(2.55)).table
    for ci, w in enumerate((2.05, 1.4, 1.4)):
        tbl.columns[ci].width = Inches(w)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.text = val
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    set_font(r, 12 if ri else 11, "FFFFFF" if ri == 0 else INK, ri == 0)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(NAVY if ri == 0 else (PALE if ri % 2 else "FFFFFF"))
    text(s, "误报只统计正常测试事件；0/28 说明模型没误报，但正常测试每折只有 4 条（8 秒），置信度很低。",
         0.62, 5.78, 12.0, 0.42, 12.5, MUTED)
    add_notes(s, "【约 55 秒】结果：默认规则在没有骨架分数时 0/7；启用门状态证据后 4/7，全是翻越；"
                 "骨架 GRU 在 7 折留一下检出 5/7，28 次正常测试全部没有误报；并集 6/7。"
                 "提醒老师：样本极少，这些数字只说明流程跑通，不代表部署效果。")

    # 8 逐事件
    s = d.base("逐事件结果与误差：漏检 E003、E007")
    data = [("事件", "类型", "折", "分数", "判定"),
            ("E001", "俯身探入", "1", "0.9997", "异常"), ("E002", "俯身探入", "2", "0.6662", "异常"),
            ("E003", "俯身探入", "3", "0.0024", "漏检"), ("E004", "翻越护栏", "4", "0.9996", "异常"),
            ("E005", "翻越护栏", "5", "0.9997", "异常"), ("E006", "翻越护栏", "6", "0.9993", "异常"),
            ("E007", "翻越护栏", "7", "0.0027", "漏检")]
    tbl = s.shapes.add_table(len(data), 5, Inches(0.62), Inches(1.66), Inches(7.05), Inches(3.5)).table
    for ci, w in enumerate((1.05, 1.9, 0.8, 1.5, 1.2)):
        tbl.columns[ci].width = Inches(w)
    for ri, row in enumerate(data):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci); cell.text = val
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    set_font(r, 11, "FFFFFF" if ri == 0 else INK, ri == 0)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(NAVY if ri == 0 else ("FFFFFF" if ri % 2 else PALE))
            if ri > 0 and row[4] == "漏检":
                cell.fill.fore_color.rgb = rgb("F8E4D8")
    text(s, "误差分析", 8.05, 1.66, 4.6, 0.4, 17, NAVY, True)
    text(s, "• E003 与 E004 同一时刻并发，左侧动作被右侧干扰\n"
            "• E007 窗口内只有 11 个采样点，慢速翻越被插值平滑\n"
            "• E002 分数 0.6662，只是勉强超过阈值\n"
            "• 正常测试最高分 0.002，阈值 0.5 下无漏报",
         8.05, 2.15, 4.7, 2.9, 13, INK, line_spacing=1.4)
    add_notes(s, "【约 40 秒】逐事件看：E001、E004、E005、E006 高分通过；E002 0.6662 勉强过阈值；"
                 "E003 和 E007 漏检，都是左侧、且 E003 与右侧并发。正常测试最高分只有 0.002。"
                 "这说明小样本下模型对个别事件很不稳定。")

    # 9 演示 + 局限
    s = d.base("实机推理演示与当前局限")
    add_image_fit(s, A / "E005_pose.jpg", 0.55, 1.55, 7.25, 4.08, border="D4E0E5")
    text(s, "预训练 YOLO11n-pose 对 E005（02:15 右翻越）的推理；事件文字来自 CSV 标注，不是模型预测。",
         0.55, 5.72, 7.5, 0.34, 11, MUTED)
    text(s, "演示输出", 8.1, 1.6, 4.5, 0.38, 16, TEAL, True)
    text(s, "495 帧推理（每 10 帧一帧）\n2.5 fps 叠加视频，约 198 s\n2110 → 1577 个检测框\n7 张异常事件截图",
         8.1, 2.05, 4.6, 1.55, 13, INK, line_spacing=1.35)
    text(s, "当前局限", 8.1, 3.75, 4.5, 0.38, 16, RED, True)
    text(s, "• 异常仅 7 条、正常仅 14 条，结果方差大\n• 正常事件来自自动候选 + 拼图复核\n• 未训练 ST-GCN / 未做门状态独立抽检\n• 反光遮罩依赖固定机位",
         8.1, 4.2, 4.7, 1.75, 12.5, INK, line_spacing=1.35)
    add_notes(s, "【约 50 秒】这是整段 198 秒视频每 10 帧推理一次的输出：495 帧、2110 个原始框、遮罩后 1577 个框，"
                 "输出 2.5 fps 的叠加视频。图上的事件文字来自人工 CSV 标注，不是模型预测。"
                 "局限：样本太少、正常事件是自动候选复核、门状态没有独立检测、遮罩固定在当前机位。")

    # 11 总结与致谢
    s = d.base("总结与致谢")
    rect(s, 0.62, 1.62, 12.1, 3.35, fill=NAVY)
    text(s, "本次已完成", 0.95, 1.85, 5.0, 0.44, 20, AQUA, True)
    text(s, "1  标注：7 条异常实例 + 14 条正常事件，7 折 LOAO 划分\n"
            "2  方法：玻璃反光遮罩 + 32 帧骨架 GRU + 可解释规则基线\n"
            "3  结果：骨架 GRU 检出 5/7、规则 4/7、并集 6/7；28 次正常测试 0 误报\n"
            "4  交付：198 秒整段推理视频、7 张异常截图、报告、答辩 PPT 与可复现脚本",
         0.95, 2.45, 11.4, 2.3, 14, WHITE, line_spacing=1.45)
    text(s, "不足与改进已写入报告第 6 节：异常样本少、正常事件待双人复核、门状态未做独立抽检。",
         0.62, 5.3, 12.0, 0.36, 12.5, MUTED)
    text(s, "谢谢老师，欢迎提问", 0.62, 5.95, 8.0, 0.5, 22, NAVY, True)
    add_notes(s, "【约 20 秒】本次已完成 7 条异常 + 14 条正常标注、骨架 GRU 的 7 折 LOAO 评估、规则基线、"
                 "整段演示视频、报告和 PPT；不足主要是样本少、正常事件来自候选复核、门状态没有独立抽检，"
                 "这些都写在报告第 6 节。汇报到这里，谢谢老师。")

    d.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
