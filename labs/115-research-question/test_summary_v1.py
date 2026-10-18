import copy,json,unittest
from pathlib import Path
from summarize_v1 import summarize

class CountingContract(unittest.TestCase):
    def setUp(self):self.data=json.loads((Path(__file__).parent/'author-cases-v1.json').read_text(encoding='utf-8'))
    def test_hand_counted_contrast_and_denominators(self):
        r=summarize(self.data)
        self.assertEqual(r['paired_differences'],[0,1,-1,1,1,0,0,1])
        self.assertEqual(r['question_weighted_difference'],'3/8')
        self.assertEqual(r['equal_parent_difference'],'1/3')
        self.assertEqual(r['conditions']['B']['task_success'],'3/4')
        self.assertEqual(r['conditions']['B']['success_given_complete'],'6/7')
        self.assertEqual(r['conditions']['B']['completion_fraction'],'7/8')
        self.assertIsNone(self.data['cases'][5]['B']['success'])
    def test_unrun_is_not_silent_failure_or_a_point_estimate(self):
        self.data['cases'][5]['B']['state']='not_run';r=summarize(self.data)
        self.assertIsNone(r['question_weighted_difference']);self.assertIsNone(r['equal_parent_difference'])
        self.assertEqual(r['conditions']['B']['task_success_bounds'],['3/4','7/8'])
        self.assertEqual(r['difference_bounds'],['3/8','1/2'])
    def test_duplicate_question_rejected(self):
        self.data['cases'].append(copy.deepcopy(self.data['cases'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate'):summarize(self.data)
    def test_missing_condition_rejected(self):
        del self.data['cases'][0]['B']
        with self.assertRaisesRegex(ValueError,'missing_condition'):summarize(self.data)
    def test_missing_judgment_rejected(self):
        self.data['cases'][0]['B']['success']=None
        with self.assertRaisesRegex(ValueError,'invalid_success_label'):summarize(self.data)
    def test_timeout_cannot_claim_answer_quality(self):
        self.data['cases'][5]['B']['success']=False
        with self.assertRaisesRegex(ValueError,'invalid_success_label'):summarize(self.data)
    def test_all_unrun_is_full_range(self):
        for row in self.data['cases']:
            for c in ['A','B']:row[c]={'state':'not_run','success':None}
        r=summarize(self.data);self.assertEqual(r['difference_bounds'],['-1','1']);self.assertIsNone(r['conditions']['A']['success_given_complete'])
    def test_all_timeouts_are_task_failure_not_semantic_labels(self):
        for row in self.data['cases']:
            for c in ['A','B']:row[c]={'state':'timeout','success':None}
        r=summarize(self.data);self.assertEqual(r['question_weighted_difference'],'0');self.assertIsNone(r['conditions']['B']['success_given_complete'])

if __name__=='__main__':unittest.main()
