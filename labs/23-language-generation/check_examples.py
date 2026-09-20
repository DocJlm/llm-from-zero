"""Closed-form probabilities, enumerated windows, and boundary tests."""
from collections import Counter
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

import language_generation as g


class SamplingChecks(unittest.TestCase):
    def test_softmax_known_ratio_and_shift(self):
        a = g.softmax([math.log(2),0,0])
        for value, expected in zip(a,[.5,.25,.25]): self.assertAlmostEqual(value,expected)
        for x,y in zip(a,g.softmax([1000+math.log(2),1000,1000])): self.assertAlmostEqual(x,y)

    def test_half_temperature_squares_probabilities(self):
        p = [.5,.25,.15,.1]
        actual = g.decode_distribution([math.log(x) for x in p],.5)['final']
        for x, expected in zip(actual,[.25/.345,.0625/.345,.0225/.345,.01/.345]):
            self.assertAlmostEqual(x,expected)

    def test_top_k_keeps_boundary_ties(self):
        self.assertEqual(g.top_k_filter([.4,.3,.3],2),[.4,.3,.3])
        self.assertEqual(g.top_k_filter([.5,.25,.15,.1],2),[2/3,1/3,0,0])

    def test_top_p_keeps_threshold_crossing_candidate(self):
        self.assertEqual(g.top_p_filter([.5,.25,.15,.1],.6),[2/3,1/3,0,0])
        self.assertEqual(g.top_p_filter([.5,.25,.15,.1],.5),[1,0,0,0])
        self.assertEqual(g.top_p_filter([.5,.25,.15,.1],.0001),[1,0,0,0])

    def test_filter_order_changes_support(self):
        p = [.5,.25,.15,.1]
        self.assertEqual(g.top_p_filter(g.top_k_filter(p,2),.6),[1,0,0,0])
        self.assertEqual(g.top_k_filter(g.top_p_filter(p,.6),2),[2/3,1/3,0,0])

    def test_disabled_filters_preserve_distribution(self):
        p = [.5,.25,.15,.1]
        self.assertEqual(g.top_k_filter(p,0),p)
        self.assertEqual(g.top_k_filter(p,100),p)
        self.assertEqual(g.top_p_filter(p,1),p)

    def test_cdf_intervals_and_zero_probability(self):
        for u, expected in ((0,0),(.499,0),(.5,1),(.75,2),(.999,3)):
            self.assertEqual(g.choose([.5,.25,.15,.1],u=u)[0],expected)
        self.assertEqual(g.choose([0,.5,0,.5],u=0)[0],1)
        self.assertEqual(g.choose([0,.5,0,.5],u=.5)[0],3)

    def test_actual_sampling_frequencies(self):
        rng = random.Random(11)
        expected = [.5,.25,.15,.1]
        counts = Counter(g.choose(expected,rng)[0] for _ in range(20000))
        for i,p in enumerate(expected): self.assertLess(abs(counts[i]/20000-p),.02)

    def test_seed_replay_and_local_rng(self):
        first = g.generate(seed=7)
        random.seed(1)
        for _ in range(20): random.random()
        self.assertEqual(first,g.generate(seed=7))
        self.assertNotEqual(first['trace'][0]['uniform_draw'],g.generate(seed=8)['trace'][0]['uniform_draw'])

    def test_manual_greedy_path_and_feedback(self):
        result = g.generate(greedy=True)
        self.assertEqual(result['generated_ids'],[1,3,4,6])
        self.assertEqual(result['full_text'],'我学AI。')
        self.assertEqual(result['trace'][2]['prefix'],['<BOS>','我','学','AI'])
        self.assertAlmostEqual(result['trace'][2]['probabilities']['raw'][4],.9)

    def test_eos_and_length_have_distinct_reasons(self):
        result = g.generate(prompt=('。',),greedy=True)
        self.assertEqual((result['generated_ids'],result['new_text'],result['stop_reason']),([6],'','eos'))
        short = g.generate(greedy=True,max_new_tokens=2)
        self.assertEqual((short['generated_ids'],short['stop_reason']),([1,3],'max_new_tokens'))
        self.assertEqual(g.generate(max_new_tokens=0)['trace'],[])

    def test_invalid_sampling_configuration(self):
        calls = [lambda:g.decode_distribution([0,1],0),lambda:g.top_p_filter([.5,.5],0),
                 lambda:g.top_k_filter([.5,.5],-1),lambda:g.softmax([-math.inf,-math.inf]),
                 lambda:g.choose([0,0],u=.1),lambda:g.choose([1],u=1),
                 lambda:g.generate(prompt=('<EOS>',)),lambda:g.generate(prompt=('陌生',))]
        for call in calls:
            with self.assertRaises(ValueError): call()


