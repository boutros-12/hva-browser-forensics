import json, csv, sys, collections, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
R = json.load(open(sys.argv[1])); V = list(csv.DictReader(open(sys.argv[2]))); OUT = sys.argv[3]
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888", "axes.labelcolor": "#222", "xtick.color": "#444", "ytick.color": "#444"})
COL = {"human": "#257de0", "playwright": "#f47230", "browser-use": "#00b894"}
NAME = {"human": "Human (n=3)", "playwright": "Playwright script (n=10)", "browser-use": "browser-use LLM agent (n=10)"}
ORDER = ["human", "playwright", "browser-use"]

# Fig 2: share of navigation visits by History signature
cats = [("API nav.\n(FROM_API)", lambda r: "FROM_API" in r["quals"]),
        ("Address bar\n(FROM_ADDR._BAR)", lambda r: "FROM_ADDRESS_BAR" in r["quals"]),
        ("Link click\n(LINK)", lambda r: r["core"] == "LINK" and "FROM_API" not in r["quals"]),
        ("Form submit\n(FORM_SUBMIT)", lambda r: r["core"] == "FORM_SUBMIT" and "FROM_API" not in r["quals"])]
fig, ax = plt.subplots(figsize=(3.4, 2.6))
import numpy as np
x = np.arange(len(cats)); w = 0.26
for i, a in enumerate(ORDER):
    rows = [r for r in V if r["actor"] == a]; n = len(rows)
    vals = [100 * sum(f(r) for r in rows) / n for _, f in cats]
    b = ax.bar(x + (i - 1) * w, vals, w - 0.03, color=COL[a], label=NAME[a])
    for xi, v in zip(x + (i - 1) * w, vals):
        ax.text(xi, v + 1.2, f"{v:.0f}", ha="center", va="bottom", fontsize=6, color="#222")
ax.set_xticks(x); ax.set_xticklabels(["API\nnavigation","Address\nbar","Link\nclick","Form\nsubmit"], fontsize=6.5)
ax.set_ylabel("% of navigation visits"); ax.set_ylim(0, 70); ax.yaxis.grid(True, color="#e6e6e6", lw=0.6); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
fig.tight_layout(); fig.savefig(f"{OUT}/fig2_transitions.png", dpi=300); plt.close(fig)

# Fig 3: inter-visit gaps (log scale)
fig, ax = plt.subplots(figsize=(3.4, 2.1))
data = [[g for v in R["runs"].values() if v["actor"] == a for g in v["gaps_s"] if g > 0] for a in ORDER]
bp = ax.boxplot(data, orientation='horizontal', widths=0.5, patch_artist=True, showfliers=True,
                flierprops=dict(marker="o", markersize=2.5, markerfacecolor="#999", markeredgecolor="none"),
                medianprops=dict(color="#222", lw=1.2))
for p, a in zip(bp["boxes"], ORDER): p.set_facecolor(COL[a]); p.set_alpha(0.85); p.set_edgecolor("#555")
ax.set_xscale("log"); ax.set_yticks([1, 2, 3]); ax.set_yticklabels([NAME[a] for a in ORDER], fontsize=6.5)
ax.set_xlabel("Gap between consecutive visits (s, log scale)"); ax.xaxis.grid(True, color="#e6e6e6", lw=0.6); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(f"{OUT}/fig3_gaps.png", dpi=300); plt.close(fig)

# Fig 4: survival after history deletion (share of deletion pairs where artifact still holds lab traces)
arts = ["History (visits table)", "History file raw bytes", "Sessions", "Cache", "History (downloads table)", "Cookies (127.0.0.1)"]
lab = ["Visits table", "History free space", "Sessions (SNSS)", "Disk cache", "Downloads table", "Site cookie"]
groups = [("human", "Human (2)"), ("playwright", "Playwright (6)"), ("browser-use", "browser-use (6)")]
M = []
for a, _ in groups:
    pairs = [r for r in R["deletion"].values() if r["actor"] == a]
    M.append([100 * sum(r[k]["after"] > 0 for r in pairs) / len(pairs) for k in arts])
M = np.array(M)
fig, ax = plt.subplots(figsize=(3.4, 1.7))
im = ax.imshow(M, cmap="Blues", vmin=0, vmax=100, aspect="auto")
ax.set_xticks(range(len(lab))); ax.set_xticklabels(lab, rotation=30, ha="right", fontsize=6.5)
ax.set_yticks(range(len(groups))); ax.set_yticklabels([g for _, g in groups], fontsize=6.5)
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        ax.text(j, i, f"{M[i,j]:.0f}%", ha="center", va="center", fontsize=6.5, color="white" if M[i, j] > 55 else "#222")
for s in ax.spines.values(): s.set_visible(False)
ax.set_xticks(np.arange(-.5, len(lab)), minor=True); ax.set_yticks(np.arange(-.5, len(groups)), minor=True)
ax.grid(which="minor", color="white", lw=2); ax.tick_params(which="minor", length=0)
fig.tight_layout(); fig.savefig(f"{OUT}/fig4_deletion.png", dpi=300); plt.close(fig)

# Fig 1: pipeline
fig, ax = plt.subplots(figsize=(7.0, 1.55)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 22)
boxes = [(1, "Golden VM\nsnapshot\n(revert per run)"), (17.5, "Task cards\nT01–T11\n(lab site + Google)"),
         (34, "Actor\nhuman | Playwright |\nbrowser-use + LLM"), (50.5, "Acquisition\nprofile copy +\nSHA-256 manifest"),
         (67, "Deletion test\nclear history\n(last hour / all time)"), (83.5, "hva_parser\nl2tcsv timeline +\nattribution verdict")]
for x0, t in boxes:
    ax.add_patch(FancyBboxPatch((x0, 3), 15, 16, boxstyle="round,pad=0.3,rounding_size=1.2", fc="#eef4fc", ec="#257de0", lw=0.9))
    ax.text(x0 + 7.5, 11, t, ha="center", va="center", fontsize=6.8, color="#111")
for x0, _ in boxes[:-1]:
    ax.annotate("", xy=(x0 + 17.2, 11), xytext=(x0 + 15.4, 11), arrowprops=dict(arrowstyle="-|>", color="#555", lw=0.9))
fig.tight_layout(pad=0.2); fig.savefig(f"{OUT}/fig1_pipeline.png", dpi=300); plt.close(fig)
print("figs ok")
