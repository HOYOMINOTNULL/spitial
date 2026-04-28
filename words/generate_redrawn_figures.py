# -*- coding: utf-8 -*-
from __future__ import annotations

import math
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle


ROOT = Path(__file__).resolve().parent
LOG_ROOT = ROOT.parent / "expr" / "query" / "paper_logs" / "logs"
OUT_DIR = ROOT / "redrawn_figures"

DATASETS = (
    "dtl_cnty.wkt.log",
    "USACensusBlockGroupBoundaries.wkt.log",
    "USADetailedWaterBodies.wkt.log",
    "parks_Europe.wkt.log",
    "lakes.bz2.wkt.log",
    "parks.bz2.wkt.log",
)
DATASET_LABELS = ("USCounty", "USCensus", "USWater", "EUParks", "OSMLakes", "OSMParks")
DATASETS_PIP = DATASETS[:4]
DATASET_LABELS_PIP = DATASET_LABELS[:4]

COLORS = {
    "accent": "#1f4e79",
    "blue": "#4f81bd",
    "teal": "#3c8d90",
    "green": "#88b04b",
    "orange": "#f39c34",
    "red": "#d35454",
    "gray": "#6b7280",
    "light_gray": "#d9dde3",
    "black": "#1f2937",
}

METHOD_COLORS = {
    "cuSpatial": "#8ecae6",
    "ParGeo": "#219ebc",
    "CGAL": "#7a9e7e",
    "Boost": "#90be6d",
    "LBVH": "#f4a261",
    "RTSpatial": "#e76f51",
    "GLIN": "#b8b8ff",
    "RayJoin": "#9c89b8",
    "LibRTS": "#c1121f",
}


def ensure_out_dir() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_times(prefix: Path, datasets: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]:
    loading_time = []
    query_time = []
    for dataset in datasets:
        path = prefix / dataset
        text = path.read_text(encoding="utf-8", errors="ignore")
        m_load = re.search(r"Loading Time (.*?) ms$", text, re.M)
        m_query = re.search(r"Query Time (.*?) ms$", text, re.M)
        if not m_load or not m_query:
            raise RuntimeError(f"Missing timing data in {path}")
        loading_time.append(float(m_load.group(1)))
        query_time.append(float(m_query.group(1)))
    return np.asarray(loading_time), np.asarray(query_time)


def load_times_vary_size(prefix: Path, query_sizes: tuple[int, ...], index_type: str, dataset: str) -> tuple[np.ndarray, np.ndarray]:
    loading_time = []
    query_time = []
    for query_size in query_sizes:
        path = prefix / f"point-contains_queries_{query_size}" / index_type / dataset
        text = path.read_text(encoding="utf-8", errors="ignore")
        m_load = re.search(r"Loading Time (.*?) ms$", text, re.M)
        m_query = re.search(r"Query Time (.*?) ms$", text, re.M)
        if not m_load or not m_query:
            raise RuntimeError(f"Missing timing data in {path}")
        loading_time.append(float(m_load.group(1)))
        query_time.append(float(m_query.group(1)))
    return np.asarray(loading_time), np.asarray(query_time)


def load_rayjoin_times(prefix: Path, datasets: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]:
    loading_time = []
    query_time = []
    adaptive_grouping = []
    for dataset in datasets:
        path = prefix / dataset
        text = path.read_text(encoding="utf-8", errors="ignore")
        m_ag = re.search(r"Adaptive Grouping: (.*?) ms$", text, re.M)
        m_load = re.search(r"Build Index: (.*?) ms$", text, re.M)
        m_query = re.search(r"Query: (.*?) ms$", text, re.M)
        if not m_ag or not m_load or not m_query:
            raise RuntimeError(f"Missing rayjoin data in {path}")
        adaptive_grouping.append(float(m_ag.group(1)))
        loading_time.append(float(m_load.group(1)))
        query_time.append(float(m_query.group(1)))
    return np.asarray(loading_time) + np.asarray(adaptive_grouping), np.asarray(query_time)


def load_update_throughput(prefix: Path, op: str, dataset: str, batch_sizes: tuple[int, ...]) -> np.ndarray:
    values = []
    for batch in batch_sizes:
        path = prefix / f"{op}_batch_{batch}" / dataset
        text = path.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"Throughput (.*?) ge", text)
        if not m:
            raise RuntimeError(f"Missing throughput in {path}")
        values.append(float(m.group(1)) / 1_000_000.0)
    return np.asarray(values)


