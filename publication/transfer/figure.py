"""Generate a figure exclusively from committed aggregate measurements."""

import json
from pathlib import Path
import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt

root = Path(__file__).parent
data = json.loads((root / "results.json").read_text())["totals"]
keys = ["received", "count", "blanket", "scoped"]
labels = ["As received", "Count by key", "Hold entire packet", "Hold changed keys"]
mpl.rcParams.update({"font.size": 10, "pdf.fonttype": 42, "svg.fonttype": "none"})
fig, axs = plt.subplots(1, 2, figsize=(8.5, 3.25))
fig.subplots_adjust(left=0.21, right=0.96, bottom=0.22, top=0.76, wspace=0.19)
for ax, (key, title, limit, colour) in zip(
    axs,
    [
        ("spurious_paths", "A    Unsupported paths credited", 84, "#ad482a"),
        ("retained", "B    Valid paths retained", 222, "#007566"),
    ],
):
    vals = [data[k][key] for k in keys]
    rect = ax.barh(range(4), vals, height=0.54, color=colour)
    ax.bar_label(rect, padding=4, fontsize=10)
    ax.set_yticks(range(4), labels if ax == axs[0] else [""] * 4)
    ax.invert_yaxis()
    ax.set_xlim(0, limit)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    ax.grid(axis="x", alpha=0.18)
    ax.set_axisbelow(True)
fig.text(
    0.03,
    0.915,
    "When corrections disappear during transfer",
    weight="bold",
    fontsize=15,
    color="#19304B",
)
fig.text(
    0.03,
    0.055,
    "144 constructed transfers   /   204 valid source paths   /   Counts describe the challenge design only.",
    fontsize=9,
)
for ext in ["pdf", "png"]:
    fig.savefig(
        root / ("figure." + ext),
        dpi=240,
        metadata={"CreationDate": None} if ext == "pdf" else {},
    )
