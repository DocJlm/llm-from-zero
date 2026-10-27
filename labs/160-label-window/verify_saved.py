"""Validate saved results independently of corpus.py, rules.py and mechanisms.py."""
import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path
from common import (ROOT, SOURCE_FILES, OUTPUT_FILES, BASELINES, require, read, rows,
                    identity, digest, exact_keys, integer, same)
from oracle import interpret

CONFIG = {'schema':'label-window-config-v1','seed':160,'layers':2,'windows':[8,16,32],
    'splits':[{'name':n,'worlds_per_stratum':c,'strata':s} for n,c,s in [
        ('train',512,[[8,2],[16,8],[32,16]]),('validation',64,[[8,2],[16,8],[32,16]]),
        ('test',64,[[8,2],[16,8],[32,16]]),('OOD',64,[[48,2],[48,8],[64,32]])]],
    'vocab':{'PAD':0,'BOS':1,'EOS':2,'SEP':3,'ASK':4,'ANS':5,'KEY_FIRST':6,'VAL_FIRST':14,'size':22}}

def verify(out, freeze=True):
    require(__debug__, 'optimized Python (-O) is not a supported invocation')
    require(out.is_dir(),'output directory missing')
    same(sorted(p.name for p in out.iterdir()),sorted(OUTPUT_FILES+['manifest.json']),'exact output files')
    require(all(p.is_file() and not p.is_symlink() for p in out.iterdir()),'output file type')
    manifest=read(out/'manifest.json')
    exact_keys(manifest,['schema','sources','outputs','environment','scope'],'manifest')
    same(manifest['schema'],'label-window-run-v1','manifest schema')
    same(manifest['sources'],{n:identity(ROOT/n) for n in SOURCE_FILES},'source identity')
    same(manifest['outputs'],{n:identity(out/n) for n in OUTPUT_FILES},'output identity')
    exact_keys(manifest['environment'],['python','implementation','device'],'environment')
    require(all(type(x) is str and x for x in manifest['environment'].values()),'environment value')
    same(manifest['environment']['device'],'cpu','device')
    same(manifest['scope'],{'neural_model_calls':0,'training_steps':0,'GPU_calls':0,'network_calls':0},'scope')
    same(read(ROOT/'config.json'),CONFIG,'fixed config')
    problems=rows(out/'problems.jsonl'); answers=rows(out/'answers.jsonl'); worlds=rows(out/'worlds.jsonl')
    predicted=rows(out/'predictions.jsonl')
    same([len(problems),len(answers),len(worlds),len(predicted)],[4224,4224,2112,16896],'record counts')
    layout=[(s['name'],E,a) for s in CONFIG['splits'] for E,a in s['strata'] for _ in range(s['worlds_per_stratum'])]
    seen_inputs=set();seen_pairs=set();oracle={};members={};invisible_pairs=Counter()
    for wi,(world,(split,E,age)) in enumerate(zip(worlds,layout)):
        wid=f'w{wi:04d}';ids=[wid+'-0',wid+'-1'];stratum=f'E{E}-a{age}';r=E-age
        exact_keys(world,['id','split','stratum','E','age','target','last_record','ids','pair_sha256'],'world')
        integer(world['target'],0,7,'world target')
        expected_world={'id':wid,'split':split,'stratum':stratum,'E':E,'age':age,
            'target':world['target'],'last_record':r,'ids':ids,'pair_sha256':world['pair_sha256']}
        same(world,expected_world,'world schedule')
        pair=problems[wi*2:wi*2+2];hashes=[]
        for variant,(p,aid) in enumerate(zip(pair,ids)):
            exact_keys(p,['id','world','split','stratum','variant','tokens','input_sha256'],'problem')
            same({k:p[k] for k in ['id','world','split','stratum','variant']},
                 {'id':aid,'world':wid,'split':split,'stratum':stratum,'variant':variant},'problem membership')
            require(len(p['tokens'])==3*E+4,'stratum token length')
            checked=interpret(p['tokens'])
            require(checked['target']==world['target'] and checked['evidence_position']==3*r+2 and
                    checked['distance']==3*age+1,'evidence/target contract')
            h=digest(p['tokens']);same(p['input_sha256'],h,'input hash')
            require(h not in seen_inputs,'duplicate input across corpus');seen_inputs.add(h);hashes.append(h)
            a=answers[wi*2+variant]
            same(a,{'id':aid,**checked},'independent answer')
            oracle[aid]=checked;members[aid]=(split,stratum,wid)
        delta=[i for i,(a,b) in enumerate(zip(pair[0]['tokens'],pair[1]['tokens'])) if a!=b]
        same(delta,[3*r+2],'one changed value')
        require(oracle[ids[0]]['answer']!=oracle[ids[1]]['answer'],'counterfactual answers differ')
        ph=digest(sorted(hashes));same(world['pair_sha256'],ph,'pair content hash')
        require(ph not in seen_pairs,'duplicate counterfactual pair');seen_pairs.add(ph)
        for w in [8,16,32]:
            span=1+2*(w-1)
            invisible=pair[0]['tokens'][-span:]==pair[1]['tokens'][-span:]
            require(invisible==(3*age+1>=span),'counterfactual suffix proof')
            if invisible:invisible_pairs[str(w)]+=1
    values={}
    for i,row in enumerate(predicted):
        exact_keys(row,['id','baseline','prediction'],'prediction')
        baseline=BASELINES[i//len(problems)];p=problems[i%len(problems)];aid=p['id']
        same([row['id'],row['baseline']],[aid,baseline],'prediction order/identity')
        if row['prediction'] is not None:integer(row['prediction'],14,21,'predicted color')
        # Forward oracle stores the final record position. No reverse-search code reused.
        visible=True if baseline=='full' else oracle[aid]['evidence_position']-1 >= max(0,len(p['tokens'])-1-2*(int(baseline[6:])-1))
        expected_prediction=oracle[aid]['answer'] if visible else None
        same(row['prediction'],expected_prediction,'independent rule prediction')
        values[baseline,aid]=row['prediction']
    metrics=[]
    for baseline in BASELINES:
        groups=[('all','all')]+[(s['name'],f'E{E}-a{a}') for s in CONFIG['splits'] for E,a in s['strata']]
        for split,stratum in groups:
            selected=[aid for aid,(s,t,w) in members.items() if split=='all' or (s,t)==(split,stratum)]
            right=sum(values[baseline,aid]==oracle[aid]['answer'] for aid in selected)
            missing=sum(values[baseline,aid] is None for aid in selected)
            world_ids={members[aid][2] for aid in selected}
            both=sum(all(values[baseline,w+'-'+str(v)]==oracle[w+'-'+str(v)]['answer'] for v in [0,1]) for w in world_ids)
            metrics.append({'baseline':baseline,'split':split,'stratum':stratum,'examples':len(selected),
                'correct':right,'abstained':missing,'wrong':len(selected)-right-missing,'accuracy':right/len(selected),
                'worlds':len(world_ids),'pairs_correct':both,'pair_accuracy':both/len(world_ids)})
    same(read(out/'scores.json'),{'kind':'deterministic_rule_results_not_neural_scores','rows':metrics},'full denominators and scores')
    totals=[{k:r[k] for k in ['baseline','examples','correct','abstained','pairs_correct']} for r in metrics if r['split']=='all']
    same([r['correct'] for r in totals],[4224,1408,2816,4096],'known aggregate correct')
    same(dict(invisible_pairs),{'8':1408,'16':704,'32':64},'unidentifiable world counts')
    same(read(out/'generation.json'),{'seed':160,'attempts':2112,'duplicate_world_attempts':0,'worlds':2112,'examples':4224},'generation receipt')
    expected=read(ROOT/'expected.json')
    if freeze:
        exact_keys(expected,['schema','data_files','mechanisms'],'expected fixture')
        same(expected['schema'],'label-window-expected-v1','expected schema')
        same(read(out/'mechanisms.json'),expected['mechanisms'],'frozen mechanism answers')
        same({n:identity(out/n) for n in ['problems.jsonl','answers.jsonl','worlds.jsonl']},expected['data_files'],'frozen corpus identity')
    return {'passed':True,'worlds':2112,'independent_answers':4224,'independent_rule_predictions':16896,
            'score_rows':len(metrics),'source_files':len(SOURCE_FILES),'frozen_checked':freeze,
            'invisible_counterfactual_pairs':dict(invisible_pairs),'totals':totals}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path)
    try:
        from common import canonical
        print(canonical(verify(parser.parse_args().output)))
    except (ValueError,OSError,KeyError,TypeError,IndexError) as e:
        print('REJECTED:',e,file=sys.stderr);sys.exit(1)
