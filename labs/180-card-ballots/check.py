"""Independent bit-mask enumeration of all index subsets and pooled versus per-card denominators."""
from fractions import Fraction
import json
from run import HERE, score

cards=json.loads((HERE/'cards.json').read_bytes())
assert len({c['card'] for c in cards})==len(cards)==6
results=[]
for k in range(1,6):
    for rule in ('first','vote'):
        data=score(cards,k,rule)
        for card,row in zip(cards,data['cards'],strict=True):
            labels=card['ordered_labels']
            totals=[0,0,0,0]
            for mask in range(1<<len(labels)):
                if mask.bit_count()!=k:
                    continue
                group=[v for bit,v in enumerate(labels) if mask>>bit&1]
                present=[(i,v) for i,v in enumerate(group) if v is not None]
                if rule=='vote':
                    present.sort(key=lambda x:(-group.count(x[1]),x[0]))
                final=present[0][1] if present else None
                totals[0]+=1
                totals[1]+=card['printed_label'] in group
                totals[2]+=final==card['printed_label']
                totals[3]+=not present
            assert totals==[row[key] for key in ('subsets','covered','final_correct','all_missing')]
            assert Fraction(row['selected'])<=Fraction(row['any_correct'])
            if k==1:
                assert row['single']==row['any_correct']==row['selected']
        results.append(data)
assert results[-1]['macro']['selected'] != results[-1]['macro']['any_correct']
print(json.dumps(results,ensure_ascii=False,indent=2))
