"""Render timing medians and across-input ranges for fictional event streams."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .report import ROOT, summarize
import json

rows = summarize()
cells = json.loads((ROOT / "benchmarks.json").read_text())["cells"]
fig, (a, b) = plt.subplots(
    1, 2, figsize=(12, 5.8), gridspec_kw={"width_ratios": [1.32, 1]}
)
fig.subplots_adjust(top=0.73, bottom=0.24, left=0.09, right=0.97, wspace=0.31)
fig.text(
    0.04,
    0.91,
    "Version-aware support after every fictional event",
    fontsize=18,
    weight="bold",
)
fig.text(
    0.04,
    0.84,
    "Same sorted target IDs at every step. Lower times are better. Single-process synthetic replay.",
    fontsize=11,
)
for i, (key, label, color) in enumerate(
    [
        ("IndexedGraph", "Prior graph", "#787480"),
        ("FastTables", "Prior tables", "#C57834"),
        ("OrderedTables", "Matched tables", "#2B4A80"),
        ("FrontierGraph", "New graph", "#008776"),
    ]
):
    x = [j + (i - 1.5) * 0.18 for j in range(3)]
    y = [r["stream"]["ms"][key] for r in rows[:3]]
    a.bar(x, y, width=0.17, color=color, label=label)
    for xx, r in zip(x, rows):
        times = [s["stream"]["ms"][key] for s in cells if s["targets"] == r["label"]]
        a.plot([xx, xx], [min(times), max(times)], lw=1.3, color="#262532")
    b.bar(
        [j + (i - 1.5) * 0.18 for j in range(2)],
        [r["stream"]["ms"][key] for r in rows[3:]],
        width=0.17,
        color=color,
    )
for ax in (a, b):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylabel("Total stream time (ms)")
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.18)
a.set_title("A    Many targets", weight="bold", loc="left")
a.set_xticks([0, 1, 2], ["768 targets", "1,536 targets", "3,072 targets"])
b.set_title("B    One target, 1,024 paths", weight="bold", loc="left")
b.set_xticks([0, 1], ["Valid alternatives", "No valid chain"])
fig.legend(
    *a.get_legend_handles_labels(),
    ncol=4,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.07),
    frameon=False
)
fig.text(
    0.04,
    0.035,
    "Eight timed runs per input. A shows the median and range of three input medians per size. B uses one input per condition.",
    fontsize=9,
)
fig.savefig(ROOT / "timing.pdf", metadata={"CreationDate": None})