def load_update_slowdown(prefix: Path, op: str, dataset: str, query_size: int, update_ratios: tuple[str, ...]) -> np.ndarray:
    values = []
    for ratio in update_ratios:
        path = prefix / f"{op}_update_{ratio}_queries_{query_size}" / dataset
        text = path.read_text(encoding="utf-8", errors="ignore")
        m_base = re.search(r"Query Time (\d.*?|.*?) ms", text)
        m_updated = re.search(r"Query Time After Updates (.*?) ms", text)
        if not m_base or not m_updated:
            raise RuntimeError(f"Missing slowdown data in {path}")
        values.append(float(m_updated.group(1)) / float(m_base.group(1)))
    return np.asarray(values)


def load_parallelism_data(prefix: Path, datasets: tuple[str, ...]) -> tuple[list[int], dict[str, list[float]], list[int], dict[str, tuple[float, float, float, float]]]:
    k_values = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]
    query_time_map: dict[str, list[float]] = {}
    predicted_k = []
    breakdown_map: dict[str, tuple[float, float, float, float]] = {}
    for dataset in datasets:
        path = prefix / dataset
        text = path.read_text(encoding="utf-8", errors="ignore")
        query_times = [float(x) for x in re.findall(r"\d+,\s*Query Time (.*?) ms", text)]
        pred_match = re.search(r"Predicated Parallelism (\d+) Time (.*?) ms", text)
        breakdown_matches = re.findall(
            r"Forward pass (.*?) ms, results \d+ BVH (.*?) ms, Backward pass (.*?) ms, results \d+",
            text,
        )
        if len(query_times) != len(k_values) or not pred_match or not breakdown_matches:
            raise RuntimeError(f"Missing parallelism data in {path}")
        pred_k = int(pred_match.group(1))
        pred_time = float(pred_match.group(2))
        forward, bvh, backward = [float(x) for x in breakdown_matches[-1]]
        predicted_k.append(pred_k)
        query_time_map[dataset] = query_times
        breakdown_map[dataset] = (pred_time, forward, bvh, backward)
    return k_values, query_time_map, predicted_k, breakdown_map


def style_axes(ax, title: str | None = None) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.25)
    if title:
        ax.set_title(title, fontsize=12, fontweight="bold", color=COLORS["black"], pad=10)


