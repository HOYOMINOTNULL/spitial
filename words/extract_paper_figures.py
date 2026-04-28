from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parent
PDF_PATH = ROOT / "期刊论文.pdf"
OUT_DIR = ROOT / "figures"


FIGURES = [
    {
        "name": "fig2_bvh_instancing.png",
        "page": 5,
        "clip": (40, 68, 570, 225),
    },
    {
        "name": "fig3_point_query.png",
        "page": 6,
        "clip": (45, 330, 300, 480),
    },
    {
        "name": "fig4_range_intersects.png",
        "page": 6,
        "clip": (305, 205, 570, 430),
    },
    {
        "name": "fig5_ray_multicast.png",
        "page": 8,
        "clip": (40, 265, 350, 650),
    },
    {
        "name": "fig6_point_perf.png",
        "page": 10,
        "clip": (325, 160, 565, 395),
    },
    {
        "name": "fig8_range_intersects_perf.png",
        "page": 12,
        "clip": (45, 45, 565, 182),
    },
    {
        "name": "fig9_load_balance_perf.png",
        "page": 12,
        "clip": (45, 235, 300, 430),
    },
    {
        "name": "fig10_update_perf.png",
        "page": 13,
        "clip": (45, 48, 565, 230),
    },
    {
        "name": "fig12_pip_perf.png",
        "page": 13,
        "clip": (55, 438, 300, 706),
    },
]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(PDF_PATH)
    matrix = fitz.Matrix(3.0, 3.0)

    for spec in FIGURES:
        page = doc[spec["page"] - 1]
        rect = fitz.Rect(*spec["clip"])
        pix = page.get_pixmap(matrix=matrix, clip=rect, alpha=False)
        out_path = OUT_DIR / spec["name"]
        pix.save(out_path)
        print(out_path)


if __name__ == "__main__":
    main()
