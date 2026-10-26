"""Original finite probabilities and symbolic block execution; no model inference."""
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
import math
import re


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in [{low}, {high}]')
    return value


def probability(value, interior=False):
    raw = str(value)
    if not re.fullmatch(r'(?:\d{1,10}(?:\.\d{1,10})?|\.\d{1,10}|\d{1,10}/\d{1,10})', raw):
        raise ValueError('use a bounded decimal or fraction, without exponent notation')
    try:
        p = F(raw)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError('probability must be a finite decimal or fraction') from exc
    if p.denominator > 10**9 or not (0 < p < 1 if interior else 0 <= p <= 1):
        raise ValueError('probability outside supported interval')
    return p


def distribution(prior_first, decoder_first, decoder_second, q_first):
    p = probability(prior_first, True)
    q = probability(q_first, True)
    d = [probability(decoder_first, True), probability(decoder_second, True)]
    prior, proposal = [p, 1-p], [q, 1-q]
    joint = [prior[i]*d[i] for i in range(2)]
    marginal = sum(joint)
    posterior = [x/marginal for x in joint]
    logp = math.log(float(marginal))
    weights = [joint[i]/proposal[i] for i in range(2)]
    elbo = math.fsum(float(proposal[i])*math.log(float(weights[i])) for i in range(2))
    gap = math.fsum(float(proposal[i])*math.log(float(proposal[i]/posterior[i])) for i in range(2))
    return {'prior': list(map(str, prior)), 'decoder_A': list(map(str, d)),
            'q': list(map(str, proposal)), 'joint_A': list(map(str, joint)),
            'marginal_A': str(marginal), 'posterior_A': list(map(str, posterior)),
            'log_probability': logp, 'elbo': elbo, 'posterior_kl': gap,
            'importance_weights': list(map(str, weights)),
            'true_event_perplexity': 1/float(marginal),
            'elbo_event_perplexity': math.exp(-elbo)}


