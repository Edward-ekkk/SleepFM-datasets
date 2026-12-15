"""Inspect the two relevant devices as a group, without reinterpreting task labels as apnea."""
import argparse
from collections import Counter
import json
from pathlib import Path
from read_devices import get,stats,load_raw,HERE,runs

def run(work):
    manifest=json.loads((HERE/'files.json').read_bytes())
    info=[]
    for row in manifest:
        path=row['path']
        if not path.endswith(('_HX.edf','_SOT.edf')):continue
        sensor='HX' if path.endswith('_HX.edf') else 'SOT'
        name=path.split('/')[-1][:4]
        file=get(work,path,row['sha256'])
        names=['SpO2'] if sensor=='SOT' else ['4129:resp_thorac','4130:resp_abdomi']
        signals,clocks=load_raw(file,names)
        assert all(rate==(4 if sensor=='SOT' else 128) for rate,_ in signals.values())
        a=dict(record=name,device=sensor,**clocks,signals={})
        for key,(hz,x) in signals.items():
            detail=stats(x,hz,sensor=='SOT')
            if sensor=='SOT':
                if detail['over_100']:
                    detail['distinct_over_100']=sorted(set(x[x>100].tolist()))
                spans=[(i,j) for i,j in detail.pop('zero_run_intervals_samples') if i>0 and j<len(x)]
                detail['interior_runs']=len(spans)
                detail['longest_interior_seconds']=max(((j-i)/hz for i,j in spans),default=0)
                detail['interior_zeros_seconds']=sum(j-i for i,j in spans)/hz
                detail['interior_ge_10s']=sum(j-i>=10*hz for i,j in spans)
                detail['interior_ge_60s']=sum(j-i>=60*hz for i,j in spans)
                detail['interior_zero_bounds_samples']=spans
                assert detail['zero_samples_inside']==round(detail['interior_zeros_seconds']*hz)
            a['signals'][key]=detail
        info.append(a)
        row.update(checked_body=True,bytes=file.stat().st_size)
    expected={(f'x{i:03d}',dev)for i in range(1,14)for dev in ('HX','SOT')}
    assert {(it['record'],it['device'])for it in info}==expected and len(info)==26
    ox=[r['signals']['SpO2'] for r in info if r['device']=='SOT']
    total=sum(t['samples']/t['hz'] for t in ox)
    zero=sum(t['interior_zeros_seconds'] for t in ox)
    out=dict(checked_edfs=len(info),raw_checks_bytes=sum(r['bytes'] for r in manifest if r['path'].endswith(('_SOT.edf','_HX.edf'))),
        source_seconds={k:sum(r['seconds'] for r in info if r['device']==k)for k in ('HX','SOT')},
        blocks_checked=sum(r['tal_clock_checked']for r in info),
        files_with_interior_zero=sum(bool(t['interior_runs'])for t in ox),
        files_with_10s_interior_zero=sum(bool(t['interior_ge_10s'])for t in ox),
        files_with_60s_interior_zero=sum(bool(t['interior_ge_60s'])for t in ox),
        longest_interior_seconds=max(t['longest_interior_seconds']for t in ox),
        interior_runs=sum(t['interior_runs']for t in ox),interior_zero_seconds=zero,
        interior_zero_share_over_entire_raw_recording_time=zero/total,
        values_over_100=sorted({v for t in ox for v in t.get('distinct_over_100',[])}),
        files_with_oxygen_above_100=sum(bool(t['over_100'])for t in ox),
        unique_local_bodies=sum(r['checked_body'] for r in manifest),
        local_bytes=sum(r.get('bytes',0)for r in manifest))
    for data,key in [(dict(**out,records=info),'raw_devices'),(manifest,'verified_files')]:
        (HERE/(key+'.json')).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
    print(str(out)[:1100])

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('work',type=Path)
    run(cli.parse_args().work)
