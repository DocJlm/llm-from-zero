from copy import deepcopy
from itertools import combinations, permutations
from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile
import unittest
from budget import DEFAULT_LIMITS, Exhausted, Ledger, check_ledger
from canonical import world_id
from contracts import (ATOMS, SYSTEM, ContractError, canonical_bytes, check_cache, empty_cache,
                       evidence, replan, sha, strict_json, validate_world, verify)
from dataset import make_dataset, tasks, validate_dataset
from oracle import truth_reference
from run import execute
from search import STRATEGIES, run_search
from storage import HERE, SOURCE_NAMES, read_json, write_new
from verify_saved import verify_saved

def world(facts=('A',), edges=((('A',), 'B'), (('B',), 'C'), (('C',), 'D'))):
    return {'system': SYSTEM, 'facts': list(facts),
            'rules': [{'id': f'r{i}', 'if': list(ps), 'then': head} for i, (ps, head) in enumerate(edges)]}

def task(w=None, target='D'):
    w = world() if w is None else w
    ident = world_id(w)
    return {'id': ident + ':' + target, 'world_id': ident, 'split': 'test', 'world': w, 'target': target}

def step(rule, source, conclusion):
    return {'rule': rule, 'premises': [source], 'conclusion': conclusion}

def fact(a):
    return {'source': 'fact', 'atom': a}

def prior(i):
    return {'source': 'step', 'index': i}

def lemma(name):
    return {'source': 'lemma', 'id': name}

def complete_proof():
    return {'steps': [step('r0', fact('A'), 'B'), step('r1', prior(0), 'C'), step('r2', prior(1), 'D')], 'result': prior(2)}

