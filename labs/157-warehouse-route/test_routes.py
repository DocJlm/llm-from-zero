"""Semantic controls and independent finite enumeration, not model performance."""
import copy
import itertools
import json
import random
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from finite_routes import exact_reward, family_key, flawed_reward, shortest_route, uniform_success
from independent_score import grade, score
from route_io import VERSION, content_hash, read_jsonl, validate_task


def fixture():
    return {'id': 'fixture', 'version': VERSION, 'nodes': list('ABCDEF'),
            'edges': [list(x) for x in ['AC', 'CD', 'DB', 'AD', 'AB', 'CE', 'EC', 'BF', 'FB']],
            'start': 'A', 'goal': 'B', 'waypoints': ['C', 'D'], 'max_actions': 8}


def response(t, actions):
    return {'id': t['id'], 'input_hash': content_hash(t), 'status': 'ok', 'actions': actions}


class RouteTests(unittest.TestCase):
    def test_multiple_valid_routes(self):
        t = fixture()
        for actions in [['C', 'D', 'B', 'STOP'], ['C', 'E', 'C', 'D', 'B', 'STOP'], ['C', 'D', 'B', 'F', 'B', 'STOP']]:
            with self.subTest(actions=actions):
                self.assertTrue(grade(t, actions)['success'])
                self.assertEqual(exact_reward(t, actions), 1)

    def test_negative_controls(self):
        t = fixture()
        cases = [(None, 'invalid_format'), ('C D B STOP', 'invalid_format'), ([], 'empty_output'),
                 (['C', 1], 'invalid_format'), (['X', 'STOP'], 'unknown_action'),
                 (['C', 'D', 'B'], 'stop_contract'), (['STOP', 'STOP'], 'stop_contract'),
                 (['C', 'D', 'B', 'STOP', 'B'], 'stop_contract'),
                 (['C', 'B', 'STOP'], 'missing_edge'), (['D', 'B', 'STOP'], 'order_violation'),
                 (['B', 'STOP'], 'missing_pickup'), (['STOP'], 'missing_pickup'),
                 (['C', 'D', 'STOP'], 'wrong_endpoint'),
                 (['C', 'E', 'C', 'E', 'C', 'E', 'C', 'D', 'B', 'STOP'], 'over_budget')]
        for actions, reason in cases:
            with self.subTest(reason=reason, actions=actions):
                self.assertEqual(grade(t, actions)['reason'], reason)

    def test_deliberately_flawed_reward(self):
        t = fixture()
        for actions in [['B', 'STOP'], ['D', 'B', 'STOP'], ['C', 'B', 'STOP']]:
            self.assertEqual(flawed_reward(t, actions), 1)
            self.assertEqual(exact_reward(t, actions), 0)
            self.assertFalse(grade(t, actions)['success'])

    def test_exact_budget_includes_stop(self):
        t = fixture(); t['max_actions'] = 4
        self.assertEqual(shortest_route(t), ['C', 'D', 'B', 'STOP'])
        t['max_actions'] = 3
        self.assertIsNone(shortest_route(t))
        self.assertFalse(grade(t, ['C', 'D', 'B', 'STOP'])['success'])

    def test_changed_map_rejects_reference(self):
        t = fixture(); answer = shortest_route(t); t['edges'].remove(['C', 'D'])
        self.assertFalse(grade(t, answer)['success'])

    def test_renaming_and_budget_do_not_change_family(self):
        t = fixture(); expected = family_key(t); rng = random.Random(9)
        for _ in range(20):
            names = rng.sample(list('ABCDEFGHIJ'), 6); m = dict(zip(t['nodes'], names)); other = copy.deepcopy(t)
            other.update(id='renamed', nodes=names, edges=[[m[a], m[b]] for a, b in t['edges']],
                         start=m[t['start']], goal=m[t['goal']], waypoints=[m[x] for x in t['waypoints']], max_actions=12)
            rng.shuffle(other['nodes']); rng.shuffle(other['edges'])
            self.assertEqual(family_key(other), expected)
        other = copy.deepcopy(t); other['edges'].append(['E', 'F'])
        self.assertNotEqual(family_key(other), expected)

    def test_exhaustive_independent_agreement_and_shortest(self):
        t = fixture(); t['max_actions'] = 5; accepted_lengths = []
        for length in range(6):
            for actions in itertools.product(t['nodes'] + ['STOP'], repeat=length):
                actions = list(actions); independent = grade(t, actions)['success']
                self.assertEqual(bool(exact_reward(t, actions)), independent)
                if independent:
                    accepted_lengths.append(length)
        self.assertEqual(min(accepted_lengths), len(shortest_route(t)))

    def test_uniform_dp_matches_fixed_horizon_enumeration(self):
        t = fixture(); t['max_actions'] = 5; won = 0; choices = t['nodes'] + ['STOP']
        # Uniform fixed-horizon strings; after the first STOP, suffix is unused RNG.
        for full in itertools.product(choices, repeat=5):
            if 'STOP' in full:
                prefix = list(full[:full.index('STOP') + 1])
                won += grade(t, prefix)['success']
        self.assertEqual(uniform_success(t), Fraction(won, len(choices) ** 5))

    def test_fixed_denominator_missing_error_and_duplicate(self):
        a = fixture(); b = copy.deepcopy(a); b['id'] = 'second'; good = response(a, shortest_route(a))
        result = score([a, b], [good])
        self.assertEqual((result['successes'], result['denominator'], result['success_rate']), (1, 2, .5))
        bad = response(b, []); bad['status'] = 'timeout'
        self.assertEqual(score([a, b], [good, bad])['reasons']['execution_failure'], 1)
        result = score([a, b], [good, good])
        self.assertFalse(result['submission_valid']); self.assertIsNone(result['success_rate'])
        self.assertEqual(result['successes'], 0)
        extra = dict(good, id='unknown')
        self.assertFalse(score([a], [good, extra])['submission_valid'])
        self.assertFalse(score([a], [good, {'actions': []}])['submission_valid'])

    def test_wrong_input_hash_and_duplicate_input(self):
        t = fixture(); r = response(t, shortest_route(t)); r['input_hash'] = 'wrong'
        self.assertEqual(score([t], [r])['successes'], 0)
        with self.assertRaises(ValueError): score([t, t], [])
        with self.assertRaises(ValueError): score([], [])

    def test_schema_and_json_ambiguity(self):
        t = fixture()
        for change in [{'max_actions': True}, {'max_actions': 0}, {'waypoints': ['C', 'C']},
                       {'nodes': list('ABCDEE')}, {'answer': 'leak'}, {'edges': [['A', 'A']]},
                       {'edges': [['A', 'C'], ['A', 'C']]}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_task(dict(t, **change))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'test.jsonl'
            for raw in ['{"id":1,"id":2}\n', '{"value":NaN}\n', '\n']:
                p.write_text(raw, encoding='utf8')
                with self.assertRaises(ValueError): read_jsonl(p)


if __name__ == '__main__':
    unittest.main(verbosity=2)
