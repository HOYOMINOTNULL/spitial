# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "redrawn_figures" / "module_call_code_redrawn.png"


def add_box(ax, xy, wh, title, code, face, edge):
    x, y = xy
    w, h = wh
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        linewidth=1.8,
        edgecolor=edge,
        facecolor=face,
    )
    ax.add_patch(patch)
    ax.text(x + 0.02, y + h - 0.05, title, fontsize=12, fontweight="bold", va="top")
    ax.text(
        x + 0.02,
        y + h - 0.11,
        code,
        fontsize=9.2,
        family="DejaVu Sans Mono",
        va="top",
        linespacing=1.3,
    )


def arrow(ax, p1, p2, color="#355070"):
    ax.add_patch(
        FancyArrowPatch(
            p1, p2, arrowstyle="->", mutation_scale=14, linewidth=2.0, color=color
        )
    )


def main():
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(14, 8), facecolor="white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5,
        0.965,
        "RTSpatial Core Data Structures and Module Call Graph",
        ha="center",
        va="top",
        fontsize=18,
        fontweight="bold",
    )
    ax.text(
        0.5,
        0.925,
        "Main execution path from Query to Shader and hit write-back, with key data structures highlighted",
        ha="center",
        va="top",
        fontsize=11,
        color="#425466",
    )

    add_box(
        ax,
        (0.05, 0.67),
        (0.26, 0.20),
        "1. SpatialIndex::Insert",
        "envelopes_.resize(...)\n"
        "aabbs_.resize(...)\n"
        "thrust::transform(...,\n"
        "  EnvelopeToOptixAabb)\n"
        "handle = BuildAccelCustom(...)\n"
        "ias_handle_ = BuildInstanceAccel(...)",
        "#eef6ff",
        "#4f81bd",
    )

    add_box(
        ax,
        (0.37, 0.67),
        (0.24, 0.20),
        "2. Core Data",
        "envelopes_   // semantic geometry\n"
        "aabbs_       // OptiX AABB\n"
        "gas_handles_ // one GAS per batch\n"
        "ias_handle_  // top-level IAS\n"
        "h_prefix_sum_/d_prefix_sum_\n"
        "reuse_buf_   // reusable buffer",
        "#f7f3ff",
        "#8e7dbe",
    )

    add_box(
        ax,
        (0.67, 0.67),
        (0.26, 0.20),
        "3. SpatialIndex::Query(point)",
        "params.prefix_sum = ...\n"
        "params.queries = queries\n"
        "params.envelopes = envelopes_\n"
        "params.handle = ias_handle_\n"
        "rt_engine_.CopyLaunchParams(...)\n"
        "rt_engine_.Render(...)",
        "#edf7ed",
        "#6a994e",
    )

    add_box(
        ax,
        (0.10, 0.35),
        (0.30, 0.20),
        "4. RayGen Shader",
        "origin.x = p.get_x();\n"
        "origin.y = p.get_y();\n"
        "origin.z = 0;\n"
        "float3 dir = {0, 0, 1};\n"
        "optixTrace(params.handle,\n"
        "           origin, dir, ...);",
        "#fff4e8",
        "#f4a261",
    )

    add_box(
        ax,
        (0.48, 0.35),
        (0.22, 0.20),
        "5. RT Core / BVH Traversal",
        "Traverse IAS first\n"
        "-> enter matched GAS\n"
        "-> candidate AABB hit tests\n"
        "-> trigger IS shader",
        "#f4f7fa",
        "#7b8794",
    )

    add_box(
        ax,
        (0.76, 0.35),
        (0.18, 0.20),
        "6. Intersection Shader",
        "primitive_idx =\n"
        "  optixGetPrimitiveIndex()\n"
        "inst_id =\n"
        "  optixGetInstanceId()\n"
        "geom_id =\n"
        "  prefix_sum[inst_id]\n"
        "  + primitive_idx\n"
        "if (envelope.Contains(query)) ...",
        "#fdeff0",
        "#bc4749",
    )

    add_box(
        ax,
        (0.30, 0.08),
        (0.40, 0.16),
        "7. Default Handler / Result Queue",
        "rtspatial_handle_point_contains(\n"
        "  geom_id, query_id, params.arg);\n\n"
        "queue->Append(\n"
        "  thrust::make_pair(geom_id, query_id));",
        "#eefaf0",
        "#5a9367",
    )

    arrow(ax, (0.31, 0.77), (0.37, 0.77))
    arrow(ax, (0.61, 0.77), (0.67, 0.77))
    arrow(ax, (0.80, 0.67), (0.25, 0.55))
    arrow(ax, (0.40, 0.45), (0.48, 0.45))
    arrow(ax, (0.70, 0.45), (0.76, 0.45))
    arrow(ax, (0.85, 0.35), (0.62, 0.24))

    ax.text(
        0.5,
        0.015,
        "Insert maintains envelopes_, aabbs_, GAS and IAS; Query launches optixTrace through ias_handle_; "
        "Intersection Shader performs exact predicate checks; the handler writes hit pairs into the queue.",
        ha="center",
        va="bottom",
        fontsize=10,
        color="#4a5568",
    )

    fig.tight_layout(pad=0.5)
    fig.savefig(OUT, dpi=220, bbox_inches="tight", facecolor="white")
    print(OUT)


if __name__ == "__main__":
    main()