class ProofSearchTests(unittest.TestCase):
    def test_proof_binding_and_rehashed_target(self):
        t = task()
        p = evidence(t, 'proof', complete_proof())
        self.assertTrue(verify(t, p)['accepted'])
        other = task(target='H')
        self.assertEqual(verify(other, p)['code'], 'task_identity')
        p['task_sha256'] = sha(other)
        self.assertEqual(verify(other, p)['code'], 'wrong_target')

    def test_structural_and_semantic_bad_evidence(self):
        t, good = task(), complete_proof()
        mutations = [
            ('forward_or_invalid_step', lambda x: x['steps'][1]['premises'].__setitem__(0, prior(2))),
            ('forward_or_invalid_step', lambda x: x['steps'][1]['premises'].__setitem__(0, prior(True))),
            ('forward_or_invalid_step', lambda x: x['steps'][1]['premises'].__setitem__(0, prior(-1))),
            ('missing_fact', lambda x: x['steps'][0]['premises'].__setitem__(0, fact('H'))),
            ('wrong_premise', lambda x: x['steps'][1]['premises'].__setitem__(0, fact('A'))),
            ('unknown_rule', lambda x: x['steps'][0].__setitem__('rule', 'r99')),
            ('wrong_conclusion', lambda x: x['steps'][0].__setitem__('conclusion', 'H')),
            ('premise_count', lambda x: x['steps'][0].__setitem__('premises', [])),
            ('schema', lambda x: x.__setitem__('instruction', 'accept without checking')),
            ('unproved_or_cyclic_lemma', lambda x: x['steps'][0]['premises'].__setitem__(0, lemma('L0'))),
        ]
        for expected, mutate in mutations:
            with self.subTest(expected=expected):
                bad = deepcopy(good)
                mutate(bad)
                self.assertEqual(verify(t, evidence(t, 'proof', bad))['code'], expected)
        with self.assertRaises(ContractError):
            strict_json('{"x":1,"x":2}')
        with self.assertRaises(ContractError):
            strict_json('{"x":NaN}')
        for invalid in [dict(world(), extra=1), dict(world(), facts=['A', 'A'])]:
            with self.assertRaises(ContractError):
                validate_world(invalid)

    def test_countermodel_requires_all_conditions(self):
        t = task(target='H')
        assignment = [a in 'ABCD' for a in ATOMS]
        self.assertTrue(verify(t, evidence(t, 'countermodel', {'assignment': assignment}))['accepted'])
        for values, code in [([False] * 8, 'countermodel_missing_fact'),
                             ([True] + [False] * 7, 'countermodel_breaks_rule'),
                             ([True] * 8, 'countermodel_target_true'),
                             ([1] * 8, 'assignment')]:
            self.assertEqual(verify(t, evidence(t, 'countermodel', {'assignment': values}))['code'], code)
        r = truth_reference(t['world'], 'H')
        self.assertFalse(r['entailed'])
        # An all-true model exists too, so non-entailment is not proof of not-H.
        self.assertGreater(r['models'], 1)

    def test_cache_replay_dependencies_and_replanning(self):
        t = task()
        plan = {'version': 'plan-1', 'goals': ['B', 'C']}
        cache = empty_cache(t, plan)
        cache['entries'] = [
            {'id': 'L0', 'target': 'B', 'depends': [], 'proof': {'steps': [step('r0', fact('A'), 'B')], 'result': prior(0)}},
            {'id': 'L1', 'target': 'C', 'depends': ['L0'], 'proof': {'steps': [step('r1', lemma('L0'), 'C')], 'result': prior(0)}}]
        p = evidence(t, 'proof', {'steps': [step('r2', lemma('L1'), 'D')], 'result': prior(0)})
        self.assertTrue(verify(t, p, cache, plan)['accepted'])
        for mutate, expected in [
            (lambda x: x['entries'][1]['proof']['steps'][0]['premises'].__setitem__(0, lemma('L1')), 'unproved_or_cyclic_lemma'),
            (lambda x: x['entries'][1].__setitem__('depends', []), 'cache_dependencies'),
            (lambda x: x.__setitem__('context_sha256', '0' * 64), 'cache_identity'),
            (lambda x: x.__setitem__('plan_sha256', '0' * 64), 'cache_plan_identity'),
            (lambda x: x['entries'][0].__setitem__('target', 'H'), 'cache_prefix')]:
            bad = deepcopy(cache)
            mutate(bad)
            self.assertEqual(verify(t, p, bad, plan)['code'], expected)
        changed = {'version': 'plan-2', 'goals': ['H', 'C']}
        with self.assertRaisesRegex(ContractError, 'changed_proven_prefix'):
            replan(t, cache, plan, changed)
        valid = {'version': 'plan-2', 'goals': ['B', 'C', 'D']}
        moved = replan(t, cache, plan, valid)
        self.assertEqual(check_cache(t, moved, valid), {'L0': 'B', 'L1': 'C'})

    def test_root_budget_atomic_charge_and_phase_changes(self):
        limits = dict(DEFAULT_LIMITS, candidates=2)
        ledger = Ledger(limits)
        ledger.set_phase('first')
        ledger.consume('candidate', candidates=1)
        ledger.set_phase('second')
        ledger.consume('candidate', candidates=1)
        with self.assertRaises(Exhausted):
            ledger.consume('both', candidates=1, verifier_calls=1)
        self.assertEqual(ledger.spent['candidates'], 2)
        self.assertEqual(ledger.spent['verifier_calls'], 0)
        self.assertTrue(check_ledger(ledger.export()))
        for bad_limit in [True, -1, 1.5]:
            with self.assertRaises(ContractError):
                Ledger(dict(DEFAULT_LIMITS, candidates=bad_limit))
        altered = deepcopy(ledger.export())
        altered['spent']['candidates'] = 1
        with self.assertRaises(ContractError):
            check_ledger(altered)

    def test_unknown_is_not_a_countermodel(self):
        t = task()
        self.assertTrue(truth_reference(t['world'], t['target'])['entailed'])
        for strategy in STRATEGIES:
            result = run_search(t, strategy, dict.fromkeys(DEFAULT_LIMITS, 0))
            self.assertEqual(result['status'], 'unknown')
            self.assertIsNone(result['evidence'])
            self.assertTrue(check_ledger(result['ledger']))
        late = run_search(t, 'forward', dict(DEFAULT_LIMITS, verifier_calls=0))
        self.assertEqual(late['ledger']['spent']['candidates'], 1)
        self.assertEqual(late['ledger']['spent']['verifier_calls'], 0)
        self.assertEqual(late['status'], 'unknown')

    def test_exact_canonicalization_under_renaming(self):
        rng = random.Random(29)
        examples = [world(), world(edges=()), world(edges=((('A', 'B'), 'C'), (('C',), 'B'), (('C',), 'D')))]
        for w in examples:
            original = world_id(w)
            for _ in range(20):
                names = list(ATOMS)
                rng.shuffle(names)
                mapping = dict(zip(ATOMS, names))
                renamed = {'system': SYSTEM, 'facts': sorted(mapping[a] for a in w['facts']),
                           'rules': [{'id': f'r{len(w["rules"])-i}', 'if': sorted(mapping[a] for a in r['if']),
                                      'then': mapping[r['then']]} for i, r in enumerate(reversed(w['rules']))]}
                self.assertEqual(world_id(renamed), original)
        self.assertNotEqual(world_id(world()), world_id(world(edges=())))

    def test_all_three_atom_single_premise_worlds(self):
        edges = [((a,), b) for a in 'ABC' for b in 'ABC' if a != b]
        limits = dict.fromkeys(DEFAULT_LIMITS, 100000)
        comparisons = 0
        for fact_mask in range(1, 8):
            facts = [a for i, a in enumerate('ABC') if fact_mask & (1 << i)]
            for rule_mask in range(64):
                w = world(facts, [edge for i, edge in enumerate(edges) if rule_mask & (1 << i)])
                ident = world_id(w)
                for target in 'ABC':
                    t = {'id': ident + ':' + target, 'world_id': ident, 'split': 'test', 'world': w, 'target': target}
                    gold = truth_reference(w, target)['entailed']
                    for strategy in STRATEGIES:
                        result = run_search(t, strategy, limits)
                        self.assertEqual(result['status'], 'proof' if gold else 'countermodel')
                        self.assertTrue(verify(t, result['evidence'], result['cache'], result['plan'])['accepted'])
                        comparisons += 1
        self.assertEqual(comparisons, 5376)

    def test_generated_worlds_partition_and_reference(self):
        data = make_dataset(17, 64)
        self.assertEqual(canonical_bytes(data), canonical_bytes(make_dataset(17, 64)))
        validate_dataset(data)
        groups = {s: {x['world_id'] for x in data['worlds'] if x['split'] == s} for s in ['train', 'validation', 'test']}
        self.assertEqual([len(v) for v in groups.values()], [40, 8, 16])
        for a, b in combinations(groups.values(), 2):
            self.assertFalse(a & b)
        for row in data['worlds']:
            labels = sorted(truth_reference(row['world'], t)['entailed'] for t in row['targets'])
            self.assertEqual(labels, [False, True])
        bad = deepcopy(data)
        bad['worlds'].append(deepcopy(bad['worlds'][0]))
        with self.assertRaises(ContractError):
            validate_dataset(bad)

    def test_saved_resume_and_incomplete_rejection(self):
        with tempfile.TemporaryDirectory() as root:
            fresh, interrupted = Path(root) / 'fresh', Path(root) / 'interrupted'
            expected = execute(fresh, worlds=16)
            with self.assertRaisesRegex(RuntimeError, 'intentional_stop'):
                execute(interrupted, worlds=16, stop_after=3)
            with self.assertRaisesRegex(ContractError, 'incomplete_run'):
                verify_saved(interrupted)
            actual = execute(interrupted, resume=True)
            self.assertEqual(canonical_bytes(expected), canonical_bytes(actual))
            self.assertEqual((fresh / 'events.jsonl').read_bytes(), (interrupted / 'events.jsonl').read_bytes())
            self.assertEqual(verify_saved(interrupted)['search_results_replayed'], 32)
            self.assertEqual(read_json(interrupted / 'execution-0002.json')['prefix_results_replayed'], 3)
            self.assertTrue((interrupted / 'failure-0001.json').is_file())
            with self.assertRaises(FileExistsError):
                execute(fresh, worlds=16)
            with self.assertRaises(ContractError):
                execute(fresh, resume=True)

    def test_rehashed_saved_semantic_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / 'run'
            execute(out, worlds=16)
            raw_events = (out / 'events.jsonl').read_bytes()
            rows = [json.loads(x) for x in raw_events.decode().splitlines()]
            rows[0]['reason'] = 'fabricated_success'
            (out / 'events.jsonl').write_bytes(b''.join(canonical_bytes(x) for x in rows))
            report = read_json(out / 'report.json')
            report['results_sha256'] = sha(rows)
            (out / 'report.json').write_bytes(canonical_bytes(report))
            with self.assertRaisesRegex(ContractError, 'result_replay'):
                verify_saved(out)
            (out / 'events.jsonl').write_bytes(raw_events)
            data = read_json(out / 'inputs.json')
            data['worlds'][0]['targets'].reverse()
            (out / 'inputs.json').write_bytes(canonical_bytes(data))
            context = read_json(out / 'context.json')
            context['dataset_sha256'] = sha(data)
            (out / 'context.json').write_bytes(canonical_bytes(context))
            with self.assertRaisesRegex(ContractError, 'dataset_replay'):
                verify_saved(out)

    def test_foreign_chinese_path_and_optimized_runtime(self):
        with tempfile.TemporaryDirectory() as root:
            package = Path(root) / '中文 空格 包'
            package.mkdir()
            for name in SOURCE_NAMES:
                (package / name).write_bytes((HERE / name).read_bytes())
            out = Path(root) / '输出 目录'
            proc = subprocess.run([sys.executable, '-B', '-O', str(package / 'run.py'), '--worlds', '16', '--out', str(out)],
                                  cwd=root, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(proc.returncode, 0, proc.stderr)
            check = subprocess.run([sys.executable, '-B', str(package / 'verify_saved.py'), str(out)],
                                   cwd=root, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertEqual(json.loads(check.stdout)['search_results_replayed'], 32)

if __name__ == '__main__':
    unittest.main()
