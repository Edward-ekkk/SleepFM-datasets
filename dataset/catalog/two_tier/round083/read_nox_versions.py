"""Check overlap and revision membership of non-deleted manual positive annotations without exporting timestamps."""
import argparse,json,sqlite3
from hashlib import sha256
from pathlib import Path
from read_legacy_nox import list_folder,download
from read_legacy_nox_events import selected


def summarize(db):
    c=sqlite3.connect(":memory:")
    try:
        c.deserialize(db);c.execute("pragma query_only=1")
        rows=c.execute("select lower(m.type),m.starts_at,m.ends_at,m.key_id from scoring_marker m join scoring_key k on k.id=m.key_id where lower(k.type)='manual' and m.ends_at>m.starts_at and coalesce(m.is_deleted,0)=0")
        e={(s,a,b,k) for s,a,b,k in rows if any(t in s for t in ("apnea","apnoea","hypop"))}
        unique={(s,a,b) for s,a,b,_ in e}
        ordered=sorted((a,b,s) for s,a,b in unique)
        merged=[];overlaps=0;touch=0
        for a,b,_ in ordered:
            if merged and a<merged[-1][1]:
                overlaps+=1;merged[-1]=(merged[-1][0],max(merged[-1][1],b))
            else:
                if merged and a==merged[-1][1]:touch+=1
                merged.append((a,b))
        revs=c.execute("select r.id,r.version,r.is_deleted,k.key_id from scoring_revision r left join scoring_revision_to_key k on r.id=k.revision_id").fetchall()
        sets={}
        for rid,version,deleted,key in revs:
            if deleted:continue
            group=sets.setdefault((rid,version),set())
            group.update((s,a,b) for s,a,b,k in e if k==key)
        return dict(unique_manual_type_start_stop=len(unique),positive_manual_score_keys=len({k for _,_,_,k in e}),
                    intervals_with_nonzero_overlap_against_preceding_union=overlaps,touching_without_overlap=touch,
                    continuous_positive_components=len(merged),
                    manual_positive_counts_per_nondeleted_revision=sorted(len(s) for s in sets.values()),
                    some_nondeleted_revision_contains_every_reported_positive=any(s==unique for s in sets.values()))
    finally:c.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("public_receipt",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();out=[]
    for r in selected(json.loads(a.public_receipt.read_bytes())):
        files=list_folder(r["provider_url"])[2];b=download(files["data.ndb"])
        if sha256(b).hexdigest()!=r["scoring_db"]["sha256"]:raise ValueError("Scoring DB changed")
        out.append(dict(label=r["label"],**summarize(b)))
    a.output.write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
