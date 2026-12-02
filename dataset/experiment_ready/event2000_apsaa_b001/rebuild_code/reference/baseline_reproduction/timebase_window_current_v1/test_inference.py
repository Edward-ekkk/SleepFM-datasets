import ast
from pathlib import Path
import unittest

import numpy as np

from .inference import (FEATURE_NAMES,binary_metrics,evaluate_points,patient_features,
                        point_prediction,select_threshold,severity)


class InferenceTests(unittest.TestCase):
    def test_cluster_count_sleep_and_holes(self):
        intervals=np.array([[0,10],[10,20],[20,30],[30,40],[40,50],[60,70]],float)
        p=[.8,.8,.2,.8,.8,.8];s=[1,1,1,1,0,1]
        result=point_prediction(intervals,p,s,80,.5,include_clusters=True)
        self.assertEqual(result['predicted_cluster_count'],3)
        self.assertEqual(result['predicted_sleep_seconds'],50)
        self.assertEqual(result['predicted_ahi'],216)
        self.assertEqual([(r['start_seconds'],r['end_seconds']) for r in result['clusters']],[(0,20),(30,40),(60,70)])
        self.assertFalse(result['exact_event_boundaries'])

    def test_wake_splits_adjacent_positive_predictions(self):
        a=np.array([[0,10],[10,20],[20,30]])
        self.assertEqual(point_prediction(a,[1,1,1],[1,0,1],30,.5)['predicted_cluster_count'],2)

    def test_quality_hole_even_less_than_fifteen_seconds_breaks(self):
        a=np.array([[0,10],[11,21]])
        self.assertEqual(point_prediction(a,[1,1],[1,1],21,.5)['predicted_cluster_count'],2)

    def test_normal_window_breaks_cluster(self):
        a=np.array([[0,10],[10,20],[20,30]])
        self.assertEqual(point_prediction(a,[1,0,1],[1,1,1],30,.5)['predicted_cluster_count'],2)

    def test_no_sleep_and_empty_are_not_ahi_zero(self):
        r=point_prediction([[0,10]],[0.],[0.],10,.5)
        self.assertEqual(r['status'],'FAILED');self.assertIsNone(r['predicted_ahi'])
        self.assertIsNone(patient_features([[0,10]],[0.],[0.],10,.5))
        self.assertIsNone(point_prediction([],[],[],10,.5)['predicted_ahi'])
        self.assertEqual(point_prediction([[0,10]],[0.],[1.],10,.5)['predicted_ahi'],0)

    def test_grades_and_threshold_equality(self):
        self.assertEqual([severity(x) for x in (0,4.999,5,14.999,15,29.999,30)],[0,0,1,1,2,2,3])
        self.assertEqual(point_prediction([[0,10]],[.5],[.5],10,.5)['predicted_cluster_count'],1)

    def test_invalid_arrays_rejected(self):
        for a,p,s in [([[0,10],[0,10]],[1,1],[1,1]),([[0,9]],[1],[1]),
                      ([[0,10]],[np.nan],[1]),([[0,10]],[1.1],[1]),([[10,20],[0,10]],[1,1],[1,1])]:
            with self.assertRaises(ValueError):point_prediction(a,p,s,30,.5)

    def test_no_added_night_gate(self):
        result=point_prediction([[940,950]],[1],[1],40000,.5)
        self.assertEqual(result['status'],'SUCCESS')
        self.assertLess(result['coverage_fraction'],.9)

    def test_feature_schema_and_gap_accounting(self):
        f=patient_features([[10,20],[20,30],[50,60]],[.8,.4,.9],[.9,.8,.9],100,.5)
        self.assertEqual(set(f),set(FEATURE_NAMES))
        self.assertAlmostEqual(f['longest_gap_hours'],40/3600)
        self.assertEqual(f['coverage_components'],2)
        self.assertGreater(f['near_threshold_negative_fraction'],0)
        self.assertTrue(np.isfinite(list(f.values())).all())

    def test_exact_threshold_sweep_matches_exhaustive_candidates(self):
        rng=np.random.default_rng(4)
        for _ in range(30):
            y=rng.integers(0,2,40);p=np.round(rng.random(40),2)
            t,m=select_threshold(y,p)
            candidates=list(set(p))+[np.nextafter(p.max(),np.inf)]
            maximum=max(binary_metrics(y,p,t)['macro_f1'] for t in candidates)
            self.assertAlmostEqual(m['macro_f1'],maximum)
            self.assertEqual(m['confusion'],binary_metrics(y,p,t)['confusion'])

    def test_degenerate_all_negative_endpoint(self):
        t,m=select_threshold([0,0],[.2,1.])
        self.assertGreater(t,1.)
        self.assertEqual(m['accuracy'],1.)

    def test_original_vendor_threshold_function_parity(self):
        # Load exact vendored source functions without importing its GPU runtime.
        from sklearn.metrics import average_precision_score, roc_auc_score
        path=Path(__file__).with_name('vendor_runtime.py')
        tree=ast.parse(path.read_text(encoding='utf-8'))
        functions=[node for node in tree.body if isinstance(node,ast.FunctionDef)
                   and node.name in ('metrics','select_threshold')]
        self.assertEqual(len(functions),2)
        namespace=dict(np=np,roc_auc_score=roc_auc_score,
                       average_precision_score=average_precision_score)
        exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),namespace)
        rng=np.random.default_rng(42)
        for n in (1,2,3,10,100,1000):
            for _ in range(50):
                y=rng.integers(0,2,n);p=rng.integers(0,101,n)/100
                threshold,metrics=select_threshold(y,p)
                old_threshold,old_metrics=namespace['select_threshold'](y,p)
                self.assertEqual(threshold,old_threshold)
                for key in ('accuracy','macro_f1'):
                    self.assertEqual(metrics[key],old_metrics[key])

    def test_fractional_label_not_silently_truncated(self):
        with self.assertRaisesRegex(ValueError,'BINARY_LABELS'):
            select_threshold([0.,.7],[.2,.9])

    def test_metric_failures_remain_in_denominator(self):
        points=[dict(record_id='a',status='SUCCESS',predicted_ahi=2.),
                dict(record_id='b',status='FAILED',predicted_ahi=None),
                dict(record_id='c',status='SUCCESS',predicted_ahi=10.)]
        m=evaluate_points(points,{'a':2.,'b':20.,'c':None})
        self.assertEqual(m['accuracy'],.5)
        self.assertEqual(m['failed_nights'],1)
        self.assertEqual(m['unknown_reference_nights'],1)
        self.assertEqual(m['ahi_n'],1)
        self.assertEqual(m['confusion_with_reject_column'][2][4],1)


if __name__=='__main__':unittest.main()
