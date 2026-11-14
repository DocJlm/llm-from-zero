"""Compare candidate answers in both orders and aggregate the recorded pair margins."""
import argparse
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def compare(prompt):
    case=next(p for p in json.loads((HERE/'prompts.json').read_bytes()) if p['id']==prompt)
    rows=[r for r in json.loads((HERE/'comparisons.json').read_bytes()) if r['prompt']==prompt]
    margins={(r['left'],r['right']):r['margin'] for r in rows}
    ids=list(case['answers'])
    scores={r['answer']:r['score'] for r in json.loads((HERE/'scalar.json').read_bytes())['rows'] if r['prompt']==prompt}
    pairs=[]
    totals={i:{'max_logits':0.,'max_wins':0} for i in ids}
    for i,left in enumerate(ids):
        for right in ids[i+1:]:
            forward,reverse=margins[left,right],margins[right,left]
            delta=forward-reverse
            pairs.append(dict(left=left,right=right,forward=forward,reverse=reverse,
                              balanced=delta/2,order_offset=(forward+reverse)/2,
                              scalar_difference=scores[left]-scores[right]))
            totals[left]['max_logits']+=delta
            totals[right]['max_logits']-=delta
            totals[left]['max_wins']+=int(forward>0)+int(reverse<0)
            totals[right]['max_wins']+=int(forward<0)+int(reverse>0)
    order={k:sorted(ids,key=lambda i:(-totals[i][k],i)) for k in ('max_logits','max_wins')}
    return dict(prompt=prompt,instruction=case['instruction'],reference=case['reference'],answers=case['answers'],
                pairs=pairs,self_pairs={i:margins[i,i] for i in ids},totals=totals,order=order,
                scalar_scores=scores)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='对照四份候选回答在正序、反序和汇总后的结果')
    parser.add_argument('--prompt',choices=('cups','hours'),default='cups')
    print(json.dumps(compare(parser.parse_args().prompt),ensure_ascii=False,indent=2))
