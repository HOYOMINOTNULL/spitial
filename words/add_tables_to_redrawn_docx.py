# -*- coding: utf-8 -*-
from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


ROOT = Path(__file__).resolve().parent
SOURCE_DOCX = ROOT / "本科毕业论文_草稿_自绘插图版.docx"
OUTPUT_ASCII = ROOT / "thesis_with_redrawn_figures_and_tables.docx"
OUTPUT_CN = ROOT / "本科毕业论文_草稿_自绘插图表格版.docx"


TABLE_SPECS = [
    {
        "after_heading": "2.4 基于RT Core的空间查询相关研究",
        "title": "表2-1 典型空间索引与RT Core方法对比",
        "headers": ["方法路线", "代表结构或工作", "主要优势", "主要局限", "适用场景"],
        "rows": [
            ["传统空间索引", "R-Tree", "支持动态更新，工程成熟", "大规模并行场景下访存效率有限", "GIS、空间数据库"],
            ["规则划分索引", "KD-Tree / Quadtree", "点数据组织较高效，结构清晰", "复杂几何和非均匀分布适应性一般", "点查询、近邻搜索"],
            ["GPU软件树遍历", "LBVH 等", "并行构建速度快，易于利用GPU吞吐", "分支发散和随机访存明显", "批量点查、范围查询"],
            ["学习型空间索引", "GLIN", "特定场景下可降低查找代价", "对复杂几何和训练成本较敏感", "静态或半静态复杂几何检索"],
            ["RT Core空间方法", "LibRTS / RayJoin", "利用硬件BVH遍历，查询吞吐高", "依赖RTX硬件，建模方式受限", "高性能空间查询、PIP、空间连接"],
        ],
        "widths_cm": [2.6, 3.3, 3.4, 3.5, 2.8],
    },
    {
        "after_heading": "3.2 核心数据结构与模块组成",
        "title": "表3-1 系统核心模块与主要职责",
        "headers": ["模块", "输入", "输出", "主要职责"],
        "rows": [
            ["数据读入模块", "矩形或多边形外包包围盒", "标准化空间对象数组", "完成空间对象加载与预处理"],
            ["AABB转换与GAS构建", "空间对象数组", "OptiX AABB数组与底层GAS", "将几何数据组织为RT Core可遍历的底层加速结构"],
            ["IAS组织模块", "多个GAS句柄", "统一IAS句柄", "把多批次GAS整合为统一空间索引入口"],
            ["查询发射模块", "点、矩形或线段查询", "射线参数与Launch Parameters", "把空间查询转化为射线追踪任务"],
            ["结果处理模块", "求交回调结果", "候选或最终命中集合", "过滤伪命中并输出查询结果"],
            ["更新与优化模块", "插入、删除、更新请求", "更新后的GAS或IAS", "支持动态维护并尝试降低碎片化开销"],
        ],
        "widths_cm": [2.7, 3.1, 3.0, 7.0],
    },
    {
        "after_heading": "3.5 范围相交查询的对角线映射",
        "title": "表3-2 查询类型与RT映射关系",
        "headers": ["查询类型", "RT建模方式", "关键处理步骤", "主要收益"],
        "rows": [
            ["点查询", "查询点表示为极短射线", "用射线起点检测AABB内部命中，并过滤伪命中", "复用BVH遍历能力，候选筛选高效"],
            ["范围包含查询", "查询矩形中心点化简为点查询", "先筛选候选矩形，再做精确包含判定", "降低矩形-矩形直接判定开销"],
            ["范围相交查询", "对角线与反对角线转化为有限射线", "执行前向投射与反向投射，并进行去重", "减少重复结果，更适配RT硬件"],
            ["动态更新", "GAS分批组织 + IAS实例化", "插入新批次，删除退化矩形，更新时refit", "避免频繁全量重建索引"],
        ],
        "widths_cm": [2.5, 3.7, 5.2, 4.0],
    },
    {
        "after_heading": "4.1 实现环境与工程流程",
        "title": "表4-1 论文与仓库公开实验环境配置",
        "headers": ["类别", "配置项", "说明"],
        "rows": [
            ["GPU平台", "NVIDIA RTX 3090", "论文公开实验使用的RT Core GPU，建议24GB显存"],
            ["CPU平台", "2 x AMD EPYC 7713", "用于CPU基线评测，总计128核心"],
            ["操作系统", "Ubuntu 20.04", "仓库文档说明实验面向Linux环境"],
            ["编译环境", "gcc 9.4.0 / CMake 3.27.7", "对应仓库给出的复现实验环境"],
            ["GPU软件栈", "CUDA 12.3 / Driver 550.127.05 / OptiX 8.0", "RTSpatial与LibRTS核心依赖"],
            ["其他环境", "Conda 23.9.0", "用于管理部分实验依赖与脚本环境"],
        ],
        "widths_cm": [2.5, 4.6, 7.8],
    },
    {
        "after_heading": "4.3 实验数据集与对比对象",
        "title": "表4-2 论文使用的主要真实数据集",
        "headers": ["数据集", "多边形数量", "数据含义", "用途说明"],
        "rows": [
            ["USCounty", "12.2K", "美国县级边界", "小规模真实地理边界数据"],
            ["USCensus", "248.9K", "美国人口普查街区组边界", "中等规模行政区边界数据"],
            ["USWater", "463.6K", "美国水域边界", "中等规模自然地物数据"],
            ["EUParks", "1.9M", "欧洲公园与绿地", "较大规模区域性空间对象集合"],
            ["OSMLakes", "8.3M", "全球水域边界", "大规模全球真实数据"],
            ["OSMParks", "11.5M", "全球公园与绿地", "最大规模真实数据集之一"],
        ],
        "widths_cm": [2.4, 2.4, 5.0, 5.1],
    },
    {
        "after_heading": "4.3 实验数据集与对比对象",
        "title": "表4-3 对比基线方法与平台分布",
        "headers": ["方法", "索引类型", "支持查询", "平台"],
        "rows": [
            ["Boost", "R-Tree", "Point / Range", "CPU"],
            ["CGAL", "KD-Tree", "Point", "CPU"],
            ["ParGeo", "KD-Tree", "Point", "CPU"],
            ["GLIN", "Learned Index", "Range", "CPU"],
            ["LBVH", "Linear BVH", "Point / Range", "GPU"],
            ["cuSpatial", "Octree", "Point / PIP", "GPU"],
            ["RayJoin", "BVH on RT cores", "PIP", "GPU"],
            ["RTSpatial / LibRTS", "BVH on RT cores", "Point / Range / PIP", "GPU"],
        ],
        "widths_cm": [2.7, 4.2, 5.0, 2.0],
    },
]


