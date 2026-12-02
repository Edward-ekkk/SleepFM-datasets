"""Scientific boundary tests; real CURRENT and real-record checks are separate."""
import unittest
import numpy as np
from .build_sources import reference_plan


class LabelContract(unittest.TestCase):
    def annotations(self,events=(),unknown=False):
        rows=[{'label':'Lights off','start_sample32':0,'end_sample32':0},
              {'label':'Lights on','start_sample32':2560,'end_sample32':2560},
              {'label':'Sleep stage N2','start_sample32':0,'end_sample32':2560}]
        if unknown:rows[-1]['end_sample32']=45*32
        rows.extend({'label':'Hypopnea','start_sample32':a,'end_sample32':b} for a,b in events)
        return rows

    def target(self,events,unknown=False):
        return reference_plan(self.annotations(events,unknown),np.array([0],np.int64),2560)[0]['respiratory_target'][0]

    def test_exact_contiguous_five_seconds(self):
        self.assertEqual(self.target([(1281,1440)]),0)
        self.assertEqual(self.target([(1281,1441)]),1)

    def test_noncontiguous_sum_is_not_positive(self):
        self.assertEqual(self.target([(1280,1360),(1400,1480)]),0)

    def test_unknown_is_not_negative_or_positive(self):
        self.assertEqual(self.target([] ,True),-1)
        self.assertEqual(self.target([(1280,1600)],True),-1)

    def test_duplicate_event_rows_union_once(self):
        self.assertEqual(self.target([(1281,1441)]*2),self.target([(1281,1441)]))

    def test_outside_center_does_not_vote(self):
        self.assertEqual(self.target([(0,1280),(1600,2560)]),0)


if __name__=='__main__':unittest.main()
