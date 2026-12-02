import copy
import unittest

import numpy as np

from .inference import FEATURE_NAMES,FEATURE_REVISION
from .probability import (attach_probabilities,build_oof_plan,calibrate_probability,
    evaluate_probabilities,fit_probability,predict_probabilities,strict_development_receipt,
    validate_evidence)


PROTECTED=[f'protected-{i:03d}' for i in range(125)]


def sources():
    return {task:dict(task=task,status='FROZEN',source_receipts_verified=True,
                checkpoint_sha256=('a' if task=='respiratory' else 'b')*64,
                old_checkpoint_loaded=False,train_people=['base-training-only'],
                calibration_people=['base-cal-only'],selection_people=['base-select-only'])
            for task in ('respiratory','sleep')}


def rows(n=40,prefix='fit',cal=False):
    result=[]
    for i in range(n):
        values={k:.2 for k in FEATURE_NAMES}
        ahi=[2.,8.,20.,40.][i%4]+(i%3)*.1
        values.update(ahi=ahi,event_count=ahi*6,predicted_sleep_hours=6.,coverage_fraction=.95,
                      observed_hours=7.,coverage_components=2.)
        person=PROTECTED[i] if cal else f'{prefix}-{i}'
        result.append(dict(record_id=f'shhs2-{prefix}-{i}',canonical_person_id=person,
            evidence_type='independent_calibration' if cal else 'oof',
            source_role='cp_calibration' if cal else 'train',feature_revision=FEATURE_REVISION,
            evidence_model_ids=['respiratory','sleep'],features=values,reference_ahi=ahi))
    return result


def receipt(feature_set='ahi_only',family='regularized',c=1.):
    return strict_development_receipt(rows(prefix='inner'),rows(12,prefix='dev'),sources(),
        forbidden_people=PROTECTED,chosen_configuration=dict(feature_set=feature_set,family=family,regularization_c=c))


