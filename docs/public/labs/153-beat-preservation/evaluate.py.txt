"""Grade every intended file, then group and bootstrap whole worlds."""
from pathlib import Path
import argparse,json
import numpy as np
from protocol import *
from scoring import Scorer
from runtime_data import contract

def aggregate(rows):
    keys=['protocol','strict','events','onset','order','peaks','background','preservation','target_waveform']
    result={'requested':len(rows),'successes':{},'rates':{}}
    for key in keys:
        applicable=[r for r in rows if key!='preservation' or r['family']=='E']
        n=sum(bool(r.get(key,False) if key in ('protocol','strict') else r.get('conditions',{}).get(key,False)) for r in applicable)
        result['successes'][key]=n;result['rates'][key]={'numerator':n,'denominator':len(applicable),'value':n/len(applicable) if applicable else None}
    return result
def grouped(rows,key,values):return {str(value):aggregate([r for r in rows if r[key]==value]) for value in values}
def evaluate(data,g,e,output,selection='smoke',arm=None):
    out=new_dir(output);scorer=Scorer(data);reports=[];summaries=[]
    assert selection in ('smoke','test') and arm in (None,'timed','pooled')
    metadata_errors=[]
    for family,root in zip(('G','E'),(Path(g),Path(e))):
        key=selection+family;ids=contract()['views'][key]['request_ids'];errors=[];summary={}
        try:
            declared=parse_json((root/'requested-ids.json').read_bytes());summary=parse_json((root/'summary.json').read_bytes())
            if type(summary) is not dict or type(summary.get('config')) is not dict:raise TypeError('run metadata object')
            config=summary['config']
            if type(declared) is not list or any(type(i) is not int for i in declared) or type(config['ids']) is not list or any(type(i) is not int for i in config['ids']) or type(summary['requested']) is not int or declared!=ids or config['ids']!=ids or config['view_key']!=key or summary['requested']!=len(ids):errors.append('declared request scope differs from frozen registry')
            if config['arm'] not in ('timed','pooled') or (arm is not None and config['arm']!=arm):errors.append('arm differs from requested evaluation')
        except (OSError,ValueError,TypeError,KeyError):errors.append('missing or invalid run metadata');summary={}
        try:
            entries=jsonl_read((root/'outputs.jsonl').read_bytes())
            if any(type(row) is not dict or type(row.get('request_id')) is not int or row['request_id'] not in ids for row in entries):errors.append('invalid or out-of-scope output ID');entries=[]
        except (OSError,ValueError,TypeError):errors.append('missing or invalid output index');entries=[]
        report=scorer.batch(ids,root,entries)
        if errors:
            for row in report['rows']:row.update(protocol=False,strict=False,conditions={},run_metadata_error=errors)
        reports.append(report);summaries.append(summary);metadata_errors.append({'family':family,'errors':errors})
    if all(s.get('model_sha256') for s in summaries) and (summaries[0]['model_sha256']!=summaries[1]['model_sha256'] or summaries[0].get('training_updates')!=summaries[1].get('training_updates')):
        for group,report in zip(metadata_errors,reports):
            group['errors'].append('G/E model or training-update binding differs')
            for row in report['rows']:row.update(protocol=False,strict=False,conditions={},run_metadata_error=group['errors'])
    rows=[row for report in reports for row in report['rows']];assert len({r['request_id'] for r in rows})==len(rows)
    for row in rows:
        world=scorer.worlds[row['world_id']];task=scorer.tasks[row['request_id']]
        row['template_id']=world['template_id'];row['background_level']=world['background'];row['classes']=world['classes'] if task['event'] is None else [world['classes'][task['event']]]
    worlds=sorted({r['world_id'] for r in rows});cluster={w:[r for r in rows if r['world_id']==w] for w in worlds};rng=np.random.default_rng(9154);rates=[]
    for _ in range(2000):
        drawn=rng.choice(worlds,len(worlds),replace=True);sample=[r for w in drawn for r in cluster[int(w)]];rates.append(sum(r['strict'] for r in sample)/len(sample))
    reported_arm=arm or next((s.get('config',{}).get('arm') for s in summaries if s.get('config',{}).get('arm') in ('timed','pooled')),'unknown');updates=next((s.get('training_updates') for s in summaries if type(s.get('training_updates')) is int),None)
    report={'metric_version':reports[0]['metric_version'],'arm':reported_arm,'training_updates':updates,'selection':selection,'run_metadata_errors':metadata_errors,'overall':aggregate(rows),'family':grouped(rows,'family',['G','E']),'action':grouped(rows,'action',sorted({r['action'] for r in rows})),'template':grouped(rows,'template_id',sorted({r['template_id'] for r in rows})),'background':grouped(rows,'background_level',sorted({r['background_level'] for r in rows})),'class_membership':{str(c):aggregate([r for r in rows if c in r['classes']]) for c in range(3)},'class_denominators_overlap':True,'world_bootstrap':{'seed':9154,'resamples':2000,'worlds':len(worlds),'unit':'world with all of its requested tasks','strict_percentile_95':np.quantile(rates,[.025,.975]).tolist(),'scope':'descriptive resampling of these limited worlds; a degenerate interval does not establish a population success rate'},'rows':rows,'full_test_requested':selection=='test','full_test_executed':selection=='test' and all(r['protocol'] for r in rows),'full_learning_executed':updates==2000 and not any(g['errors'] for g in metadata_errors),'denominator_policy':'frozen external request registry, including malformed, absent, or failed outputs; output files cannot reduce this denominator','media_listened':False}
    write_json(out/'results.json',report);write_json(out/'truth-reads.json',scorer.store.audit);print(json.dumps({'arm':report['arm'],'requested':len(rows),'protocol':report['overall']['successes']['protocol'],'strict':report['overall']['successes']['strict'],'worlds':len(worlds)}));return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--G',required=True);p.add_argument('--E',required=True);p.add_argument('--output',required=True);p.add_argument('--selection',choices=['smoke','test'],default='smoke');p.add_argument('--arm',choices=['timed','pooled']);a=p.parse_args();evaluate(a.data,a.G,a.E,a.output,a.selection,a.arm)
