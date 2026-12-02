"""Second static pass: referenced memo IDs, skipping every bulk byte payload."""
import collections,json,mmap,struct,time
import numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'qc/OSASUD';P=ROOT/'raw/OSASUD/dataset_OSAS.pickle'
def main():
    used=set();counts=collections.Counter();pos=0;n=0;last=time.monotonic();memo=0
    noarg=set(b'().]}(NaebtR0u1s2l}d')|{0x81,0x85,0x86,0x87,0x88,0x89,0x90,0x91,0x92,0x93,0x94,0x8f}
    with P.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        size=len(m)
        while pos<size:
            op=m[pos];pos+=1;n+=1
            if op==ord('h'):used.add(m[pos]);pos+=1
            elif op==ord('j'):used.add(struct.unpack_from('<I',m,pos)[0]);pos+=4
            elif op==0x94:memo+=1
            elif op in noarg:pass
            elif op in [0x80,ord('K'),ord('q')]:pos+=1
            elif op==ord('M'):pos+=2
            elif op in [ord('J'),ord('r')]:pos+=4
            elif op in [ord('G'),0x95]:pos+=8
            elif op in [0x8c,ord('C'),0x8a,ord('U')]:k=m[pos];pos+=1+k
            elif op in [ord('X'),ord('B'),ord('T'),0x8b]:k=struct.unpack_from('<I',m,pos)[0];pos+=4+k
            elif op in [0x8d,0x8e,0x96]:k=struct.unpack_from('<Q',m,pos)[0];pos+=8+k
            else:raise ValueError(f'Unsupported static opcode{op} at{pos-1}')
            if op==ord('.'):break
            if n%10000000==0:print(json.dumps({'bytes':pos,'opcodes':n,'memo_refs_unique':len(used)}),flush=True)
    np.save(OUT/'referenced_memo_ids.npy',np.asarray(sorted(used),dtype=np.uint32),allow_pickle=False)
    result={'scanned_bytes':pos,'file_bytes':size,'opcode_count':n,'memo_slots':memo,'referenced_memo_ids_unique':len(used),'static_only':True,'elapsed_s':time.monotonic()-last}
    (OUT/'memo_scan_summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
