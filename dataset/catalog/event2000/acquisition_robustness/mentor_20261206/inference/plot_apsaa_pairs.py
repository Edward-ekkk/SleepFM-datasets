"""Plot same-night recall and availability from a completed aggregate JSON, without patient signals."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    data=json.loads(args.results.read_bytes())
    rows=sorted((r for r in data["records"] if r["status"]=="scored"),key=lambda r:r["record_id"])
    if not rows:
        raise SystemExit("No evaluated nights")
    have={f.name for f in font_manager.fontManager.ttflist}
    chinese=next((name for name in ["Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC","SimHei"] if name in have),None)
    def label(zh,en): return zh if chinese else en
    plt.rcParams.update({"font.family":chinese or "DejaVu Sans","font.size":10,"axes.unicode_minus":False,
                         "axes.spines.top":False,"axes.spines.right":False})
    fig,(recall,quality)=plt.subplots(2,1,figsize=(11.8,6.4),sharex=True,
                                      gridspec_kw={"height_ratios":[2.2,1]})
    c1,c2="#176683","#b44c27"
    x=np.arange(1,len(rows)+1)
    fig.subplots_adjust(left=.105,right=.985,top=.80,bottom=.17,hspace=.33)
    fig.text(.045,.955,label("同一夜切换气流传感器，呼吸事件召回率如何变化？",
             "How does respiratory-event recall change when the flow sensor changes?"),
             ha="left",va="top",fontsize=19,weight="bold")
    fig.text(.045,.882,label(f"APSAA · 冻结 TimeBase · {len(rows)} 夜 · {data['coverage']['both_known_windows']:,} 个共同可评分窗口",
             f"APSAA · Frozen TimeBase · {len(rows)} nights · {data['coverage']['both_known_windows']:,} paired windows"),
             ha="left",va="top",fontsize=11,color="#485563")
    def pct(row,key):
        v=row["metrics"][key]["sensitivity"]
        return v*100 if v is not None else np.nan
    a=np.array([pct(r,"pressure") for r in rows]); b=np.array([pct(r,"thermal") for r in rows])
    recall.vlines(x,np.minimum(a,b),np.maximum(a,b),color="#a9afb5",lw=1.6,zorder=1)
    recall.scatter(x,a,s=36,color=c1,label=label("鼻压 50 Hz","Nasal pressure 50 Hz"),zorder=3)
    recall.scatter(x,b,s=49,facecolor="none",edgecolor=c2,linewidth=1.7,marker="D",
                   label=label("口鼻热敏 10 Hz","Oronasal thermal 10 Hz"),zorder=4)
    recall.set_ylabel(label("阳性窗口召回率（%）","Positive-window recall (%)"))
    recall.set_ylim(-4,107); recall.set_yticks([0,25,50,75,100])
    recall.legend(loc="lower right",bbox_to_anchor=(1.0,1.0),ncols=2,frameon=False,columnspacing=1.5,handletextpad=.3)
    qa=np.array([r["strict_coverage"]["pressure"]*100 for r in rows])
    qb=np.array([r["strict_coverage"]["thermal"]*100 for r in rows])
    quality.scatter(x,qa,s=27,color=c1,zorder=3)
    quality.scatter(x,qb,s=47,facecolor="none",edgecolor=c2,linewidth=1.4,marker="D",zorder=4)
    quality.set_ylabel(label("可用窗口占比（%）","Valid windows (%)")); quality.set_ylim(-4,107)
    quality.set_yticks([0,50,100]); quality.set_xlim(.2,len(rows)+.8)
    quality.set_xticks(sorted(set([1,len(rows)]+list(range(5,len(rows),5)))))
    quality.set_xlabel(label("受试者序号（按公开记录编号排序）","Subject index in original release order"))
    for ax in [recall,quality]:
        ax.grid(axis="y",color="#dce2e5",linewidth=.6); ax.set_axisbelow(True)
        ax.spines["left"].set_color("#b7bfc3"); ax.spines["bottom"].set_color("#b7bfc3")
        ax.tick_params(color="#b7bfc3",labelsize=9)
    foot=label("每列为同一夜；胸带、腹带、血氧和人工参考相同。来源人工判读使用了鼻压。","Each column is one night. Effort belts, oxygen and annotations are held fixed. Source scoring used nasal pressure.")
    if (~np.isfinite(a)).any():
        foot+=label(" 无已知阳性的夜保留覆盖率，召回率无定义。"," Recall is undefined for nights without known positives.")
    fig.text(.045,.035,foot,fontsize=9,color="#485563")
    fig.savefig(args.output,dpi=180,facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    main()
