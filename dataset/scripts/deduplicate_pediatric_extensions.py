"""Exact full-payload checks; this does not prove absence of partial reuse or shared people."""
import collections,hashlib,json
from qc_small_pediatric import BASE,dump

def main():
 files=['records_neonatal_robin.jsonl','records_pediatric_psg9.jsonl','records_isleeps_combined.jsonl'];rows=[];channels=collections.defaultdict(list);whole=collections.defaultdict(list);canonical=collections.defaultdict(list)
 for name in files:
  for line in (BASE/'catalog'/name).read_text(encoding='utf-8').splitlines():
   r=json.loads(line);q=r.get('signal_qc',r.get('full_signal_qc'));identity=r['dataset_id']+':'+r['record_id'];rows.append((identity,q))
   ds=[]
   for c in q['channels']:
    if c['all_constant']:continue
    digest=c['digital_samples_sha256'];ds.append(digest);channels[digest].append({'record':identity,'channel':c['name'],'samples':c['samples']})
   whole[hashlib.sha256(json.dumps(sorted(ds)).encode()).hexdigest()].append(identity);canonical[q['canonical_signal_sha256']].append(identity)
 target=lambda v:any('neonatal_robin:' in i or 'pediatric_psg9:' in i for i in v)
 exact_whole=[v for v in whole.values() if len(v)>1 and target(v)]
 repeated_channels=[v for v in channels.values() if len({c['record'] for c in v})>1 and target([c['record'] for c in v])]
 report={'new_datasets':['neonatal_robin','pediatric_psg9'],'new_record_count':28,'comparison_catalogs':files,'compared_record_count':len(rows),
  'all_nonconstant_channel_multiset_duplicates_involving_new_records':exact_whole,'any_nonconstant_full_channel_payload_matches_involving_new_records':repeated_channels,
  'new_canonical_signal_count':len({q['canonical_signal_sha256'] for i,q in rows if target([i])}),
  'known_control_duplicate_detected':[v for v in canonical.values() if len(v)>1],
  'hash_method':'Full original signed digital sample sequences encoded little-endian int32 per channel; unordered multiset permits channel rename/reorder; exclude globally constant channels. Also compare canonical calibration-aware hashes.',
  'limits':['No partial-window, resampling-invariant, or approximate waveform similarity test performed.','No shared-person conclusion follows from distinct signals.','UCDDB hashes represent physical float arrays, so they were not mixed with this digital-hash comparison.'],
  'source_cohort_context':'Robin:19 infants Tuebingen; pediatric9:9 young pediatric/neonatal patients Kansas City according to official sources.'}
 dump(BASE/'qc/pediatric_extensions_duplicate_audit.json',report);print(json.dumps({k:v for k,v in report.items() if k!='any_nonconstant_full_channel_payload_matches_involving_new_records'}));print('matching_full_channel_groups',len(repeated_channels))

if __name__=='__main__':main()