def stream_key(seed, sample_id, step):
    integer(seed, 'seed', 0, 2**63-1)
    integer(step, 'step', 0, 2**31-1)
    if not isinstance(sample_id, str) or not 1 <= len(sample_id) <= 128:
        raise ValueError('sample_id must be a nonempty string of at most 128 characters')
    raw = json.dumps(['cola-companion-v1', seed, sample_id, step],
                     ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def trajectory(prefix, budget, block, patch, steps, eos_index=None, seed=11, sample_id='sample-0'):
    for name, value, low, high in [('prefix', prefix, 0, 128), ('budget', budget, 0, 128),
                                  ('block', block, 1, 16), ('patch', patch, 1, 4),
                                  ('steps', steps, 1, 32)]:
        integer(value, name, low, high)
    if prefix % patch:
        raise ValueError('prefix must align to a complete patch')
    if eos_index is not None:
        integer(eos_index, 'eos_index', 0, 255)
    stream_key(seed, sample_id, 0)
    width = block*patch
    cfg = {'prefix': prefix, 'budget': budget, 'block': block, 'patch': patch,
           'steps': steps, 'eos_index': eos_index, 'seed': seed, 'sample_id': sample_id}
    events, blocks, returned = [], [], []
    if budget:
        if prefix:
            events.append({'kind': 'encode', 'tokens': prefix})
        cache = prefix//width*block
        if cache:
            events.append({'kind': 'prefill', 'latent_positions': cache})
        offset, fresh, b = prefix % width, 0, 0
        while len(returned) < budget:
            for s in range(steps):
                key = stream_key(seed, sample_id, b*steps+s)
                for branch in ['conditioned', 'unconditioned']:
                    events.append({'kind': 'denoise', 'block_index': b, 'step': s,
                                   'branch': branch, 'noise_key': key, 'cache_positions': cache})
            events.append({'kind': 'commit', 'block_index': b, 'cache_before': cache,
                           'cache_after': cache+block})
            cache += block
            events.append({'kind': 'decode', 'block_index': b, 'token_capacity': width})
            raw = [f'prefix-{prefix-offset+i}' for i in range(offset)]
            new = ['EOS' if fresh+i == eos_index else f'token-{fresh+i}'
                   for i in range(width-offset)]
            raw.extend(new)
            accepted = []
            for token in new:
                if len(returned) == budget:
                    break
                accepted.append(token)
                returned.append(token)
                if token == 'EOS':
                    break
            blocks.append({'block_index': b, 'prefix_positions': offset, 'raw_decoded': raw,
                           'accepted': accepted, 'cache_after': cache})
            if returned and returned[-1] == 'EOS':
                break
            fresh += len(new)
            offset, b = 0, b+1
    counts = {k: sum(x['kind'] == k for x in events)
              for k in ['encode', 'prefill', 'denoise', 'commit', 'decode']}
    return {'config': cfg, 'events': events, 'blocks': blocks, 'returned': returned,
            'reason': 'eos' if returned and returned[-1] == 'EOS' else 'budget', 'counts': counts,
            'scope': 'fixed symbolic tokens; no learned model, timing, or cache tensors'}


def visibility(lengths, block):
    integer(block, 'block', 1, 16)
    if not isinstance(lengths, list) or not 1 <= len(lengths) <= 4:
        raise ValueError('lengths needs one to four samples')
    for length in lengths:
        integer(length, 'length', 1, 12)
    rows = [{'sample': s, 'position': i, 'copy': c}
            for c in ['clean', 'noisy'] for s, n in enumerate(lengths) for i in range(n)]
    mask = []
    for q in rows:
        line = []
        for k in rows:
            same = q['sample'] == k['sample']
            qb, kb = q['position']//block, k['position']//block
            allowed = same and ((q['copy'] == 'clean' and k['copy'] == 'clean' and kb <= qb)
                or (q['copy'] == 'noisy' and k['copy'] == 'clean' and kb < qb)
                or (q['copy'] == k['copy'] == 'noisy' and kb == qb))
            line.append(int(allowed))
        mask.append(line)
    return {'lengths': lengths, 'block': block, 'layout': 'clean|noisy',
            'positions': rows, 'allowed': mask}


def score(truth_text, prediction_text):
    truth = {}
    for line in truth_text.splitlines():
        item = json.loads(line)
        if (type(item) is not dict or set(item) != {'task', 'id', 'answer'} or
            not all(type(item[x]) is str and item[x] for x in ['task', 'id']) or
            item['answer'] not in ['A', 'B', 'C', 'D']):
            raise ValueError('invalid truth schema')
        key = item['task'], item['id']
        if key in truth:
            raise ValueError('duplicate truth id')
        truth[key] = item['answer']
    if not truth:
        raise ValueError('empty truth')
    rows, issues, seen = [], [], Counter()
    for number, line in enumerate(prediction_text.splitlines(), 1):
        try:
            item = json.loads(line)
        except (ValueError, TypeError):
            issues.append({'line': number, 'reason': 'invalid_json'})
            continue
        if (type(item) is not dict or set(item) != {'task', 'id', 'answer'} or
            not all(type(item[x]) is str and item[x] for x in ['task', 'id'])):
            issues.append({'line': number, 'reason': 'schema'})
            continue
        key = item['task'], item['id']
        if key not in truth:
            issues.append({'line': number, 'reason': 'unknown_id'})
            continue
        seen[key] += 1
        rows.append((number, key, item['answer']))
    accepted = {}
    for number, key, answer in rows:
        if seen[key] > 1:
            issues.append({'line': number, 'reason': 'duplicate_id'})
        elif answer not in ['A', 'B', 'C', 'D']:
            issues.append({'line': number, 'reason': 'invalid_answer'})
        else:
            accepted[key] = answer
    tasks = []
    for task in sorted({x[0] for x in truth}):
        keys = [x for x in truth if x[0] == task]
        valid = sum(k in accepted for k in keys)
        correct = sum(accepted.get(k) == truth[k] for k in keys)
        tasks.append({'task': task, 'expected': len(keys), 'valid': valid, 'correct': correct,
                      'accuracy_full_denominator': correct/len(keys),
                      'accuracy_valid_only': correct/valid if valid else None})
    valid, correct = len(accepted), sum(accepted[k] == truth[k] for k in accepted)
    return {'tasks': tasks, 'expected': len(truth), 'valid': valid, 'correct': correct,
            'coverage': valid/len(truth), 'micro_accuracy_full': correct/len(truth),
            'macro_accuracy_full': math.fsum(x['accuracy_full_denominator'] for x in tasks)/len(tasks),
            'conditional_accuracy_valid': correct/valid if valid else None,
            'macro_accuracy_covered_tasks': (math.fsum(x['accuracy_valid_only'] for x in tasks
                 if x['accuracy_valid_only'] is not None)/sum(x['valid'] > 0 for x in tasks)) if valid else None,
            'complete': valid == len(truth) and not issues,
            'missing_or_invalid': [list(k) for k in sorted(truth) if k not in accepted],
            'issues': sorted(issues, key=lambda x: (x['line'], x['reason']))}
