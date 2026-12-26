import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).parent
d = json.loads((root / "outcomes.json").read_text())
m = d["metrics"]
names = list(d["paired_f1"])[1:]
blue = "#125D8D"
orange = "#C35624"
fig, (a, b) = plt.subplots(
    1, 2, figsize=(12, 7), gridspec_kw={"width_ratios": [1.05, 1]}
)
fig.subplots_adjust(left=0.16, top=0.78, bottom=0.19, right=0.96, wspace=0.53)
fig.text(
    0.04,
    0.93,
    "What changes when evidence is revised or retrieved?",
    weight="bold",
    fontsize=18,
)
fig.text(
    0.04,
    0.875,
    "Different synthetic endpoints. No clinical performance estimate.",
    fontsize=12,
)
a.set_title("A   Referral-line selection", loc="left", weight="bold", pad=18)
for i, name in enumerate(names):
    x, y = [m[k + "/" + name]["all"]["f1"] for k in ["direct", "retrieval"]]
    a.plot([x, y], [i, i], color="0.75", lw=2)
    a.scatter(x, i, c=blue, s=46, label="Direct" if not i else None, zorder=3)
    a.scatter(
        y,
        i,
        facecolor="none",
        edgecolor=orange,
        s=85,
        label="Retrieval" if not i else None,
        zorder=4,
        lw=1.7,
    )
a.axvline(m["candidate"]["all"]["f1"], ls=":", color="#304451", label="Candidate rules")
a.set_yticks(range(len(names)), names, fontsize=9)
a.invert_yaxis()
a.set_xlim(-0.03, 1.03)
a.set_xlabel("F1 over 12 translation pairs")
a.legend(
    loc="upper center", bbox_to_anchor=(0.5, -0.135), ncol=3, frameon=False, fontsize=8
)
b.set_title("B   Unsupported full support", loc="left", weight="bold", pad=18)
rows = json.loads((root / "graph.json").read_text())["metrics"]
for i, v in enumerate(rows.values()):
    n = v.get("fp", 0)
    b.barh(i, n, color=orange, height=0.43)
    b.text(n + 30, i, str(n), va="center", fontsize=10)
b.set_yticks(
    range(5),
    ["Time window", "Historical union", "Current action", "Full join", "Witness graph"],
    fontsize=9,
)
b.invert_yaxis()
b.set_xlim(0, 2060)
b.set_xlabel("Count among 1,760 incomplete trajectories")
for ax in (a, b):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
fig.text(
    0.04,
    0.028,
    "Model order follows local execution. The structured experiment repeats 25 scripted perturbations across 20 domain labels and four variants.",
    fontsize=9,
)
fig.savefig(root / "comparison.pdf", metadata={"CreationDate": None})
