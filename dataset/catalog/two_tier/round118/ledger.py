"""Join fixed source registries, independently re-read plans and overlap evidence.

Run inside a Git checkout containing source metadata. A second lookup root for
a sparse checkout may be supplied as an argument. Every alternate file is
checked against the Git tree before use. No access state is changed.
"""
from pathlib import Path
from hashlib import sha1,sha256
from collections import Counter,defaultdict
import csv
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
DS=HERE.parents[2]
V='experiment_ready/training_ready_v2/'
CAT=HERE.parent
def obj(p):return json.loads(p.read_bytes())
def rows(p):return [json.loads(t)for t in p.read_text(encoding='utf-8-sig').splitlines()]
def csvrows(p):return list(csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines()))

def original_files(roots):
    def git(*cmd):return subprocess.check_output(['git','-C',str(DS.parent),*cmd])
    tokens=git('ls-tree','-r','-z','HEAD','--','dataset/experiment_ready','dataset/derived','LFS_OBJECTS.jsonl')
    hashes={t.split(b'\t')[1].decode():t.split(b'\t')[0].split()[2].decode()for t in tokens.split(b'\0')if t}
    def get(key):
        assert not Path(key).is_absolute()and '..'not in Path(key).parts
        if key not in hashes:return None
        for root in roots:
            f=root/key
            if f.is_file() and f.stat().st_size<24000000:
                b=f.read_bytes()
                if sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==hashes[key]:return b
        raise ValueError('Use a complete metadata checkout or a second Git root: '+key)
    return get,hashes

def training():
    totals={}
    for k,n in [('shhs_main',8080),('shhs_extra',541),('mesa_mros',5542)]:
        meta=obj(CAT/'round103/receipts.json')[k]
        batches=meta['batches']
        assert len(batches)==meta['planned_batches']==meta['completed_batches_verified']==18
        assert meta['covered_record_pairs']==1108*n and not meta['exact_existing_cache_fingerprint_pairs']
        for j,b in enumerate(batches):
            assert j==b['batch']and b['query_records']==min(64,1108-j*64)
            assert b['complete_result_records']==n and b['query_reference_pairs']==n*b['query_records']
            assert b['candidate_peak_entries']==b['results_with_candidates']==0
        totals[k]=meta['covered_record_pairs']
    thermal=obj(CAT/'round106/thermal_full.json')
    a,b=thermal['report'],thermal['independent']
    assert b['final'] and b['verified_receipts']==a['records']==472
    assert a['aggregate']==b['aggregate'] and a['receipt_chain_sha256']==b['receipt_chain_sha256']
    assert a['aggregate']['queries']==472*1108 and not a['aggregate']['exact_matches']and not a['aggregate']['review_peaks']
    return totals,a['aggregate']['queries']

