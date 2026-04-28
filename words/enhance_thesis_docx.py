# -*- coding: utf-8 -*-
from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


ROOT = Path(__file__).resolve().parent
SOURCE_DOCX = ROOT / "thesis_with_redrawn_figures_and_tables.docx"
FIG_DIR = ROOT / "redrawn_figures"
OUTPUT_ASCII = ROOT / "thesis_with_redrawn_figures_tables_enhanced.docx"
OUTPUT_CN = ROOT / "本科毕业论文_草稿_自绘插图表格增强版.docx"


def set_run_font(run, east_asia: str = "Songti SC", size: int = 10, bold: bool = False, monospace: bool = False) -> None:
    run.font.name = "Consolas" if monospace else "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia if not monospace else "Consolas")
    run.font.size = Pt(size)
    run.bold = bold


def insert_paragraph_after(paragraph):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = paragraph._parent.add_paragraph()
    new_para._p.getparent().remove(new_para._p)
    new_para._p = new_p
    return new_para


def add_paragraph_after(paragraph, text: str, *, center: bool = False, size: int = 12, bold: bool = False, monospace: bool = False, indent: bool = True, spacing_after: int = 0):
    p = insert_paragraph_after(paragraph)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(spacing_after)
    if indent and not center and not monospace:
        p.paragraph_format.first_line_indent = Cm(0.74)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, monospace=monospace)
    return p


def add_image_after(paragraph, image_path: Path, caption: str, width_cm: float):
    p_img = add_paragraph_after(paragraph, "", center=True, indent=False, spacing_after=3)
    run = p_img.add_run()
    run.add_picture(str(image_path), width=Cm(width_cm))

    p_cap = add_paragraph_after(p_img, caption, center=True, size=10, indent=False, spacing_after=6)
    return p_cap


def find_heading(doc: Document, text: str):
    for p in doc.paragraphs:
        if p.text.strip() == text:
            return p
    raise RuntimeError(f"Heading not found: {text}")


def rename_caption(doc: Document, old: str, new: str):
    for p in doc.paragraphs:
        if p.text.strip() == old:
            p.text = ""
            run = p.add_run(new)
            set_run_font(run, size=10)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            return
    raise RuntimeError(f"Caption not found: {old}")