def save_figure(fig, name: str) -> None:
    fig.savefig(OUT_DIR / name, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_bvh_instancing_diagram() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), facecolor="white")
    for ax in axes:
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis("off")

    ax = axes[0]
    ax.text(5, 9.5, "BVH Traversal Idea", ha="center", va="center", fontsize=13, fontweight="bold")
    ax.add_patch(Rectangle((1, 5.3), 7.2, 3.4, fill=False, lw=1.4, ec=COLORS["black"]))
    ax.text(1.1, 8.4, "Scene", fontsize=11, fontweight="bold")
    for xy, label in [((1.6, 6.0), "B2"), ((4.0, 7.2), "B5"), ((5.2, 6.0), "B3"), ((6.4, 7.8), "B1")]:
        ax.add_patch(Rectangle(xy, 1.6, 1.3, facecolor="#f4f7fb", ec=COLORS["gray"], lw=1.1))
        ax.text(xy[0] + 0.1, xy[1] + 0.9, label, fontsize=10)
    ax.annotate("Ray 1", xy=(6.9, 6.3), xytext=(5.8, 8.3), arrowprops=dict(arrowstyle="->", lw=1.5))
    ax.annotate("Ray 2", xy=(2.0, 6.1), xytext=(7.0, 9.0), arrowprops=dict(arrowstyle="->", lw=1.5))
    nodes = {"N1": (5.2, 3.8), "N2": (3.3, 2.6), "N3": (7.0, 2.6), "N4": (1.9, 1.2), "N5": (4.7, 1.2)}
    for name, (x, y) in nodes.items():
        ax.add_patch(FancyBboxPatch((x - 0.35, y - 0.28), 0.7, 0.56, boxstyle="round,pad=0.05", fc="white", ec=COLORS["black"]))
        ax.text(x, y, name, ha="center", va="center", fontsize=10)
    for a, b in [("N1", "N2"), ("N1", "N3"), ("N2", "N4"), ("N2", "N5")]:
        x1, y1 = nodes[a]
        x2, y2 = nodes[b]
        ax.plot([x1, x2], [y1 - 0.28, y2 + 0.28], color=COLORS["gray"], lw=1.1)
    ax.text(1.0, 3.6, "BVH", fontsize=12, color=COLORS["accent"], fontweight="bold")

    ax = axes[1]
    ax.text(5, 9.5, "Instancing: Local Models -> World Scene", ha="center", va="center", fontsize=13, fontweight="bold")
    ax.add_patch(Rectangle((1.0, 5.8), 3.0, 2.1, facecolor="#eef6ff", ec=COLORS["blue"], lw=1.4))
    ax.text(2.5, 7.5, "Model A", ha="center", fontsize=12, fontweight="bold")
    ax.text(2.5, 6.6, "Local coordinates", ha="center", fontsize=10)
    ax.add_patch(Rectangle((1.3, 2.0), 3.0, 2.1, facecolor="#eefaf0", ec=COLORS["green"], lw=1.4))
    ax.text(2.8, 3.7, "Model B", ha="center", fontsize=12, fontweight="bold")
    ax.text(2.8, 2.8, "Local coordinates", ha="center", fontsize=10)
    ax.add_patch(Rectangle((5.7, 3.0), 3.0, 4.2, facecolor="#fff6ea", ec=COLORS["orange"], lw=1.4))
    ax.text(7.2, 6.8, "Scene", ha="center", fontsize=12, fontweight="bold")
    ax.text(7.2, 6.0, "World coordinates", ha="center", fontsize=10)
    for y, label in [(6.2, "Transform #1"), (5.0, "Transform #2"), (3.8, "Transform #3")]:
        ax.add_patch(Circle((6.6, y), 0.12, color=COLORS["black"]))
        ax.text(7.0, y, label, fontsize=10, va="center")
    ax.add_patch(FancyArrowPatch((4.2, 6.7), (5.7, 6.2), arrowstyle="simple", mutation_scale=15, color=COLORS["blue"], alpha=0.8))
    ax.add_patch(FancyArrowPatch((4.4, 3.1), (5.7, 4.0), arrowstyle="simple", mutation_scale=15, color=COLORS["green"], alpha=0.8))

    ax = axes[2]
    ax.text(5, 9.5, "Traversal Graph", ha="center", va="center", fontsize=13, fontweight="bold")
    ax.add_patch(Rectangle((3.6, 6.8), 2.8, 1.7, facecolor="#f7f1ff", ec="#7b5ea7", lw=1.4))
    ax.text(5.0, 7.65, "IAS", ha="center", va="center", fontsize=13, fontweight="bold")
    gas_boxes = [("GAS #1", 1.2, 2.5, COLORS["blue"]), ("GAS #1", 4.2, 2.5, COLORS["blue"]), ("GAS #2", 7.0, 2.5, COLORS["green"])]
    for label, x, y, color in gas_boxes:
        ax.add_patch(Rectangle((x, y), 1.8, 1.4, facecolor="white", ec=color, lw=1.4))
        ax.text(x + 0.9, y + 0.7, label, ha="center", va="center", fontsize=11)
    for end, label in [((2.1, 3.9), "T1"), ((5.1, 3.9), "T2"), ((7.9, 3.9), "T3")]:
        ax.add_patch(FancyArrowPatch((5.0, 6.8), end, arrowstyle="->", mutation_scale=14, lw=1.2, color=COLORS["gray"]))
        ax.text((5.0 + end[0]) / 2, (6.8 + end[1]) / 2 + 0.15, label, fontsize=10, color=COLORS["gray"])

    fig.tight_layout()
    save_figure(fig, "bvh_instancing_redrawn.png")


