"""Synthetic external population, outcome embargo and failure-denominator tests."""
from __future__ import annotations
import errno
import copy
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from unittest.mock import patch
from . import evaluation as ev
from . import common
from .inputs import write, sha

def population():
    return [dict(record_id=r,canonical_person_id=p,cohort=c,analysis_role='external',
                 source=dict(path='/registered/'+r,size=123,mtime_ns=456)) for r,p,c in
      [('mesa-sleep-0001','mesa:1','mesa'),('mros-visit1-aa0001','mros:aa0001','mros1'),('mros-visit2-aa0001','mros:aa0001','mros2')]]

class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()

    def test_metadata_projection_never_decodes_clinical_fields(self):
        path=self.root/'old.json'
        write(path,{'rows':[dict(record_id='abc',canonical_person_id='mesa:1',role='train',reference_ahi=123456.789,
              labels={'secret':'clinical-secret'},nested=['brace } [ quote " and slash \\'])]})
        original=json.loads;decoded=[]
        def audit(text,*args,**kwargs):decoded.append(text);return original(text,*args,**kwargs)
        with patch.object(ev.json,'loads',side_effect=audit):rows=ev.metadata_rows(path)
        self.assertEqual(rows,[dict(record_id='abc',canonical_person_id='mesa:1',role='train')])
        self.assertNotIn('123456.789',decoded);self.assertFalse(any('clinical-secret' in token for token in decoded))

    def test_list_and_records_layouts_project_equally(self):
        for i,obj in enumerate(([{'record_id':'x','ahi':5}],{'records':[{'record_id':'x','ahi':5}]})):
            path=self.root/str(i);write(path,obj);self.assertEqual(ev.metadata_rows(path),[{'record_id':'x'}])

    def test_crossvisit_people_are_not_pooled_as_independent(self):
        rows=population();history={'historic':[dict(record_id=rows[0]['record_id'],canonical_person_id='mesa:1',role='train')]}
        result=ev.freeze_population(rows,{'shhs:1'},{'shhs:2'},history,expected_counts={'mesa':1,'mros1':1,'mros2':1})
        self.assertEqual((result['records'],result['people'],result['mros_cross_visit_people']),(3,2,1))
        self.assertFalse(result['strict_new_untouched_test']);self.assertIn('not_study_blind',result['rows'][0]['exposure_status'])

    def test_canonical_fit_and_protected_overlap_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'BASE_FIT'):ev.freeze_population(population(),{'mros:aa0001'},set(),{})
        with self.assertRaisesRegex(ValueError,'PROTECTED'):ev.freeze_population(population(),set(),{'mesa:1'},{})
        with self.assertRaisesRegex(ValueError,'FULL_REGISTERED'):ev.freeze_population(population(),set(),set(),{},expected_counts={'mesa':3})

    def test_patient_failure_whitelist_never_caches_io_or_source_errors(self):
        self.assertTrue(ev._patient_failure(ValueError('NO_ORIGINAL_VALID_80_SECOND_WINDOWS')))
        errors=[OSError(code,'transient') for code in (errno.EIO,errno.ESTALE,errno.ENOSPC,errno.EMFILE)]
        errors += [ValueError('REGISTERED_HDF_SOURCE_CHANGED'),ValueError('OFFICIAL_REFERENCE_SOURCE_CHANGED'),KeyError('channel'),FileNotFoundError('unmounted'),RuntimeError('CUDA OOM')]
        self.assertTrue(all(not ev._patient_failure(error) for error in errors))

    def test_reference_id_visit_and_missing_outcomes_are_exact(self):
        sources={}
        for cohort,text,iid,ahi in [('mesa','mesaid,nsrr_ahi_hp3r_aasm15\n1,15\n2,999\n','mesaid','nsrr_ahi_hp3r_aasm15'),('mros1','nsrrid,nsrr_ahi_hp3r_aasm15\nAA0001,\n','nsrrid','nsrr_ahi_hp3r_aasm15'),('mros2','nsrrid,poahi3a\naa0001,30\n','nsrrid','poahi3a')]:
            path=self.root/(cohort+'.csv');path.write_text(text,encoding='latin1')
            sources[cohort]=dict(path=str(path),sha256=sha(path),id_column=iid,ahi_column=ahi,encoding='latin1')
        refs=ev._extract_references(dict(rows=population(),reference_sources=sources))
        self.assertEqual(len(refs),3);self.assertEqual(refs[0]['reference_grade'],2)
        self.assertIsNone(refs[1]['reference_ahi']);self.assertEqual(refs[2]['reference_grade'],3)
        self.assertNotIn(999,[r['reference_ahi'] for r in refs])

    def test_failed_predictions_stay_in_accuracy_and_f1_denominator(self):
        refs=[dict(record_id=str(i),reference_ahi=a,reference_grade=g) for i,(a,g) in enumerate([(2,0),(10,1),(25,2),(40,3)])]
        points=[dict(record_id=str(i),predicted_ahi=a,status='SUCCESS') for i,a in enumerate([2,10,25])]+[dict(record_id='3',predicted_ahi=None,status='FAILED')]
        result=ev.point_metrics(points,refs)
        self.assertEqual(result['accuracy_with_failures'],.75);self.assertEqual(result['accuracy_valid_predictions'],1)
        self.assertEqual(result['prediction_failures'],1);self.assertEqual(result['confusion_matrix'][3][4],1)

    def test_review_budget_counts_failures_and_combined_policy_separately(self):
        refs=[];points=[]
        for i in range(10):
            refs.append(dict(record_id=str(i),reference_ahi=2,reference_grade=0))
            points.append(dict(record_id=str(i),status='FAILED' if i<2 else 'SUCCESS',original_grade=0,review_required=i<3,
                 probability_methods={} if i<2 else {'x':{'original_grade_confidence':i/10}}))
        result=ev.review_metrics(points,refs,'x')
        self.assertEqual(result['fixed_review_results'][0]['automatic_fraction'],.8)
        self.assertFalse(result['fixed_review_results'][0]['review_budget_feasible'])
        self.assertEqual(result['fixed_review_results'][2]['actual_reviewed'],2)
        self.assertEqual(result['combined_policy']['automatic_fraction'],.7)

    def test_prepare_refuses_new_population_after_calibration_access(self):
        main=self.root/'main';patient=self.root/'patient';delivery=self.root/'delivery';patient.mkdir();write(patient/'CALIBRATION_ACCESS.json',{})
        with patch.object(common,'verify_delivery',return_value={'config':{},'artifact_sha256':{}}):
            with self.assertRaisesRegex(ValueError,'BEFORE_FINAL100_ACCESS'):ev.prepare_evaluation(main,patient,delivery)

    def test_outcomes_closed_without_complete_prediction_receipt(self):
        delivery=self.root/'delivery';write(delivery/'evaluation/PREDICTION_RESULT.json',dict(status='RUNNING'))
        with patch.object(common,'validate_deployment',return_value={}),patch.object(ev,'_manifest',return_value={'records':3}),patch.object(ev,'_identity',return_value={}),patch.object(ev,'_extract_references') as outcomes:
            with self.assertRaisesRegex(ValueError,'MUST_FREEZE_BEFORE_OUTCOMES'):ev.evaluate_evaluation(self.root/'main',self.root/'patient',delivery)
            outcomes.assert_not_called()

    def test_tampered_artifact_blocks_reference_access(self):
        delivery=self.root/'delivery';folder=delivery/'evaluation';write(folder/'PATIENT_SIGNALS.json',dict(predictions=[]))
        write(folder/'records/x.json',{'changed':True})
        write(folder/'PREDICTION_RESULT.json',dict(status='COMPLETE',identity={},records=3,reference_outcomes_read=False,signals_sha256=sha(folder/'PATIENT_SIGNALS.json'),prediction_artifacts_sha256={'records/x.json':'wrong'}))
        with patch.object(common,'validate_deployment',return_value={}),patch.object(ev,'_manifest',return_value={'records':3}),patch.object(ev,'_identity',return_value={}),patch.object(ev,'_extract_references') as outcomes:
            with self.assertRaisesRegex(ValueError,'ARTIFACT_CHANGED'):ev.evaluate_evaluation(self.root/'main',self.root/'patient',delivery)
            outcomes.assert_not_called()

    def test_real_enrich_and_record_verification_rebuild_raw_review_semantics(self):
        from timebase_window_current_v1 import probability as prob
        from timebase_window_current_v1.inference import point_prediction, patient_features
        from timebase_window_current_v1.test_probability import PROTECTED, sources
        from .test_adaptive import evidence
        from .test_inputs import fixture
        from . import adaptive, predict, inputs
        train, dev, cal = evidence(), evidence(32,'development'), evidence(100,'cal',True)
        source=sources(); configuration=dict(family='regularized',feature_set='reliability',regularization_c=1.)
        selection=prob.strict_development_receipt(train,dev,source,forbidden_people=PROTECTED,chosen_configuration=configuration)
        model=prob.fit_probability(train,source,feature_set='reliability',family='regularized',forbidden_people=PROTECTED,method_selection_receipt=selection)
        model=prob.calibrate_probability(model,cal,source,expected_people=PROTECTED[:100])
        scale=adaptive.fit_error_scale(train,source,alpha=1.,protected_people=PROTECTED)
        interval=adaptive.fit_interval_calibrator(scale,cal,source,expected_people=PROTECTED[:100])
        # A deliberately wide *synthetic* calibrator guarantees a multi-grade
        # final review flag while raw point_prediction.review_required is false.
        interval.pop('calibrator_sha256')
        for method in interval['methods'].values():method['quantiles']={'90':100.,'95':200.}
        interval=adaptive._seal(interval,'calibrator_sha256')
        spec,_=fixture(self.root); input_row=inputs.prepare_record(spec)
        starts=np.asarray(input_row['input_starts']); intervals=np.column_stack((starts+40,starts+50))
        p=np.zeros(len(starts));p[0]=.9;s=np.full(len(starts),.9)
        raw=point_prediction(intervals,p,s,input_row['recording_seconds'],.5,include_clusters=True)
        raw.update(features=patient_features(intervals,p,s,input_row['recording_seconds'],.5),
                   record_id=spec['record_id'],canonical_person_id=spec['canonical_person_id'],cohort='mesa',
                   input_source_proof=input_row['source_proof'],input_review_reasons=[],reference_outcomes_read=False)
        self.assertFalse(raw['review_required'])
        point=predict.enrich_point(raw,{'chosen':model},'chosen',interval)
        self.assertTrue(point['review_required'])
        main=self.root/'main';folder=self.root/'evaluation';record=spec['record_id'];relative='records/'+record
        write(main/'models/respiratory/checkpoints/DECODER.json',{'threshold':.5})
        write(self.root/'model.json',model);write(self.root/'interval.json',interval)
        write(folder/'inputs'/f'{record}.json',input_row)
        (folder/'records').mkdir(parents=True)
        np.savez_compressed(folder/(relative+'.npz'),intervals=intervals,respiratory_probability=p,sleep_probability=s)
        cached=dict(identity={},prediction=point,input_row_sha256=sha(folder/'inputs'/f'{record}.json'),arrays_sha256=sha(folder/(relative+'.npz')))
        write(folder/(relative+'.json'),cached);ev._record_html(folder/(relative+'.html'),point,dict(intervals=intervals,respiratory_probability=p,sleep_probability=s))
        manifest={'rows':[dict(record_id=record,canonical_person_id=spec['canonical_person_id'],cohort='mesa',input_spec=spec)]}
        deployment=dict(probability_models={'chosen':str(self.root/'model.json')},interval_calibrator=str(self.root/'interval.json'),primary_method='chosen')
        artifacts={name:sha(folder/name) for name in (relative+'.json',relative+'.npz',relative+'.html','inputs/'+record+'.json')}
        receipt=dict(identity={},prediction_artifacts_sha256=artifacts)
        ev._verify_record_predictions(main,folder,manifest,receipt,[point],deployment)
        # A disagreement follows the same raw->enrich path; confidence belongs
        # to the original grade, not to the maximum class probability.
        with patch.object(prob,'predict_probabilities',return_value=np.array([[.01,.9,.05,.04]])):
            disagree=predict.enrich_point(raw,{'chosen':model},'chosen',interval)
            self.assertTrue(disagree['grade_disagreement']);cached['prediction']=disagree
            write(folder/(relative+'.json'),cached)
            ev._verify_record_predictions(main,folder,manifest,receipt,[disagree],deployment)
        poisoned=copy.deepcopy(point);poisoned['features']['ahi']+=1;cached['prediction']=poisoned;write(folder/(relative+'.json'),cached)
        with self.assertRaisesRegex(ValueError,'NOT_REPRODUCIBLE'):
            ev._verify_record_predictions(main,folder,manifest,receipt,[poisoned],deployment)

if __name__=='__main__':unittest.main()