def set_run_font(run, east_asia: str = "Songti SC", size: int = 10, bold: bool = False) -> None:
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run.font.size = Pt(size)
    run.bold = bold


def set_paragraph_text(paragraph, text: str, *, bold: bool = False, center: bool = False, size: int = 10) -> None:
    paragraph.clear()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold)


def insert_paragraph_after(paragraph):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = paragraph._parent.add_paragraph()
    new_para._p.getparent().remove(new_para._p)
    new_para._p = new_p
    return new_para


def create_table_after(doc: Document, paragraph, title: str, headers: list[str], rows: list[list[str]], widths_cm: list[float]):
    title_para = insert_paragraph_after(paragraph)
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_para.paragraph_format.space_before = Pt(8)
    title_para.paragraph_format.space_after = Pt(4)
    title_run = title_para.add_run(title)
    set_run_font(title_run, size=10, bold=True)

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    hdr = table.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].width = Cm(widths_cm[i])
        hdr[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_paragraph_text(hdr[i].paragraphs[0], text, bold=True, center=True, size=10)

    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            cells[i].width = Cm(widths_cm[i])
            cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            center = i < 2 or (len(headers) <= 4 and i != len(headers) - 1)
            set_paragraph_text(cells[i].paragraphs[0], text, center=center, size=10)

    # Move table to the target position.
    title_para._p.addnext(table._tbl)

    # Add a small spacer after the table.
    spacer = insert_paragraph_after(title_para)
    spacer.paragraph_format.space_after = Pt(4)
    return spacer


def main() -> None:
    doc = Document(SOURCE_DOCX)
    heading_map = {}
    for p in doc.paragraphs:
        heading_map.setdefault(p.text.strip(), []).append(p)

    last_inserted = {}
    for spec in TABLE_SPECS:
        candidates = heading_map.get(spec["after_heading"], [])
        if not candidates:
            raise RuntimeError(f"Heading not found: {spec['after_heading']}")
        anchor = last_inserted.get(spec["after_heading"], candidates[0])
        tail = create_table_after(
            doc,
            anchor,
            spec["title"],
            spec["headers"],
            spec["rows"],
            spec["widths_cm"],
        )
        last_inserted[spec["after_heading"]] = tail

    doc.save(OUTPUT_ASCII)
    shutil.copyfile(OUTPUT_ASCII, OUTPUT_CN)
    print(OUTPUT_ASCII)
    print(OUTPUT_CN)


if __name__ == "__main__":
    main()
