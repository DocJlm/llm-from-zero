"""Small, explicit evaluation mechanisms; no model, API or training calls."""
from collections import Counter
from difflib import SequenceMatcher
from math import isfinite, log, log1p, expm1


def latest_records(records, lessons):
    """Return latest revisions and citation IDs, independent of file order.

    Duplicate record IDs and conflicting texts for a revision are errors.
    A missing lesson returns None, rather than an invented answer.
    """
    if len(set(lessons)) != len(lessons):
        raise ValueError('duplicate requested lesson')
    seen, revision_text, latest = set(), {}, {}
    for row in records:
        if set(row) != {'id', 'lesson', 'revision', 'text'}:
            raise ValueError('record schema')
        if any(not isinstance(row[k], str) or not row[k] for k in ('id','lesson','text')):
            raise ValueError('nonempty strings required')
        if type(row['revision']) is not int or row['revision'] < 1:
            raise ValueError('positive integer revision required')
        if row['id'] in seen:
            raise ValueError('duplicate record id')
        seen.add(row['id'])
        key = row['lesson'], row['revision']
        if key in revision_text and revision_text[key] != row['text']:
            raise ValueError('conflicting revision')
        revision_text[key] = row['text']
        old = latest.get(row['lesson'])
        # Same revision and text: pick lexically first ID, so permutation is invariant.
        if old is None or row['revision'] > old['revision'] or (
                row['revision'] == old['revision'] and row['id'] < old['id']):
            latest[row['lesson']] = dict(row)
    return {lesson: latest.get(lesson) for lesson in lessons}


def field_scores(gold, prediction):
    if not gold:
        raise ValueError('nonempty gold required')
    for mapping in (gold,prediction):
        if any(not isinstance(k,str) or type(v) not in (str,int,float,bool) or
               (type(v) is float and not isfinite(v)) for k,v in mapping.items()):
            raise ValueError('flat string-keyed finite scalar fields required')
    # Python equates True, 1 and 1.0; the declared scalar type is part of this contract.
    correct = sum(k in prediction and type(prediction[k]) is type(value)
                  and prediction[k] == value for k,value in gold.items())
    gold_text = ';'.join(f'{k}={v}' for k,v in gold.items())
    prediction_text = ';'.join(f'{k}={v}' for k,v in prediction.items())
    return dict(correct_fields=correct, fields=len(gold),
                field_accuracy=correct / len(gold),
                exact_schema_and_values=set(prediction)==set(gold) and correct==len(gold),
                sequence_similarity=SequenceMatcher(None, gold_text, prediction_text,
                                                    autojunk=False).ratio(),
                gold_text=gold_text, prediction_text=prediction_text)


def consensus(votes):
    if not votes or any(not isinstance(v,str) or not v for v in votes):
        raise ValueError('nonempty answer strings required')
    counts = Counter(votes)
    # Explicit tie rule for this teaching implementation, not an inferred Gemini rule.
    winner = min(counts, key=lambda label: (-counts[label], label))
    return winner, counts[winner] / len(votes)


def route(votes, greedy, threshold):
    if not isfinite(threshold) or not 0 <= threshold <= 1.01:
        raise ValueError('threshold must be in [0, 1.01]')
    if not isinstance(greedy,str) or not greedy:
        raise ValueError('greedy answer required')
    winner, fraction = consensus(votes)
    fallback = fraction < threshold
    return dict(answer=greedy if fallback else winner, consensus=winner,
                fraction=fraction, fallback=fallback,
                candidate_calls=len(votes), extra_greedy_calls=int(fallback))