def draw_point_query_diagram() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), facecolor="white")
    for ax in axes:
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis("off")
    axes[0].text(5, 9.2, "Query rectangles and points", ha="center", fontsize=13, fontweight="bold")
    axes[0].add_patch(Rectangle((1.0, 1.3), 7.2, 6.4, fill=False, ec=COLORS["gray"], lw=1.2, linestyle="--"))
    rects = [((2.0, 5.0), 3.2, 2.0, "r1"), ((4.6, 3.8), 2.3, 2.6, "r2"), ((2.2, 1.9), 2.8, 1.8, "r3")]
    for (x, y), w, h, label in rects:
        axes[0].add_patch(Rectangle((x, y), w, h, facecolor="#f8fafc", ec=COLORS["black"], lw=1.2))
        axes[0].text(x + 0.2, y + h - 0.4, label, fontsize=12)
    points = {"s1": (1.7, 5.9), "s2": (5.1, 6.0), "s3": (1.7, 3.4), "s4": (3.5, 2.7)}
    for label, (x, y) in points.items():
        axes[0].plot(x, y, "o", color=COLORS["black"])
        axes[0].text(x - 0.7, y - 0.35, label, fontsize=12)
    axes[0].legend([], frameon=False)

    axes[1].text(5, 9.2, "Cast short rays and collect hits", ha="center", fontsize=13, fontweight="bold")
    axes[1].add_patch(Rectangle((1.0, 1.3), 7.2, 6.4, fill=False, ec=COLORS["gray"], lw=1.2, linestyle="--"))
    for (x, y), w, h, label in rects:
        axes[1].add_patch(Rectangle((x, y), w, h, facecolor="#f8fafc", ec=COLORS["black"], lw=1.2))
        axes[1].text(x + 0.2, y + h - 0.4, label, fontsize=12)
    ray_specs = {
        "s1": ((1.7, 5.9), (2.7, 5.9), COLORS["light_gray"], "False positive"),
        "s2": ((5.1, 6.0), (6.1, 6.0), COLORS["black"], "Hit"),
        "s3": ((1.7, 3.4), (2.7, 3.4), "#b0b7c3", "Miss"),
        "s4": ((3.5, 2.7), (4.5, 2.7), COLORS["black"], "Hit"),
    }
    for label, (start, end, color, _) in ray_specs.items():
        axes[1].plot(start[0], start[1], "o", color=color)
        axes[1].annotate("", xy=end, xytext=start, arrowprops=dict(arrowstyle="->", lw=1.5, color=color))
        axes[1].text(start[0] - 0.7, start[1] - 0.35, label, fontsize=12)
    fig.tight_layout()
    save_figure(fig, "point_query_redrawn.png")


def draw_intersects_diagram() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), facecolor="white")
    titles = [
        "Case A: diagonal of r2 intersects r1",
        "Case B: anti-diagonal of r1 intersects r2",
        "Case C: both tests report intersection",
    ]
    for ax, title in zip(axes, titles):
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis("off")
        ax.text(5, 9.1, title, ha="center", fontsize=11, fontweight="bold")

    # A
    axes[0].add_patch(Rectangle((1.2, 3.7), 5.8, 3.2, facecolor="#f8fafc", ec=COLORS["black"]))
    axes[0].add_patch(Rectangle((5.0, 2.4), 3.6, 3.1, facecolor="#d9dde3", ec=COLORS["gray"]))
    axes[0].annotate("", xy=(8.6, 2.4), xytext=(5.0, 5.5), arrowprops=dict(arrowstyle="->", lw=1.3))
    axes[0].text(1.4, 6.5, "r1", fontsize=12)
    axes[0].text(7.8, 5.1, "r2", fontsize=12)
    # B
    axes[1].add_patch(Rectangle((1.2, 3.5), 5.6, 3.0, facecolor="#f8fafc", ec=COLORS["black"]))
    axes[1].add_patch(Rectangle((5.4, 4.2), 3.2, 3.1, facecolor="#d9dde3", ec=COLORS["gray"]))
    axes[1].annotate("", xy=(6.8, 6.3), xytext=(1.2, 2.3), arrowprops=dict(arrowstyle="->", lw=1.3))
    axes[1].text(1.4, 6.1, "r1", fontsize=12)
    axes[1].text(7.9, 7.0, "r2", fontsize=12)
    # C
    axes[2].add_patch(Rectangle((1.5, 3.4), 5.6, 3.3, facecolor="#f8fafc", ec=COLORS["black"]))
    axes[2].add_patch(Rectangle((3.0, 2.4), 4.2, 3.2, facecolor="#d9dde3", ec=COLORS["gray"]))
    axes[2].annotate("", xy=(7.1, 2.4), xytext=(3.0, 5.6), arrowprops=dict(arrowstyle="->", lw=1.2))
    axes[2].annotate("", xy=(7.2, 6.7), xytext=(1.5, 2.5), arrowprops=dict(arrowstyle="->", lw=1.2))
    axes[2].text(1.7, 6.2, "r1", fontsize=12)
    axes[2].text(3.2, 2.8, "r2", fontsize=12)
    fig.tight_layout()
    save_figure(fig, "range_intersects_redrawn.png")


