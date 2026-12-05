"""Look up the two oral-flow studies and their deposited dataset/supplement relationships."""
import json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"recheck"))
from trace_deposits import datasets,lookup
if __name__=="__main__":
    with ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(lookup,["EXT_ID:17005578","PMCID:PMC4513262",'DOI:"10.1152/japplphysiol.00964.2018"']))
    for r in rows:
        r["dataset_title_lookup"]=datasets('titles.title:"'+r["title"].strip(".")+'"')
    (HERE/"registries.json").write_bytes((json.dumps(rows,indent=2,ensure_ascii=False)+"\n").encode())
    for r in rows:print(r["doi"],r["datacite_related_datasets"]["count"],r["dataset_title_lookup"]["count"],r["crossref_relations"],r["labelled_supplements"])
