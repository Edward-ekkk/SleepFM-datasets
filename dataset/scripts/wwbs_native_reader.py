"""Stream original UTF-16 TSV members; each sensor has its own time/value columns."""
from array import array
import csv,hashlib,io,subprocess
import numpy as np


class _HashingStream(io.RawIOBase):
    def __init__(self,raw):self.raw=raw;self.digest=hashlib.sha256();self.bytes=0
    def readable(self):return True
    def readinto(self,buffer):
        chunk=self.raw.read(len(buffer));buffer[:len(chunk)]=chunk;self.digest.update(chunk);self.bytes+=len(chunk);return len(chunk)


def read_wwbs_channels(archive,member,channels=('ECG','RespPiezo','RespQuality','BR','Activityclass','ECGLeadOn_Off','Markers')):
    if not member.endswith('.csv') or '/' in member or '\\' in member:raise ValueError('Expected original flat CSV member name')
    proc=subprocess.Popen(['tar','-xOf',str(archive),member],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    counter=_HashingStream(proc.stdout);text=io.TextIOWrapper(io.BufferedReader(counter),encoding='utf-16',newline='')
    data={};row_count=0
    try:
        note=text.readline().strip();reader=csv.reader(text,delimiter='\t');header=next(reader)
        for name in channels:
            if name+' Timestamp' not in header or name+' Value' not in header:raise ValueError('Missing requested channel '+name)
            data[name]={'index':header.index(name+' Timestamp'),'time':array('d'),'value':array('d'),'blank_pairs':0,'incomplete_pairs':0,'nonnumeric_values':[]}
        for row in reader:
            if len(row)!=len(header):raise ValueError('Unexpected source row width')
            row_count+=1
            for name,item in data.items():
                i=item['index'];t,v=row[i:i+2]
                if not t and not v:item['blank_pairs']+=1;continue
                if not t or not v:item['incomplete_pairs']+=1
                item['time'].append(float(t) if t else float('nan'))
                try:item['value'].append(float(v) if v else float('nan'))
                except ValueError:
                    item['value'].append(float('nan'));item['nonnumeric_values'].append({'source_row':row_count,'value':v})
        rc=proc.wait(timeout=20);err=proc.stderr.read().decode('utf8',errors='replace')
        if rc:raise ValueError('Archive member reader failed: '+err)
    finally:
        if proc.poll() is None:proc.terminate();proc.wait(timeout=20)
        text.close();proc.stdout.close();proc.stderr.close()
    for item in data.values():
        item['published_timestamp']=np.asarray(item.pop('time'));item['values']=np.asarray(item.pop('value'));item.pop('index')
    return {'source_header':note,'columns':header,'row_count':row_count,'channels':data,
            'full_member_bytes':counter.bytes,'full_member_sha256':counter.digest.hexdigest(),'archive_reader_exit_code':rc,
            'clock_unit':'milliseconds inferred consistently from source 250 Hz ECG/25 Hz RESP and 4/40 timestamp steps; original ticks retained',
            'no_rowwise_cross_channel_alignment':True,'clinical_apnea_events':None}