def draw_ray_multicast_diagram() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), facecolor="white")
    for ax in axes:
        ax.set_xlim(0, 12)
        ax.set_ylim(0, 10)
        ax.axis("off")
    axes[0].text(6, 9.2, "Single-ray execution can be imbalanced", ha="center", fontsize=13, fontweight="bold")
    axes[0].add_patch(Rectangle((1.0, 1.2), 10.0, 7.0, fill=False, ec=COLORS["gray"], linestyle="--"))
    for offset in [2.5, 5.2, 7.7]:
        axes[0].add_patch(Rectangle((offset, offset / 2 + 1.5), 1.9, 1.9, facecolor="#d9dde3", ec=COLORS["gray"]))
    axes[0].annotate("", xy=(9.4, 2.8), xytext=(1.6, 7.4), arrowprops=dict(arrowstyle="->", lw=1.5, color=COLORS["black"]))
    axes[0].text(1.2, 7.8, "Thread #1 handles all intersections", fontsize=11, color=COLORS["red"])
    axes[0].text(1.2, 0.5, "One ray traverses a dense region and becomes the bottleneck", fontsize=10, color=COLORS["gray"])

    axes[1].text(6, 9.2, "Ray Multicast splits work across sub-spaces", ha="center", fontsize=13, fontweight="bold")
    for i, x0 in enumerate([0.8, 4.2, 7.6], start=1):
        axes[1].add_patch(Rectangle((x0, 1.4), 2.8, 5.8, fill=False, ec=COLORS["gray"], linestyle="--"))
        axes[1].add_patch(Rectangle((x0 + 0.6, 3.0), 1.5, 1.8, facecolor="#d9dde3", ec=COLORS["gray"]))
        axes[1].annotate("", xy=(x0 + 2.1, 2.5), xytext=(x0 + 0.5, 6.4), arrowprops=dict(arrowstyle="->", lw=1.3))
        axes[1].text(x0 + 0.3, 7.6, f"Sub-space {i}", fontsize=10, fontweight="bold")
        axes[1].text(x0 + 0.3, 0.7, f"Thread #{i}", fontsize=10, color=COLORS["accent"])
    axes[1].text(1.0, 0.2, "The original workload is duplicated into multiple offset rays, reducing per-thread work.", fontsize=10, color=COLORS["gray"])
    fig.tight_layout()
    save_figure(fig, "ray_multicast_redrawn.png")


def draw_point_query_chart() -> None:
    methods = [
        ("cuspatial", "cuSpatial"),
        ("pargeo", "ParGeo"),
        ("cgal", "CGAL"),
        ("rtree", "Boost"),
        ("lbvh", "LBVH"),
        ("rtspatial", "RTSpatial"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1.35, 1]}, facecolor="white")

    query_time_data = {}
    for key, label in methods:
        _, q = load_times(LOG_ROOT / "point-contains_queries_100000" / key, DATASETS)
        query_time_data[label] = q

    x = np.arange(len(DATASET_LABELS))
    width = 0.12
    for idx, (_, label) in enumerate(methods):
        axes[0].bar(
            x + (idx - 2.5) * width,
            query_time_data[label],
            width=width,
            label=label,
            color=METHOD_COLORS[label],
            edgecolor="black",
            linewidth=0.5,
        )
    style_axes(axes[0], "Reported point-query performance")
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Query time (ms)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(DATASET_LABELS, rotation=0)
    axes[0].legend(ncol=3, fontsize=9, frameon=False, loc="upper left")

    query_sizes = (50000, 100000, 200000, 400000, 800000)
    dataset = "parks.bz2.wkt.log"
    labels = [f"{n//1000}K" for n in query_sizes]
    for _, label in methods:
        key = label.lower() if label != "Boost" else "rtree"
    key_map = {"cuSpatial": "cuspatial", "ParGeo": "pargeo", "CGAL": "cgal", "Boost": "rtree", "LBVH": "lbvh", "RTSpatial": "rtspatial"}
    for label in key_map:
        _, q = load_times_vary_size(LOG_ROOT, query_sizes, key_map[label], dataset)
        axes[1].plot(labels, q, marker="o", lw=1.8, label=label, color=METHOD_COLORS[label])
    style_axes(axes[1], "Reported trend on OSMParks")
    axes[1].set_yscale("log")
    axes[1].set_ylabel("Query time (ms)")
    axes[1].legend(ncol=2, fontsize=9, frameon=False, loc="upper left")

    fig.tight_layout()
    save_figure(fig, "point_query_reported_redrawn.png")


