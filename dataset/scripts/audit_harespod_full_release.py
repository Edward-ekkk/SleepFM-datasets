"""Stream both complete 7z archives once; do not expand the whole release to disk."""
import collections,hashlib,io,json,subprocess,tarfile
from pathlib import PurePosixPath
import numpy as np
from harespod_release_reader import read_harespod_table,parse_harespod_markers
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round020'
    manifest=json.loads((out/'HARESPOD_download_manifest.json').read_text('utf8'))
    pilot=json.loads((out/'HARESPOD_native_pilot_audit.json').read_text('utf8'))
    assert pilot['record_groups_numerically_audited']==3
    groups={};hashes=collections.defaultdict(list);member_hashes=[]
    for name in ['Data_Cons.7z','Data_Incomp.7z']:
        f=next(x for x in manifest['files'] if x['filename']==name);p=REPO/f['cache_path'];assert sha(p)==f['sha256']
        # libarchive reads the 7z and streams a transient tar on stdout; nothing is executed or written as extracted files.
        process=subprocess.Popen(['bsdtar','-cf','-','@'+str(p)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            with tarfile.open(fileobj=process.stdout,mode='r|') as archive:
                for member in archive:
                    if not member.isfile():continue
                    parts=PurePosixPath(member.name).parts
                    if len(parts)!=3 or '..' in parts:raise ValueError('Unexpected release layout')
                    branch,group,filename=parts
                    with archive.extractfile(member) as handle:b=handle.read()
                    assert len(b)==member.size
                    digest_file=hashlib.sha256(b).hexdigest();member_hashes.append({'archive':name,'member':member.name,'bytes':len(b),'sha256':digest_file})
                    rec=groups.setdefault((branch,group),{'group':group,'release_branch':branch,'channels':[],'altitude_markers':None})
                    if filename=='key_timestamp.txt':
                        rec['altitude_markers']=parse_harespod_markers(b.decode('utf-8-sig'));continue
                    if not filename.endswith('.csv'):raise ValueError('Unexpected non-CSV signal member')
                    r=read_harespod_table(io.BytesIO(b),filename);v=r['values'];t=r['timestamp_ns_naive'];dt=np.diff(t);finite=np.isfinite(v)
                    rows=b.decode('utf-8-sig').splitlines();assert len(rows)==len(v)
                    for index,line in enumerate(rows):
                        clock,number=line.split(',');value=float(number)
                        if clock!=r['source_timestamp_text'][index] or not (value==v[index] or (np.isnan(value) and np.isnan(v[index]))):raise ValueError('Independent native row mismatch')
                    valhash=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest();hashes[(r['signal_type'],valhash)].append(branch+'/'+group)
                    edges=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1,len(v)];j=int(np.argmax(np.diff(edges)));start,stop=int(edges[j]),int(edges[j+1])
                    rec['channels'].append({'file':filename,'signal':r['signal_type'],'processing_stage':r['processing_stage'],
                      'samples':len(v),'first_timestamp_ns_naive':int(t[0]),'last_timestamp_ns_naive':int(t[-1]),
                      'first_timestamp_text':str(r['source_timestamp_text'][0]),'last_timestamp_text':str(r['source_timestamp_text'][-1]),
                      'first_last_span_seconds':float((t[-1]-t[0])/1e9),'median_step_ms':float(np.median(dt)/1e6),
                      'min_step_ms':float(dt.min()/1e6),'max_step_ms':float(dt.max()/1e6),'nonincreasing_steps':int(np.sum(dt<=0)),
                      'gaps_above_1_5_median':int(np.sum(dt>1.5*np.median(dt))),'finite_fraction':float(finite.mean()),
                      'min':float(v[finite].min()) if finite.any() else None,'max':float(v[finite].max()) if finite.any() else None,
                      'zeros':int(np.sum(v==0)),'ones':int(np.sum(v==1)),
                      'longest_equal_value_run_samples':stop-start,'longest_equal_value_run_span_seconds':float((t[stop-1]-t[start])/1e9),
                      'units':r['units'],'normalized_by_author':r['normalized_by_author'],
                      'value_sha256':valhash,'timestamp_and_value_sha256':hashlib.sha256(t.astype('<i8').tobytes()+v.astype('<f8').tobytes()).hexdigest(),
                      'independent_complete_row_comparison':True})
                    if len(rec['channels'])==5:print('AUDITED',branch,group,flush=True)
            error=process.stderr.read().decode('utf8',errors='replace');code=process.wait()
            if code:raise RuntimeError('Archive stream failed: '+error)
        except BaseException:
            process.kill();process.wait();raise
    records=[]
    for key,record in sorted(groups.items()):
        assert {c['signal'] for c in record['channels']}=={'rsp','spo','spv','hr','prt'}
        begin=max(c['first_timestamp_ns_naive'] for c in record['channels']);end=min(c['last_timestamp_ns_naive'] for c in record['channels'])
        record['common_sensor_span_seconds']=max(0,(end-begin)/1e9)
        markers=record['altitude_markers']
        if markers:
            times=np.array([m['timestamp_ns_naive'] for m in markers['markers']],dtype=np.int64)
            markers['diagnostic_shift_hours_not_applied']={str(h):int(np.sum((times+h*3600*10**9>=begin)&(times+h*3600*10**9<=end))) for h in [-8,0,8]}
            markers['within_common_sensor_span_without_shift']=markers['diagnostic_shift_hours_not_applied']['0']
            markers['manual_alignment_still_required']=markers['within_common_sensor_span_without_shift']!=len(times)
        record['clinical_supervision_windows']=0;records.append(record)
    result={'status':'COMPLETE_RELEASED23_GROUPS_NUMERICALLY_AUDITED_PARTIAL_ONLY','records':records,
            'record_groups':len(records),'archive_branch_counts':dict(collections.Counter(r['release_branch'] for r in records)),
            'same_signal_value_duplicate_groups':[{'signal':k[0],'groups':v} for k,v in hashes.items() if len(v)>1],
            'full_training_dedup_completed':False,'strict_training_nights_added':0,'new_TimeBase_evaluations':0,
            'author_processing_not_undone':True,
            'physical_raw_ADC_or_original_unresampled_respiration_not_present':all(c['processing_stage'] in ['3filt','5cut'] for r in records for c in r['channels'] if c['signal']=='rsp')}
    dump(out/'HARESPOD_full_release_audit.json',result);dump(out/'HARESPOD_complete_member_hashes.json',{'files':member_hashes})
    print(json.dumps({k:v for k,v in result.items() if k not in ['records','same_signal_value_duplicate_groups']}),flush=True)


if __name__=='__main__':main()
