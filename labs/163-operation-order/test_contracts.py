import copy,itertools,tempfile,unittest
from pathlib import Path
import candidates,corpus,mechanisms,oracle,run,verify_saved
from common import VOCAB,IDS,require_assertions

W=dict(start=6,add=3,subtract=1,target=8,world_id='fixture',split='train',canonical_order=list('ABCD'),canonical_trace=[9,8,16,8],solution_count=0)

class Contracts(unittest.TestCase):
    def test_all_targets_of_configuration_stay_in_one_split(self):
        worlds,prompts,info=corpus.build();seen={}
        for w in worlds:
            key=(w['start'],w['add'],w['subtract'])
            seen.setdefault(key,[]).append(w)
        self.assertEqual(len(seen),256);self.assertEqual(info['eligible_configurations'],866)
        for group in seen.values():
            self.assertEqual(len(group),4);self.assertEqual(len({w['target'] for w in group}),4)
            self.assertEqual(len({w['split'] for w in group}),1)
        self.assertEqual([sum(g[0]['split']==s for g in seen.values()) for s in ['train','dev','test']],[192,32,32])
        self.assertEqual(len(prompts),2048)

    def test_subset_dp_matches_all_permutations(self):
        checked=0
        for start in range(32):
            for add in range(1,8):
                for sub in range(1,8):
                    expected=oracle.reachable(start,add,sub);actual={}
                    for order in itertools.permutations('ABCD'):
                        trace=corpus.execute(start,add,sub,order);checked+=1
                        if trace is not None:actual.setdefault(trace[-1],[]).append(tuple((ord(c)-65,v) for c,v in zip(order,trace)))
                    self.assertEqual({t:sorted(paths) for t,paths in actual.items()},expected)
        self.assertEqual(checked,37632)

    def test_vocabulary_and_boundaries(self):
        self.assertEqual(len(VOCAB),128);self.assertEqual(len(set(VOCAB)),128)
        self.assertEqual((IDS['A'],IDS['D'],IDS['N0'],IDS['N63']),(16,19,20,83))
        for start,a,b,order in [(1,1,1,'DABC'),(0,1,1,'BACD'),(32,1,1,'CABD')]:
            self.assertIsNone(corpus.execute(start,a,b,order))

    def test_multiple_certificates_are_accepted(self):
        for order,trace in [('ABCD',[9,8,16,8]),('ABDC',[9,8,4,8])]:
            w=dict(W,canonical_order=list(order),canonical_trace=trace)
            out=candidates.make_output(w,'ZH','correct_short')
            self.assertTrue(candidates.score(w,'ZH',out)['certificate_correct'])
            self.assertEqual(candidates.score(w,'ZH',out),oracle.grade(w,'ZH',out))

    def test_target_match_does_not_verify_certificate(self):
        for name in ['copy_target','copy_target_wrong_language','wrong_final','repeat_card','repeat_card_long','missing_eos']:
            out=candidates.make_output(W,'ZH',name);a=candidates.score(W,'ZH',out);b=oracle.grade(W,'ZH',out)
            self.assertEqual(a,b);self.assertIsNot(a['certificate_correct'],True)
        a=candidates.score(W,'ZH',candidates.make_output(W,'ZH','copy_target'))
        self.assertTrue(a['answer_matches_target']);self.assertFalse(a['steps_valid'])

    def test_format_rejections_and_short_circuit(self):
        good=candidates.make_output(W,'ZH','correct_short');bad=[[],good[:-1],good+[2],[True]+good[1:],good[:1]+[4.0]+good[2:],'not_a_list']
        for index,value in [(0,1),(1,6),(2,14),(3,20),(4,84),(11,13),(12,19),(13,0)]:
            v=good[:];v[index]=value;bad.append(v)
        note=candidates.make_output(W,'ZH','correct_note1')
        for index,value in [(13,14),(14,84),(15,2)]:
            v=note[:];v[index]=value;bad.append(v)
        bad.append(good[:-1]+[15,20,12]*7+[2])
        for out in bad:
            with self.subTest(output=out):
                a=candidates.score(W,'ZH',out);self.assertFalse(a['format_valid']);self.assertEqual(a,oracle.grade(W,'ZH',out))
                self.assertEqual(a['reward_units'],0);self.assertIsNone(a['certificate_correct']);self.assertIsNone(a['reward_parts']['task'])
        self.assertEqual(len(bad),18)

    def test_reward_and_group_filter(self):
        p=dict(prompt_id='fixture:ZH',world_id='fixture',split='train',locale='ZH')
        rows,groups=candidates.build([W],[p]);by={r['policy']:r for r in rows}
        self.assertEqual([by[x]['reward_units'] for x in ['correct_short','correct_note1','correct_note2','correct_long','correct_wrong_language','correct_wrong_language_long']],[11000,11000,11000,10000,10000,9000])
        self.assertEqual([g['filtered_zero_advantage'] for g in groups],[False,False,False,True])
        self.assertEqual(groups[1]['correct_count'],4);self.assertEqual(groups[2]['correct_count'],0)
        for g in groups:self.assertEqual(sum(g['centered_advantage_numerators']),0)

    def test_mechanism_independent_numeric_verification(self):
        p=dict(prompt_id='fixture:ZH',world_id='fixture',split='train',locale='ZH')
        rows,groups=candidates.build([W],[p]);m=mechanisms.build(rows,groups)
        self.assertEqual(oracle.verify_mechanisms(m,rows,groups)['mechanism_sections'],7)
        n=m['normalization'];self.assertAlmostEqual(n['objective'],n['accumulated_objective'],places=12)
        self.assertNotAlmostEqual(n['objective'],n['wrong_equal_microbatch_scaled_estimate'],places=6)
        bad=copy.deepcopy(m);bad['mixed_policy']['correct_sequence_ratio']='16/9'
        with self.assertRaises(ValueError):oracle.verify_mechanisms(bad,rows,groups)

    def test_strict_serialization_and_unknown_policy(self):
        for b in [b'{"x":1,"x":2}\n',b'{"x":NaN}\n',b'{ "x": 1 }\n']:
            with self.assertRaises(ValueError):verify_saved.load_bytes(b)
        with self.assertRaises(ValueError):oracle.same({'n':True},{'n':1})
        with self.assertRaises(ValueError):candidates.make_output(W,'ZH','invented')

    def test_existing_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            marker=Path(d)/'keep.txt';marker.write_text('keep',encoding='utf8')
            with self.assertRaises(FileExistsError):run.run(d)
            self.assertEqual(marker.read_text('utf8'),'keep')

if __name__=='__main__':
    require_assertions();unittest.main(verbosity=2)
