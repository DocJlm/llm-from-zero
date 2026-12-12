import unittest
from script_state import compare, experiment, run, trace


class ChoiceTests(unittest.TestCase):
    def test_six_orders_after_like_exits(self):
        expected={'LMI':'M','LIM':'I','MLI':'M','MIL':'I','ILM':'I','IML':'I'}
        labels={'L':'LIKE','M':'MY','I':'IF'}
        for code, answer in expected.items():
            keys=[labels[s] for s in code]
            self.assertEqual(trace(keys,False)['winner'],labels[answer])
            self.assertEqual(trace(keys,True)['winner'],'LIKE')
            self.assertEqual(trace(keys,False,sort_all=True)['winner'],'IF')

    def test_changes_are_identifiable(self):
        rows=list(experiment())
        self.assertEqual(len({(tuple(r['keys']),r['matches']) for r in rows}),26)
        for field,n in [('sort2',2),('stack5',4),('sort5',6)]:
            for w in (1,2,4,8):
                case=compare(rows,field,w)
                self.assertEqual((case['mismatches'],case['total']),(n,26))
        self.assertEqual(compare(rows,'sort2',4)['mean_of_rates'],'1/12')
        self.assertEqual(compare(rows,'sort2',1)['mean_of_rates'],'1/13')

    def test_queue_snapshots_and_reply_position(self):
        choice=run('exhibit')
        self.assertEqual(choice['steps'],[['LIKE'],['LIKE','MY'],['LIKE','MY','IF']])
        self.assertEqual(choice['rejected'],['LIKE'])
        self.assertEqual(choice['tail'],'EXHIBIT IF IT OPENS EARLY')
        self.assertEqual([r['slot'] for r in choice['replies']],[1,2,3,1])
        self.assertEqual(choice['replies'][0],choice['replies'][3])
        self.assertEqual(run('exhibit',sort_all=True)['tail'],'IT OPENS EARLY')
        self.assertEqual(run('badge')['tail'],'YOUR BADGE BREAKS')
        self.assertEqual(run('badge',5)['tail'],'BADGE BREAKS')
        self.assertEqual(run('drawing')['tail'],'YOUR DRAWING')
        self.assertEqual(run('drawing')['rejected'],[])

    def test_fallback_and_unsupported_inputs(self):
        self.assertEqual(trace(['LIKE'],False)['winner'],'NONE')
        self.assertEqual(trace([],False)['winner'],'NONE')
        for keys, rank in [(['MY','MY'],2),(['NEW'],2),(['IF'],7)]:
            with self.assertRaises(ValueError):
                trace(keys,False,rank)


if __name__=='__main__':
    unittest.main()