def draw_range_intersects_chart() -> None:
    methods = [("glin", "GLIN"), ("rtree", "Boost"), ("lbvh", "LBVH"), ("rtspatial", "RTSpatial")]
    selectivities = [("0.0001", "0.01%"), ("0.001", "0.1%"), ("0.01", "1.0%")]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.1), facecolor="white")
    for ax, (sel, title) in zip(axes, selectivities):
        data = {}
        for key, label in methods:
            _, q = load_times(LOG_ROOT / f"range-intersects_select_{sel}_queries_10000" / key, DATASETS)
            data[label] = q
        x = np.arange(len(DATASET_LABELS))
        width = 0.18
        for idx, (_, label) in enumerate(methods):
            ax.bar(
                x + (idx - 1.5) * width,
                data[label],
                width=width,
                label=label,
                color=METHOD_COLORS[label],
                edgecolor="black",
                linewidth=0.5,
            )
        style_axes(ax, f"Selectivity = {title}")
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(DATASET_LABELS, rotation=20)
        if ax is axes[0]:
            ax.set_ylabel("Query time (ms)")
            ax.legend(ncol=2, fontsize=9, frameon=False, loc="upper left")
    fig.tight_layout()
    save_figure(fig, "range_intersects_reported_redrawn.png")


def draw_parallelism_chart() -> None:
    prefix = LOG_ROOT / "ray_duplication_range-intersects_select_0.001_queries_50000" / "rtspatial-vary-parallelism"
    k_values, query_time_map, predicted_k, breakdown_map = load_parallelism_data(prefix, DATASETS)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1.25, 1]}, facecolor="white")
    ax = axes[0]
    for idx, dataset in enumerate(DATASETS):
        label = DATASET_LABELS[idx]
        ax.plot(k_values, query_time_map[dataset], marker="o", lw=1.7, label=label)
        pred = predicted_k[idx]
        if pred in k_values:
            y = query_time_map[dataset][k_values.index(pred)]
            ax.scatter([pred], [y], s=80, marker="*", color="gold", edgecolors="black", zorder=5)
    style_axes(ax, "Reported effect of Ray Multicast")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(k_values)
    ax.get_xaxis().set_major_formatter(plt.ScalarFormatter())
    ax.set_xlabel("Parallel rays per query (k)")
    ax.set_ylabel("Query time (ms)")
    ax.legend(ncol=2, fontsize=8, frameon=False, loc="upper left")

    ax = axes[1]
    order = ["Prediction", "Forward", "BVH", "Backward"]
    stacked = np.array([breakdown_map[d] for d in DATASETS], dtype=float)
    stacked = stacked / stacked.sum(axis=1, keepdims=True) * 100.0
    bottoms = np.zeros(len(DATASETS))
    colors = [COLORS["orange"], COLORS["blue"], COLORS["teal"], COLORS["red"]]
    for idx, phase in enumerate(order):
        ax.bar(DATASET_LABELS, stacked[:, idx], bottom=bottoms, label=phase, color=colors[idx], edgecolor="white")
        bottoms += stacked[:, idx]
    style_axes(ax, "Time breakdown at predicted k")
    ax.set_ylabel("Time percentage (%)")
    ax.legend(ncol=2, fontsize=9, frameon=False, loc="upper left")
    fig.tight_layout()
    save_figure(fig, "parallelism_reported_redrawn.png")


