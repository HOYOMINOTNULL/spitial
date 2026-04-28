from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parent
PDF_PATH = ROOT / "期刊论文.pdf"
OUT_DIR = ROOT / "page_previews"
PAGES = [5, 6, 8, 10, 12, 13]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(PDF_PATH)
    matrix = fitz.Matrix(1.3, 1.3)
    for page_no in PAGES:
        page = doc[page_no - 1]
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        out = OUT_DIR / f"page_{page_no}.png"
        pix.save(out)
        print(out)


if __name__ == "__main__":
    main()
