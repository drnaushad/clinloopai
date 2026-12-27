"""Reproduce the comparison from unrounded secondary measurements."""

from pathlib import Path
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).parent
rows = json.loads((root / "secondary.json").read_text())["cells"]
fig, axes = plt.subplots(
    1, 2, figsize=(11, 5.4), gridspec_kw=dict(width_ratios=[1.6, 1])
)
fig.subplots_adjust(top=0.73, bottom=0.23, left=0.18, right=0.96, wspace=0.24)
fig.text(
    0.035,
    0.92,
    "What makes a version-aware evidence graph faster?",
    weight="bold",
    size=17,
)
fig.text(
    0.035,
    0.847,
    "Synthetic replay   /   Identical ordered target lists returned after each update   /   8 timed runs per engine",
)
names = [
    "12 targets",
    "96 targets",
    "384 targets",
    "512 paths · valid alternatives",
    "512 paths · no match",
]
for i, ax in enumerate(axes):
    for j, (engine, label, color) in enumerate(
        [
            ("Cached", "Prior graph", "#837e88"),
            ("Tables", "Original tables", "#bd6230"),
            ("FastTables", "Matched tables", "#345184"),
            ("IndexedGraph", "Indexed graph", "#007564"),
        ]
    ):
        vals = [
            (
                r["times"]["stream"]["median"][engine]
                if not i
                else r["peak_python_bytes"][engine] / 1024
            )
            for r in rows
        ]
        y = [k + (j - 1.5) * 0.16 for k in range(len(rows))]
        if not i:
            for r, h in zip(rows, y):
                samples = r["times"]["stream"]["samples_ms"][engine]
                ax.plot([min(samples), max(samples)], [h, h], color=color, lw=1.4)
        ax.scatter(
            vals,
            y,
            color=color,
            s=27,
            marker="s" if engine == "IndexedGraph" else "o",
            label=label,
            zorder=3,
        )
    ax.set_yticks(range(5), names if not i else [""] * 5, fontsize=9)
    ax.invert_yaxis()
    ax.spines[["left", "top", "right"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", alpha=0.2)
    ax.set_title(
        ["A   Stream time, ms (log scale)", "B   Peak Python heap, KiB"][i],
        loc="left",
        fontsize=11,
        weight="bold",
    )
axes[0].set_xscale("log")
axes[0].set_xticks(
    [0.3, 1, 3, 10, 30, 100, 300], ["0.3", "1", "3", "10", "30", "100", "300"]
)
axes[1].set_xlim(0, 2600)
axes[1].set_xticks([0, 1000, 2000])
fig.legend(
    *axes[0].get_legend_handles_labels(),
    loc="lower center",
    bbox_to_anchor=(0.5, 0.065),
    ncol=4,
    frameon=False
)
fig.text(
    0.035,
    0.035,
    "Time shows the median and full range. Heap was traced separately during ingestion and a final query. No clinical outcome was measured.",
    fontsize=9,
)
fig.savefig(root / "comparison.pdf", metadata={"CreationDate": None})
