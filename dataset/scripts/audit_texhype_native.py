"""Audit all small native recordings after a fixed three-record parsing pilot."""
import collections,hashlib,json,re,zipfile
import numpy as np
from stage_two_tier_payloads import REPO,dump
from texhype_native_reader import read_texhype_native,read_texhype_derived_segments,STAMP,clock_ms


def main():
    out=REPO/'dataset/catalog/two_tier/round017';archive=REPO/'private_cache/two_tier_round017/TEXHYPE/TexHype_Dataset_Final.zip'
    with zipfile.ZipFile(archive) as z:
        prefixes=sorted(n.rsplit('/',1)[0] for n in z.namelist() if n.endswith('/ADC.TXT'))
        pilot=[prefixes[i] for i in [0,len(prefixes)//2,len(prefixes)-1]]
        pilot_status=[]
        for p in pilot:
            try:read_texhype_native(archive,p);pilot_status.append({'record':p,'status':'PARSED'})
            except ValueError as e:pilot_status.append({'record':p,'status':'HOLD','reason':str(e)})
        records=[];holds=[];groups=collections.defaultdict(list)
        for p in prefixes:
            try:read_texhype_native(archive,p)
            except ValueError as e:
                text=z.read(p+'/ADC.TXT').decode('ascii')
                bad=[{'line':i+1,'text':l} for i,l in enumerate(text.splitlines()) if l.strip() and not re.fullmatch(r'\s*(-?\d+);'+STAMP+r'\s*',l)]
                cleaned=z.read(p+'/ADC_processed.TXT').decode('ascii').splitlines()[1:]
                holds.append({'record':p,'status':'HOLD_MALFORMED_NATIVE_CLOCK_LINES','reason':str(e),
                              'malformed_line_count':len(bad),'examples':bad[:5],
                              'author_processed_text_equals_native_lines':cleaned==text.splitlines(),
                              'no_automatic_timestamp_repair':True})
                continue
            r=read_texhype_native(archive,p);v=r['adc_counts'];t=r['stored_clock_ms'];b=r['button_clock_ms'];dt=np.diff(t)
            processed=z.read(p+'/ADC_processed.TXT').decode('ascii').splitlines()
            assert processed[0]=='data;time'
            # Independent parsing of the author's cleaned copy verifies original values and clocks.
            pv=[];pt=[]
            for line in processed[1:]:
                if not line.strip():continue
                left,right=line.split(';');pv.append(int(left));match=re.fullmatch(STAMP,right);assert match;pt.append(clock_ms(match.groups()))
            adc_equal=np.array_equal(pv,v) and np.array_equal(pt,t)
            bp=z.read(p+'/Button_processed.TXT').decode('ascii');pb=[clock_ms(m.groups()) for m in re.finditer(STAMP,bp)]
            button_equal=np.array_equal(pb,b)
            csvs=[n for n in z.namelist() if n.startswith(p+'/') and n.endswith('_RR.csv')];derived=[]
            subject=p.split('/')[-2]
            for n in csvs:
                d=read_texhype_derived_segments(archive,n);label_subject=n.rsplit('/',1)[1].split('_')[0]
                derived.append({'member':n,'rows':len(d['bpm_labels']),'samples_per_row':300,'finite':bool(np.isfinite(d['signals']).all()),
                                'signal_min':float(d['signals'].min()),'signal_max':float(d['signals'].max()),
                                'bpm_min':float(d['bpm_labels'].min()),'bpm_max':float(d['bpm_labels'].max()),
                                'filename_subject_matches_parent':label_subject==subject,'filename_subject':label_subject,
                                'raw_clock_mapping_verified':False})
            h=hashlib.sha256(v.astype('<i8').tobytes()).hexdigest();groups[h].append(p)
            records.append({'record':p,'folder_participant':subject,'posture':p.split('/')[-1],
                            'samples':len(v),'first_last_span_seconds':float((t[-1]-t[0])/1000),
                            'nominal_sampling_hz':10,'step_ms_min':int(dt.min()),'step_ms_median':float(np.median(dt)),'step_ms_max':int(dt.max()),
                            'nonincreasing_steps':int(np.sum(dt<=0)),'gaps_over_150ms':int(np.sum(dt>150)),
                            'adc_min':int(v.min()),'adc_max':int(v.max()),'first_adc_value':int(v[0]),'zero_samples':int(np.sum(v==0)),
                            'raw_equals_author_cleaned_adc':bool(adc_equal),'button_count':len(b),
                            'button_exact_duplicate_timestamps':len(b)-len(np.unique(b)),
                            'button_backward_steps':int(np.sum(np.diff(b)<0)),
                            'button_intervals_under_500ms':int(np.sum((np.diff(b)>=0)&(np.diff(b)<500))),
                            'buttons_outside_adc_span':int(np.sum((b<t[0])|(b>t[-1]))),
                            'raw_equals_author_cleaned_buttons':bool(button_equal),'derived':derived,'value_sha256':h,
                            'clinical_event_supervision_windows':0})
    report={'status':'EIGHT_NATIVE_PARSED_TWO_CLOCK_FORMAT_HOLDS_PARTIAL_ONLY','pilot_selected_before_expansion':pilot,
            'pilot_outcomes':pilot_status,'whole_small_archive_was_already_acquired_no_further_download_after_pilot':True,
            'folder_participants':5,'native_posture_recordings_acquired':len(prefixes),'native_posture_recordings_parsed':len(records),'records':records,'holds':holds,
            'value_only_duplicate_groups':[g for g in groups.values() if len(g)>1],
            'derived_segments_are_not_independent_originals':True,'full_training_dedup_completed':False,
            'strict_training_nights_added':0,'new_TimeBase_evaluations':0}
    dump(out/'TEXHYPE_native_audit.json',report)
    for r in records:print(r['record'],r['samples'],r['first_last_span_seconds'],r['raw_equals_author_cleaned_adc'],r['button_exact_duplicate_timestamps'],r['buttons_outside_adc_span'],r['derived'])


if __name__=='__main__':main()