class ProbabilityTests(unittest.TestCase):
    def test_cross_visit_identity_rejected(self):
        s=sources();s['respiratory']['train_people']=['fit-0']
        with self.assertRaisesRegex(ValueError,'CROSS_VISIT'):
            validate_evidence(rows(),s,evidence_type='oof',forbidden_people=PROTECTED)

    def test_calibration_people_cannot_indirectly_train_evidence(self):
        s=sources();s['respiratory']['train_people']=[PROTECTED[90]]
        with self.assertRaisesRegex(ValueError,'PROTECTED'):
            fit_probability(rows(),s,forbidden_people=PROTECTED)

    def test_strict_development_cannot_influence_probability_training_features(self):
        s=sources();s['sleep']['selection_people']=['dev-0']
        with self.assertRaises(ValueError):
            strict_development_receipt(rows(),rows(12,prefix='dev'),s,forbidden_people=PROTECTED,
                chosen_configuration=dict(feature_set='ahi_only',family='regularized',regularization_c=1.))

    def test_ahionly_and_reliability_share_same_ahi_basis(self):
        a=fit_probability(rows(),sources(),forbidden_people=PROTECTED)
        b=fit_probability(rows(),sources(),feature_set='reliability',forbidden_people=PROTECTED)
        self.assertEqual(a['design_names'],b['design_names'][:4])
        np.testing.assert_allclose(a['mean'],b['mean'][:4])
        p=predict_probabilities(a,[r['features'] for r in rows(4)])
        self.assertEqual(p.shape,(4,4));np.testing.assert_allclose(p.sum(1),1.)

    def test_calibration_requires_frozen_method_and_exact_people(self):
        model=fit_probability(rows(),sources(),forbidden_people=PROTECTED)
        cal=rows(100,prefix='cal',cal=True)
        with self.assertRaisesRegex(ValueError,'FROZEN_METHOD'):
            calibrate_probability(model,cal,sources(),expected_people=PROTECTED[:100])
        model=fit_probability(rows(),sources(),forbidden_people=PROTECTED,method_selection_receipt=receipt())
        with self.assertRaisesRegex(ValueError,'EXACT_PREDECLARED'):
            calibrate_probability(model,cal,sources(),expected_people=PROTECTED[:99])
        calibrated=calibrate_probability(model,cal,sources(),expected_people=PROTECTED[:100])
        self.assertEqual(calibrated['status'],'CALIBRATED')
        p=predict_probabilities(calibrated,[r['features'] for r in cal]);np.testing.assert_allclose(p.sum(1),1.)
        with self.assertRaisesRegex(ValueError,'REUSED'):
            calibrate_probability(calibrated,cal,sources(),expected_people=PROTECTED[:100])

    def test_calibration_source_excludes_the_entire_protected_pool(self):
        model=fit_probability(rows(),sources(),forbidden_people=PROTECTED,
                              method_selection_receipt=receipt())
        cal=rows(100,prefix='cal',cal=True)
        contaminated=sources()
        # This explored patient is absent from CAL itself but remains protected.
        contaminated['sleep']['selection_people']=[PROTECTED[124]]
        with self.assertRaisesRegex(ValueError,'PROTECTED_PERSON_USED_BY_CALIBRATION_SOURCE'):
            calibrate_probability(model,cal,contaminated,expected_people=PROTECTED[:100])

    def test_original_grade_confidence_is_not_max_probability(self):
        point=dict(status='SUCCESS',predicted_ahi=16.,original_grade=2)
        r=attach_probabilities(point,[.1,.6,.2,.1])
        self.assertEqual(r['original_grade_confidence'],.2)
        self.assertEqual(r['original_grade'],2)
        self.assertTrue(r['grade_disagreement'])
        self.assertEqual(r['probability_argmax_grade'],1)

    def test_failed_point_has_no_probability_invention(self):
        r=attach_probabilities(dict(status='FAILED',predicted_ahi=None),None)
        self.assertIsNone(r['grade_probabilities']);self.assertTrue(r['review_required'])

    def test_probabilistic_evaluation_uses_original_grade_for_review(self):
        r=rows(4)
        r[0]['features']['ahi']=20. # incorrect original grade despite model p supporting truth
        p=np.eye(4)*.7+.075
        out=evaluate_probabilities(r,p,scope='synthetic')
        self.assertEqual(out['original_grade_accuracy'],.75)
        self.assertEqual(out['probability_argmax_accuracy'],1.)
        self.assertEqual(out['review_results'][1]['grading_error_rate'],0.)

    def test_model_mutation_is_rejected(self):
        m=fit_probability(rows(),sources(),forbidden_people=PROTECTED)
        m['temperature']=2.
        with self.assertRaisesRegex(ValueError,'CHANGED'):
            predict_probabilities(m,[r['features'] for r in rows(4)])

    def test_shallow_tree_serialized_predictor(self):
        model=fit_probability(rows(),sources(),family='shallow_boosting',forbidden_people=PROTECTED)
        p=predict_probabilities(model,[r['features'] for r in rows(4)])
        self.assertEqual(p.argmax(1).tolist(),[0,1,2,3])

    def test_ordinal_location_scale_probabilities(self):
        model=fit_probability(rows(),sources(),family='ordinal_location_scale',forbidden_people=PROTECTED)
        p=predict_probabilities(model,[r['features'] for r in rows(4)])
        self.assertTrue((p>0).all());np.testing.assert_allclose(p.sum(1),1.)

    def test_oof_plan_has_strict_inner_exclusion_and_all_visits(self):
        manifest=[]
        for i in range(12):
            for visit in (1,2):
                manifest.append(dict(record_id=f'shhs{visit}-{i}',canonical_person_id=f'person-{i}',
                    usage_role='train',status='READY',train_eligible=True,eligible=True))
        for role in ('val_cal','val_select'):
            manifest.append(dict(record_id=f'shhs1-{role}',canonical_person_id=role,
                usage_role=role,status='READY',train_eligible=False,eligible=True))
        reservation=[dict(canonical_person_id=p,usage_role='cp_calibration' if i<100 else 'cp_evaluation')
                     for i,p in enumerate(PROTECTED)]
        plan=build_oof_plan(manifest,reservation,expected_shhs2_people=12)
        self.assertEqual(plan['extra_base_training_jobs'],10)
        dev=set(plan['fold_people'][0])
        for model in plan['models']:
            self.assertFalse(set(model['target_people'])&set(model['train_people']))
            self.assertTrue(set(PROTECTED)<=set(model['excluded_people_all_visits']))
            if model['name'].startswith('inner'):
                self.assertFalse(dev&set(model['train_people']))


if __name__=='__main__':unittest.main()
