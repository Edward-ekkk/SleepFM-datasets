"""Source-side reader entry point when the original EDF and model runtimes use different Python versions."""
import argparse
from pathlib import Path
import numpy as np
from prepare_extension import SourceReader,check,jsonread


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["dataset","raw","roster","native","output"]:
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--id",required=True)
    a=p.parse_args()
    src=SourceReader(a.dataset,a.raw,a.roster)
    row=next(r for r in src.roster["records"] if r["record_id"]==a.id)
    observed=next(r for r in jsonread(a.native)["records"] if r["record_id"]==a.id)
    receipt,arrays=src.prepare_row(row,with_arrays=True)
    check(receipt==observed and arrays is not None,"raw source replay before inference")
    thermal,pressure,starts,target=arrays
    np.savez(a.output,thermal=thermal,pressure=pressure,starts=starts,targets=target)
