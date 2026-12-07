"""Preserve irregular sensor clocks and distinguish source raw values from normalized labels."""
import csv,io,zipfile
from pathlib import Path
import numpy as np

HEADERLESS_MEMBERS = {
    'data/inode_acc/raw/acc_normal.csv',
    'data/tens/synchronous_with_inode_acc/raw/tens_normal.csv',
}


def read_gdansk_pair(archive,raw_member):
    if not raw_member.startswith('data/') or '/raw/' not in raw_member or not raw_member.endswith('.csv') or '..' in raw_member.split('/'):raise ValueError('Expected original data/raw member')
    labelled=raw_member.replace('/raw/','/labelled/').removesuffix('.csv')+'.txt'
    archive=Path(archive)
    if archive.is_dir():
        # Pass the published dataset folder; members already begin with data/.
        root=archive.resolve()
        paths=[(root/n).resolve() for n in (raw_member,labelled)]
        for p in paths:p.relative_to(root)
        raw,label=[p.read_text('utf-8-sig') for p in paths]
    else:
        with zipfile.ZipFile(archive) as z:
            raw=z.read(raw_member).decode('utf-8-sig');label=z.read(labelled).decode('utf-8-sig')
    reader=csv.reader(io.StringIO(raw))
    first=next(reader);rows=list(reader);headerless=first!=['seconds','data']
    if headerless:
        if raw_member not in HEADERLESS_MEMBERS:raise ValueError('Unexpected raw column schema')
        rows.insert(0,first)  # Never discard a real first sample.
    a=np.asarray([[float(x) for x in row] for row in rows if row],dtype=float);b=np.loadtxt(io.StringIO(label),delimiter=',',ndmin=2)
    if a.shape[1]!=2 or b.shape[1]!=3:raise ValueError('Unexpected numeric schema')
    match=len(a)==len(b) and np.allclose(a[:,0],b[:,2],rtol=0,atol=1e-9)
    rawclock=bool(np.all(np.isfinite(a[:,0])) and np.all(np.diff(a[:,0])>0))
    labelclock=bool(np.all(np.isfinite(b[:,2])) and np.all(np.diff(b[:,2])>0))
    prefix_offsets=[offset for offset in (0,1) if len(a)>=len(b)+offset and np.allclose(a[offset:offset+len(b),0],b[:,2],rtol=0,atol=1e-9)]
    return {'raw_values':a[:,1],'source_raw_time_seconds':a[:,0],'source_normalized_values':b[:,0],'source_phase_labels':b[:,1],'source_label_time_seconds':b[:,2],'raw_headerless_first_sample_preserved':headerless,'raw_label_row_clock_matches':bool(match),'label_clock_raw_prefix_offsets':prefix_offsets,'raw_clock_strictly_increasing':rawclock,'label_clock_strictly_increasing':labelclock,'label_assignment_to_raw_status':'HOLD_NORMALIZATION_TIME_SUPPORT_NOT_VERIFIED','nominal_sampling_hz':25 if raw_member.startswith('data/inode_acc/') else 10,'raw_physical_units':'not independently calibrated','noise_label':999,'noise_label_is_not_hardware_failure_ground_truth':True,'apnea_event_truth':None,'timebase_training_ready':False}