def build(receipts,roots):
    get,hashes=original_files(roots)
    pick=lambda q:get('dataset/'+q)
    def lines(q):return [json.loads(t)for t in pick(q).decode('utf-8-sig').splitlines()]
    adm=json.loads(pick(V+'admission.json'))
    assert adm['status']=='HOLD_FINAL_VALIDATION_PENDING' and not adm['final_validation_complete']
    for q,h in adm['files_sha256'].items():
        assert sha256(pick(V+q)).hexdigest()==h,q
    index=lines(V+'registry.jsonl')
    rejected=lines(V+'held_records.jsonl')
    old=lines(V+'ALL_RECORD_METRICS.jsonl')
    kept={r['record_key']for r in index}
    omitted={r['record_key']for r in rejected}
    assert len(kept)==len(index)==1108 and len(omitted)==len(rejected)==367 and kept.isdisjoint(omitted)
    assert kept|omitted=={r['record_key']for r in old}and len(old)==1475
    initial={r['record_key']for r in old if r['training_ready_v2']}
    updated={r['record_key']for r in json.loads(pick(V+'THERMAL_REVISION_READER_VERIFICATION.json'))['records']}
    assert initial<=kept and kept-initial==updated and len(updated)==15
    reader=json.loads(pick(V+'READER_VERIFICATION.json'))
    smoke={r['record_key']:r for r in reader['records']}
    assert reader['registry_sha256']==adm['files_sha256']['registry.jsonl']and len(smoke)==len(reader['records'])==1108
    prior=rows(CAT/'round058/records.jsonl')
    assert [r['record_key']for r in index]==[r['record_key']for r in prior]
    assert [r['query_ordinal']for r in prior]==list(range(1108))
    assert len(set(r['source_signal_sha256']for r in index))==1108
    assert len(set(r['person_group_id']for r in index))==1108
    history=csvrows(CAT/'round114/progress.csv')
    add=csvrows(CAT/'round117/delta.csv')
    d=obj(CAT/'round117/delta.json')
    assert not d['issues'] and d['screen']['new_lags']==sum(int(v['requested'])for v in add)
    flags=Counter()
    for t in obj(CAT/'round115/triggers.json'):
        for p in t['rows']:
            assert p['triggers'] and all(u['original']==u['constant']and u['direct']==0 for u in p['triggers'])
            flags[p['ordinal']]+=1
    gaps=Counter()
    support=obj(CAT/'round117/support.json')
    for r in support['pairs']:
        assert r['ge600_ignore_query_mask']==r['ge600']==0
        gaps[r['ordinal']]+=1
    assert len(gaps)==46 and sum(gaps.values())==56 and len(flags)==9 and sum(flags.values())==12
    assert len(history)==len(add)==len(receipts)==len(index)
    primary,thermal=training()
    lfs={t['sha256']:t for t in map(json.loads,get('LFS_OBJECTS.jsonl').splitlines())}
    groups=defaultdict(Counter)
    byfile={}
    records=[]
    for i,row in enumerate(index):
        q=row['source_registry']
        parent=q.rsplit('/',1)[0]
        if q not in byfile:
            registry=pick(q)
            status=pick(parent+'/admission.json')
            script=pick(parent+'/reader.py')
            assert json.loads(status)['status']=='FINAL'
            content=[json.loads(y)for y in registry.splitlines()]
            table={(t['dataset_id'],t['record_id']):t for t in content}
            assert len(table)==len(content)
            byfile[q]=(table,[sha256(b).hexdigest()for b in [registry,status,script]])
        table,check=byfile[q]
        assert check==[row['source_'+k+'_sha256']for k in ['registry','admission','reader']]
        name=row['dataset_id']
        base=table[name,row['record_id']]
        geom=base['input_geometry']
        assert geom['channels']==['Flow','SpO2','Thor','Abdo']and geom['sampling_hz']==32
        assert geom['target_seconds']==[40,50] and geom['stride_seconds']==10 and geom['input_seconds']==80 and geom['trim_each_end_seconds']==900
        assert base['registry_state']=='FINAL'and base['event_training_ready']
        ref=next((r for r in base.get('references',[])if r.get('can_supervise_after_admission')),None)
        assert (ref or {}).get('reference','native_manual')==row['selected_reference']
        assert (ref or {}).get('array_prefix','')==row['selected_array_prefix']
        assert (ref or base)['class_counts']==[row['negative_windows'],row['positive_windows']]
        assert base['plan_path']==row['source_plan_path']
        route='official_rebuild'if name=='APSAA'else 'LFS'
        stat=groups[name]
        for k in ['signal','plan']:
            path='dataset/'+base.get(k+'_path',base.get('signal_npz_path'))
            digest=base.get(k+'_sha256',base.get('signal_npz_sha256'))
            assert digest==row['source_'+k+'_sha256']
            if route=='LFS':
                proof=lfs[digest]
                assert proof['anonymous_full_readback']=='PASS' and path in proof['paths']
                pointer='version https://git-lfs.github.com/spec/v1\noid sha256:%s\nsize %d\n'%(digest,proof['bytes'])
                raw=pointer.encode()
                assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==hashes[path]
                stat[k+'_bytes']+=proof['bytes']
            else:
                assert path not in hashes and not base['public_payload_redistribution_permitted']
                v=json.loads(pick(parent+'/publication_verification.json'))
                assert v['status']=='PASS'and v['all_selected_payloads_independently_rebuilt_sha256_identical']
        s=smoke[row['record_key']]
        assert s['status']=='PASS'and s['windows']==row['supervised_windows']and s['class_counts']==[row['negative_windows'],row['positive_windows']]
        h=history[i]
        r=receipts[i]
        assert i==r['ordinal']==int(h['public_ordinal'])==int(add[i]['public_ordinal'])
        assert r['sha256']==row['source_plan_sha256']and name==h['dataset_id']
        assert r['supervised']==row['supervised_windows']==int(h['supervised_windows'])
        assert r['positive']==row['positive_windows']==int(h['positive_windows'])
        assert r['target_seconds']==row['unique_supervised_target_seconds']==int(h['unique_supervised_target_seconds'])
        assert r['uninterrupted_seconds']==row['longest_supervised_target_run_seconds']
        assert r['unknown']==row['unknown_target_windows']
        assert flags[i]==int(h['union_alert_pairs'])and gaps[i]==int(h['other_key_insufficient_pairs'])
        assert int(h['equal_other_key_full_signals'])==int(h['strict_admitted'])==0 and int(h['audited_public_views'])==1630
        assert not any(int(add[i][k])for k in ['review','strong','unresolved'])
        stat.update(records=1,supervised=r['supervised'],target_seconds=r['target_seconds'],positive=r['positive'],
                    no_positive=int(not r['positive']),no_original_flag=int(not gaps[i]and not flags[i]),
                    only_numerical_alert=int(bool(flags[i])and not gaps[i]),continuity_pending=int(bool(gaps[i])),
                    all_zero_negative=int(not row['negative_windows']))
        records.append(dict(public_ordinal=i,dataset_id=name,delivery=route,plan_check=r['method'],
                supervised_windows=r['supervised'],positive=r['positive'],negative=r['supervised']-r['positive'],
                unknown=r['unknown'],nonoverlap_seconds=r['target_seconds'],longest_run_seconds=r['uninterrupted_seconds'],
                historical_alert_pairs=flags[i],continuity_gap_pairs=gaps[i],strict_admitted=0))
    total=sum(groups.values(),Counter())
    return dict(source_registries=len(byfile),summary=dict(total),by_source=dict(groups),previous_training_checks=primary,
            additional_training_flow_views=thermal,plan_routes=dict(Counter(r['method']for r in receipts)),
            initial_pass=len(initial),prior_repaired=len(updated),held=len(omitted),status=adm['status']),records

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    data,records=build(obj(HERE/'plan_receipts.json'),[DS.parent,*map(Path,sys.argv[1:])])
    assert data==obj(HERE/'candidate_audit.json')
    assert [{k:str(v)for k,v in r.items()}for r in records]==csvrows(HERE/'candidates.csv')
    print(data['summary'])
