"""Read original semicolon/decimal-comma summary table; no waveform or event clock."""
import csv


def read_controlled_breathing_stats(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader((line for line in f if line.strip()),delimiter=';'))
    if not rows or not {'Device','gender','age','HR_6breaths/min'}.issubset(rows[0]):raise ValueError('Unexpected source table schema')
    parsed=[]
    for row in rows:parsed.append({k:(v if k in ('Device','gender') else float(v.replace(',','.'))) for k,v in row.items()})
    return {'source_rows':rows,'numeric_rows':parsed,'data_role':'participant_summary_statistics_only','signals':None,'sample_time':None,'apnea_event_truth':None,'timebase_training_ready':False}
