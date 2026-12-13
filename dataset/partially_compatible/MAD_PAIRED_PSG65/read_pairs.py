"""Read the two reported AHI measurements per participant from the publisher's unmodified workbook."""
from hashlib import sha256
from pathlib import Path

from openpyxl import load_workbook

EXPECTED="1d7e5f20bd2b2443157a91521d06ac808e90f127d3e7c33db486feaa7836431d"

def read_pairs(path):
    path=Path(path)
    if sha256(path.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError("Unexpected file identity for Mendeley version 1")
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        lines=iter(wb["BD"].values)
        header=next(lines)
        result=[]
        for row in lines:
            values=dict(zip(header,row))
            if values["id"] is not None:
                result.append((values["id"],values["IAHBASAL"],values["IAHDAM"]))
        if len(result)!=65 or len({r[0] for r in result})!=65 or not all(isinstance(v,(int,float)) and v>=0 for r in result for v in r[1:]):
            raise ValueError("Unexpected paired summary table")
        return result
    finally:
        wb.close()

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("workbook",type=Path)
    print(len(read_pairs(p.parse_args().workbook)),"paired AHI measurements")
