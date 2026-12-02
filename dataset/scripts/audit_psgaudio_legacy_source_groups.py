"""Compare legacy original source identities with the verified V3 source audit.

Reuses the existing private HMAC key without exporting it or raw identifiers.
Source grouping is separate from waveform dedup and never proves independence.
"""
from pathlib import Path,PurePosixPath
from collections import defaultdict,Counter
import argparse,hashlib,hmac,json,os,xml.etree.ElementTree as ET


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['root','manifest','reference-manifest','reference-private-audit',
                 'reference-public-groups','hmac-key','private-output','public-output']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-version',choices=['V1','V2'],required=True)
    parser.add_argument('--expected-records',type=int,default=18);a=parser.parse_args()
    assert 'experiment_ready'not in a.public_output.resolve().parts
    key=a.hmac_key.read_bytes();assert len(key)==32
    def digest(value):return hmac.new(key,value.encode(),hashlib.sha256).hexdigest()
    old=json.loads(a.reference_private_audit.read_text())['records']
    public=json.loads(a.reference_public_groups.read_text())
    assert public['status']=='SOURCE_GROUPING_AUDITED_NOT_INDEPENDENT_IDENTITY_PROOF'
    assert public['official_manifest_sha256']==sha(a.reference_manifest)
    assert len(old)==public['original_RML_files_verified']==287
    published={x['record_id']:x for x in public['records']}
    assert len(published)==len(old) and {x['record_id']for x in old}==set(published)
    for r in old:assert r['original_RML_sha256']==published[r['record_id']]['original_RML_sha256']
    rows=[json.loads(s)for s in a.manifest.read_text().splitlines()if s.strip()]
    rows=[r for r in rows if r['path'].startswith('/'+a.source_version+'/APNEA_RML/')and r['path'].endswith('.rml')]
    assert len(rows)==a.expected_records
    bad={'','0','-1','none','null','unknown','anonymous','n/a'};new=[]
    for row in rows:
        f=a.root/'objects'/(row['official_md5']+'.rml');b=f.read_bytes()
        assert len(b)==row['bytes']and hashlib.md5(b).hexdigest()==row['official_md5']
        doc=ET.fromstring(b);patients=[e for e in doc.iter()if e.tag.split('}')[-1]=='Patient'];assert len(patients)==1
        fields={e.tag.split('}')[-1]:(e.text or '').strip()for e in patients[0]}
        guid,dbid,pid=[fields.get(k,'')for k in ['DatabaseGUID','PatientDBID','PatientID']]
        new.append({'record_id':PurePosixPath(row['path']).stem,
            'primary_key':digest('DB\0'+guid+'\0'+dbid)if guid.lower()not in bad and dbid.lower()not in bad else None,
            'secondary_key':digest('PID\0'+pid)if pid.lower()not in bad else None,
            'demographic_consistency_key':digest('DEM\0'+fields.get('BirthDate','')+'\0'+fields.get('Gender','')),
            'original_RML_sha256':hashlib.sha256(b).hexdigest()})
    assert len({r['record_id']for r in new})==len(new)
    assert {r['record_id']for r in new}.isdisjoint(published),'LEGACY_RECORD_ID_ALREADY_IN_V3'
    flags={k:len({r[k]for r in new if r[k]})>1 for k in ['primary_key','secondary_key']}
    old_flags={'primary_key':public['primary_identifier_used'],'secondary_key':public['secondary_identifier_used']}
    records=old+new;parents=list(range(len(records)));available={};unresolved=[];seen={}
    def find(i):
        while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
        return i
    def union(i,j):parents[find(j)]=find(i)
    for i,r in enumerate(records):
        enabled=old_flags if i<len(old)else flags
        values=[(k,r[k])for k in enabled if enabled[k]and r[k]];available[i]=bool(values)
        if not values:unresolved.append(i)
        for value in values:
            if value in seen:union(i,seen[value])
            else:seen[value]=i
    for i in unresolved[1:]:union(unresolved[0],i)
    groups=defaultdict(list)
    for i,r in enumerate(records):groups[find(i)].append(i)
    output=[]
    for members in groups.values():
        previous=[i for i in members if i<len(old)];current=[i for i in members if i>=len(old)]
        if not current:continue
        prior_groups={published[records[i]['record_id']]['person_group_id']for i in previous}
        conflict=len({records[i]['demographic_consistency_key']for i in members})>1
        group=next(iter(prior_groups))if len(prior_groups)==1 else 'PSG_AUDIO:group_'+digest('GROUP\0'+'\0'.join(sorted(records[i]['record_id']for i in members)))[:24]
        for i in current:
            r=records[i];output.append({'record_id':r['record_id'],'person_group_id':group,
                'group_record_count':len(members),'legacy_records_in_group':len(current),'previous_V3_records_in_group':len(previous),
                'source_identifier_evidence_available':available[i],'within_group_demographic_inconsistency':conflict,
                'bridges_multiple_previous_groups':len(prior_groups)>1,'original_RML_sha256':r['original_RML_sha256'],
                'independent_person_identity_verified':False})
    a.private_output.mkdir(parents=True,exist_ok=True);os.chmod(a.private_output,0o700)
    private_file=a.private_output/'hashed_identity_audit.json'
    private_file.write_text(json.dumps({'records':new},indent=2)+'\n');os.chmod(private_file,0o600)
    result={'status':'SOURCE_GROUPING_AUDITED_NOT_INDEPENDENT_IDENTITY_PROOF',
        'source_version':a.source_version,'original_RML_files_verified':len(new),'previous_V3_originals_compared':len(old),
        'official_manifest_sha256':sha(a.manifest),'reference_official_manifest_sha256':sha(a.reference_manifest),
        'reference_public_grouping_sha256':sha(a.reference_public_groups),'script_sha256':sha(Path(__file__)),
        'cohort_constant_IDs_ignored':True,'legacy_primary_identifier_used':flags['primary_key'],
        'legacy_secondary_identifier_used':flags['secondary_key'],
        'legacy_records_overlapping_previous_groups':sum(r['previous_V3_records_in_group']>0 for r in output),
        'legacy_records_with_demographic_inconsistency':sum(r['within_group_demographic_inconsistency']for r in output),
        'legacy_records_without_usable_source_identifiers':sum(not r['source_identifier_evidence_available']for r in output),
        'previous_group_identifiers_reused_when_unambiguous':True,'raw_identity_contact_dates_exported':False,
        'HMAC_key_or_private_identifier_fingerprints_exported':False,'waveform_dedup_complete':False,
        'training_split_assignment_performed':False,'experiment_ready':False,'records':sorted(output,key=lambda r:r['record_id'])}
    a.public_output.parent.mkdir(parents=True,exist_ok=True)
    a.public_output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k!='records'}),flush=True)


if __name__=='__main__':main()
