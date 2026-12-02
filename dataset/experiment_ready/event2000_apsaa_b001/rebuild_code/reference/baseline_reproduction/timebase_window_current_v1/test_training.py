import tempfile
from pathlib import Path
import unittest
import numpy as np
import torch
from timebase_window_current_v1.runtime import fitting_rows, write, read, sha, validate_sources
from timebase_window_current_v1.train import binary_metrics, original_weights, focal, loader


class TrainingContracts(unittest.TestCase):
    def test_canonical_visits_cannot_cross_roles(self):
        rows=[dict(status='READY',usage_role=r,canonical_person_id='shhs:123') for r in ['train','val_select']]
        with self.assertRaisesRegex(ValueError,'CROSS_VISIT'):fitting_rows(rows,'train')

    def test_reserved_sibling_visit_cannot_train(self):
        rows=[dict(status='READY',usage_role='train',canonical_person_id='shhs:1'),
              dict(status='SEALED',usage_role='cp_calibration',canonical_person_id='shhs:1',reserved_patient=True)]
        with self.assertRaisesRegex(ValueError,'PROTECTED'):fitting_rows(rows,'train')

    def test_unknown_not_silently_negative(self):
        with self.assertRaises(ValueError):binary_metrics(np.array([0,-1]),np.array([.1,.2]))

    def test_focal_matches_original_mean_not_weighted_denominator(self):
        logits=torch.tensor([[1.,-1.],[0.,2.]],requires_grad=True);y=torch.tensor([0,1])
        w=original_weights([90,10]);ce=torch.nn.functional.cross_entropy(logits,y,reduction='none')
        expected=(w[y]*(1-torch.exp(-ce)).pow(2)*ce).mean()
        torch.testing.assert_close(focal(logits,y,w),expected,rtol=0,atol=0)

    def test_metric_boundary_ge(self):
        value=binary_metrics(np.array([0,1]),np.array([.49,.5]))
        self.assertEqual(value['accuracy'],1.)

    def test_atomic_json_replaces_whole_value(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'status.json';write(p,{'old':1});write(p,{'new':2})
            self.assertEqual(read(p),{'new':2})

    def test_oof_excludes_both_visits(self):
        rows=[dict(status='READY',usage_role='train',canonical_person_id=person,record_id=visit)
              for person,visit in [('a','shhs1a'),('a','shhs2a'),('b','shhs1b'),('b','shhs2b')]]
        fit=dict(train=['b'],val_cal=[],val_select=[])
        self.assertEqual([r['record_id'] for r in fitting_rows(rows,'train',fit)],['shhs1b','shhs2b'])

    def test_external_source_pin_is_enforced(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'code').mkdir();(root/'code/a.py').write_text('pass')
            write(root/'CONFIG.json',{});write(root/'METHOD_CONTRACT.json',{})
            external=root/'external.py';external.write_text('old')
            write(root/'SOURCE_RELEASE.json',dict(files={'a.py':sha(root/'code/a.py')},
                  config_sha256=sha(root/'CONFIG.json'),method_contract_sha256=sha(root/'METHOD_CONTRACT.json'),
                  external_sources={str(external):sha(external)}))
            validate_sources(root);external.write_text('new')
            with self.assertRaisesRegex(ValueError,'EXTERNAL_SOURCE_CHANGED'):validate_sources(root)

    def test_sampler_matches_original_and_resume(self):
        from torch.utils.data import DataLoader,TensorDataset
        ds=TensorDataset(torch.arange(29))
        for workers in (0,1):
            with self.subTest(workers=workers):
                settings=dict(workers=workers,batch_size=7,seed=42)
                old=DataLoader(ds,batch_size=7,num_workers=workers,shuffle=True,
                      generator=torch.Generator().manual_seed(42),persistent_workers=workers>0)
                gen=torch.Generator().manual_seed(42)
                new=loader(ds,settings,True,gen)
                flatten=lambda source:torch.cat([x[0] for x in source])
                torch.testing.assert_close(flatten(old),flatten(new),rtol=0,atol=0)
                state=gen.get_state()
                expected=flatten(old);actual=flatten(new)
                torch.testing.assert_close(expected,actual,rtol=0,atol=0)
                resumed=loader(ds,settings,True,torch.Generator().set_state(state),resumed=True)
                torch.testing.assert_close(expected,flatten(resumed),rtol=0,atol=0)


if __name__=='__main__':unittest.main()
