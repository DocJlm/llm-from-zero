"""Original finite CPU calculations for section 1617; not model inference."""
from pathlib import Path
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
import math
import platform
import torch

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'research/unified-chameleon-mechanism-inputs-v1.json'
SPEC = ROOT / 'research/unified-chameleon-mechanism-spec-v1.md'
OUT = ROOT / 'research/unified-chameleon-mechanism-check-v1.json'
assert not OUT.exists(), 'Evidence cannot be overwritten'
data = json.loads(INPUT.read_text(encoding='utf8'))
toy = data['original_toy']
torch.set_num_threads(1)

def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest())

def softmax(values):
    maximum = max(values)
    exps = [math.exp(x - maximum) for x in values]
    return [x / sum(exps) for x in exps]

def logsumexp(values):
    maximum = max(values)
    return maximum + math.log(sum(math.exp(x - maximum) for x in values))

checks = []
def check(name, passed, evidence):
    checks.append(dict(name=name, passed=bool(passed), evidence=evidence))

report = dict(started_at=datetime.now(timezone.utc).isoformat(),
              scope=data['scope'], python=platform.python_version(), torch=torch.__version__,
              device='cpu', threads=torch.get_num_threads(), optimizer_calls=0,
              model_runs=0, input=identity(INPUT), spec=identity(SPEC),
              script=identity(Path(__file__).resolve()), checks=checks)
