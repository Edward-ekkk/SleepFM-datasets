"""Regression checks for download denial, stale evidence and format boundaries."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from search_gate import evaluate, HERE

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'proof.json').write_text('{}')
        self.proof = dict(path='proof.json', sha256=hashlib.sha256(b'{}').hexdigest(), scope='Synthetic validation fixture only')
        self.policy = json.loads((HERE / 'SEARCH_POLICY.json').read_bytes())
        self.candidate = dict(search_control=dict(stage='SOURCE_CONFIRMED'), is_known_alias=False,
            source_checks={k:dict(status='PASS', evidence=self.proof) for k in self.policy['source_checks']},
            primary_release_documentation=self.proof, release_file_manifest=self.proof,
            signal_files=['night01.edf'], annotation_files=['night01.xml'],
            planned_sample_record_ids=['night01'], sample_selection_rationale='Single available format')

    def test_source_pass_only_allows_sample(self):
        self.assertTrue(evaluate(self.candidate, 'sample', self.root, self.policy)['allowed'])
        self.assertFalse(evaluate(self.candidate, 'bulk', self.root, self.policy)['allowed'])

    def test_absent_manual_labels_deny(self):
        del self.candidate['source_checks']['manual_respiratory_event_intervals']
        self.assertFalse(evaluate(self.candidate, 'sample', self.root, self.policy)['allowed'])

    def test_stale_evidence_deny(self):
        (self.root / 'proof.json').write_text('{"changed":true}')
        self.assertFalse(evaluate(self.candidate, 'sample', self.root, self.policy)['allowed'])

    def test_parked_or_alias_deny(self):
        self.candidate['search_control']['stage'] = 'STOP_REVIEWED_RELEASE'
        self.assertFalse(evaluate(self.candidate, 'sample', self.root, self.policy)['allowed'])
        self.candidate['search_control']['stage'] = 'SOURCE_CONFIRMED'
        self.candidate['is_known_alias'] = True
        self.assertFalse(evaluate(self.candidate, 'sample', self.root, self.policy)['allowed'])

    def test_bulk_is_bounded_to_validated_strata(self):
        self.candidate.update(search_control=dict(stage='SAMPLE_PASSED'),
            validated_samples=[dict(record_id='night01', stratum='formatA',
                checks={k:dict(status='PASS', evidence=self.proof)for k in self.policy['sample_checks']})],
            requested_bulk_strata=['formatA'], requested_bulk_records=20)
        result=evaluate(self.candidate,'bulk',self.root,self.policy)
        self.assertTrue(result['allowed']);self.assertFalse(result['training_admission_granted'])
        self.candidate['requested_bulk_strata']=['formatB']
        self.assertFalse(evaluate(self.candidate,'bulk',self.root,self.policy)['allowed'])
        self.candidate['requested_bulk_strata']=['formatA'];self.candidate['requested_bulk_records']=21
        self.assertFalse(evaluate(self.candidate,'bulk',self.root,self.policy)['allowed'])
        self.candidate['requested_bulk_records']=20;self.candidate['planned_sample_record_ids']=['different_night']
        self.assertFalse(evaluate(self.candidate,'bulk',self.root,self.policy)['allowed'])

    def test_outside_root_evidence_denied(self):
        self.candidate['release_file_manifest']=dict(path='../external.json',sha256='0'*64,scope='Outside')
        self.assertFalse(evaluate(self.candidate,'sample',self.root,self.policy)['allowed'])

if __name__=='__main__':
    unittest.main()
