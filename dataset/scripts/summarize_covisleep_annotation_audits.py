"""Validate coverage of the released COVISLEEP annotation streams; never admit data."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--headers',type=Path,required=True)
    p.add_argument('--stages',type=Path,required=True);p.add_argument('--audit',type=Path,action='append',required=True)
    p.add_argument('--completed-review',type=Path);p.add_argument('--allow-partial',action='store_true')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    cfg=read(a.input);headers=read(a.headers);stages=read(a.stages)
    expected={r['member']:r for r in cfg['records']};assert len(expected)==len(cfg['records'])==37
    assert headers['complete_all93_header_review'] and headers['headers_inspected']==93
    hs={r['member']:r for r in headers['records']};assert len(hs)==len(headers['records'])==93
    assert {n for n,r in hs.items() if 'EDF Annotations' in r['channel_labels']}==set(expected)
    assert stages['annotations_official_MD5_verified'] and stages['all_annotations_ZIP_CRC_verified']
    assert stages['non_checkpoint_csv_members']==93
    assert all(set(r['columns'])<={'','Time','Epoch ID','Sleep Stage'} for r in stages['column_schemas'])
    observed={};scripts=set()
    for path in a.audit:
        audit=read(path);assert audit['input_sha256']==sha(a.input);assert audit['admitted_event_records']==0
        assert len(audit['records'])==audit['audited'];scripts.add(audit['script_sha256'])
        for r in audit['records']:
            name=r['member'];assert name in expected and name not in observed, 'UNKNOWN_OR_DUPLICATE_MEMBER'
            x=expected[name];assert r['complete_member_crc_verified'] and r['CRC32']==x['zip']['CRC32']
            assert r['full_member_bytes']==x['zip']['uncompressed_bytes']
            assert r['header_sha256']==x['header']['header_sha256']==hs[name]['header_sha256']
            assert r['data_records']==hs[name]['data_record_count'] and r['annotation_channels']>0
            assert r['full_signal_QC_performed'] is False and r['admitted_event_records']==0
            observed[name]=r
    assert len(scripts)==1, 'MIXED_INDEPENDENT_PARSER_VERSIONS'
    missing=sorted(set(expected)-set(observed));complete=not missing
    if not a.allow_partial:
        assert complete, f'INCOMPLETE_37_MEMBER_COVERAGE: {len(missing)} missing'
        assert a.completed_review, 'COMPLETED_DOWNLOAD_REVIEW_REQUIRED'
    if a.completed_review:
        completed=read(a.completed_review)
        assert completed['status']=='ALL37_ANNOTATION_CHANNEL_RECORDS_REVIEWED_NOT_ADMITTED'
        rs={r['member']:r for r in completed['records']};assert len(rs)==len(completed['records'])==37
        assert set(rs)==set(expected) and completed['input_sha256']==sha(a.input)
        for name,r in observed.items():
            old=rs[name];assert old['full_member_sha256']==r['full_member_sha256'] and old['CRC32']==r['CRC32']
            assert old['annotation_count']==r['nonempty_annotation_texts']
            assert old['full_member_bytes']==r['full_member_bytes']
    rows=sorted(observed.values(),key=lambda r:r['member']);texts=sum(r['nonempty_annotation_texts'] for r in rows)
    result=dict(checked_utc=datetime.now(timezone.utc).isoformat(),
        status='COMPLETE_RELEASED_STREAM_INVENTORY_NOT_ADMITTED' if complete else 'PARTIAL_RELEASED_STREAM_INVENTORY_NOT_ADMITTED',
        original_EDF_headers_reviewed=93,EDF_headers_without_annotation_channel=56,
        annotation_channel_originals_required=37,independently_audited_originals=len(rows),missing_members=missing,
        full_original_bytes_rehashed=sum(r['full_member_bytes'] for r in rows),
        TAL_entries=sum(r['TAL_entries'] for r in rows),nonempty_annotation_texts=texts,
        max_timekeeping_clock_error_seconds=max((r['max_timekeeping_clock_error_seconds'] for r in rows),default=None),
        complete_stage_CSV_archive_verified=True,stage_CSVs_excluding_checkpoints=93,
        stage_CSV_byte_identity_not_waveform_dedup=True,whole_37_member_coverage=complete,
        all_released_EDF_annotation_channels_have_no_event_text=complete and texts==0,
        physiological_absence_of_apnea_claimed=False,full_archive_MD5_verified=False,
        full_signal_QC_or_CURRENT_window_validation_performed=False,admitted_event_records=0,
        input_sha256=sha(a.input),headers_evidence_sha256=sha(a.headers),stages_evidence_sha256=sha(a.stages),
        independent_parser_sha256=next(iter(scripts)),summary_script_sha256=sha(Path(__file__)),records=rows,
        scope='All93headers and the complete released staging archive; only listed original annotation streams have independent full SHA256/CRC/TAL rechecks. Missing members preclude full annotation coverage. A lack of event annotations does not imply event-negative physiology. No quartet/QC/dedup/model admission.')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['status','independently_audited_originals','whole_37_member_coverage','nonempty_annotation_texts','admitted_event_records']}))

if __name__=='__main__':main()
