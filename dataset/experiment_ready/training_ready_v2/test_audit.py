import json,tempfile,unittest
from pathlib import Path
import numpy as np
from .audit import metrics,sha,union_stats

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'plan.npz'
        self.policy=json.loads((Path(__file__).parent/'POLICY.json').read_bytes())
    def tearDown(self):self.tmp.cleanup()
    def evaluate(self,n_signal,n_supervised,n_geometric=None):
        n_geometric=n_geometric or n_signal
        starts=np.arange(n_signal,dtype=np.int64)*10+900
        y=np.full(n_signal,-1,dtype=np.int8);y[:n_supervised]=0
        np.savez(self.path,input_starts_seconds=starts,respiratory_target=y,center_event_all_known=y>=0)
        row={'dataset_id':'UCDDB','record_id':'test','person_group_id':'UCDDB:test',
             'registry_state':'FINAL','event_training_ready':True,'duration_seconds':1800+80+(n_geometric-1)*10,
             'inference_windows':n_signal,'supervised_windows':n_supervised,'class_counts':[n_supervised,0],
             'input_geometry':{'channels':['Flow','SpO2','Thor','Abdo'],'sampling_hz':32,'input_seconds':80,'target_seconds':[40,50],'stride_seconds':10,'trim_each_end_seconds':900,'dtype':'float32'},
             'plan_path':'experiment_ready/test.npz','plan_sha256':sha(self.path),'signal_sha256':'a'*64}
        entry={'record':row,'batch':'.','source_registry':'experiment_ready/registry.jsonl','source_registry_sha256':'b'*64,'source_admission_sha256':'c'*64}
        return metrics(entry,self.path,self.policy)
    def test_overlapping_contexts_not_added(self):
        self.assertEqual(union_stats([0,10,20],80),(100,100))
        self.assertEqual(union_stats([0,10,40],10),(30,20))
    def test_four_hour_boundary_and_all_negative_allowed(self):
        result=self.evaluate(1440,1440)
        self.assertTrue(result['training_ready_v2']);self.assertEqual(result['unique_supervised_target_seconds'],14400)
        self.assertEqual(result['usable_signal_context_union_seconds'],14470)
        self.assertFalse(self.evaluate(1439,1439)['training_ready_v2'])
    def test_exact_signal_coverage_boundary(self):
        self.assertTrue(self.evaluate(1440,1440,1800)['training_ready_v2'])
        self.assertIn('SIGNAL_WINDOW_COVERAGE_LT_80PCT',self.evaluate(1440,1440,1801)['rejection_reasons'])
    def test_exact_known_label_boundary(self):
        self.assertTrue(self.evaluate(1800,1440)['training_ready_v2'])
        self.assertIn('KNOWN_LABEL_FRACTION_LT_80PCT',self.evaluate(1801,1440)['rejection_reasons'])
    def test_unknown_not_added_to_supervision(self):
        result=self.evaluate(1800,1440)
        self.assertEqual(result['unknown_target_windows'],360)
        self.assertEqual(result['unique_supervised_target_seconds'],14400)
        self.assertEqual(result['negative_windows'],1440)
    def test_policy_must_match_frozen_thresholds(self):
        self.policy['minimum_known_label_fraction_of_signal_windows']=0.7
        with self.assertRaisesRegex(ValueError,'FROZEN_V2_POLICY_CHANGED'):self.evaluate(1440,1440)

if __name__=='__main__':unittest.main()