def choose_threshold(validation, thresholds=(0, .5, .75, 1, 1.01)):
    if not validation or any(r.get('split') != 'validation' for r in validation):
        raise ValueError('only nonempty validation split may select threshold')
    if not thresholds:
        raise ValueError('threshold candidates required')
    trials = []
    for threshold in thresholds:
        outputs = [route(r['votes'],r['greedy'],threshold) for r in validation]
        trials.append(dict(threshold=threshold,
                           correct=sum(o['answer']==r['gold'] for o,r in zip(outputs,validation)),
                           extra_greedy_calls=sum(o['extra_greedy_calls'] for o in outputs)))
    # Equal accuracy: prefer fewer extra calls, then smaller threshold. Fixed in advance.
    best = min(trials,key=lambda t:(-t['correct'],t['extra_greedy_calls'],t['threshold']))
    return dict(threshold=best['threshold'], selection_trials=trials,
                selection_split='validation', count=len(validation))


def evaluate_routes(rows, threshold):
    if not rows or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('nonempty rows with unique ids required')
    outputs = [dict(id=r['id'],gold=r['gold'],greedy=r['greedy'],
                    **route(r['votes'],r['greedy'],threshold)) for r in rows]
    n = len(rows)
    return dict(threshold=threshold, count=n, rows=outputs,
                routed_accuracy=sum(o['answer']==o['gold'] for o in outputs)/n,
                greedy_accuracy=sum(o['greedy']==o['gold'] for o in outputs)/n,
                consensus_accuracy=sum(o['consensus']==o['gold'] for o in outputs)/n,
                candidate_calls=sum(o['candidate_calls'] for o in outputs),
                extra_greedy_calls=sum(o['extra_greedy_calls'] for o in outputs))


def pass_at_k(n, c, k):
    """Probability a uniformly chosen size-k subset of n has >=1 success.

    Common estimator when n exchangeable sampled outputs contain c successes.
    It does not implement a deployment-time answer selector.
    """
    if any(type(x) is not int for x in (n,c,k)) or not (1 <= k <= n and 0 <= c <= n):
        raise ValueError('require integer n>=k>=1, 0<=c<=n')
    if c==0:
        return 0.0
    if n-c<k:
        return 1.0
    # Algebraically 1-C(n-c,k)/C(n,k), avoiding subtraction of near-equal numbers.
    terms = []
    for j in range(k):
        remaining=n-j
        # Near one success probability, computing c/remaining may round to 1.
        terms.append(log1p(-c/remaining) if c <= remaining//2
                     else log((remaining-c)/remaining))
    return -expm1(sum(terms))


def summarize_attempts(matrix):
    if not matrix or not matrix[0] or any(len(r)!=len(matrix[0]) for r in matrix):
        raise ValueError('nonempty rectangular score matrix required')
    if any(not isfinite(x) or not 0<=x<=1 for row in matrix for x in row):
        raise ValueError('scores must be finite in [0,1]')
    tasks, attempts = len(matrix),len(matrix[0])
    means = [sum(row)/attempts for row in matrix]
    return dict(tasks=tasks, attempts_per_task=attempts,
                total_attempts=tasks*attempts, task_means=means,
                mean_single_attempt_score=sum(means)/tasks,
                oracle_best_partial_score=sum(max(r) for r in matrix)/tasks,
                mean_single_attempt_full_success=sum(x==1 for r in matrix for x in r)/(tasks*attempts),
                tasks_with_any_full_success=sum(any(x==1 for x in r) for r in matrix)/tasks)


def zero_success_upper(n, alpha=.05):
    """One-sided exact binomial upper bound after zero successes in n IID trials."""
    if type(n) is not int or n<1 or not 0<alpha<1:
        raise ValueError('n positive, alpha in (0,1)')
    return -expm1(log(alpha)/n)


PROTOCOL_KEYS = ('model','dataset_sha256','prompt_sha256','tools','harness',
                 'attempts','sampling','budget','aggregation','scorer','date')


def protocol_diff(left, right):
    if set(left)!=set(PROTOCOL_KEYS) or set(right)!=set(PROTOCOL_KEYS):
        raise ValueError('complete protocol records required')
    return {key:dict(left=left[key],right=right[key]) for key in PROTOCOL_KEYS if left[key]!=right[key]}
