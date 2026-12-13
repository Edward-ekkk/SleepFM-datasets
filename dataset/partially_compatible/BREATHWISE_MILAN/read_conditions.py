"""Read the original subject-by-condition table, preserving the authors' units and column names."""

from pathlib import Path
import re
from openpyxl import load_workbook


def read_conditions(path):
    workbook = load_workbook(Path(path),read_only=True,data_only=True)
    try:
        sheet = workbook["DB"]
        iterator = iter(sheet.values)
        header = next(iterator)
        if header[:3] != ("Pt ID","age","sesso"):
            raise ValueError("Unexpected participant columns")
        if len(set(header))!=len(header) or any(not isinstance(h,str) for h in header):
            raise ValueError("Ambiguous column names")
        output=[]
        for row in iterator:
            if row[0] is None:
                continue
            grouped={str(i):{} for i in range(4)}
            other={}
            for name,value in zip(header,row):
                m=re.fullmatch(r"([0-3])_(.+)",name)
                if m:
                    grouped[m[1]][m[2]]=value
                else:
                    other[name]=value
            output.append({"subject":other,"condition_columns":grouped})
        return output
    finally:
        workbook.close()
