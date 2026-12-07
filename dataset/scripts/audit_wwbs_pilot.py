"""Verify complete selected raw members without expanding the 20 GB archive."""
import hashlib,json
import numpy as np
from stage_two_tier_payloads import REPO,dump
from wwbs_native_reader import read_wwbs_channels


def main():
    out=REPO/'dataset/catalog/two_tier/round012';selection=json.loads((out/'WWBS_pilot_selection.json').read_text('utf8'));archive=REPO/'private_cache/two_tier_round012/WWBS/WWBS Metrics Datasets.rar';rows=[];hashes={}
    for chosen in selection['selected']:
        r=read_wwbs_channels(archive,chosen['name']);assert r['full_member_bytes']==chosen['bytes'];s={}
        for name,c in r['channels'].items():
            t=c['published_timestamp'];v=c['values'];dt=np.diff(t);a={'samples':len(v),'blank_table_pairs':c['blank_pairs'],'incomplete_pairs':c['incomplete_pairs'],'nonnumeric_values':c['nonnumeric_values'],'empty_channel':len(v)==0}
            if len(v):
                finite=v[np.isfinite(v)];a.update({'first_timestamp':float(t[0]),'last_timestamp':float(t[-1]),'span_seconds_under_ms_clock':float((t[-1]-t[0])/1000),'nonfinite_times':int((~np.isfinite(t)).sum()),'nonincreasing_steps':int((dt<=0).sum()),'median_positive_step':float(np.median(dt[dt>0])) if (dt>0).any() else None,'max_step':float(np.max(dt)) if len(dt) else None,'finite_fraction':float(np.isfinite(v).mean()),'min':float(finite.min()) if len(finite) else None,'max':float(finite.max()) if len(finite) else None,'zero_values':int((v==0).sum())})
                a['time_and_values_sha256']=hashlib.sha256(t.astype('<f8').tobytes()+v.astype('<f8').tobytes()).hexdigest()
                if name=='RespPiezo':
                    edges=np.r_[0,np.flatnonzero(np.diff(v)!=0)+1,len(v)];lengths=np.diff(edges);j=int(np.argmax(lengths));lo,hi=int(edges[j]),int(edges[j+1]-1)
                    a['longest_exact_constant_run_samples']=int(lengths[j]);a['longest_exact_constant_run_span_seconds']=float((t[hi]-t[lo])/1000);a['longest_run_value']=float(v[lo]);a['constant_run_is_not_certified_clipping']=True
                    hashes.setdefault(a['time_and_values_sha256'],[]).append(chosen['name'])
            s[name]=a
        row={'member':chosen['name'],'source_header':r['source_header'],'table_rows':r['row_count'],'full_member_bytes':r['full_member_bytes'],'full_member_sha256':r['full_member_sha256'],'tar_complete_read_exit_zero':True,'channels':s,'no_rowwise_alignment':True};rows.append(row)
        report={'status':'PILOT_RUNNING' if len(rows)<len(selection['selected']) else 'THREE_COMPLETE_MEMBERS_AUDITED_PARTIAL_ONLY','archive_members_acquired':selection['archive_entries'],'native_records_audited':len(rows),'uncompressed_archive_bytes':selection['total_uncompressed_bytes'],'records':rows,'exact_complete_respiration_duplicates':[x for x in hashes.values() if len(x)>1],'clinical_event_windows':0,'strict_training_nights':0,'full_training_dedup_completed':False,'all_archive_records_numerically_audited':False,'clock_units':'milliseconds inferred from published hardware rates and independent per-channel timestamp increments; original timestamps preserved'}
        dump(out/'WWBS_native_audit.json',report);print(json.dumps({'record':chosen['name'],'respiration':s['RespPiezo'],'resp_quality':s['RespQuality'],'BR':s['BR']},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
