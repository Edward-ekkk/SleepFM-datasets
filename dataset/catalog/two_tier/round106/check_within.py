"""Reproduce the within-source audit. Pass the private directory from anchors.py."""
from collections import Counter
from pathlib import Path
import json
import sys
from shift_scan import controls, screen, table
from anchors import unpack


def load(path):
    return json.loads(path.read_bytes())


def summarize(tags, rows, tests):
    keys = sorted({t["key"] for t in tags})
    assert sorted(rows)==keys and len(keys)==33
    total=Counter()
    summary=[]
    for key in keys:
        items=[t for t in tags if t["key"]==key]
        original=[t for t in items if "original" in t["methods"]]
        counts=rows[key]["counts"]
        assert len(original)==6 and counts["query_records"]==len(keys)-1
        assert counts["self_templates_verified"]==2*len({t["template"] for t in items})
        assert counts["native_comparisons"]==4*counts["positions"]
        assert counts["original_positions"]+counts.get("additional_positions",0)==counts["positions"]
        assert counts["review_pairs"]==len(rows[key]["flagged_keys"])
        total.update(counts)
        def support(subset):
            return [len({t["start"] for t in subset if t["supported"][i]}) for i in (0,1)]
        summary.append(dict(key=key,original_supported_starts=support(original),
                            all_supported_starts=support(items),counts=counts,
                            max_abs_correlation=rows[key]["max_abs_correlation"],
                            flagged_keys=rows[key]["flagged_keys"]))
    assert total["query_records"]==1056
    return dict(records=len(keys),undirected_pairs=len(keys)*(len(keys)-1)//2,
                scheduled_templates=len(tags),unique_segments=len({t["template"] for t in tags}),
                controls=tests,counts=dict(total),
                max_abs_correlation=max(t["max_abs_correlation"] for t in summary),by_reference=summary)


if __name__=="__main__":
    if not __debug__:
        raise ValueError("Enable Python assertions")
    folder=Path(sys.argv[1])
    data=table(folder)
    tests=controls(data)
    rows={}
    for row in load(folder/"records.json"):
        key=row["key"]
        x,m=unpack(folder,row)
        rows[key]=screen(data,x,m,key,True)
        print(key,rows[key]["counts"]["review_pairs"])
    out=summarize(load(folder/"anchors.json"),rows,tests)
    (folder/"within.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
