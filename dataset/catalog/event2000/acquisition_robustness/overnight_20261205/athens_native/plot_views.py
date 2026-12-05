"""Show known-positive exposure and detected cases for the same evaluated Athens nights."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    d=json.loads(a.results.read_bytes())
    group=d["populations"]["same_nights_both_released_assessed"]
    modes=["Pressure","Thermistor"]
    colors=["#217474","#af6a44","#dbe2e4"]
    labels=["Detected","Scored, missed","No valid input"]
    keys=["detected","on_output_false_negative","known_positive_no_output"]
    fig,(top,bottom)=plt.subplots(2,1,figsize=(9.2,5.4),layout="constrained",gridspec_kw={"height_ratios":[1.2,1]})
    denom=group["Pressure"]["known_positive"]
    if not denom or denom!=group["Thermistor"]["known_positive"]:
        raise ValueError("Require equal positive support")
    for i,m in enumerate(modes):
        y=1-i
        left=0.
        for j,(key,label,color) in enumerate(zip(keys,labels,colors)):
            num=group[m][key];frac=num/denom
            top.barh(y,frac,left=left,height=.48,color=color,label=label if i==0 else None)
            if frac>=.045:
                top.text(left+frac/2,y,f"{num:,}",ha="center",va="center",color="white" if j<2 else "#223640",fontsize=9)
            left+=frac
        if abs(left-1)>1e-12:
            raise ValueError("Positive total")
    top.set(yticks=[1,0],yticklabels=modes,xlim=(0,1),ylim=(-.48,1.48))
    top.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,-.14),frameon=False,fontsize=9)
    top.set_title(f"Known positive centers across {group['Pressure']['nights']} nights (n={denom:,})",loc="left",fontweight="bold")
    top.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    for i,(key,label,color) in enumerate([("conditional_recall","Recall when a score is available","#4f8292"),
                                         ("detected_over_all_known_positive","Detected / all known positives","#514d76")]):
        for j,m in enumerate(modes):
            v=group[m][key]
            yy=(1-j)+(.16 if i==0 else -.16)
            bottom.barh(yy,v,height=.27,color=color,label=label if j==0 else None)
            bottom.text(v+.012,yy,f"{v:.1%}",va="center",fontsize=9)
    bottom.set(yticks=[1,0],yticklabels=modes,xlim=(0,1),ylim=(-.42,1.42))
    bottom.legend(ncol=2,loc="upper center",bbox_to_anchor=(.5,-.14),frameon=False,fontsize=9)
    bottom.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    for ax in [top,bottom]:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="x",alpha=.18);ax.set_axisbelow(True);ax.tick_params(axis="y",length=0)
    fig.savefig(a.output,dpi=180,bbox_inches="tight",facecolor="white")


if __name__=="__main__":
    main()
