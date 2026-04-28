from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "本科毕业论文_草稿.md"
OUTPUT = ROOT / "本科毕业论文_草稿.docx"


def set_run_font(run, east_asia: str, size: int, bold: bool = False, italic: bool = False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def configure_document(doc: Document):
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.5)
    section.start_type = WD_SECTION.NEW_PAGE

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Songti SC")
    normal.font.size = Pt(12)


def add_title(doc: Document, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    run = p.add_run(text)
    set_run_font(run, "Heiti SC", 18, bold=True)


def add_note(doc: Document, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.right_indent = Cm(0.5)
    run = p.add_run(text)
    set_run_font(run, "Songti SC", 10, italic=True)
    run.font.color.rgb = RGBColor(90, 90, 90)


def add_heading(doc: Document, text: str, level: int):
    p = doc.add_heading(text, level=1 if level == 1 else 2)
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(6)
    run = p.runs[0]
    set_run_font(run, "Heiti SC", 16 if level == 1 else 14, bold=True)


def add_paragraph(doc: Document, text: str, *, indent: bool = True):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    run = p.add_run(text)
    set_run_font(run, "Songti SC", 12)


def main():
    doc = Document()
    configure_document(doc)

    lines = INPUT.read_text(encoding="utf-8").splitlines()
    in_references = False

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            add_title(doc, line[2:].strip())
            continue
        if line.startswith("> "):
            add_note(doc, line[2:].strip())
            continue
        if line.startswith("## "):
            heading = line[3:].strip()
            in_references = heading == "参考文献"
            add_heading(doc, heading, 1)
            continue
        if line.startswith("### "):
            add_heading(doc, line[4:].strip(), 2)
            continue

        if line.startswith("[") and "]" in line:
            add_paragraph(doc, line, indent=False)
        elif line.startswith("GPU") or line.startswith("With ") or line.startswith("This thesis ") or line.startswith("The evaluation chapter "):
            add_paragraph(doc, line, indent=False)
        elif in_references:
            add_paragraph(doc, line, indent=False)
        else:
            add_paragraph(doc, line, indent=True)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
