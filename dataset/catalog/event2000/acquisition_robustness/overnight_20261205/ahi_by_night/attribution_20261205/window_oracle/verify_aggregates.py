"""Reaggregate private night rows and check all published numbers locally."""
import json
import math
from pathlib import Path

from window_attribution import summarize

HERE=Path(__file__).resolve().parent


def verify(actual,expected):
    differences=[]
    def check(a,b):
        if isinstance(a,dict):
            assert set(a)==set(b)
            for k in a:check(a[k],b[k])
        elif isinstance(a,list):
            assert len(a)==len(b)
            for v,w in zip(a,b):check(v,w)
        elif isinstance(a,float):
            assert math.isclose(a,b,rel_tol=0,abs_tol=1e-12),(a,b)
            differences.append(abs(a-b))
        else:assert a==b,(a,b)
    check(actual,expected)
    return max(differences,default=0)


def transitions(rows):
    result={}
    for a,b in [('model_window_clusters','source_window_clusters'),
                ('source_event_onset_sleep','source_window_clusters')]:
        pair=[r for r in rows if all(r['grade'][k] is not None for k in (a,b))]
        counts=dict(n=len(pair),corrected=0,worsened=0,both_correct=0,both_wrong=0,different_grade=0)
        for r in pair:
            ca=r['grade'][a]==r['reference_grade'];cb=r['grade'][b]==r['reference_grade']
            counts['corrected']+=not ca and cb;counts['worsened']+=ca and not cb
            counts['both_correct']+=ca and cb;counts['both_wrong']+=not ca and not cb
            counts['different_grade']+=r['grade'][a]!=r['grade'][b]
        result[a+'_to_'+b]=counts
    severe=[r for r in rows if r['reference_grade']==3]
    result['source_severe']=dict(n=len(severe),
        model_window_still_severe=sum(r['grade']['model_window_clusters']==3 for r in severe),
        source_window_still_severe=sum(r['grade']['source_window_clusters']==3 for r in severe),
        source_onset_still_severe=sum(r['grade']['source_event_onset_sleep']==3 for r in severe))
    return result


def main():
    ath=json.loads((HERE/'athens_aggregate.json').read_bytes())
    mgh=json.loads((HERE/'mgh_aggregate.json').read_bytes())
    audit=json.loads((HERE/'mgh_unknown_audit.json').read_bytes())
    groups=[('Athens_pressure','athens','Pressure',ath['views']['Pressure']),
            ('Athens_thermal','athens','Thermistor',ath['views']['Thermistor']),
            ('MGH_registered_known','mgh','Airflow',mgh['all'])]
    for key in ['native_defined','geometric_AH_list_original_stage_scope']:
        groups.append(('MGH_'+key,'mgh_unknowns/'+key,None,audit[key]))
    receipt={};paired={}
    for name,folder,mode,expected in groups:
        rows=[json.loads(f.read_bytes()) for f in sorted((HERE/'private'/folder).glob('*.json'))]
        if mode is not None:rows=[r for r in rows if r['view']==mode]
        actual=summarize(rows)
        delta=verify(actual,expected)
        receipt[name]=dict(nights=len(rows),integer_fields_exact=True,max_float_abs_difference=delta)
        paired[name]=transitions(rows)
        print(name,len(rows),'verified',flush=True)
    (HERE/'local_reaggregation.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (HERE/'paired_transitions.json').write_text(json.dumps(paired,indent=2)+'\n')


if __name__=='__main__':main()
