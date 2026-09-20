"""Bounded standard-library chapter checks; no model, training, or external calls."""
import argparse
import ast
from contextlib import redirect_stdout
from fractions import Fraction as F
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = 'research/reading/retention-review-fixture.json'
CHAPTER = 'research/reading/retention-drafts/checking-retained-abilities.md'
REPORT = 'labs/54-small-sft/outputs/comparison-v2/report.json'


def identity(path):
    raw = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError('Preserve earlier arithmetic record')
    assert identity(FIXTURE)['sha256'] == '52492d0577137352d9ec9ca4ecfd515abb77aa4a670904d60a7c124b57455a11'
    fixture = json.loads((ROOT / FIXTURE).read_text(encoding='utf-8'))
    assert identity(REPORT)['sha256'] == 'd9bfe78f319382fae9ec5265bd2467e0db96051c0130825bb71992adc392bd9c'
    report = json.loads((ROOT / REPORT).read_text(encoding='utf-8'))
    chapter = (ROOT / CHAPTER).read_text(encoding='utf-8')
    checks, values = [], {}

    def check(name, condition, detail=None):
        if not condition:
            raise AssertionError(name)
        checks.append({'name': name, 'passed': True, 'detail': detail})

    pairs = {}
    for name, row in fixture['paired_tasks'].items():
        total = sum(row.values())
        before = row['both_correct'] + row['before_only']
        after = row['both_correct'] + row['after_only']
        pairs[name] = {'n': total, 'before': before, 'after': after,
                       'delta': float(F(after - before, total)),
                       'retained': float(F(row['both_correct'], before)) if before else None}
        check(name + '_paired_delta', F(after - before, total) == F(row['after_only'] - row['before_only'], total))
    old, new = pairs['old'], pairs['new']
    micro = [F(old[t] + new[t], old['n'] + new['n']) for t in ('before', 'after')]
    macro = [(F(old[t], old['n']) + F(new[t], new['n'])) / 2 for t in ('before', 'after')]
    check('exercise1_micro_macro', micro == [F(9, 16), F(11, 16)] and macro == [F(11, 24), F(19, 24)])
    check('exercise1_conditional_retention', old['retained'] == .625 and old['after'] == 7)
    values['pairs'] = pairs
    values['aggregation'] = {'micro': list(map(float, micro)), 'macro': list(map(float, macro))}

    behavior = fixture['answerability_independent_example']
    answer_metrics = {}
    for stage in ('before', 'after'):
        row = behavior['answerable'][stage]
        total, answered = sum(row.values()), row['correct_answer'] + row['wrong_answer']
        conditional = F(row['correct_answer'], answered) if answered else None
        coverage = F(answered, total)
        all_correct = F(row['correct_answer'], total)
        unknown = behavior['unanswerable'][stage]
        abstain = F(unknown['correct_abstain'], sum(unknown.values()))
        check(stage + '_answerable_denominators', total == 12 and sum(unknown.values()) == 4
              and conditional * coverage == all_correct)
        answer_metrics[stage] = {'conditional_on_answerable': float(conditional), 'coverage_on_answerable': float(coverage),
                                 'all_answerable_accuracy': float(all_correct), 'correct_abstain_on_unanswerable': float(abstain)}
    check('exercise3_accuracy_and_coverage_tradeoff', answer_metrics['before']['conditional_on_answerable'] == .8
          and answer_metrics['after']['conditional_on_answerable'] == 1 and answer_metrics['after']['coverage_on_answerable'] == .5)
    values['answerability'] = answer_metrics

    nll = {}
    for model, record in report['new_task'].items():
        data = record['test']['assistant_NLL']
        generation = record['test']['generation']
        check(model + '_content_and_EOT_recombine', data['targets'] == 45 and data['content_targets'] == 33
              and data['eot_targets'] == 12
              and abs(data['content_nll_sum'] + data['eot_nll_sum'] - data['nll_sum']) < 1e-10
              and abs(data['nll_sum'] / 45 - data['mean_nll']) < 1e-14)
        check(model + '_stored_generation_counts_recounted', len(generation['records']) == 12
              and sum(r['raw_string_exact_match'] for r in generation['records']) == generation['raw_string_EM_count']
              and sum(r['stopped_on_EOT'] for r in generation['records']) == generation['EOT_stop_count']
              and sum(r['invalid_protocol_or_UNK_content'] for r in generation['records']) == generation['invalid_protocol_or_UNK_count'])
        nll[model] = {'total': data['mean_nll'], 'content': data['content_nll_sum'] / 33,
                      'EOT': data['eot_nll_sum'] / 12, 'raw_EM': generation['raw_string_EM_count'],
                      'EOT_stop': generation['EOT_stop_count'], 'invalid_protocol_or_UNK': generation['invalid_protocol_or_UNK_count']}
    full, answer = nll['selected_full_sequence'], nll['selected_assistant_only']
    check('exercise2_total_vs_content_order_reverses', full['total'] < answer['total'] and full['content'] > answer['content'])
    check('exercise2_format_not_correctness', full['raw_EM'] == answer['raw_EM'] == 0
          and full['EOT_stop'] == answer['EOT_stop'] == 12 and full['invalid_protocol_or_UNK'] == 5 and answer['invalid_protocol_or_UNK'] == 0)
    old_probe = {model: row['test'] for model, row in report['old_domain_probe']['models'].items()}
    check('old_probe_fixed198_targets', all(v['targets'] == 198 and abs(v['nll_sum'] / 198 - v['mean_nll']) < 1e-14 for v in old_probe.values()))
    check('old_probe_rounding_in_chapter', all(abs(old_probe[key]['mean_nll'] - value) < 5e-7 for key, value in
          [('original_Lab30_step60', 5.356824), ('shared_expanded_step0', 5.483730),
           ('selected_full_sequence', 6.306927), ('selected_assistant_only', 5.884640)]))
    check('four_groups_twelve_correlated_turns', all(len(set(r['knowledge_group'] for r in rec['test']['generation']['records'])) == 4
          and all(r['gold_history_context'] for r in rec['test']['generation']['records']) for rec in report['new_task'].values()))
    check('report_repair_is_not_new_blind_test', report['evaluation_history']['v2_is_first_blind_heldout'] is False)
    values['Lab54_referenced_fields_only'] = {'new_test': nll, 'old_probe_198': old_probe}

    local = fixture['mixture_scalar_example']
    a, lr = local['old_weight'], local['learning_rate']
    gn, go = local['new_gradient'], local['old_gradient']
    gm = [(1-a)*x+a*y for x,y in zip(gn, go)]
    step = [-lr*v for v in gm]
    dot = lambda x, y: math.fsum(a*b for a,b in zip(x,y))
    check('exercise4_mixed_direction', gm == [0, -1.25] and step == [0, .125]
          and dot(gn, step) == -.25 and dot(go, step) == .125 and dot(gm, step) == -.15625)
    check('exercise4_new_only_old_first_order', -lr * dot(go, gn) == .5)
    fixed = fixture['fixed_compute_mix']
    extra = fixture['fixed_new_exposure_mix']
    old_fixed = fixed['scored_tokens'] * fixed['old_token_fraction']
    total_extra = extra['new_scored_tokens'] / (1-extra['old_token_fraction'])
    check('exercise4_mix_budget', old_fixed == 25000 and abs(total_extra - 133333.3333333333) < 1e-9)
    values['local_mixture_not_measured'] = {'gradient': gm, 'step': step, 'old_first_order_change': dot(go, step),
                                           'old_tokens_fixed_total': old_fixed, 'total_tokens_fixed_new': total_extra}
    candidates = [v for v in fixture['validation_selection'] if v['old_score'] >= fixture['decision_rule']['old_validation_floor']]
    selected = max(candidates, key=lambda v: (v['new_score'], -v['cost_units']))
    check('exercise5_validation_only_selection', selected['recipe'] == 'mix_25' and fixture['decision_rule']['no_test_scores_present'])
    values['selected_synthetic_validation_recipe'] = selected
    b = fixture['zero_error_binomial']
    upper = 1-b['one_sided_alpha'] ** (1/b['independent_trials'])
    check('exercise6_zero_error_inversion', b['observed_errors'] == 0 and abs(upper - .13910834066826516) < 1e-14
          and abs((1-upper)**b['independent_trials'] - b['one_sided_alpha']) < 1e-14)
    budget = fixture['evaluation_budget']
    calls = (budget['base_models'] + budget['candidate_models']) * budget['prompts'] * budget['generations_per_prompt']
    check('exercise6_cost', calls == 6000 and calls*budget['assumed_mean_input_tokens'] == 768000
          and calls*budget['assumed_mean_output_tokens'] == 576000)
    values['zero_error_and_budget'] = {'upper_error_rate': upper, 'responses': calls, 'input_tokens_assumed': 768000, 'output_tokens_assumed': 576000}
    check('InstructGPT_DROP_deltas', abs(33.34-27.78-5.56) < 1e-14 and abs(35.27-33.34-1.93) < 1e-14
          and abs(15.23-13.08-2.15) < 1e-14)
    check('OLMo2_stage_deltas', abs(49.7-46.8-2.9) < 1e-14 and abs(42.8-44.1+1.3) < 1e-14 and abs(85.9-91.9+6) < 1e-14)
    check('historical_Qwen3_retention_boundary', 41-36 == 5 and 83-79 == 4 and 83-85 == -2)

    snippets = re.findall(r'^```python\n(.*?)^```', chapter, re.M | re.S)
    check('two_snippets_and_six_answers', len(snippets) == 2 and chapter.count('<summary>展开解答</summary>') == 6
          and chapter.count('<details>') == chapter.count('</details>') == 6)
    outputs = []
    for index, code in enumerate(snippets):
        tree = ast.parse(code)
        check(f'snippet_{index}_no_import_or_filesystem', not any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(tree))
              and not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('open','exec','eval','__import__') for n in ast.walk(tree)))
        capture = io.StringIO()
        namespace = {}
        with redirect_stdout(capture):
            exec(compile(tree, f'<retention-chapter-{index}>', 'exec'), namespace)
        outputs.append(capture.getvalue())
        if index == 0:
            check('snippet_0_matches_fixed_counts', [namespace[k] for k in ('ob','oa','on','nb','na','nn')] == [8,7,12,1,4,4])
        else:
            check('snippet_1_matches_fixed_local_gradients', namespace['g'] == gm and namespace['update'] == step)
    values['snippet_outputs'] = outputs
    payload = {'status': 'passed', 'check_count': len(checks), 'checks': checks, 'values': values,
               'inputs': [identity(FIXTURE), identity(CHAPTER), identity(REPORT), identity('research/retention-review-check.py')],
               'scope': 'Standard-library arithmetic, two chapter snippets, stored report referenced fields/counts only. No Lab54 forward, training, saved-model replay, inference, or website verification.'}
    if args.output:
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'checks': len(checks), 'code_blocks': len(snippets), 'chapter_sha256': identity(CHAPTER)['sha256']}))


if __name__ == '__main__':
    main()
