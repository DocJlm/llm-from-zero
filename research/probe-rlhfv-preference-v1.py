"""Run only read, whitelisted pure source functions on author-given CPU examples."""
import ast
from datetime import datetime, timezone
import difflib
import hashlib
import json
import math
from pathlib import Path
import platform
from typing import Tuple

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.references/multimodal-instruction/rlhfv-code-v1'
OUT = ROOT / 'research/instruction-rlhfv-probe-v1'
REFERENCE_SHA = 'ca1376142d5de82edd33bdb569bb30821607c6a558d20d1586d831621efa1232'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def selected_functions(path, names, namespace):
    module = ast.parse(path.read_text(encoding='utf-8'))
    found = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {node.name for node in found} == set(names)
    # No source imports, module statements, Trainer, cache writes or model entrypoints.
    body = ast.Module(body=found, type_ignores=[])
    exec(compile(body, str(path), 'exec'), namespace)
    return dict(source=identity(path), functions=[dict(name=n.name, lines=[n.lineno, n.end_lineno]) for n in found])


def main():
    report_path = OUT / 'report.json'
    assert not report_path.exists()
    reference_path = OUT / 'reference.json'
    assert identity(reference_path)['sha256'] == REFERENCE_SHA
    reference = json.loads(reference_path.read_text(encoding='utf-8'))
    ns = dict(torch=torch, F=F, Tuple=Tuple, difflib=difflib)
    selected = [selected_functions(SOURCE / 'utils/diff_lib.py',
                 ['complete_modification_spans', 'get_match_info', 'span_not_empty', 'join_by_space',
                  'generate_modification_mapping_impl', 'generate_modification_mapping', 'spans2ids', 'get_diff_ids'], ns),
                selected_functions(SOURCE / 'muffin/train/trainers.py', ['compute_weighted_logp', 'dpo_loss'], ns),
                selected_functions(SOURCE / 'muffin/eval/muffin_inference_logp.py', ['get_batch_logps'], ns)]
    results = []
    for case in reference['diff_cases']:
        rejected, chosen = ns['get_diff_ids'](case['rejected'], case['chosen'], min_match_size=case['min_match_size'])
        assert rejected == case['expected_rejected_ids'] and chosen == case['expected_chosen_ids'], case['id']
        results.append(dict(id=case['id'], passed=True, rejected_ids=rejected, chosen_ids=chosen,
                            interpretation=case['meaning']))
    case = reference['weighted_case']
    labels = torch.tensor(case['labels'], dtype=torch.long)
    logps = torch.tensor(case['per_token_logp'], dtype=torch.float64)
    weights = torch.tensor(case['token_weight'], dtype=torch.float64)
    summed = ns['compute_weighted_logp'](logps, labels, weights, False)
    averaged = ns['compute_weighted_logp'](logps, labels, weights, True)
    unit = ns['compute_weighted_logp'](logps, labels, torch.ones_like(weights), True)
    assert summed.item() == -22 and math.isclose(averaged.item(), -11/3, rel_tol=1e-12)
    assert unit.item() == -3
    mask = labels[:, 1:] != -100
    assert mask.tolist() == case['expected_shift_mask']
    assert (weights * mask).sum().item() == 6
    results.append(dict(id='weighted_mean_and_mask', passed=True, shifted_mask=mask.tolist(),
                        effective_weight_sum=6, sum=summed.item(), average=averaged.item(),
                        unit_average=unit.item(), corrected_only_author_reference=-4,
                        interpretation='Unchanged target weight remains1; prompt/padding are masked after shift; weighted mean is not corrected-only score.'))
    case = reference['shift_case']
    logits = torch.tensor(case['logit_weights'], dtype=torch.float64).log()
    shift_labels = torch.tensor(case['labels'], dtype=torch.long)
    per, total, average = ns['get_batch_logps'](logits, shift_labels, return_all=True)
    assert math.isclose(total.item(), math.log(3/16), rel_tol=1e-12)
    assert math.isclose(average.item(), math.log(3/16)/2, rel_tol=1e-12)
    results.append(dict(id='shift_and_logprob_gather', passed=True, logit_weights=case['logit_weights'],
                        per_token_logp=per.tolist(), sum=total.item(), average=average.item(), target_count=2,
                        interpretation='Input weights are invented; utilities receive their logs as logits, no model forward. Masked positions may have raw per-token values and must be excluded downstream.'))
    c = reference['dpo_case']
    tensors = [torch.tensor([c[name]], dtype=torch.float64) for name in
               ['policy_chosen', 'policy_rejected', 'reference_chosen', 'reference_rejected']]
    loss, chosen_reward, rejected_reward = ns['dpo_loss'](*tensors, beta=c['beta'])
    assert math.isclose(loss.item(), math.log1p(math.exp(-0.5)), rel_tol=1e-12)
    results.append(dict(id='reference_relative_dpo', passed=True, loss=loss.item(), chosen_reward=chosen_reward.item(),
                        rejected_reward=rejected_reward.item(), margin=0.5,
                        interpretation='Preferred-relative-reference margin, not chosen likelihood alone.'))
    pwin, prej = [t.clone().requires_grad_() for t in tensors[:2]]
    zero_loss, _, _ = ns['dpo_loss'](pwin, prej, *tensors[2:], beta=0.0)
    zero_loss.sum().backward()
    assert math.isclose(zero_loss.item(), math.log(2), rel_tol=1e-12)
    assert pwin.grad.item() == prej.grad.item() == 0
    results.append(dict(id='zero_beta_is_zero_signal', passed=True, loss=zero_loss.item(),
                        policy_gradients=[pwin.grad.item(), prej.grad.item()],
                        interpretation='beta=0 removes all preference signal; it is not reference-free training.'))
    zero_labels = torch.tensor(reference['zero_target_case']['labels'])
    invalid_average = ns['compute_weighted_logp'](logps, zero_labels, weights, True)
    assert torch.isnan(invalid_average).all()
    results.append(dict(id='zero_target_utility', passed=True, average='NaN',
                        interpretation=reference['zero_target_case']['scope']))
    # Arithmetic from manually read Table1; no claims about rerunning evaluation.
    rates = dict(object_mhuman_relative=(33.6-21.9)/33.6*100,
                 all_mhuman_relative=(74.7-55.5)/74.7*100,
                 object_halbench_response_relative=(50.5-12.2)/50.5*100,
                 object_mhuman_percentage_points=33.6-21.9)
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='passed_bounded_cpu_source_probes',
                  reference=identity(reference_path), script=identity(Path(__file__).resolve()), selected_source_functions=selected,
                  environment=dict(python=platform.python_version(), torch=torch.__version__, device='cpu', dtype='float64'),
                  results=results, source_table_arithmetic=rates,
                  limits=dict(used_author_invented_arrays=True, actual_tokenizer=False, actual_dataset_rows=False,
                              source_collator_executed=False, model_forward=False, upstream_module_imported=False,
                              trainer_or_gpu_or_paid_api=False, full_training_reproduction=False),
                  meaning='passed means the specified boundary behavior or arithmetic was reproduced, not that the upstream training workflow passed validation.')
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(report=identity(report_path), checks=len(results), passed=all(x['passed'] for x in results), rates=rates)))


if __name__ == '__main__':
    main()
