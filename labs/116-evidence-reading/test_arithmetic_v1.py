from pathlib import Path
from fractions import Fraction
import json,unittest
from check_arithmetic_v1 import compute,rate_comparison,formula_comparison

class SourceArithmetic(unittest.TestCase):
    def test_footnote_has_two_different_denominators(self):
        r=rate_comparison('32.5','43.1');self.assertEqual(r['method_over_baseline'],'431/325');self.assertEqual(r['throughput_relative_increase'],'106/325');self.assertEqual(r['fixed_work_time_relative_reduction'],'106/431')
        self.assertEqual(Fraction(r['method_over_baseline'])*(1-Fraction(r['fixed_work_time_relative_reduction'])),1)
    def test_zero_rate_is_not_a_time_estimate(self):
        with self.assertRaisesRegex(ValueError,'positive'):rate_comparison('0','43.1')
    def test_same_subspace_counterexample(self):
        r=formula_comparison(2,'2');self.assertEqual(r['distance_squared'],'0');self.assertEqual(r['from_definition'],'1');self.assertEqual(r['derived_expression'],'1');self.assertEqual(r['printed_expression'],'1/2')
    def test_orthogonal_subspace_counterexample(self):
        r=formula_comparison(2,'0');self.assertEqual(r['from_definition'],'0');self.assertEqual(r['printed_expression'],'-1/2')
    def test_rank_one_alone_would_not_expose_the_parenthesis_issue(self):
        r=formula_comparison(1,'1');self.assertTrue(r['printed_matches_definition_for_this_case'])
    def test_selected_table_points_are_not_an_inference_test(self):
        data=json.loads((Path(__file__).parent/'numeric-inputs-v1.json').read_text(encoding='utf-8'));r=compute(data)
        self.assertEqual(r['table5_second_minus_first_percentage_points'],{'WikiSQL':'0','MultiNLI':'2/5'});self.assertFalse(r['upstream_model_execution']);self.assertIsNone(r['actual_model_results'])

if __name__=='__main__':unittest.main()
