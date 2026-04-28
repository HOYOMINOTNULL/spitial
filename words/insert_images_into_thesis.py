from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


ROOT = Path(__file__).resolve().parent
DOCX_PATH = ROOT / "本科毕业论文_草稿.docx"
OUTPUT_PATH = ROOT / "thesis_with_figures.docx"
FIG_DIR = ROOT / "figures"


INSERTIONS = [
    {
        "after_heading": "2.3 RT Core与OptiX编程模型",
        "image": "fig2_bvh_instancing.png",
        "caption": "图2-1 BVH、实例化与加速结构示意图（来源：LibRTS论文）",
        "width_cm": 15.5,
    },
    {
        "after_heading": "3.3 点查询的射线化表达",
        "image": "fig3_point_query.png",
        "caption": "图3-1 点查询转化为短光线命中的示意图（来源：LibRTS论文）",
        "width_cm": 10.5,
    },
    {
        "after_heading": "3.5 范围相交查询的对角线映射",
        "image": "fig4_range_intersects.png",
        "caption": "图3-2 范围相交查询的对角线与反对角线映射示意图（来源：LibRTS论文）",
        "width_cm": 10.5,
    },
    {
        "after_heading": "3.6 Ray Multicast负载均衡策略",
        "image": "fig5_ray_multicast.png",
        "caption": "图3-3 Ray Multicast负载均衡思想示意图（来源：LibRTS论文）",
        "width_cm": 15.5,
    },
    {
        "after_heading": "4.4 查询性能结果分析",
        "image": "fig6_point_perf.png",
        "caption": "图4-1 点查询性能对比结果（来源：LibRTS论文）",
        "width_cm": 15.5,
    },
    {
        "after_heading": "4.4 查询性能结果分析",
        "image": "fig8_range_intersects_perf.png",
        "caption": "图4-2 不同选择率下范围相交查询性能对比（来源：LibRTS论文）",
        "width_cm": 15.5,
    },
    {
        "after_heading": "4.5 Ray Multicast、更新能力与可扩展性分析",
        "image": "fig9_load_balance_perf.png",
        "caption": "图4-4 Ray Multicast参数选择与负载均衡效果（来源：LibRTS论文）",
        "width_cm": 15.5,
    },
    {
        "after_heading": "4.5 Ray Multicast、更新能力与可扩展性分析",
        "image": "fig10_update_perf.png",
        "caption": "图4-5 索引构建、更新吞吐与更新敏感性结果（来源：LibRTS论文）",
        "width_cm": 15.5,
    },
    {
        "after_heading": "4.4 查询性能结果分析",
        "image": "fig12_pip_perf.png",
        "caption": "图4-3 点在多边形应用中的端到端性能对比（来源：LibRTS论文）",
        "width_cm": 12.5,
    },
]


def set_run_font(run, east_asia: str, size: int, bold: bool = False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run.font.size = Pt(size)
    run.bold = bold


def insert_paragraph_after(paragraph, style=None):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = paragraph._parent.add_paragraph()
    new_para._p.getparent().remove(new_para._p)
    new_para._p = new_p
    if style:
        new_para.style = style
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


def main():
    doc = Document(DOCX_PATH)
    heading_map = {}
    for p in doc.paragraphs:
        heading_map.setdefault(p.text.strip(), []).append(p)

    last_inserted = {}
    for item in INSERTIONS:
        candidates = heading_map.get(item["after_heading"], [])
        if not candidates:
            print(f"Heading not found: {item['after_heading']}")
            continue
        anchor = last_inserted.get(item["after_heading"], candidates[0])
        tail = add_image_after(
            anchor,
            FIG_DIR / item["image"],
            item["caption"],
            item["width_cm"],
        )
        last_inserted[item["after_heading"]] = tail

    doc.save(OUTPUT_PATH)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
