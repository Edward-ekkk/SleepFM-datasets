"""Audit selected PSG-Audio V1/V2 nights as download finishes; never admit.

One canonical pressure-flow view per original recording. Thermistor pilots are
retained separately and are not additional records. All native quality flags
and unknown label intervals remain active; no fallback weakens their criteria.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,subprocess,sys,time,traceback


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.pending')
    tmp.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n');tmp.replace(p)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['root','manifest','output','native-output','reference-code']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--source-version',choices=['V1','V2'],required=True)
    p.add_argument('--watch',action='store_true');a=p.parse_args()
    assert 'experiment_ready' not in a.output.resolve().parts and 'experiment_ready' not in a.native_output.resolve().parts
    scripts=Path(__file__).resolve().parent
    code={name:sha(scripts/name) for name in ['audit_psgaudio_legacy_native.py','build_psgaudio_legacy_candidate.py','check_event2000_current_candidate.py','watch_psgaudio_legacy_candidates.py']}
    code['reference_code_manifest']=sha(a.reference_code/'SHA256.json');code['official_source_manifest']=sha(a.manifest)
    code['source_version']=a.source_version
    code['flow_policy']='Pressure explicitly identified by EDF transducer and RML CanFlow; one view per original night'
    dump(a.output/'build_code_proof.json',code)
    rows=[json.loads(l) for l in a.manifest.read_text().splitlines() if l.strip()]
    ids=sorted({PurePosixPath(r['path']).parent.name for r in rows if r['path'].startswith('/'+a.source_version+'/APNEA_EDF/') and r['path'].endswith('.edf')})
    assert ids and all(r['path'].startswith('/'+a.source_version+'/') for r in rows)
    for rid in ids:
        assert sum(r['path']=='/'+a.source_version+'/APNEA_RML/'+rid+'.rml' for r in rows)==1
    while True:
        for rid in ids:
            dest=a.output/'record_receipts'/(rid+'.json')
            if dest.exists() and json.loads(dest.read_text()).get('build_code_proof')==code:continue
            required=[r for r in rows if (r['path'].startswith('/'+a.source_version+'/APNEA_EDF/'+rid+'/') and r['path'].endswith('.edf')) or r['path']=='/'+a.source_version+'/APNEA_RML/'+rid+'.rml']
            if not all((a.root/'objects'/(r['official_md5']+PurePosixPath(r['path']).suffix.lower())).is_file() for r in required):continue
            native=a.native_output/rid
            try:
                print('AUDIT',rid,flush=True)
                subprocess.run([sys.executable,'-u',str(scripts/'audit_psgaudio_legacy_native.py'),'--root',str(a.root),
                  '--manifest',str(a.manifest),'--record',rid,'--source-version',a.source_version,'--flow-modality','Pressure','--output',str(native),
                  '--reference-code',str(a.reference_code)],check=True)
                subprocess.run([sys.executable,'-u',str(scripts/'build_psgaudio_legacy_candidate.py'),'--native-audit',str(native),
                  '--output',str(a.output),'--reference-code',str(a.reference_code)],check=True)
                receipt=json.loads(dest.read_text());receipt['build_code_proof']=code;dump(dest,receipt)
            except Exception as e:
                dump(dest,{'record_id':rid,'status':'HOLD_NATIVE_OR_CURRENT_CHECK_FAILED','build_code_proof':code,
                  'error':type(e).__name__+': '+str(e),'experiment_ready':False})
                traceback.print_exc()
        receipts=[json.loads(p.read_text()) for p in (a.output/'record_receipts').glob('*.json')]
        receipts=[r for r in receipts if r.get('build_code_proof')==code]
        source=json.loads((a.root/'progress.json').read_text());complete=len(receipts)==len(ids)
        dump(a.output/'build_progress.json',{'status':'COMPLETE_CANDIDATES_NOT_ADMITTED' if complete else 'RUNNING',
          'selected':len(ids),'processed':len(receipts),'candidate_math_CPU_pass':sum(r['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' for r in receipts),
          'held':sum(r['status'].startswith('HOLD') for r in receipts),'download_state':source['status'],'experiment_ready':False})
        if complete or not a.watch or source['status']!='RUNNING':break
        time.sleep(15)


if __name__=='__main__':main()