class EvaluationChecks(unittest.TestCase):
    def test_nll_from_large_logits(self):
        self.assertAlmostEqual(g.nll_from_logits([1000,999],1),math.log1p(math.e))
        self.assertTrue(math.isinf(g.nll_from_logits([0,-math.inf],1)))

    def test_known_joint_probability_and_perplexity(self):
        result = g.metrics([math.log(2),math.log(4),math.log(2)])
        self.assertAlmostEqual(result['nll_sum'],-math.log(1/16))
        self.assertAlmostEqual(result['perplexity'],16**(1/3))

    def test_weighted_tokens_not_mean_document_losses(self):
        combined = g.metrics([math.log(2)]+[math.log(4)]*3)
        self.assertAlmostEqual(combined['mean_nll'],7*math.log(2)/4)
        self.assertAlmostEqual(combined['perplexity'],2**(7/4))
        self.assertNotAlmostEqual(combined['perplexity'],3)
        self.assertNotAlmostEqual(combined['mean_nll'],1.5*math.log(2))

    def test_tokenization_changes_ppl_not_disclosed_bpb(self):
        two = g.metrics([math.log(2),math.log(2)],len('AI'.encode('utf-8')))
        one = g.metrics([math.log(4)],len('AI'.encode('utf-8')))
        self.assertEqual((two['perplexity'],one['perplexity']),(2,4))
        self.assertEqual(two['bits_per_byte'],one['bits_per_byte'])
        self.assertAlmostEqual(one['bits_per_byte'],1)
        self.assertEqual(len('中A'.encode('utf-8')),4)

    def test_shifted_valid_labels_not_unconditional_minus_batch(self):
        self.assertEqual(g.shifted_valid_count([[0,1,2,3]]),3)
        self.assertEqual(g.shifted_valid_count([[-100,-100,2,3]]),2)
        self.assertEqual(g.shifted_valid_count([[-100]*4]),0)
        self.assertEqual(g.shifted_valid_count([[0,1,2,3],[-100,-100,2,3]]),5)

    def test_overlapping_windows_score_every_target_once(self):
        for stride in (1,2,3):
            plan = g.window_plan(9,4,stride)
            targets = [i for w in plan for i in w['targets']]
            self.assertEqual(targets,list(range(1,9)))
            for w in plan:
                for i in w['targets']:
                    self.assertTrue(1 <= i-w['begin'] <= 3)
                    self.assertLess(i,w['end'])

    def test_nonoverlap_misses_chunk_first_positions(self):
        targets = [i for w in g.window_plan(9,4,4) for i in w['targets']]
        self.assertEqual(targets,[1,2,3,5,6,7])
        self.assertEqual(sorted(set(range(1,9))-set(targets)),[4,8])

    def test_context_changes_known_table_probability(self):
        tokens = ['我','学','AI','。','你','用','AI','。']
        slide = g.evaluate_windows(tokens,4,1)
        stride = g.evaluate_windows(tokens,4,3)
        a = next(r for r in slide['rows'] if r['position']==4)
        b = next(r for r in stride['rows'] if r['position']==4)
        self.assertEqual(a['context'],['我','学','AI'])
        self.assertEqual(b['context'],['AI'])
        self.assertAlmostEqual(a['nll'],-math.log(.9))
        self.assertAlmostEqual(b['nll'],-math.log(.4))

    def test_bos_eos_and_bpb_coverage(self):
        tokens = ['我','学','AI','。','你','用','AI','。']
        normal = g.evaluate_windows(tokens)
        no_bos = g.evaluate_windows(tokens,use_bos=False)
        eos = g.evaluate_windows(tokens,include_eos=True)
        chunk = g.evaluate_windows(tokens,stride=4)
        self.assertEqual(normal['stats']['valid_tokens'],8)
        self.assertEqual(no_bos['missing_text_positions'],[0])
        self.assertEqual(eos['stats']['valid_tokens'],9)
        self.assertIn('bits_per_byte',normal['stats'])
        for r in (no_bos,eos,chunk): self.assertNotIn('bits_per_byte',r['stats'])
        self.assertEqual(g.evaluate_windows([],include_eos=True)['stats']['valid_tokens'],1)

    def test_invalid_or_empty_evaluation_is_not_zero_loss(self):
        calls = [lambda:g.metrics([]),lambda:g.metrics([1],0),lambda:g.window_plan(1,4,1),
                 lambda:g.window_plan(9,4,5),lambda:g.window_plan(9,4,1.5),
                 lambda:g.evaluate_windows([]),lambda:g.nll_from_logits([0],2)]
        for call in calls:
            with self.assertRaises(ValueError): call()

    def test_cli_json_and_no_overwrite(self):
        with tempfile.TemporaryDirectory(prefix='language-generation-check-') as temp:
            directory = Path(temp)/'run'
            command = [sys.executable,'-X','utf8',str(Path(g.__file__)),'--out',str(directory)]
            first = subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(first.returncode,0,first.stderr)
            data = (directory/'report.json').read_bytes()
            report = json.loads(data)
            self.assertEqual(report['sampling']['greedy']['full_text'],'我学AI。')
            second = subprocess.run(command,capture_output=True,text=True)
            self.assertNotEqual(second.returncode,0)
            self.assertEqual((directory/'report.json').read_bytes(),data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
