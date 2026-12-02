"""Conservatively group original PSG-Audio nights using source patient IDs.

Raw identity, contact, birth-date and device fields are never exported. Source
IDs provide grouping evidence, not independent proof of different people.
"""
from pathlib import Path,PurePosixPath
from collections import Counter,defaultdict
import argparse,hashlib,hmac,json,os,xml.etree.ElementTree as ET


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['root','manifest','private-output','public-output']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();assert 'experiment_ready' not in a.public_output.resolve().parts
    a.private_output.mkdir(parents=True,exist_ok=True);os.chmod(a.private_output,0o700)
    salt=a.private_output/'grouping_hmac.key'
    if not salt.exists():
        with salt.open('xb') as f:f.write(os.urandom(32))
        os.chmod(salt,0o600)
    key=salt.read_bytes();assert len(key)==32
    def digest(value):return hmac.new(key,value.encode(),hashlib.sha256).hexdigest()
    rows=[json.loads(s) for s in a.manifest.read_text().splitlines()]
    manuals=[r for r in rows if r['path'].startswith('/V3/APNEA_RML/') and r['path'].endswith('.rml')]
    assert len(manuals)==287;private=[];bad={'','0','-1','none','null','unknown','anonymous','n/a'}
    for row in manuals:
        f=a.root/'objects'/(row['official_md5'].lower()+'.rml');b=f.read_bytes()
        assert len(b)==row['bytes'] and hashlib.md5(b).hexdigest()==row['official_md5'].lower()
        doc=ET.fromstring(b);patients=[e for e in doc.iter() if e.tag.split('}')[-1]=='Patient'];assert len(patients)==1
        fields={e.tag.split('}')[-1]:(e.text or '').strip() for e in patients[0]}
        guid,dbid,patient_id=[fields[k] for k in ['DatabaseGUID','PatientDBID','PatientID']]
        primary=digest('DB\0'+guid+'\0'+dbid) if guid.lower() not in bad and dbid.lower() not in bad else None
        secondary=digest('PID\0'+patient_id) if patient_id.lower() not in bad else None
        demographics=digest('DEM\0'+fields.get('BirthDate','')+'\0'+fields.get('Gender',''))
        private.append({'record_id':PurePosixPath(row['path']).stem,'primary_key':primary,'secondary_key':secondary,
          'demographic_consistency_key':demographics,'original_RML_sha256':hashlib.sha256(b).hexdigest()})
    primary=set(r['primary_key'] for r in private if r['primary_key']);secondary=set(r['secondary_key'] for r in private if r['secondary_key'])
    # A cohort-wide constant identifier is uninformative (e.g. anonymization).
    use_primary=len(primary)>1;use_secondary=len(secondary)>1
    parent=list(range(len(private)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(i,j):parent[find(j)]=find(i)
    seen={};unresolved=[]
    for i,r in enumerate(private):
        values=[]
        if use_primary and r['primary_key']:values.append(('primary',r['primary_key']))
        if use_secondary and r['secondary_key']:values.append(('secondary',r['secondary_key']))
        if not values:unresolved.append(i)
        for value in values:
            if value in seen:union(i,seen[value])
            else:seen[value]=i
    # Unknown identities form one conservative group; never split them as if unique.
    for i in unresolved[1:]:union(unresolved[0],i)
    groups=defaultdict(list)
    for i,r in enumerate(private):groups[find(i)].append(r)
    public=[];conflicts=0
    for members in groups.values():
        ids=sorted(r['record_id'] for r in members);group='PSG_AUDIO:group_'+digest('GROUP\0'+'\0'.join(ids))[:24]
        conflict=len({r['demographic_consistency_key'] for r in members})>1;conflicts+=conflict
        for r in members:public.append({'record_id':r['record_id'],'person_group_id':group,'group_record_count':len(members),
          'source_identifier_evidence_available':bool((use_primary and r['primary_key']) or (use_secondary and r['secondary_key'])),
          'within_group_demographic_inconsistency':conflict,'original_RML_sha256':r['original_RML_sha256'],
          'independent_person_identity_verified':False})
    (a.private_output/'hashed_identity_audit.json').write_text(json.dumps({'records':private},indent=2)+'\n');os.chmod(a.private_output/'hashed_identity_audit.json',0o600)
    result={'status':'SOURCE_GROUPING_AUDITED_NOT_INDEPENDENT_IDENTITY_PROOF','original_RML_files_verified':len(private),
      'official_manifest_sha256':sha(a.manifest),'script_sha256':sha(Path(__file__)),'unique_database_patient_keys':len(primary),
      'unique_source_patient_ID_keys':len(secondary),'cohort_constant_IDs_ignored':True,'primary_identifier_used':use_primary,
      'secondary_identifier_used':use_secondary,'unresolved_identity_records':len(unresolved),'conservative_source_groups':len(groups),
      'groups_with_multiple_nights':sum(len(g)>1 for g in groups.values()),'groups_with_demographic_inconsistency':conflicts,
      'group_size_distribution':dict(Counter(len(g) for g in groups.values())),
      'raw_identity_contact_dates_exported':False,'HMAC_key_or_private_identifier_fingerprints_exported':False,
      'group_count_is_not_verified_participant_count':True,'records':sorted(public,key=lambda r:r['record_id']),
      'training_split_assignment_performed':False,'experiment_ready':False}
    a.public_output.parent.mkdir(parents=True,exist_ok=True);a.public_output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='records'}),flush=True)


if __name__=='__main__':main()