try:
    wins = []
    for row in data['win_counts']:
        n = row['wins'] + row['ties'] + row['losses']
        rate = F(100) * (F(row['wins']) + F(row['ties'], 2)) / n
        wins.append(dict(**row, denominator=n, exact_percent=str(rate),
                         recomputed_percent=float(rate),
                         within_rounding=abs(rate-F(row['printed_percent'])) <= F(1,20)))
    check('published_win_counts', all(r['within_rounding'] for r in wins)
          and wins[0]['denominator'] == 1048 and wins[1]['denominator'] == 441
          and wins[2]['denominator'] == 607
          and all(wins[0][k] == wins[1][k] + wins[2][k] for k in ['wins','ties','losses']), wins)

    sizes = data['data_trillion_tokens']
    total = sum(F(sizes[k]) for k in ['text','pairs','interleaved'])
    f = data['fulfillment_percent']
    weighted = (F(f['table10_mixed'])*f['mixed_count'] + F(f['table10_text'])*f['text_count']) / (f['mixed_count']+f['text_count'])
    check('published_unresolved_differences', total-F(sizes['table1']) == F(2,5)
          and weighted-F(f['figure9_overall']) > F(1,10),
          dict(data_sum=str(total), table1=sizes['table1'], delta_trillion=str(total-F(sizes['table1'])),
               weighted_table10_percent=float(weighted), figure9_percent=f['figure9_overall'],
               state='unresolved_source_scope_difference_not_corrected'))

    mapping = dict(enumerate(toy['local_to_global']))
    inverse = {v:k for k,v in mapping.items()}
    wrong_inverse = dict(zip(sorted(inverse.keys()), sorted(inverse.values())))
    check('id_pairs_preserved', all(inverse[mapping[k]] == k for k in mapping)
          and inverse != wrong_inverse, dict(local_to_global=mapping,
          correct_inverse=inverse, independent_sorts=wrong_inverse,
          upstream_asset_claim='not tested; actual tokenizer asset not downloaded'))

    ctx = data['context']
    block = ctx['image_codes'] + ctx['boundary_tokens']
    remaining = {str(k):ctx['max_positions']-k*block for k in [1,3,4]}
    check('context_positions', block == 1026 and remaining['3'] == 1018
          and remaining['4'] == -8, dict(block=block, remaining=remaining,
          code_begin_image_forbidden_at_or_after=ctx['max_positions']-block))

    def restrict(probabilities, allowed):
        mass = sum(probabilities[i] for i in allowed)
        if not allowed or mass <= 0:
            raise ValueError('No probability mass in allowed outputs')
        return [p/mass if i in allowed else 0.0 for i,p in enumerate(probabilities)]
    text_probs = restrict(toy['probabilities'], {0,1})
    image_probs = restrict(toy['probabilities'], {2,3})
    rejected = False
    try:
        restrict(toy['probabilities'], set())
    except ValueError:
        rejected = True
    check('legal_output_set', rejected and text_probs[2:] == [0.,0.]
          and image_probs[:2] == [0.,0.] and abs(text_probs[1]-2/3) < 1e-15
          and abs(image_probs[2]-6/7) < 1e-15,
          dict(text=text_probs, image=image_probs, empty_set_rejected=rejected))

    base = toy['logits']
    shifted = [v+1024 for v in base]
    base_probs, shifted_probs = softmax(base), softmax(shifted)
    rounded = torch.tensor(shifted, dtype=torch.float32, device='cpu').to(torch.bfloat16).to(torch.float32)
    rounded_probs = torch.softmax(rounded, dim=-1).tolist()
    check('precision_and_shift', base_probs == shifted_probs and rounded.tolist() == [1024.]*3
          and max(abs(p-1/3) for p in rounded_probs) < 1e-7,
          dict(base_probabilities=base_probs, float64_shifted_probabilities=shifted_probs,
               bf16_stored_values=rounded.tolist(), probabilities_after_bf16_rounding=rounded_probs,
               claim='finite rounding example; not evidence of model training divergence'))

    coefficient, step = toy['zloss_coefficient'], toy['finite_difference_step']
    gradients = []
    for offset in toy['offsets']:
        values = [v+offset for v in base]
        lz, probs = logsumexp(values), softmax(values)
        analytic = [2*coefficient*lz*p for p in probs]
        numeric = []
        for i in range(len(values)):
            hi, lo = values[:], values[:]
            hi[i] += step
            lo[i] -= step
            numeric.append(coefficient*(logsumexp(hi)**2-logsumexp(lo)**2)/(2*step))
        gradients.append(dict(offset=offset, logZ=lz, zloss=coefficient*lz**2,
                              cross_entropy_target2=lz-values[2], analytic=analytic, numeric=numeric,
                              maximum_absolute_error=max(abs(a-b) for a,b in zip(analytic,numeric))))
    check('zloss_gradient', max(g['maximum_absolute_error'] for g in gradients) < 1e-8
          and abs(gradients[0]['cross_entropy_target2']-gradients[-1]['cross_entropy_target2']) < 1e-12
          and gradients[0]['zloss'] != gradients[-1]['zloss'], gradients)

    heads = toy['layernorm_heads']
    def normalize(values, epsilon):
        mean = sum(values)/len(values)
        var = sum((v-mean)**2 for v in values)/len(values)
        return [(v-mean)/math.sqrt(var+epsilon) for v in values]
    per_head = [normalize(h,toy['layernorm_eps']) for h in heads]
    all_dims = normalize([v for h in heads for v in h],toy['layernorm_eps'])
    check('qk_normalization_axis', all(abs(sum(h)) < 1e-12 for h in per_head)
          and abs(sum(all_dims[:2])) > 1,
          dict(per_head=per_head, over_all_dimensions=all_dims,
               affine='unit scale and zero bias; no RoPE or attention execution'))

    x, diagonal = toy['residual_input'], toy['branch_diagonal']
    def rms(values):
        scale = math.sqrt(sum(v*v for v in values)/len(values))
        return [v/scale for v in values]
    def branch(values):
        return [d*v for d,v in zip(diagonal,values)]
    pre = [a+b for a,b in zip(x,branch(rms(x)))]
    branch_norm = [a+b for a,b in zip(x,rms(branch(x)))]
    post_add = rms([a+b for a,b in zip(x,branch(x))])
    check('residual_normalization_position', pre != branch_norm and branch_norm != post_add
          and pre != post_add, dict(pre_norm=pre, branch_output_norm=branch_norm,
                                    after_residual_sum_norm=post_add, epsilon=0))
    report.update(passed=all(c['passed'] for c in checks), finished_at=datetime.now(timezone.utc).isoformat())
except Exception as error:
    report.update(passed=False, error=repr(error))
    raise
finally:
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps(dict(passed=report.get('passed',False), groups=len(checks),
                         failed=[c['name'] for c in checks if not c['passed']]), ensure_ascii=False))
assert report['passed']
