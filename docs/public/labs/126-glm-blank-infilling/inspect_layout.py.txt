"""Inspect GLM-style symbolic layouts and potential information paths on CPU."""
import argparse
from fractions import Fraction
import hashlib
import itertools
import json
import math
from pathlib import Path

MASK, SOP, EOP = '<mask>', '<sop>', '<eop>'


def load(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key: '+key)
            result[key] = value
        return result
    def reject(value):
        raise ValueError('non-finite JSON value: '+value)
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs, parse_constant=reject)


def validate(case):
    if case['schema'] != 'glm-authored-symbolic-case-v1':
        raise ValueError('unknown schema')
    tokens, spans, order = case['tokens'], case['spans'], case['generation_order']
    if not all(isinstance(value,list) for value in (tokens,spans,order)):
        raise ValueError('tokens, spans and generation_order must be arrays')
    if not 1 <= len(tokens) <= 24 or any(not isinstance(t,str) or not t or t in (MASK,SOP,EOP) for t in tokens):
        raise ValueError('expected 1..24 nonempty ordinary token symbols')
    if not 1 <= len(spans) <= 4:
        raise ValueError('expected 1..4 disjoint spans')
    previous = 0
    for span in spans:
        if not isinstance(span,list) or len(span)!=2 or any(type(v) is not int for v in span):
            raise ValueError('span endpoints must be integers')
        start,end = span
        if not previous <= start < end <= len(tokens):
            raise ValueError('spans must be nonempty, sorted and disjoint')
        previous = end
    if any(type(v) is not int for v in order) or sorted(order)!=list(range(len(spans))):
        raise ValueError('generation_order must be a permutation of span indices')


def layout(case, order=None):
    validate(case)
    tokens,spans=case['tokens'],case['spans']
    order=case['generation_order'] if order is None else order
    source,anchors,last=[],{},0
    for i,(start,end) in enumerate(spans):
        source.extend(tokens[last:start]);anchors[i]=len(source);source.append(MASK);last=end
    source.extend(tokens[last:])
    inputs=list(source);targets=list(source)
    position1=list(range(len(source)));position2=[0]*len(source)
    for index in order:
        start,end=spans[index];span=tokens[start:end]
        inputs.extend([SOP]+span);targets.extend(span+[EOP])
        position1.extend([anchors[index]]*(len(span)+1));position2.extend(range(1,len(span)+2))
    a,b=len(source),len(inputs)-len(source)
    mask=[[key<a or key<=query for key in range(a+b)] for query in range(a+b)]
    return {'original_tokens':tokens,'spans':spans,'generation_order':list(order),'source':source,
            'inputs':inputs,'targets':targets,'loss_mask':[0]*a+[1]*b,'position_1':position1,'position_2':position2,
            'source_length':a,'target_positions':b,'input_length':a+b,'allow_attention':mask,
            'mask_legend':'row=query, column=key, true=visible; no padding, memory, ENC or optional masking branches',
            'visible_edges':sum(sum(row) for row in mask)}


def reachable(mask, query):
    seen={query};frontier={query}
    while frontier:
        new={key for row in frontier for key,allowed in enumerate(mask[row]) if allowed}-seen
        seen.update(new);frontier=new
    return sorted(seen)


def mix(mask, values):
    # A deliberately simple averaging network, not a Transformer execution.
    return [sum((values[j] for j,allowed in enumerate(row) if allowed),Fraction())/sum(row) for row in mask]


def fraction(value):
    return {'exact':str(value),'decimal':float(value)}


def inspect(case):
    main=layout(case);a=main['source_length'];n=main['input_length'];query=a;future=a+1
    mask=main['allow_attention']
    wrong=[([True]*n if i<a else list(row)) for i,row in enumerate(mask)]
    feature=[Fraction(int(i==future)) for i in range(n)]
    correct1=mix(mask,feature);correct2=mix(mask,correct1)
    wrong1=mix(wrong,feature);wrong2=mix(wrong,wrong1)
    orders=[]
    for order in itertools.permutations(range(len(case['spans']))):
        item=layout(case,order)
        hidden=[(i,j) for i in range(a,n) for j in reachable(item['allow_attention'],i) if j>i]
        assert not hidden
        orders.append({'order':list(order),'inputs':item['inputs'],'targets':item['targets'],
                       'position_1':item['position_1'],'position_2':item['position_2'],
                       'visible_edges':item['visible_edges'],'future_B_reachable':False})
    probabilities=case['authored_target_probabilities']
    if not isinstance(probabilities,list) or not probabilities or any(type(p) not in (float,int) or not math.isfinite(p) or not 0<p<=1 for p in probabilities):
        raise ValueError('teaching probabilities must be finite and in (0,1]')
    mean_nll=-sum(math.log(p) for p in probabilities)/len(probabilities)
    return {'scope':'authored symbolic layout, graph reachability and two-step averaging counterexample; no tokenizer, weights or Transformer execution',
            'layout':main,'all_orders':orders,
            'information_flow':{'query':query,'future_input_position':future,'future_token':main['inputs'][future],
                'correct_reachable':reachable(mask,query),'wrong_prefix_reachable':reachable(wrong,query),
                'wrong_mask_changes':'Part A incorrectly sees all B; B rows remain causal',
                'uniform_average_correct_one_layer':fraction(correct1[query]),'uniform_average_correct_two_layers':fraction(correct2[query]),
                'uniform_average_wrong_one_layer':fraction(wrong1[query]),'uniform_average_wrong_two_layers':fraction(wrong2[query]),
                'interpretation':'A path permits information flow; it does not prove a trained model actually used that path.'},
            'perplexity_example':{'source':'authored probabilities, not model measurements','probabilities':probabilities,'targets':len(probabilities),
                'mean_negative_log_probability':mean_nll,'correct_perplexity':math.exp(mean_nll),
                'literal_paper_equation4_without_log':math.exp(-sum(probabilities)/len(probabilities)),
                'note':'The v2 printed equation omits log; preceding cross-entropy definition gives the correct expression. No claim that the paper experiments used the misprinted expression.'},
            'model_forwards':0,'training_updates':0,'gpu_runs':0}


def main():
    base=Path(__file__).resolve().parent
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',type=Path,default=base/'case-v1.json')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():parser.error('output directory already exists')
    result=inspect(load(args.case))
    result['sources']=[{'name':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [args.case,Path(__file__)]]
    args.out.mkdir(parents=True,exist_ok=False)
    for p in [args.case,Path(__file__)]:
        (args.out/p.name).write_bytes(p.read_bytes())
    (args.out/'report.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'completed':True,'input_length':result['layout']['input_length'],'target_positions':result['layout']['target_positions'],
                      'orders':len(result['all_orders']),'model_forwards':0},ensure_ascii=False))


if __name__=='__main__':main()
