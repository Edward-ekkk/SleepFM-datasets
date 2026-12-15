"""Check whether the public RML has an existing official source, and inspect the feature table."""
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO,TextIOWrapper
import json
from pathlib import Path
import sys
from xml.etree import ElementTree
from zipfile import ZipFile
import requests

HERE=Path(__file__).resolve().parent
PREFIX='https://raw.githubusercontent.com/Solomon-Nderit/Evaluating-Noise-Reduction-Techniques/74be30cf90cd8ff261b0f164623ca009ba800601/'
ZIP='data/datasets/poc_dataset_2.zip'
RML='data/patient_description.rml'


def fetch(path,h):
    r=requests.get(PREFIX+path,timeout=(12,110))
    r.raise_for_status()
    if sha256(r.content).hexdigest()!=h:
        raise ValueError('Publisher file has changed')
    return r.content


def inspect():
    r=fetch(RML,'717154eaada649c78d8b1c5b17d5a7f4c253bc487a61f0a9addb1b5bcad1e770')
    official=HERE.parents[1]/'cloud_archive/downloads/athens_isleeps/athens_files.csv'
    with official.open(encoding='utf-8-sig') as f:
        matched=[a for a in csv.DictReader(f) if a['file_type']=='RML' and
                 int(a['bytes'])==len(r) and a['previously_read_sha256']==sha256(r).hexdigest()]
    assert len(matched)==1 and matched[0]['group']=='A001'
    # Do not export patient fields, dates or individual annotations.
    events=[e for e in ElementTree.fromstring(r).iter() if e.tag.rsplit('}',1)[-1]=='Event'
            and e.attrib.get('Family')=='Respiratory']
    assert all('Start' in e.attrib and 'Duration' in e.attrib for e in events)
    types=Counter(e.attrib['Type'] for e in events)
    z=fetch(ZIP,'2e2cd743421d9911031304a76e2777474801e227420b705686d3ba7f3008520c')
    with ZipFile(BytesIO(z)) as archive:
        members=[m for m in archive.infolist() if not m.is_dir()]
        assert len(members)==1 and members[0].file_size==106150915 and members[0].filename.endswith('.csv')
        with archive.open(members[0]) as stream:
            reader=csv.reader(TextIOWrapper(stream,encoding='utf-8-sig',newline=''))
            header=next(reader)
            assert len(header)==18
            counts=Counter()
            tail=[Counter() for _ in range(3)]
            for row in reader:
                counts[len(row)]+=1
                if len(row)==len(header):
                    for c,v in zip(tail,row[-3:]):
                        c[v]+=1
            assert set(counts)=={18}
    return dict(feature_archive=PREFIX+ZIP,zip_bytes=len(z),zip_sha256=sha256(z).hexdigest(),
                csv_bytes=members[0].file_size,columns=header,data_rows=counts[18],
                last_three_distinct_values=[len(c) for c in tail],
                rml_sha256=sha256(r).hexdigest(),rml_bytes=len(r),matches=matched,
                timed_respiratory_element_counts=dict(types),new_independent_records=0)


if __name__=='__main__':
    obj=inspect()
    print(obj['columns'],obj['data_rows'],obj['last_three_distinct_values'],obj['timed_respiratory_element_counts'])
    Path(sys.argv[1]).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf8')
