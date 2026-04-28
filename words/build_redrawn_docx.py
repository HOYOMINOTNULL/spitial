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
SOURCE_DOCX = ROOT / "本科毕业论文_草稿_纯文字备份.docx"
FIG_DIR = ROOT / "redrawn_figures"
OUTPUT_ASCII = ROOT / "thesis_with_redrawn_figures.docx"
OUTPUT_CN = ROOT / "本科毕业论文_草稿_自绘插图版.docx"


INSERTIONS = [
    {
        "after_heading": "2.3 RT Core与OptiX编程模型",
        "image": "bvh_instancing_redrawn.png",
        "caption": "图2-1 基于BVH的遍历与实例化关系示意图（根据LibRTS论文内容重新绘制）",
        "width_cm": 15.8,
    },
    {
        "after_heading": "3.3 点查询的射线化表达",
        "image": "point_query_redrawn.png",
        "caption": "图3-1 点查询向短光线命中问题的映射示意图（重新绘制）",
        "width_cm": 14.8,
    },
    {
        "after_heading": "3.5 范围相交查询的对角线映射",
        "image": "range_intersects_redrawn.png",
        "caption": "图3-2 范围相交查询的对角线与反对角线判定示意图（重新绘制）",
        "width_cm": 15.2,
    },
    {
        "after_heading": "3.6 Ray Multicast负载均衡策略",
        "image": "ray_multicast_redrawn.png",
        "caption": "图3-3 Ray Multicast负载均衡思想示意图（重新绘制）",
        "width_cm": 15.8,
    },
    {
        "after_heading": "4.4 查询性能结果分析",
        "image": "point_query_reported_redrawn.png",
        "caption": "图4-1 论文公开日志重建的点查询性能对比图",
        "width_cm": 15.8,
    },
    {
        "after_heading": "4.4 查询性能结果分析",
        "image": "range_intersects_reported_redrawn.png",
        "caption": "图4-2 论文公开日志重建的范围相交查询性能对比图",
        "width_cm": 16.0,
    },
    {
        "after_heading": "4.4 查询性能结果分析",
        "image": "pip_reported_redrawn.png",
        "caption": "图4-3 论文公开日志重建的点在多边形查询端到端性能图",
        "width_cm": 14.0,
    },
    {
        "after_heading": "4.5 Ray Multicast、更新能力与可扩展性分析",
        "image": "parallelism_reported_redrawn.png",
        "caption": "图4-4 论文公开日志重建的Ray Multicast效果与时间分解图",
        "width_cm": 15.8,
    },
    {
        "after_heading": "4.5 Ray Multicast、更新能力与可扩展性分析",
        "image": "update_reported_redrawn.png",
        "caption": "图4-5 论文公开日志重建的索引构建、更新吞吐与更新敏感性图",
        "width_cm": 16.0,
    },
]


def set_run_font(run, east_asia: str, size: int, bold: bool = False) -> None:
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run.font.size = Pt(size)
    run.bold = bold


def insert_paragraph_after(paragraph):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = paragraph._parent.add_paragraph()
    new_para._p.getparent().remove(new_para._p)
    new_para._p = new_p
    return new_para


def add_image_after(paragraph, image_path: Path, caption: str, width_cm: float):
    p_img = insert_paragraph_after(paragraph)
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    run = p_img.add_run()
    run.add_picture(str(image_path), width=Cm(width_cm))

    p_cap = insert_paragraph_after(p_img)
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p_cap.paragraph_format.space_after = Pt(6)
    run_cap = p_cap.add_run(caption)
    set_run_font(run_cap, "Songti SC", 10)
    return p_cap


def main() -> None:
    doc = Document(SOURCE_DOCX)
    heading_map = {}
    for p in doc.paragraphs:
        heading_map.setdefault(p.text.strip(), []).append(p)

    last_inserted = {}
    for item in INSERTIONS:
        candidates = heading_map.get(item["after_heading"], [])
        if not candidates:
            raise RuntimeError(f"Heading not found: {item['after_heading']}")
        anchor = last_inserted.get(item["after_heading"], candidates[0])
        tail = add_image_after(anchor, FIG_DIR / item["image"], item["caption"], item["width_cm"])
        last_inserted[item["after_heading"]] = tail

    doc.save(OUTPUT_ASCII)
    shutil.copyfile(OUTPUT_ASCII, OUTPUT_CN)
    print(OUTPUT_ASCII)
    print(OUTPUT_CN)


if __name__ == "__main__":
    main()
