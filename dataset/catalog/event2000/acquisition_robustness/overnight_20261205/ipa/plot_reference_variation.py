"""Generate the aggregate PSG-IPA figure from published receipts."""
from pathlib import Path
import argparse
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    raw, output = [json.loads(p.read_bytes()) for p in (a.audit, a.results)]
    groups = [r for r in output["records"] if r["status"] == "scored"]
    audited = {r["record_key"]: r for r in raw["records"]}
    source = sum(np.array(audited[r["record_key"]]["geometric_common_sleep_known_counts_by_invalid_channel_bitmask_and_positive_votes_0_to_12"])
                 for r in groups)
    all_votes, retained = source.sum(axis=0), source[0]
    collect = lambda v: np.array([v[0], v[1:12].sum(), v[12]])
    original = collect(all_votes)
    kept = collect(retained)
    plt.rcParams.update({"font.size": 10, "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False})
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.4, 4.1), layout="constrained",
                                      gridspec_kw={"width_ratios": [1, 1.15]})
    ypos = np.array([2, 1, 0])
    ratio = kept / original
    left.barh(ypos, ratio, color=["#497e8a", "#777499", "#b85e37"], height=.42)
    for y, frac, k, total in zip(ypos, ratio, kept, original):
        left.text(frac+.011, y, f"{k:,}/{total:,} ({frac:.1%})", va="center", fontsize=9)
    left.set(yticks=ypos, yticklabels=["All 12 negative", "Scorers disagree", "All 12 positive"],
             xlim=(0, .74), ylim=(-.6, 2.6), xticks=np.arange(0, .61, .2), xticklabels=["0%", "20%", "40%", "60%"],
             xlabel="Share of sleep-known 10 s centers retained")
    left.set_title("A   Four-channel signal coverage", loc="left", fontsize=11)
    names = []
    for i, group in enumerate(groups):
        y = len(groups)-1-i
        label = group["record_key"].split(":")[1].split("_")[0]
        names.append(f"{label}  (n={group['common_sleep_known_scored_centers']:,})")
        vals = [r["positive_f1"] for r in group["rater_comparisons"] if r["positive_f1"] is not None]
        if not vals:
            right.text(.025, y, "No reference positives or positive calls", va="center", fontsize=8.5, color="#52606d")
            continue
        right.plot([min(vals), max(vals)], [y, y], color="#acc8cc", linewidth=2, zorder=1)
        right.scatter(vals, y + np.linspace(-.13, .13, len(vals)), color="#397784", alpha=.78, s=18, zorder=2)
        right.plot([np.median(vals)]*2, [y-.21, y+.21], color="#182e37", linewidth=1.5)
    right.set(yticks=np.arange(len(groups))[::-1], yticklabels=names, xlim=(-.035, 1.02),
              ylim=(-.55, len(groups)-.45), xlabel="Positive-class F1 against each manual scorer")
    right.set_title("B   Frozen predictions, varied reference", loc="left", fontsize=11)
    for ax in [left, right]:
        ax.set_axisbelow(True)
        ax.grid(axis="x", alpha=.2)
        ax.tick_params(axis="y", length=0)
    fig.savefig(a.output, dpi=185, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
