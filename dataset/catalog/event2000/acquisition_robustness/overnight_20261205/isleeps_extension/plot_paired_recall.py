"""Draw per-night recall for the locked nonpilot extension; every scored night is counted in the caption."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args()
    data=json.loads(args.results.read_bytes())
    if data["status"]!="complete":
        raise ValueError("requires full registered source and overlap disposition")
    scored=[r for r in data["records"] if r["status"]=="scored"]
    groups=[("四通道覆盖率 <70%",lambda c:c<.7,"#B86715","s"),
        ("70%–<80%",lambda c:.7<=c<.8,"#5E55A4","^"),("≥80%",lambda c:c>=.8,"#006D77","o")]
    plt.rcParams["font.family"]="sans-serif"
    plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei","Noto Sans CJK SC","DejaVu Sans"]
    fig,ax=plt.subplots(figsize=(6.9,6.0));fig.subplots_adjust(left=.15,right=.96,bottom=.20,top=.83)
    ax.set_aspect("equal");ax.set(xlim=(-.03,1.03),ylim=(-.03,1.03),xlabel="热敏输入的阳性召回率",ylabel="鼻压输入的阳性召回率")
    ax.plot([0,1],[0,1],color="#89939F",linewidth=1.2,linestyle=(0,(4,3)),zorder=1)
    for label,test,color,shape in groups:
        q=[r for r in scored if r["positive"] and test(r["thermal_window_coverage"])]
        ax.scatter([r["metrics"]["thermal"]["sensitivity"] for r in q],[r["metrics"]["pressure"]["sensitivity"] for r in q],
            s=33,marker=shape,c=color,alpha=.78,edgecolor="white",linewidths=.45,zorder=2,label=label+"  ("+str(len(q))+")")
    for axis in [ax.xaxis,ax.yaxis]:axis.set_major_formatter(PercentFormatter(1,0))
    ax.set_xticks([0,.2,.4,.6,.8,1]);ax.set_yticks([0,.2,.4,.6,.8,1])
    ax.grid(alpha=.16,color="#89939F");ax.spines[["top","right"]].set_visible(False)
    ax.legend(loc="lower right",frameon=False,fontsize=9)
    fig.text(.12,.93,"iSLEEPS 同夜鼻压与热敏比较",fontweight="bold",fontsize=16,color="#17232D")
    npos=sum(r["positive"]>0 for r in scored)
    fig.text(.12,.875,f"{len(scored)} 夜评分，{npos} 夜有人工阳性窗；每个点代表其中一个夜。",fontsize=10,color="#33414D")
    fig.text(.12,.075,"虚线以上表示同夜使用鼻压时召回率更高。覆盖率按原热敏四通道均有效的窗口计算。",fontsize=9,color="#33414D")
    fig.savefig(args.output,dpi=190,bbox_inches="tight",facecolor="white");plt.close(fig)


if __name__=="__main__":
    main()
