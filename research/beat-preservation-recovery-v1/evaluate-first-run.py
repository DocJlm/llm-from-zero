"""Grade every intended file, then group and bootstrap whole worlds."""
from pathlib import Path
import argparse,json
import numpy as np
from protocol import *
from scoring import Scorer

def aggregate(rows):
    keys=['protocol','strict','events','onset','order','peaks','background','preservation','target_waveform']
    result={'requested':len(rows),'successes':{},'rates':{}}
    for key in keys:
        applicable=[r for r in rows if key!='preservation' or r['family']=='E']
        n=sum(bool(r.get(key,False) if key in ('protocol','strict') else r.get('conditions',{}).get(key,False)) for r in applicable)
        result['successes'][key]=n;result['rates'][key]={'numerator':n,'denominator':len(applicable),'value':n/len(applicable) if applicable else None}
    return result
def grouped(rows,key,values):return {str(value):aggregate([r for r in rows if r[key]==value]) for value in values}
def evaluate(data,g,e,output):
    out=new_dir(output);scorer=Scorer(data);reports=[];summaries=[]
    for root in (Path(g),Path(e)):
        ids=parse_json((root/'requested-ids.json').read_bytes());entries=jsonl_read((root/'outputs.jsonl').read_bytes());reports.append(scorer.batch(ids,root,entries));summaries.append(parse_json((root/'summary.json').read_bytes()))
    assert summaries[0]['config']['arm']==summaries[1]['config']['arm'] and summaries[0]['model_sha256']==summaries[1]['model_sha256']
    rows=[row for report in reports for row in report['rows']];assert len({r['request_id'] for r in rows})==len(rows)
    for row in rows:
        world=scorer.worlds[row['world_id']];task=scorer.tasks[row['request_id']]
        row['template_id']=world['template_id'];row['background_level']=world['background'];row['classes']=world['classes'] if task['event'] is None else [world['classes'][task['event']]]
    worlds=sorted({r['world_id'] for r in rows});cluster={w:[r for r in rows if r['world_id']==w] for w in worlds};rng=np.random.default_rng(9154);rates=[]
    for _ in range(2000):
        drawn=rng.choice(worlds,len(worlds),replace=True);sample=[r for w in drawn for r in cluster[int(w)]];rates.append(sum(r['strict'] for r in sample)/len(sample))
    report={'metric_version':reports[0]['metric_version'],'arm':summaries[0]['config']['arm'],'training_updates':summaries[0]['training_updates'],'overall':aggregate(rows),'family':grouped(rows,'family',['G','E']),'action':grouped(rows,'action',sorted({r['action'] for r in rows})),'template':grouped(rows,'template_id',sorted({r['template_id'] for r in rows})),'background':grouped(rows,'background_level',sorted({r['background_level'] for r in rows})),'class_membership':{str(c):aggregate([r for r in rows if c in r['classes']]) for c in range(3)},'class_denominators_overlap':True,'world_bootstrap':{'seed':9154,'resamples':2000,'worlds':len(worlds),'unit':'world with all of its requested tasks','strict_percentile_95':np.quantile(rates,[.025,.975]).tolist(),'scope':'descriptive resampling of these limited worlds; a degenerate interval does not establish a population success rate'},'rows':rows,'full_test_executed':len(rows)==768,'full_learning_executed':summaries[0]['training_updates']==2000,'denominator_policy':'all requested IDs, including malformed, absent, or failed outputs','media_listened':False}
    write_json(out/'results.json',report);write_json(out/'truth-reads.json',scorer.store.audit);print(json.dumps({'arm':report['arm'],'requested':len(rows),'protocol':report['overall']['successes']['protocol'],'strict':report['overall']['successes']['strict'],'worlds':len(worlds)}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--G',required=True);p.add_argument('--E',required=True);p.add_argument('--output',required=True);a=p.parse_args();evaluate(a.data,a.G,a.E,a.output)
