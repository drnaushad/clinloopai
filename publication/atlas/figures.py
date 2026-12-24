"""Render static synthetic results without model or patient access."""

import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from matplotlib.patches import Patch

root = Path(__file__).parent


def read(name):
    return json.loads((root / (name + ".json")).read_text())


plt.rcParams.update(
    {
        "font.size": 10,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)
fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
fig.subplots_adjust(left=0.15, right=0.98, bottom=0.26, top=0.73, wspace=0.72)
fig.text(
    0.03,
    0.92,
    "Synthetic stress tests  |  Version history and bilingual scope",
    fontsize=16,
    weight="bold",
)
navy, green, red = "#213C5C", "#087969", "#B43E35"
a = axes[0]
a.set_title("A    Unsupported full support", loc="left", weight="bold")
m = read("scale")["first"]["counts"]
for i, k in enumerate(["current", "union", "window"]):
    v = m[k].get("fp", 0)
    a.barh(i, v / 80000, color=red, height=0.54)
    a.text(v / 80000 + 0.025, i, f"{v:,}", va="center", fontsize=9)
a.set_yticks(range(3), ["Current version", "Historical union", "Time window"])
a.set_xlim(0, 1.26)
a.set_xticks([0, 0.5, 1])
a.xaxis.set_major_formatter(PercentFormatter(1))
a.set_xlabel("Among 80,000 incomplete scripted histories")
b = axes[1]
b.set_title("B    Original referral reader", loc="left", weight="bold")
for lang, label, c, shift in [
    ("en", "English", navy, 0.16),
    ("ko", "Korean", green, -0.16),
]:
    vals = read("bilingual")["metrics"][lang]
    b.barh(
        [i + shift for i in range(3)],
        [vals[x] for x in ("f1", "recall", "precision")],
        height=0.29,
        color=c,
        label=label,
    )
b.set_yticks(range(3), ["F1", "Recall", "Precision"])
b.set_xlim(0, 1)
b.legend(loc="lower center", bbox_to_anchor=(0.5, -0.38), ncol=2, frameon=False)
fig.text(
    0.03,
    0.045,
    "Different tasks and denominators. Ten history patterns and eight paired referral forms. No patient outcomes.",
    color=navy,
)
fig.savefig(root / "figure1.pdf", metadata=dict(CreationDate=None))
plt.close(fig)
data = read("comparison")
fig, ax = plt.subplots(figsize=(9, 7.5))
fig.subplots_adjust(left=0.26, right=0.93, bottom=0.17, top=0.83)
fig.text(
    0.04,
    0.93,
    "Exact referral-line selection  |  Four translated pairs",
    fontsize=16,
    weight="bold",
)
fig.text(
    0.04,
    0.88,
    "Each reader saw the same eight fictional reports. A wrong positive line may count as both FP and FN.",
)
for j, (key, c) in enumerate(zip(["tp", "fp", "fn"], [green, red, navy])):
    ax.barh(
        [i + 0.23 * (j - 1) for i in range(len(data))],
        [v["metrics"]["all"][key] for v in data.values()],
        color=c,
        height=0.205,
        label=key.upper(),
    )
ax.set_yticks(range(len(data)), ["Scoped rules", *list(data)[1:]])
ax.invert_yaxis()
ax.set_xticks(range(7))
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.055), ncol=3, frameon=False)
fig.text(
    0.04,
    0.035,
    "Pinned models in execution order. Exploratory counts only. No clinical ranking.",
    color=navy,
)
fig.savefig(root / "figure2.pdf", metadata=dict(CreationDate=None))
