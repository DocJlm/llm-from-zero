import argparse,copy
from collections import Counter
from pathlib import Path
from common import fresh,save,digest,require,read_lines,load,parse
from worlds import validate,read_bundle,SEQUENCES
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args();examples,refs,data_id=read_bundle(a.data);d=Path(a.data);rows=[read_lines(d/n) for n in ['targets.jsonl','references.jsonl','requests.jsonl']];counts=validate(*rows)
assert len({tuple(s) for s in SEQUENCES})==34 and set(tuple(s) for s in SEQUENCES[:32]).isdisjoint(map(tuple,SEQUENCES[32:]))
assert Counter(x['split'] for x in examples)=={'train':576,'dev':112,'unseen_voice_test':128,'seen_voice_new_content_test':96,'reserved':112}
for e in examples:
    assert e['reference']['voice']==e['voice'] and e['reference']['sequence']>=32 and e['sequence']<32
    assert len(e['features']) in [36,60] and e['num_samples']==len(e['features'])*320
    if e['split']=='train':assert e['voice']<12 and e['sequence']<24
negative=[]
def reject(name,mutate):
    bad=copy.deepcopy(rows);mutate(bad)
    try:validate(*bad)
    except (ValueError,TypeError,KeyError):negative.append({'name':name,'rejected':True});return
    raise AssertionError(name)
def resign(w):w['content_sha256']=digest({k:v for k,v in w.items() if k not in ['id','split','content_sha256']})
reject('duplicate-target-ID',lambda x:x[0][1].update(id=x[0][0]['id']))
reject('heldout-labelled-train',lambda x:x[0][-1].update(split='train'))
reject('target-used-as-reference',lambda x:x[2][0].update(reference_id=x[0][0]['id'],reference_sha256=x[0][0]['content_sha256']))
reject('wrong-reference-voice',lambda x:x[2][0].update(reference_id=x[1][4]['id'],reference_sha256=x[1][4]['content_sha256']))
reject('changed-target-feature-valid-SHA',lambda x:(x[0][0]['features'][0].__setitem__(4,.9),resign(x[0][0])))
reject('changed-reference-feature-valid-SHA',lambda x:(x[1][0]['features'][0].__setitem__(4,.9),resign(x[1][0])))
reject('target-sequence-in-reference-pool',lambda x:x[1][0].update(symbols=SEQUENCES[0]))
reject('bool-voice',lambda x:x[0][0].update(voice=False))
reject('wrong-feature-dimension',lambda x:x[0][0]['features'][0].pop())
reject('nonfinite-feature',lambda x:x[0][0]['features'][0].__setitem__(0,float('nan')))
reject('changed-request-text',lambda x:x[2][0]['symbols'].__setitem__(0,7-x[2][0]['symbols'][0]))
reject('missing-request',lambda x:x[2].pop())
for raw in ['{"a":1,"a":2}','{"a":NaN}']:
    try:parse(raw)
    except ValueError:negative.append({'name':'strict-JSON-'+raw,'rejected':True})
    else:raise AssertionError('JSON')
out=fresh(a.output);save(out/'results.json',{'passed':True,'counts':counts,'negative_cases':negative,'distinct_content_sequences':34,'reference_target_content_disjoint':True,'data_id':data_id,'audio_generated':False});print({'passed':True,'negative_cases':len(negative),'counts':counts})
