"""Plot audited native rail-duration and matched quality-coverage counts."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retention",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    data=json.loads(a.retention.read_bytes())["all_nights"]["groups"]
    fig,(left,right)=plt.subplots(1,2,figsize=(10.5,4.1),layout="constrained",gridspec_kw={"width_ratios":[1,1.08]})
    y=np.arange(5)[::-1]
    reason=data["unanimous_positive"]["disjoint_context_reason"]
    keys=["FIR_halo_alone","single_sample","two_or_more_under_0.25s","0.25_to_under_1s","1_to_under_5s"]
    numbers=[reason[k] for k in keys]
    left.barh(y,numbers,height=.54,color=["#737b8b","#737b8b","#89b4b2","#58918e","#2f6765"])
    for pos,total in zip(y,numbers):
        left.text(total+8,pos,str(total),va="center")
    left.set(yticks=y,yticklabels=["Filter margin alone","One ADC sample","≥2 samples, <0.25 s","0.25 to <1 s","1 to <5 s"],
             xlabel="Rejected centers across five nights",xlim=(0,465))
    left.set_title("A   Longest native rail run per context",loc="left",fontsize=11,fontweight="bold")
    axheight=np.array([1.25, .25])
    for key,color,tag,shift in [("positive","#a1583a","All 12 positive",.17),("negative","#3a7882","All 12 negative",-.17)]:
        groups=[data["unanimous_"+key],data["matched_"+key]]
        pct=[100*r["valid"]/r["centers"] for r in groups]
        right.barh(axheight+shift,pct,height=.28,color=color,label=tag)
        for yy,val,g in zip(axheight+shift,pct,groups):
            right.text(val+.6,yy,f"{g['valid']:,}/{g['centers']:,} ({val:.1f}%)",va="center",fontsize=9)
    right.set(yticks=axheight,yticklabels=["All centers","Matched centers"],xlim=(0,67),ylim=(-.22,1.72),
              xlabel="Centers with a valid 80 s context (%)")
    right.legend(loc="lower right",fontsize=8,frameon=False)
    right.set_title("B   Coverage before and after matching",loc="left",fontsize=11,fontweight="bold")
    for ax in (left,right):
        ax.spines[["right","top"]].set_visible(False)
        ax.tick_params(axis="y",length=0)
        ax.set_axisbelow(True)
        ax.grid(axis="x",alpha=.22)
    fig.savefig(a.output,dpi=180,bbox_inches="tight",facecolor="white")


if __name__=="__main__":
    main()
