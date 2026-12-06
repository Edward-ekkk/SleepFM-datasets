"""Bounded public download and native checks for the first two-tier collection batch.

Raw files remain in an ignored local cache; public receipts contain relative paths
and hashes. No source code from a downloaded dataset is executed.
"""
from __future__ import annotations
import argparse, concurrent.futures, csv, hashlib, json, re, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote
import numpy as np

REPO = Path(__file__).resolve().parents[2]
CACHE = REPO / "private_cache/two_tier_round001"
OUT = REPO / "dataset/catalog/two_tier/round001"
SOURCES = {
    "SIM_APNOEA": "respiratory-oximetry-apnoea/1.0.0",
    "BIDMC": "bidmc/1.0.0",
    "CPAP_CIRCUM": "pressure-flow-circum-cpap/1.0.0",
}

def dump(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")

def digest(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for b in iter(lambda:f.read(4*1024*1024), b""):
            h.update(b)
    return h.hexdigest()

def fetch(url, path, expected_sha=None, expected_size=None, etag=None):
    if path.exists() and (expected_size is None or path.stat().st_size == expected_size):
        actual = digest(path)
        if expected_sha and actual == expected_sha:
            return {"url":url,"path":path.relative_to(CACHE).as_posix(),"bytes":path.stat().st_size,"sha256":actual,"reused":True,"publisher_sha256_match":True}
        if etag and expected_size is not None and re.fullmatch(r'[a-f0-9]{32}',etag.strip('"')) and digest(path,'md5')==etag.strip('"'):
            return {"url":url,"path":path.relative_to(CACHE).as_posix(),"bytes":path.stat().st_size,"sha256":actual,"reused":True,"publisher_sha256_match":False,"etag":etag}
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix+".part")
    last = None
    for attempt in range(2):
        try:
            request = Request(url, headers={"User-Agent":"SleepFM-dataset-audit/1.0", **({"If-Match":etag} if etag else {})})
            with urlopen(request, timeout=45) as response, temporary.open("wb") as output:
                size = 0; h=hashlib.sha256(); report=0
                headers=dict(response.headers.items())
                for block in iter(lambda:response.read(1024*1024), b""):
                    output.write(block); h.update(block); size += len(block)
                    if size-report > 64*1024*1024:
                        print(json.dumps({"downloading":path.name,"MB":round(size/1e6,1)}),flush=True);report=size
                if headers.get("Content-Length") and size != int(headers["Content-Length"]):
                    raise ValueError("HTTP body length mismatch")
                if expected_size is not None and size != expected_size:
                    raise ValueError("Pinned object size changed")
                if expected_sha and h.hexdigest()!=expected_sha:
                    raise ValueError("Publisher SHA256 mismatch")
            temporary.replace(path)
            return {"url":url,"path":path.relative_to(CACHE).as_posix(),"bytes":size,"sha256":h.hexdigest(),"publisher_sha256_match":bool(expected_sha),"etag":headers.get("ETag"),"reused":False}
        except Exception as error:
            last=error
            if attempt==0: time.sleep(1)
    raise RuntimeError(f"{url}: {type(last).__name__}: {last}")

def remote(source, name):
    return "https://physionet.org/files/"+SOURCES[source]+"/"+quote(name, safe="/")

def hashes(source):
    result={}
    for line in (CACHE/source/"SHA256SUMS.txt").read_text("utf8").splitlines():
        match=re.match(r"^([a-f0-9]{64})\s+\*?(.+)$",line)
        if match:result[match[2].removeprefix("./")]=match[1]
    return result

def manifests():
    jobs=[]
    for source in SOURCES:
        for name in ["SHA256SUMS.txt"]:
            jobs.append((source,name,remote(source,name)))
        jobs.append((source,"landing.html","https://physionet.org/content/"+SOURCES[source]+"/"))
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        fs={pool.submit(fetch,url,CACHE/source/name):(source,name) for source,name,url in jobs}
        for future in concurrent.futures.as_completed(fs):
            result=future.result();results.append(result)
    for source in SOURCES:
        names=list(hashes(source))
        print(json.dumps({"source":source,"files":len(names),"examples":names[:14],"license_files":[n for n in names if re.search(r'license|readme',n,re.I)]},ensure_ascii=False),flush=True)
        for name in names:
            if '/' not in name and re.search(r'license|readme',name,re.I):
                results.append(fetch(remote(source,name),CACHE/source/name,hashes(source)[name]))
    dump(OUT/"manifest_receipts.json",results)

def numeric_csv(source, name):
    path=CACHE/source/name
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.reader(f);columns=next(reader)
    array=np.genfromtxt(path, delimiter=",",skip_header=1,encoding="utf-8-sig",ndmin=2)
    return columns,array

def stats(columns, array, time_column=0):
    raw_t=array[:,time_column];t=raw_t[np.isfinite(raw_t)];dt=np.diff(t)
    return {"rows":len(array),"columns":columns,"start_seconds":float(t[0]) if len(t) else None,"last_seconds":float(t[-1]) if len(t) else None,"median_step_seconds":float(np.median(dt)) if len(dt) else None,"strictly_increasing_time":bool(np.all(dt>0) and len(t)==len(raw_t)),"column_finite_fraction":[float(np.isfinite(array[:,i]).mean()) for i in range(array.shape[1])],"column_finite_range":[[float(np.min(array[np.isfinite(array[:,i]),i])),float(np.max(array[np.isfinite(array[:,i]),i]))] if np.any(np.isfinite(array[:,i])) else None for i in range(array.shape[1])]}

def choose_files(source, bulk=False):
    names=hashes(source)
    if source=="BIDMC":
        ids=range(1,54) if bulk else [1,27,53]
        return [f"bidmc_csv/bidmc_{i:02d}_{kind}.csv" for i in ids for kind in ["Signals","Numerics","Breaths"]]
    if source=="SIM_APNOEA":
        if bulk:return [n for n in names if n.endswith('.csv') and n.startswith(("Inline_PQ_Data/","Neck_Pulse_Oximeter_Data/"))]
        specs=[(1,"0cmH2O_normal"),(10,"4cmH2O_apnoea1"),(20,"8cmH2O_apnoea2")]
        chosen=[]
        for participant, condition in specs:
            for prefix in ["Inline_PQ_Data","Neck_Pulse_Oximeter_Data"]:
                matches=[n for n in names if n.startswith(f"{prefix}/Subject{participant}/") and condition.replace('apnoea','apnea') in n.replace('apnoea','apnea') and n.endswith('.csv')]
                if len(matches)!=1:raise ValueError((participant,condition,prefix,matches))
                chosen+=matches
        return chosen
    if source=="CPAP_CIRCUM":
        if bulk:return [n for n in names if n.startswith('raw-data/') and n.endswith('.csv')]
        chosen=[]
        for participant, condition in [(1,'0cmH2O_norm'),(15,'4cmH2O_pant'),(30,'8cmH2O_deep')]:
            matches=[n for n in names if n.startswith(f'raw-data/{participant:02d}/') and condition in n and n.endswith('.csv') and '_raw' not in n]
            if len(matches)!=1:raise ValueError((participant,condition,matches))
            chosen+=matches
        return chosen
    raise KeyError(source)

def pilot(source):
    selected=choose_files(source)
    receipts=[];checks=[]
    for name in selected:
        receipts.append(fetch(remote(source,name),CACHE/source/name,hashes(source)[name]))
        columns,array=numeric_csv(source,name)
        value=stats(columns,array);value['path']=name
        # Breaths tables have two raters and padding; they are not uniformly sampled signals.
        value['is_annotation_table']=name.endswith('_Breaths.csv')
        checks.append(value)
    report={"source":source,"scope":"3 preselected original trials/records, native arrays only; no TimeBase training admission", "selected_before_signal_review":True,"receipts":receipts,"checks":checks,"full_model_admission":False}
    dump(OUT/(source+'_pilot.json'),report)
    print(json.dumps(report,ensure_ascii=False,allow_nan=False),flush=True)

def boas():
    import mne
    from partial_signal_readers import NativeEdf
    selection_file=OUT/'BOAS_pilot_selection.json'
    if not selection_file.exists():selection_file=CACHE/'boas_pilot_selection.json'
    selection=json.loads(selection_file.read_text('utf8'))
    dump(OUT/'BOAS_pilot_selection.json',selection)
    receipts=[];records=[]
    for row in selection['records']:
        path=CACHE/'BOAS'/row['source_path']
        receipt=fetch(row['source_url'],path,expected_size=row['full_object_bytes'],etag=row['etag']);receipts.append(receipt)
        md5=digest(path,'md5');etag_match=md5==row['etag'].strip('"')
        if not etag_match:raise ValueError('BOAS complete MD5 does not match pinned single-part ETag')
        base=row['source_path'].removesuffix('_eeg.edf')
        for suffix in ['_events.tsv','_events.json','_channels.tsv','_eeg.json']:
            name=base+suffix
            receipts.append(fetch('https://s3.amazonaws.com/openneuro.org/ds005555/'+name,CACHE/'BOAS'/name))
        with NativeEdf(path) as reader:
            labels=reader.labels; channel_stats=[]
            invalid=[label for label in labels if reader.info(label)['pmax']<=reader.info(label)['pmin']]
            other=mne.io.read_raw_edf(str(path),exclude=invalid,preload=False,verbose='ERROR')
            for index,label in enumerate(labels):
                if label not in ['PSG_SPO2','PSG_THOR','PSG_ABD','PSG_CAN','PSG_THER']:continue
                info=reader.info(label);digital=reader.read(label,digital=True)
                basic={**info,"samples":len(digital),"digital_sha256":hashlib.sha256(digital.astype('<i4').tobytes()).hexdigest(),"digital_unique_count":int(len(np.unique(digital))),"valid_physical_calibration":label not in invalid}
                if label in invalid:
                    basic['reason']='Degenerate source physical range; physiological values not reconstructed.'
                    channel_stats.append(basic);continue
                signal=reader.read(label);dmin=info['dmin'];dmax=info['dmax'];differences=[]
                for start in [0,len(signal)//2,len(signal)-256]:
                    other_values=other.get_data(picks=[label],start=start,stop=start+256)[0]
                    if info['units']=='uV':other_values=other_values*1e6
                    differences.append(float(np.max(np.abs(other_values-signal[start:start+256]))))
                if max(differences)>1e-7:raise ValueError('Independent MNE calibration comparison failed')
                basic.update(minimum=float(signal.min()),maximum=float(signal.max()),percentiles=np.percentile(signal,[1,50,99]).tolist(),finite_fraction=float(np.isfinite(signal).mean()),digital_min_rail_fraction=float(np.mean(digital==dmin)),digital_max_rail_fraction=float(np.mean(digital==dmax)),adjacent_equal_fraction=float(np.mean(np.diff(digital)==0)),independent_MNE_first_middle_last_max_error=max(differences))
                if label=='PSG_SPO2':basic['fraction_in_50_to_100_percent']=float(np.mean((signal>=50)&(signal<=100)))
                channel_stats.append(basic)
            duration=float(reader.duration_seconds);other.close()
        with (CACHE/'BOAS'/(base+'_events.tsv')).open(encoding='utf8',newline='') as f:
            stage_rows=list(csv.DictReader(f,delimiter='\t'))
        manual=sorted(set(x['stage_hum'] for x in stage_rows))
        records.append({"record":row['record'],"file":row['source_path'],"bytes":path.stat().st_size,"sha256":receipt['sha256'],"md5_matches_pinned_http_etag":True,"duration_seconds":duration,"channels":channel_stats,"invalid_physical_calibration_channels":invalid,"four_named_channels_with_valid_calibration":'PSG_SPO2' not in invalid,"stage_columns":list(stage_rows[0]),"manual_stage_values":manual,"stage_rows":len(stage_rows),"stage_start_seconds":float(stage_rows[0]['onset']),"stage_last_end_seconds":float(stage_rows[-1]['onset'])+float(stage_rows[-1]['duration']),"respiratory_event_supervision_available":False,"full_model_admission":False})
        dump(OUT/'BOAS_pilot.json',{"records":records,"receipts":receipts,"status":"IN_PROGRESS"})
        print(json.dumps({"completed":row['record'],"duration_hours":duration/3600,"manual_stage_values":manual}),flush=True)
    dump(OUT/'BOAS_pilot.json',{"records":records,"receipts":receipts,"status":"THREE_ORIGINALS_PARSED_PARTIAL_ONLY","full_training_set_dedup_completed":False})

def bidmc_bulk():
    from partial_signal_readers import load_bidmc_native
    gate=json.loads((OUT/'BIDMC_native_pilot_validation.json').read_text('utf8'))
    if gate['status']!='PASS_NATIVE_FORMAT_CLOCK_AND_WAVEFORM_CROSSCHECK' or not all(r['partial_bulk_gate_pass'] for r in gate['records']):
        raise ValueError('BIDMC pilot gate not passed')
    official=hashes('BIDMC');records=[];all_receipts=[]
    def acquire_record(number):
        record=f'bidmc{number:02d}'
        names=[record+x for x in ['.hea','.dat','n.hea','n.dat','.breath']]+[f'bidmc_csv/bidmc_{number:02d}_Breaths.csv']
        receipts=[fetch(remote('BIDMC',name),CACHE/'BIDMC'/name,official[name]) for name in names]
        result=load_bidmc_native(CACHE,record);s=result['waveforms'];n=result['numerics'];breaths=result['breath_annotation_sample_numbers']
        annotation_checks=[]
        for i in range(breaths.shape[1]):
            column=breaths[:,i];column=column[np.isfinite(column)]
            annotation_checks.append({'rater':i+1,'out_of_range_count':int(np.sum((column<0)|(column>len(s['time_seconds'])))),'nonincreasing_pairs':int(np.sum(np.diff(column)<=0)),'duplicate_sample_numbers':int(len(column)-len(np.unique(column))),'reference_sequence_usable_without_repair':bool(np.all((column>=0)&(column<=len(s['time_seconds']))) and np.all(np.diff(column)>0))})
        h=hashlib.sha256()
        for label in sorted(s['columns']):
            h.update(label.encode());h.update(s['signals'][:,s['columns'].index(label)].astype('<f8').tobytes())
        oxy=n['signals'][:,n['columns'].index('SpO2')]
        r={"record":record,"duration_seconds":float(s['time_seconds'][-1]),"waveform_samples":len(s['time_seconds']),"sampling_hz":s['sampling_hz'],"native_numeric_hz":n['sampling_hz'],"signal_columns":s['columns'],"signal_units":s['units'],"numeric_columns":n['columns'],"numeric_units":n['units'],"native_checksums_pass":True,"finite_breaths_by_rater":np.isfinite(breaths).sum(axis=0).tolist(),"annotation_checks":annotation_checks,"annotations_silently_repaired":False,"spo2_finite_fraction":float(np.isfinite(oxy).mean()),"spo2_50_100_fraction":float(np.mean((oxy>=50)&(oxy<=100))),"canonical_all_channel_physical_hash":h.hexdigest(),"original_waveform_sha256":next(x['sha256'] for x in receipts if x['path'].endswith('/'+record+'.dat')),"manual_apnea_hypopnea_supervision":False,"strict_goal_credit":0,"count_unit":"published 8-minute ICU excerpt, not an original sleep night","provenance":"BIDMC derivative of MIMIC-II matched waveforms; parent cohort is not an independent additional source"}
        return r,receipts
    # At most 30 records in a bounded bulk batch, four download workers.
    for first in [1,31]:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futures={pool.submit(acquire_record,i):i for i in range(first,min(first+30,54))}
            for future in concurrent.futures.as_completed(futures):
                r,receipts=future.result();records.append(r);all_receipts+=receipts
                dump(OUT/'BIDMC_acquisition.json',{"status":"RUNNING","records":sorted(records,key=lambda x:x['record']),"receipts":all_receipts})
                print(json.dumps({'BIDMC_completed':len(records),'record':r['record']}),flush=True)
    groups={}
    for r in records:groups.setdefault(r['canonical_all_channel_physical_hash'],[]).append(r['record'])
    duplicates=[v for v in groups.values() if len(v)>1]
    dump(OUT/'BIDMC_acquisition.json',{"status":"ALL_53_NATIVE_RECORDS_AUDITED_PARTIAL_ONLY","records":sorted(records,key=lambda x:x['record']),"receipts":all_receipts,"duplicate_groups":duplicates,"dedup_scope":"Exact all-channel physical waveform comparison within this source. Not shifted-copy, full-training-set or person-level dedup.","strict_goal_credit":0,"full_training_set_dedup_completed":False})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['manifests','pilot','boas','bidmc_bulk']);parser.add_argument('--source',choices=list(SOURCES));args=parser.parse_args()
    if args.stage=='manifests':manifests()
    elif args.stage=='boas':boas()
    elif args.stage=='bidmc_bulk':bidmc_bulk()
    else:pilot(args.source)