def main():
    doc = Document(SOURCE_DOCX)

    # 1) new module-call figure in section 3.2
    h32 = find_heading(doc, "3.2 核心数据结构与模块组成")
    p = add_paragraph_after(
        h32,
        "如图3-1所示，RTSpatial 的核心执行链可以概括为：Insert 阶段维护 envelopes_、aabbs_、GAS 和 IAS；Query 阶段通过 ias_handle_ 发起 optixTrace；随后由 Intersection Shader 恢复 geom_id 并执行精确谓词判断；最后通过 handler 将命中结果写入队列。",
        spacing_after=0,
    )
    p = add_image_after(
        p,
        FIG_DIR / "module_call_code_redrawn.png",
        "图3-1 核心数据结构与模块调用关系图（含关键代码摘录）",
        16.0,
    )
    p = add_paragraph_after(
        p,
        "其中，Insert 阶段的关键代码位于 SpatialIndex::Insert 与 RTEngine::BuildAccelCustom / BuildInstanceAccel 中；Query 阶段的关键代码位于 SpatialIndex::Query(point)、RayGen Shader 和 Intersection Shader 中。该图强调了“语义几何对象”和“OptiX 可遍历结构”之间的桥接关系。",
        spacing_after=0,
    )

    # Renumber existing chapter 3 figure captions
    rename_caption(doc, "图3-1 点查询向短光线命中问题的映射示意图（重新绘制）", "图3-2 点查询向短光线命中问题的映射示意图（重新绘制）")
    rename_caption(doc, "图3-2 范围相交查询的对角线与反对角线判定示意图（重新绘制）", "图3-3 范围相交查询的对角线与反对角线判定示意图（重新绘制）")
    rename_caption(doc, "图3-3 Ray Multicast负载均衡思想示意图（重新绘制）", "图3-4 Ray Multicast负载均衡思想示意图（重新绘制）")

    # 2) formulas for 3.3
    h33 = find_heading(doc, "3.3 点查询的射线化表达")
    p = h33
    p = add_paragraph_after(p, "从数学上看，若查询点记为 p=(x_q,y_q)，目标矩形记为 r=[x_min,x_max]×[y_min,y_max]，则点包含谓词可以写为：", spacing_after=0)
    p = add_paragraph_after(p, "Contains(r,p) ⇔ x_min ≤ x_q ≤ x_max ∧ y_min ≤ y_q ≤ y_max", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "为了让 RT Core 处理该问题，项目将查询点编码为一条极短射线，其参数方程写为：", spacing_after=0)
    p = add_paragraph_after(p, "r(t) = o + t·d,  其中 o=(x_q, y_q, 0), d=(0, 0, 1), t∈[0, ε]", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "当且仅当射线原点已经落在 AABB 内部时，有效参数区间满足：", spacing_after=0)
    p = add_paragraph_after(p, "t_enter ≤ 0 ≤ t_exit", center=True, indent=False, spacing_after=0)

    # 3) formulas for 3.4
    h34 = find_heading(doc, "3.4 范围包含查询的转化方法")
    p = h34
    p = add_paragraph_after(p, "设查询矩形记为 s=[s_x^-, s_x^+]×[s_y^-, s_y^+]，其中心点为 c_s，则有：", spacing_after=0)
    p = add_paragraph_after(p, "c_s = ((s_x^- + s_x^+) / 2, (s_y^- + s_y^+) / 2)", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "若目标矩形 r 完全包含查询矩形 s，则必有：", spacing_after=0)
    p = add_paragraph_after(p, "Contains(r, s) ⇒ Contains(r, c_s)", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "因此，范围包含查询可以先化简为中心点点查询，再用精确包含关系过滤：", spacing_after=0)
    p = add_paragraph_after(p, "Contains(r, s) ⇔ [Contains(r, c_s) ∧ s_x^- ≥ r_x^- ∧ s_x^+ ≤ r_x^+ ∧ s_y^- ≥ r_y^- ∧ s_y^+ ≤ r_y^+]", center=True, indent=False, spacing_after=0)

    # 4) formulas for 3.5
    h35 = find_heading(doc, "3.5 范围相交查询的对角线映射")
    p = h35
    p = add_paragraph_after(p, "对两个轴对齐矩形 r1 与 r2，交谓词可以写为：", spacing_after=0)
    p = add_paragraph_after(p, "Intersects(r1, r2) ⇔ r1.x_min ≤ r2.x_max ∧ r1.x_max ≥ r2.x_min ∧ r1.y_min ≤ r2.y_max ∧ r1.y_max ≥ r2.y_min", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "LibRTS 的关键观察是：若两个矩形相交，则至少可以由一个矩形的对角线或另一个矩形的反对角线与对方矩形的交来检测。设查询矩形 s 的对角线端点为 p1=(s_x_max,s_y_min)、p2=(s_x_min,s_y_max)，则对应的有限射线参数为：", spacing_after=0)
    p = add_paragraph_after(p, "o = p1,   d = p2 - p1,   t_min = 0,   t_max = 1", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "于是范围相交查询被拆成两个阶段：Forward Casting 检测 query diagonal → geom AABB，Backward Casting 检测 geom anti-diagonal → query AABB，最后再做去重与精确判定。", spacing_after=0)

    # 5) formulas/loss for 3.6
    h36 = find_heading(doc, "3.6 Ray Multicast负载均衡策略")
    p = h36
    p = add_paragraph_after(p, "设共有 |R| 条待发射射线、|N| 个基础几何对象，selectivity 记为 s，并把一条原始射线复制为 k 条多播射线，则作者把总成本写成一个加权损失函数：", spacing_after=0)
    p = add_paragraph_after(p, "C(k) = (1 - w)·C_R(k) + w·C_I(k)", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "其中，射线发射与搜索成本近似写为：", spacing_after=0)
    p = add_paragraph_after(p, "C_R(k) = |R| · k · log(|N|)", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "交点处理成本近似写为：", spacing_after=0)
    p = add_paragraph_after(p, "C_I(k) = |N| · |R| · s / k", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "因此并行度预测问题可以写成：", spacing_after=0)
    p = add_paragraph_after(p, "k* = argmin_{k ∈ {1,2,4,...,k_max}} C(k)", center=True, indent=False, spacing_after=0)
    p = add_paragraph_after(p, "这说明 k 过小时会造成单条射线负载过重，而 k 过大又会引入过多射线发射与 BVH 搜索开销，因此需要在两者之间寻找折中。", spacing_after=0)

    doc.save(OUTPUT_ASCII)
    shutil.copyfile(OUTPUT_ASCII, OUTPUT_CN)
    print(OUTPUT_ASCII)
    print(OUTPUT_CN)


if __name__ == "__main__":
    main()
