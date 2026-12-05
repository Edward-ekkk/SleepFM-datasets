"""Audit scored versus unavailable respiratory centers for each real airflow view."""
import argparse
from pathlib import Path

from prepare_extension import check, jsonread, save, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['results', 'source', 'output']:
        p.add_argument('--'+key, type=Path, required=True)
    a = p.parse_args()
    report, source = jsonread(a.results), jsonread(a.source)
    check(report['status']=='complete' and report['native_summary_sha256']==sha(a.source),'bound complete cohort')
    sources = {r['record_id']:r for r in source['records']}
    result = []
    for r in report['records']:
        if r['status'] != 'scored':
            continue
        c = sources[r['record_id']]['counts']
        check(c['pressure_only']['valid']==c['thermal_only']['valid']==0,'native-exclusive windows need their own inference')
        check(c['pressure']==c['thermal']==c['common'] and r['positive']==c['common']['positive'],'comparable panels')
        by_sensor = {k:r['metrics'][k]['tp'] for k in ['pressure','thermal']}
        result.append(dict(record_id=r['record_id'],all_known=c['all']['known'],emitted_known=c['common']['known'],
            all_positive=c['all']['positive'],emitted_positive=c['common']['positive'],detected=by_sensor))
    totals = {k:sum(r[k] for r in result) for k in ['all_known','emitted_known','all_positive','emitted_positive']}
    totals['known_center_coverage']=totals['emitted_known']/totals['all_known']
    totals['positive_center_coverage']=totals['emitted_positive']/totals['all_positive']
    totals['absent_known']=totals['all_known']-totals['emitted_known']
    totals['absent_positive']=totals['all_positive']-totals['emitted_positive']
    sensors={}
    for k in ['pressure','thermal']:
        tp = sum(r['detected'][k] for r in result)
        check(tp==report['groups']['all']['pooled'][k]['tp'],'frozen detections')
        sensors[k] = {'tp':tp,'conditional_sensitivity':tp/totals['emitted_positive'],
            'all_known_positive_capture':tp/totals['all_positive']}
    save(a.output,{'scope':'Post hoc output-coverage accounting in the completed fixed nonpilot cohort, including abstentions. No imputation of unknown labels or source-held nights.',
        'source_sha256':sha(a.source),'results_sha256':sha(a.results),'scored_recordings':len(result),
        'held_from_fixed_roster':report['canonical_denominator']-len(result),'totals':totals,'sensors':sensors,
        'companion_channels':'All three non-airflow inputs held fixed. Original native masks independently reproduced and identical on the model input grid for these nights.',
        'records':result})


if __name__=='__main__':
    main()
