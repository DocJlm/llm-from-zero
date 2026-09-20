"""Original finite-table sampling and likelihood arithmetic for chapters 505-506.

Python standard library only. The conditional table is authored, not trained.
The seven token IDs are local to this lab, not Lab21's byte-token protocol.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

TOKENS = ('我', '学', '用', 'AI', '。', '你', '<EOS>')
EOS = 6
BOS = '<BOS>'  # Context sentinel only; never an output candidate.


def softmax(logits):
    if not logits or any(math.isnan(x) or x == math.inf for x in logits):
        raise ValueError('Scores must be finite or negative infinity, with at least one finite score.')
    peak = max(logits)
    if peak == -math.inf:
        raise ValueError('All candidates are excluded.')
    weights = [math.exp(x-peak) for x in logits]
    total = math.fsum(weights)
    return [w/total for w in weights]


def normalize(probabilities):
    if not probabilities or any(not math.isfinite(x) or x < 0 for x in probabilities):
        raise ValueError('Nonnegative finite probabilities required.')
    total = math.fsum(probabilities)
    if total <= 0:
        raise ValueError('At least one candidate must remain.')
    return [x/total for x in probabilities]


def top_k_filter(probabilities, k):
    if not isinstance(k, int) or isinstance(k, bool) or k < 0:
        raise ValueError('top_k must be an integer >= 0; 0 disables filtering.')
    probabilities = normalize(probabilities)
    if not k or k >= len(probabilities):
        return probabilities
    threshold = sorted(probabilities, reverse=True)[k-1]
    # Like the referenced HF threshold: ties at the boundary all remain.
    return normalize([p if p >= threshold else 0 for p in probabilities])


def top_p_filter(probabilities, cutoff):
    if not math.isfinite(cutoff) or not 0 < cutoff <= 1:
        raise ValueError('top_p must lie in (0, 1].')
    probabilities = normalize(probabilities)
    if cutoff == 1:
        return probabilities
    order = sorted(range(len(probabilities)), key=lambda i: (-probabilities[i], i))
    keep, cumulative = set(), 0.0
    for i in order:
        keep.add(i)
        cumulative = math.fsum((cumulative, probabilities[i]))
        if cumulative >= cutoff:
            break
    return normalize([p if i in keep else 0 for i, p in enumerate(probabilities)])


def decode_distribution(logits, temperature=1.0, top_k=0, top_p=1.0):
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError('Temperature must be positive. Use greedy mode for deterministic argmax.')
    raw = softmax(logits)
    scaled = softmax([z/temperature for z in logits])
    after_k = top_k_filter(scaled, top_k)
    after_p = top_p_filter(after_k, top_p)
    return {'raw':raw, 'temperature':scaled, 'top_k':after_k, 'final':after_p}


def choose(probabilities, rng=None, u=None):
    probabilities = normalize(probabilities)
    if u is None:
        if rng is None: raise ValueError('Provide an RNG or an explicit draw.')
        u = rng.random()
    if not math.isfinite(u) or not 0 <= u < 1:
        raise ValueError('Uniform draw must lie in [0, 1).')
    cumulative = 0.0
    for i, p in enumerate(probabilities):
        cumulative = math.fsum((cumulative, p))
        if u < cumulative:
            return i, u
    # Only a final floating-point rounding gap can reach here.
    return max(i for i, p in enumerate(probabilities) if p > 0), u


def model_logits(prefix):
    """Authored conditional table with one explicit short-context rule."""
    if any(token not in TOKENS and token != BOS for token in prefix):
        raise ValueError('Unknown local token.')
    last = prefix[-1] if prefix else BOS
    if last == BOS:
        row = [.65,.02,.02,.05,.01,.20,.05]
    elif last in ('我','你'):
        row = [.01,.60,.25,.05,.01,.01,.07]
    elif last in ('学','用'):
        row = [.03,.03,.02,.75,.05,.02,.10]
    elif last == 'AI':
        row = [.02,.04,.02,.10,.72,.02,.08]
        dot_probability = .9 if '我' in prefix[-3:] else .4
        row = [p*(1-dot_probability)/.28 if i != 4 else dot_probability for i,p in enumerate(row)]
    elif last == '。':
        row = [.02,.01,.01,.02,.01,.03,.90]
    else:
        raise ValueError('The model is not called after EOS.')
    return [math.log(p) for p in row]


def generate(seed=7, max_new_tokens=12, prompt=('我',), greedy=False,
             temperature=1.0, top_k=0, top_p=1.0):
    if not isinstance(max_new_tokens, int) or max_new_tokens < 0:
        raise ValueError('max_new_tokens must be a nonnegative integer.')
    if any(t not in TOKENS or t == '<EOS>' for t in prompt):
        raise ValueError('Prompt must use visible local tokens, without EOS.')
    prefix = [BOS, *prompt]
    generated, trace = [], []
    rng = random.Random(seed)
    stop_reason = 'max_new_tokens'
    for step in range(max_new_tokens):
        logits = model_logits(prefix)
        raw = softmax(logits)
        if greedy:
            token_id = max(range(len(logits)), key=lambda i: logits[i])
            probabilities = [float(i == token_id) for i in range(len(logits))]
            stages, draw = {'raw':raw, 'final':probabilities}, None
        else:
            stages = decode_distribution(logits,temperature,top_k,top_p)
            token_id, draw = choose(stages['final'],rng)
        token = TOKENS[token_id]
        trace.append({'step':step,'prefix':list(prefix),'logits':logits,
                      'probabilities':stages,'uniform_draw':draw,
                      'selected_id':token_id,'selected_token':token})
        generated.append(token_id)
        prefix.append(token)
        if token_id == EOS:
            stop_reason = 'eos'
            break
    visible = ''.join(TOKENS[i] for i in generated if i != EOS)
    return {'seed':seed,'prompt':list(prompt),'greedy':greedy,
            'temperature':temperature,'top_k':top_k,'top_p':top_p,
            'max_new_tokens':max_new_tokens,'generated_ids':generated,
            'new_text':visible,'full_text':''.join(prompt)+visible,
            'stop_reason':stop_reason,'trace':trace}


def nll_from_logits(logits, target):
    if not isinstance(target,int) or not 0 <= target < len(logits):
        raise ValueError('Target outside vocabulary.')
    softmax(logits)  # Check domain, including all-masked inputs.
    peak = max(logits)
    # Subtract before adding log-sum-exp to reduce cancellation.
    return (peak-logits[target]) + math.log(math.fsum(math.exp(z-peak) for z in logits))


def metrics(nll_values, byte_count=None):
    if not nll_values or any(math.isnan(x) or x < -1e-12 for x in nll_values):
        raise ValueError('At least one nonnegative NLL required.')
    total = math.fsum(nll_values)
    mean = total/len(nll_values)
    try:
        perplexity = math.exp(mean)
    except OverflowError:
        perplexity = math.inf
    result = {'nll_sum':total,'valid_tokens':len(nll_values),'mean_nll':mean,
              'perplexity':perplexity}
    if byte_count is not None:
        if not isinstance(byte_count,int) or byte_count <= 0:
            raise ValueError('Positive UTF-8 byte count required.')
        result['utf8_bytes'] = byte_count
        result['bits_per_byte'] = total/(math.log(2)*byte_count)
    return result


def shifted_valid_count(label_rows, ignore=-100):
    return sum(label != ignore for row in label_rows for label in row[1:])


def window_plan(sequence_length, window_size, stride):
    """Within-window next-token shifts; position zero of each window lacks a predictor.

    window_size includes target slots, so each target sees at most window_size-1
    previous tokens. An overlapping context token can be reused but never scored twice.
    """
    if any(not isinstance(v,int) or isinstance(v,bool) for v in (sequence_length,window_size,stride)):
        raise ValueError('Lengths and stride must be integers.')
    if not 2 <= window_size or not 1 <= stride <= window_size or sequence_length < 2:
        raise ValueError('Need sequence>=2, window>=2, and stride in [1,window].')
    plan, previous_end = [], 0
    for begin in range(0, sequence_length, stride):
        end = min(begin+window_size,sequence_length)
        target_start = max(previous_end,begin+1)
        targets = list(range(target_start,end))
        plan.append({'begin':begin,'end':end,'targets':targets,
                     'context_starts':{str(i):begin for i in targets}})
        previous_end = end
        if end == sequence_length: break
    return plan


def evaluate_windows(tokens, window_size=4, stride=1, use_bos=True, include_eos=False):
    if any(t not in TOKENS[:-1] for t in tokens):
        raise ValueError('Document must contain visible local tokens only.')
    sequence = ([BOS] if use_bos else []) + list(tokens) + (['<EOS>'] if include_eos else [])
    plan = window_plan(len(sequence),window_size,stride)
    rows = []
    for window in plan:
        for i in window['targets']:
            prefix = sequence[window['begin']:i]
            target = TOKENS.index(sequence[i])
            nll = nll_from_logits(model_logits(prefix),target)
            rows.append({'position':i,'context':prefix,'target':sequence[i],'nll':nll})
    positions = [row['position'] for row in rows]
    assert len(positions) == len(set(positions))
    text_start = int(use_bos)
    text_positions = set(range(text_start,text_start+len(tokens)))
    scored_text = set(positions) & text_positions
    byte_count = len(''.join(tokens).encode('utf-8'))
    # BPB needs complete text coverage and text-only NLL under a common boundary policy.
    stats = metrics([r['nll'] for r in rows],
                    byte_count if scored_text == text_positions and not include_eos else None)
    return {'window_size':window_size,'stride':stride,'use_bos':use_bos,'include_eos':include_eos,
            'sequence':sequence,'windows':plan,'scored_positions':positions,
            'missing_text_positions':sorted(text_positions-scored_text),
            'stats':stats,'rows':rows,
            'bpb_status':'complete_text_only' if 'bits_per_byte' in stats else 'not_reported_incomplete_or_eos_protocol'}


def make_report(seed=7):
    probabilities = [.5,.25,.15,.10]
    logits = [math.log(p) for p in probabilities]
    documents = [[math.log(2)], [math.log(4)]*3]
    canonical_text = 'AI'
    nll_two = [math.log(2),math.log(2)]
    nll_one = [math.log(4)]
    sequence = ['我','学','AI','。','你','用','AI','。']
    return {
        'kind':'authored_conditional_table_and_exact_probability_arithmetic_not_trained_model',
        'local_vocabulary':list(TOKENS),'bos_context_sentinel':BOS,
        'sampling':{
            'base':generate(seed=seed), 'greedy':generate(seed=seed,greedy=True),
            'filtered':generate(seed=seed,temperature=.8,top_k=3,top_p=.9),
            'truncated':generate(seed=seed,greedy=True,max_new_tokens=2),
        },
        'four_candidate_arithmetic':{
            'input_probabilities':probabilities,
            'temperature_half':decode_distribution(logits,.5)['final'],
            'k_then_p':top_p_filter(top_k_filter(probabilities,2),.6),
            'p_then_k':top_k_filter(top_p_filter(probabilities,.6),2),
        },
        'aggregation':{
            'documents':[metrics(row) for row in documents],
            'correct_token_weighted':metrics([x for row in documents for x in row]),
            'wrong_unweighted_mean_nll':sum(metrics(row)['mean_nll'] for row in documents)/2,
            'wrong_arithmetic_mean_ppl':sum(metrics(row)['perplexity'] for row in documents)/2,
        },
        'tokenization_units':{
            'text':canonical_text,'utf8_hex':canonical_text.encode('utf-8').hex(),
            'two_tokens':{'tokens':['A','I'],**metrics(nll_two,2)},
            'one_token':{'tokens':['AI'],**metrics(nll_one,2)},
            'assumption':'Constructed same text probability 1/4 and identical text-only boundary policy.',
            'chinese_byte_example':{'text':'中A','codepoints':2,'utf8_bytes':len('中A'.encode('utf-8'))},
        },
        'shift_boundary':{
            'rows':[[0,1,2,3],[-100,-100,2,3]],
            'correct_counts':[shifted_valid_count([row]) for row in [[0,1,2,3],[-100,-100,2,3]]],
            'incorrect_valid_minus_batch':[3,1],
        },
        'windows':{f'stride_{s}':evaluate_windows(sequence,4,s) for s in (1,3,4)},
        'no_bos':evaluate_windows(sequence,4,1,use_bos=False),
        'with_eos':evaluate_windows(sequence,4,1,include_eos=True),
        'limits':['No model weights, APIs or tokenizer training.',
                  'Word symbols are complete Unicode strings; Lab21 byte token IDs are incompatible.',
                  'Scored probabilities use the unmodified conditional table, never sampling filters.',
                  'Window scores describe the authored rule table, not a measured large-model benchmark.'],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',help='Optional new output directory; existing directories are preserved.')
    parser.add_argument('--seed',type=int,default=7)
    args = parser.parse_args()
    report = make_report(args.seed)
    report['reproduction'] = {'python':sys.version.split()[0],
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    encoded = json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if args.out:
        directory = Path(args.out)
        directory.mkdir(parents=True,exist_ok=False)
        (directory/'report.json').write_text(encoded,encoding='utf-8')
        print(f'Report written to {directory / "report.json"}')
    else:
        print(encoded,end='')


if __name__ == '__main__':
    main()