def draw_update_chart() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), gridspec_kw={"width_ratios": [1.35, 1, 1]}, facecolor="white")

    methods = [("rtree", "Boost"), ("glin", "GLIN"), ("lbvh", "LBVH"), ("rtspatial", "RTSpatial")]
    x = np.arange(len(DATASET_LABELS))
    width = 0.18
    for idx, (key, label) in enumerate(methods):
        load, _ = load_times(LOG_ROOT / "range-contains_queries_100000" / key, DATASETS)
        axes[0].bar(
            x + (idx - 1.5) * width,
            load,
            width=width,
            label=label,
            color=METHOD_COLORS[label],
            edgecolor="black",
            linewidth=0.5,
        )
    style_axes(axes[0], "Reported index construction cost")
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Time (ms)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(DATASET_LABELS, rotation=20)
    axes[0].legend(ncol=2, fontsize=9, frameon=False, loc="upper left")

    batch_sizes = (1000, 10000, 100000, 1000000)
    insert_tp = load_update_throughput(LOG_ROOT, "insertion", "uniform_n_50000000.wkt.log", batch_sizes)
    delete_tp = load_update_throughput(LOG_ROOT, "deletion", "uniform_n_50000000.wkt.log", batch_sizes)
    bx = np.arange(len(batch_sizes))
    axes[1].bar(bx - 0.18, insert_tp, width=0.36, label="Insertion", color=COLORS["blue"], edgecolor="black")
    axes[1].bar(bx + 0.18, delete_tp, width=0.36, label="Deletion", color=COLORS["red"], edgecolor="black")
    style_axes(axes[1], "Reported batch-update throughput")
    axes[1].set_yscale("log")
    axes[1].set_ylabel("M rectangles / sec")
    axes[1].set_xticks(bx)
    axes[1].set_xticklabels(["1K", "10K", "100K", "1M"])
    axes[1].legend(frameon=False, fontsize=9, loc="upper left")

    ratios = ("0.0002", "0.002", "0.02", "0.2")
    ratio_labels = ["0.02%", "0.2%", "2.0%", "20.0%"]
    dataset = "parks.bz2.wkt.log"
    point = load_update_slowdown(LOG_ROOT, "point-contains", dataset, 100000, ratios)
    contains = load_update_slowdown(LOG_ROOT, "range-contains", dataset, 100000, ratios)
    intersects = load_update_slowdown(LOG_ROOT, "range-intersects", dataset, 10000, ratios)
    bx = np.arange(len(ratios))
    axes[2].bar(bx - 0.22, point, width=0.22, label="Point", color=COLORS["blue"], edgecolor="black")
    axes[2].bar(bx, contains, width=0.22, label="Range contains", color=COLORS["gray"], edgecolor="black")
    axes[2].bar(bx + 0.22, intersects, width=0.22, label="Range intersects", color=COLORS["black"], edgecolor="black")
    style_axes(axes[2], "Reported slowdown after updates")
    axes[2].set_ylabel("Slowdown")
    axes[2].set_xticks(bx)
    axes[2].set_xticklabels(ratio_labels)
    axes[2].legend(frameon=False, fontsize=8, loc="upper left")

    fig.tight_layout()
    save_figure(fig, "update_reported_redrawn.png")


def draw_pip_chart() -> None:
    methods = [("cuspatial", "cuSpatial"), ("rayjoin", "RayJoin"), ("rtspatial", "RTSpatial")]
    loaders = {"cuspatial": load_times, "rayjoin": load_rayjoin_times, "rtspatial": load_times}
    total_time = {}
    for key, label in methods:
        load, q = loaders[key](LOG_ROOT / "pip_queries_100000" / key, DATASETS_PIP)
        total_time[label] = load + q

    fig, ax = plt.subplots(figsize=(8.2, 4.2), facecolor="white")
    x = np.arange(len(DATASET_LABELS_PIP))
    width = 0.22
    for idx, (_, label) in enumerate(methods):
        ax.bar(
            x + (idx - 1) * width,
            total_time[label],
            width=width,
            label=label,
            color=METHOD_COLORS[label],
            edgecolor="black",
            linewidth=0.5,
        )
    style_axes(ax, "Reported end-to-end PIP performance")
    ax.set_yscale("log")
    ax.set_ylabel("Time (ms)")
    ax.set_xticks(x)
    ax.set_xticklabels(DATASET_LABELS_PIP)
    ax.legend(frameon=False, ncol=3, fontsize=9, loc="upper left")
    fig.tight_layout()
    save_figure(fig, "pip_reported_redrawn.png")


def main() -> None:
    ensure_out_dir()
    draw_bvh_instancing_diagram()
    draw_point_query_diagram()
    draw_intersects_diagram()
    draw_ray_multicast_diagram()
    draw_point_query_chart()
    draw_range_intersects_chart()
    draw_parallelism_chart()
    draw_update_chart()
    draw_pip_chart()
    for path in sorted(OUT_DIR.iterdir()):
        print(path)


if __name__ == "__main__":
    main()
