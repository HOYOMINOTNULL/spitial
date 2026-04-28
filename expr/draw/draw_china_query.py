import os
import re
import sys

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import hatches


china_datasets = (
    "CHN_ADM1_simplified.wkt.log",
    "CHN_ADM2_simplified.wkt.log",
    "CHN_ADM1.wkt.log",
    "CHN_ADM2.wkt.log",
)
china_dataset_labels = (
    "CHN_ADM1_S",
    "CHN_ADM2_S",
    "CHN_ADM1",
    "CHN_ADM2",
)


def get_running_time(prefix, datasets):
    loading_time = []
    query_time = []
    for dataset in datasets:
        path = os.path.join(prefix, dataset)
        with open(path, "r", encoding="utf-8", errors="ignore") as fi:
            for line in fi:
                m = re.search(r"Loading Time (.*) ms$", line)
                if m is not None:
                    loading_time.append(float(m.groups()[0]))
                m = re.search(r"Query Time (.*) ms$", line)
                if m is not None:
                    query_time.append(float(m.groups()[0]))
    return np.asarray(loading_time), np.asarray(query_time)


def is_available(base_dir, index_type, datasets):
    for dataset in datasets:
        path = os.path.join(base_dir, index_type, dataset)
        if not os.path.exists(path):
            return False
    return True


def get_available_index_types(base_dir, candidates, datasets):
    return [item for item in candidates if is_available(base_dir, item, datasets)]


def apply_bar_hatches(ax):
    bars = [thing for thing in ax.containers if isinstance(thing, matplotlib.container.BarContainer)]
    for i, bar in zip(range(len(bars)), bars):
        for patch in bar:
            patch.set_hatch(hatches[i % len(hatches)])


def china_cmap(n):
    cmap = plt.get_cmap("gist_gray")
    colors = list(cmap(np.linspace(0, 1, max(n + 2, 4)))[::-1])
    if len(colors) > n:
        colors = colors[:n]
    return colors


def draw_point_query(prefix):
    base_dir = os.path.join(prefix, "point-contains_queries_100000")
    index_types = get_available_index_types(
        base_dir,
        ("cuspatial", "pargeo", "cgal", "rtree", "lbvh", "rtspatial"),
        china_datasets,
    )
    if not index_types:
        print("No China point query logs found, skip drawing point query figure.")
        return

    label_map = {
        "cuspatial": "cuSpatial",
        "pargeo": "ParGeo",
        "cgal": "CGAL",
        "rtree": "Boost",
        "lbvh": "LBVH",
        "rtspatial": "RTSpatial",
    }

    plt.rcParams.update({"font.size": 12})
    fig, ax = plt.subplots(nrows=1, ncols=1, figsize=(9, 4.2))
    query_time = {}

    for index_type in index_types:
        _, q = get_running_time(os.path.join(base_dir, index_type), china_datasets)
        query_time[label_map[index_type]] = q

    df = pd.DataFrame.from_dict(query_time)
    colors = china_cmap(len(index_types))
    df.plot(kind="bar", width=0.8, ax=ax, color=colors, edgecolor="black")
    apply_bar_hatches(ax)

    loc = [x for x in range(len(china_dataset_labels))]
    ax.set_xticks(loc, china_dataset_labels, rotation=0)
    ax.set_xlabel("China datasets (100K point queries)")
    ax.set_ylabel("Query Time (ms)")
    ax.set_yscale("log")
    ax.margins(y=0.25)
    ax.legend(loc="upper left", ncol=3, frameon=False, columnspacing=1)
    fig.tight_layout(pad=0.2)
    fig.savefig("china_point_query.pdf", format="pdf", bbox_inches="tight")


def draw_range_contains_query(prefix):
    base_dir = os.path.join(prefix, "range-contains_queries_100000")
    index_types = get_available_index_types(
        base_dir,
        ("glin", "rtree", "lbvh", "rtspatial"),
        china_datasets,
    )
    if not index_types:
        print("No China range-contains logs found, skip drawing range-contains figure.")
        return

    label_map = {
        "glin": "GLIN",
        "rtree": "Boost",
        "lbvh": "LBVH",
        "rtspatial": "RTSpatial",
    }

    plt.rcParams.update({"font.size": 12})
    fig, ax = plt.subplots(nrows=1, ncols=1, figsize=(9, 4.2))
    query_time = {}

    for index_type in index_types:
        _, q = get_running_time(os.path.join(base_dir, index_type), china_datasets)
        query_time[label_map[index_type]] = q

    df = pd.DataFrame.from_dict(query_time)
    colors = china_cmap(len(index_types))
    df.plot(kind="bar", width=0.8, ax=ax, color=colors, edgecolor="black")
    apply_bar_hatches(ax)

    loc = [x for x in range(len(china_dataset_labels))]
    ax.set_xticks(loc, china_dataset_labels, rotation=0)
    ax.set_xlabel("China datasets (100K range-contains queries)")
    ax.set_ylabel("Query Time (ms)")
    ax.set_yscale("log")
    ax.margins(y=0.25)
    ax.legend(loc="upper left", ncol=2, frameon=False, columnspacing=1.2)
    fig.tight_layout(pad=0.2)
    fig.savefig("china_range_contains_query.pdf", format="pdf", bbox_inches="tight")


def draw_range_intersects_query(prefix):
    candidates = ("glin", "rtree", "lbvh", "rtspatial")
    label_map = {
        "glin": "GLIN",
        "rtree": "Boost",
        "lbvh": "LBVH",
        "rtspatial": "RTSpatial",
    }
    selectivities = ("0.0001", "0.001", "0.01")

    available_any = False
    plt.rcParams.update({"font.size": 12})
    fig, axes = plt.subplots(nrows=1, ncols=3, figsize=(14, 4.2))

    for idx, selectivity in enumerate(selectivities):
        base_dir = os.path.join(prefix, f"range-intersects_select_{selectivity}_queries_10000")
        index_types = get_available_index_types(base_dir, candidates, china_datasets)
        ax = axes[idx]
        if not index_types:
            ax.axis("off")
            continue
        available_any = True
        query_time = {}
        for index_type in index_types:
            _, q = get_running_time(os.path.join(base_dir, index_type), china_datasets)
            query_time[label_map[index_type]] = q

        df = pd.DataFrame.from_dict(query_time)
        colors = china_cmap(len(index_types))
        df.plot(kind="bar", width=0.8, ax=ax, color=colors, edgecolor="black")
        apply_bar_hatches(ax)

        loc = [x for x in range(len(china_dataset_labels))]
        ax.set_xticks(loc, china_dataset_labels, rotation=10)
        ax.set_title(f"Selectivity = {float(selectivity) * 100:.02f}%")
        ax.set_ylabel("Query Time (ms)")
        ax.set_yscale("log")
        ax.margins(y=0.2)
        ax.legend(loc="upper left", ncol=2, frameon=False, fontsize=10)

    if not available_any:
        print("No China range-intersects logs found, skip drawing range-intersects figure.")
        plt.close(fig)
        return

    fig.tight_layout(pad=0.3)
    fig.savefig("china_range_intersects_query.pdf", format="pdf", bbox_inches="tight")


if __name__ == "__main__":
    logs_dir = sys.argv[1]
    draw_point_query(logs_dir)
    draw_range_contains_query(logs_dir)
    draw_range_intersects_query(logs_dir)
