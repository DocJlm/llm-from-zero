from fractions import Fraction
from pathlib import Path
import json,unittest
from oracle_v1 import calculate,text_tree,compare_rows
from replicate_v1 import checked_source

class ReplicationContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=json.loads((Path(__file__).parent/'fixture-v1.json').read_text(encoding='utf-8'))
    def test_hand_derived_fraction_reference(self):
        result=calculate(self.fixture)
        self.assertEqual(text_tree(result['outputs']),[['0','-3/20'],['751/1000','-229/1000'],['497/400','-53/50']])
        self.assertEqual(text_tree(result['delta']),[['-3/20','-33/200','51/200'],['3/25','9/100','-3/25']])
    def test_zero_adapter_cannot_detect_two_wrong_scale_references(self):
        correct=calculate(self.fixture,zero_b=True)['outputs']
        for mode in ['missing','double']:
            self.assertEqual(calculate(self.fixture,zero_b=True,scale_mode=mode)['outputs'],correct)
    def test_nonzero_fixture_has_precomputed_sensitivity(self):
        correct=calculate(self.fixture)['outputs']
        for mode,expected in [('missing',Fraction(117,1000)),('double',Fraction(351,1000))]:
            wrong=calculate(self.fixture,scale_mode=mode)['outputs']
            self.assertEqual(max(abs(a-b) for row,other in zip(correct,wrong) for a,b in zip(row,other)),expected)
    def test_absolute_and_relative_parts_have_different_jobs(self):
        self.assertTrue(compare_rows([[5e-7,1000.005]],[[0,1000]],atol=1e-6,rtol=1e-5)['passed'])
        self.assertFalse(compare_rows([[2e-6,1000]],[[0,1000]],atol=1e-6,rtol=1e-5)['passed'])
    def test_nonfinite_and_wrong_shape_are_not_close(self):
        self.assertFalse(compare_rows([[float('nan')]],[[0]],atol=1e-6,rtol=1e-5)['passed'])
        with self.assertRaisesRegex(ValueError,'shape'):
            compare_rows([[1,2]],[[1]],atol=1e-6,rtol=1e-5)
    def test_different_source_bytes_are_rejected_before_execution(self):
        class DifferentSource:
            def read_bytes(self):return b"raise RuntimeError('must never execute this source')"
        with self.assertRaisesRegex(ValueError,'upstream_sha_mismatch_before_execution'):
            checked_source(DifferentSource())

if __name__=='__main__':unittest.main()
