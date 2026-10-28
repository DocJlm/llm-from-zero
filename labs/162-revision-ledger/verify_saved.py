"""Independent semantic checks plus frozen identity of the complete A corpus.

No imports from corpus, rules or metrics. Shared common helpers only serialize
JSON/check SHA. The oracle uses its own parser and set-based solution.
"""
from pathlib import Path
from collections import defaultdict
import argparse,json
from common import ROOT,ARTIFACTS,canonical,digest_json,read_json,read_lines,file_record,source_records
from oracle import inspect,wrong_answers,evaluate,require
RULES=('replay','last_arrival','ignore_cancel','right_value_last_reference')
SPLITS=('train','dev','test');VIEWS=('V0','V1','V2','V3')
SLICES=('all_cancelled','only_highest_cancelled','same_value_different_revision','late_lower_revision')
def same(a,b,code):require(canonical(a)==canonical(b),code)
def check_world(world):
    require(set(world)=={'world_id','construction_index','records','split'},'world_fields')
    require(type(world['construction_index']) is int and world['construction_index']>=0,'world_index')
    records=world['records'];require(isinstance(records,list) and len(records)==32,'world_records')
    for r in records:
        require(set(r)=={'entity','revision','value','cancelled'},'record_fields')
        for k,hi in [('entity',8),('revision',64),('value',8)]:require(type(r[k]) is int and 0<=r[k]<hi,'world_domain')
        require(type(r['cancelled']) is bool,'cancel_flag')
    keys=[(r['entity'],r['revision']) for r in records]
    require(keys==sorted(keys) and len(set(keys))==32,'world_record_order')
    require(all(sum(r['entity']==e for r in records)==4 for e in range(8)),'four_records_each')
    require(world['world_id']==digest_json({'records':records}),'world_hash')
    require(world['split'] in SPLITS,'world_split')
def check_case(case,world):
    require(set(case)=={'case_id','world_id','split','view','entity','input_ids','answer_ids','slices','train_eligible'},'case_fields')
    view=case['view'];require(view in VIEWS,'view');require(type(case['entity']) is int and 0<=case['entity']<8,'query_entity')
    require(case['case_id']==f'{world["world_id"]}:{view}:E{case["entity"]}','case_id')
    require(case['world_id']==world['world_id'] and case['split']==world['split'],'case_split_binding')
    require(type(case['train_eligible']) is bool and case['train_eligible']==(world['split']=='train' and view!='V3'),'training_view_leakage')
    require(isinstance(case['input_ids'],list) and len(case['input_ids'])<={'V0':292,'V1':292,'V2':420,'V3':1316}[view],'input_length_bound')
    result=inspect(case['input_ids']);require(result['query']==case['entity'],'input_query_binding')
    expected_records={(r['entity'],r['revision']):r['value'] for r in world['records']}
    require(result['records']==expected_records,'input_world_records')
    require(result['cancelled']=={(r['entity'],r['revision']) for r in world['records'] if r['cancelled']},'input_world_cancellations')
    notes=[e for e in result['events'] if e[0]=='NOTE'];require(len(notes)=={'V0':0,'V1':0,'V2':32,'V3':256}[view],'NOTE_count')
    same(case['answer_ids'],result['truth'],'case_truth');same(case['slices'],result['flags'],'slice_truth')
    return result
def check_prediction(row,case,result):
    require(row.get('rule') in RULES,'prediction_rule');rule=row['rule']
    answer=wrong_answers(result)[rule]
    expected={'case_id':case['case_id'],'rule':rule,'answer_ids':answer,**evaluate(answer,result['truth'])}
    same(row,expected,'prediction_semantics');return expected
def all_group_names():
    keys={'all'}
    for s in SPLITS:keys.add('split='+s)
    for v in VIEWS:keys.add('view='+v)
    for s in SPLITS:
        for v in VIEWS:
            keys.add(f'split={s}|view={v}')
            for t in SLICES:keys.add(f'split={s}|view={v}|slice={t}')
    for t in SLICES:keys.add('slice='+t)
    return keys
def select_groups(case):
    s=case['split'];v=case['view'];keys=['all','split='+s,'view='+v,f'split={s}|view={v}']
    for t,yes in case['slices'].items():
        if yes:keys += ['slice='+t,f'split={s}|view={v}|slice={t}']
    return keys
def empty_counts():return dict(cases=0,format_valid=0,value_correct=0,reference_correct=0,exact=0,unknown_true=0,unknown_pred=0,unknown_tp=0)
def verify(directory,require_anchor=True):
    directory=Path(directory);require(directory.is_dir(),'output_directory')
    require({p.name for p in directory.iterdir()}==set(ARTIFACTS)|{'file-manifest.json'},'artifact_inventory')
    manifest=read_json(directory/'file-manifest.json');config=read_json(ROOT/'config.json')
    same(manifest['sources'],source_records(),'source_identity')
    actual=[file_record(directory/name) for name in ARTIFACTS];same(manifest['artifacts'],actual,'artifact_hash')
    require(manifest['version']==config['version'],'version')
    require(all(manifest[k]==0 for k in ['training_steps','model_forwards','network_calls']),'run_scope')
    if require_anchor:
        anchor=read_json(ROOT/'expected.json');require(anchor['version']==config['version'],'anchor_version');same(anchor['reference_artifacts'],actual,'frozen_corpus_identity')
    world_rows=list(read_lines(directory/'worlds.jsonl'));require(len(world_rows)==1024,'world_count')
    for w in world_rows:check_world(w)
    world_ids=[w['world_id'] for w in world_rows]
    require(world_ids==sorted(set(world_ids)),'world_uniqueness_order')
    require(len({w['construction_index'] for w in world_rows})==1024,'construction_index_unique')
    worlds={w['world_id']:w for w in world_rows}
    expected_splits={'train':world_ids[:768],'dev':world_ids[768:896],'test':world_ids[896:]}
    require(all(w['world_id'] in expected_splits[w['split']] for w in world_rows),'split_world_leakage')
    split=read_json(directory/'split-manifest.json');same(split['world_ids'],expected_splits,'split_manifest_worlds')
    require(split['world_count']==1024 and split['case_count']==32768 and split['prediction_count']==131072,'split_manifest_counts')
    require(split['seed']==314159 and split['version']==config['version'] and split['V3_training_allowed'] is False,'split_manifest_settings')
    same(split['unique_questions_per_split'],{'train':6144,'dev':1024,'test':1024},'split_questions')
    same(split['case_counts_per_split'],{'train':24576,'dev':4096,'test':4096},'split_cases')
    attempts=max(w['construction_index'] for w in world_rows)+1
    same(split['generation'],{'attempts':attempts,'duplicate_rejections':attempts-1024,'accepted_worlds':1024},'generation_counts')
    cases={};results={};prefixes={};cores={};truth_by_question={};lengths={v:[] for v in VIEWS};v0={}
    for c in read_lines(directory/'cases.jsonl'):
        require(c.get('world_id') in worlds,'unknown_world');wid=c['world_id'];r=check_case(c,worlds[wid]);cid=c['case_id'];require(cid not in cases,'duplicate_case')
        key=(wid,c['view']);prefix=c['input_ids'][:-3]
        if key in prefixes:require(prefixes[key]==prefix,'query_prefix_changed')
        else:prefixes[key]=prefix
        core=[event for event in r['events'] if event[0]!='NOTE']
        if key in cores:require(core==cores[key],'view_core_changed')
        else:cores[key]=core
        q=(wid,c['entity'])
        if q in truth_by_question:require(r['truth']==truth_by_question[q],'view_truth_changed')
        else:truth_by_question[q]=r['truth']
        if c['view']=='V0':v0[q]=c['input_ids']
        lengths[c['view']].append(len(c['input_ids']))
        # Retain only compact semantic records, not repeated large token arrays.
        cases[cid]={k:v for k,v in c.items() if k!='input_ids'}
        results[cid]={'query':r['query'],'truth':r['truth'],'events':[e for e in r['events'] if e[0]=='SET' and e[1]==r['query']]}
    require(len(cases)==32768,'case_count')
    require(set(cases)=={f'{wid}:{v}:E{e}' for wid in world_ids for v in VIEWS for e in range(8)},'case_cartesian_product')
    for wid,w in worlds.items():
        base=[('SET',x['entity'],x['revision'],x['value']) for x in w['records']]+[('CANCEL',x['entity'],x['revision']) for x in w['records'] if x['cancelled']]
        require(cores[wid,'V0']==base,'V0_order')
        require(cores[wid,'V1']==cores[wid,'V2']==cores[wid,'V3'],'NOTE_core_invariance')
    groups={(r,g):empty_counts() for r in RULES for g in all_group_names()};world_sets={key:set() for key in groups};seen=set();quartets=defaultdict(dict)
    for row in read_lines(directory/'predictions.jsonl'):
        cid=row.get('case_id');require(cid in cases,'prediction_case');c=cases[cid];r=results[cid];checked=check_prediction(row,c,r)
        key=(cid,row['rule']);require(key not in seen,'duplicate_prediction');seen.add(key)
        quartets[row['rule'],c['world_id'],c['entity'],c['split']][c['view']]=(checked['exact'],tuple(checked['answer_ids']))
        for group in select_groups(c):
            key=(row['rule'],group);d=groups[key];d['cases']+=1;world_sets[key].add(c['world_id'])
            for field in ('format_valid','value_correct','reference_correct','exact'):d[field]+=int(checked[field])
            unknown=c['answer_ids'][1]==9;pred_unknown=checked['answer_ids'][1]==9
            d['unknown_true']+=int(unknown);d['unknown_pred']+=int(pred_unknown);d['unknown_tp']+=int(unknown and pred_unknown)
    require(len(seen)==131072,'prediction_count');require(manifest['case_count']==32768 and manifest['prediction_count']==131072,'manifest_counts')
    metrics=read_json(directory/'metrics.json');require(len(metrics['rows'])==288,'metric_rows');metric_seen=set()
    for row in metrics['rows']:
        key=(row['rule'],row['group']);require(key in groups and key not in metric_seen,'metric_group');metric_seen.add(key);d=groups[key]
        expected={**d,'rule':key[0],'group':key[1],'worlds':len(world_sets[key]),'accuracy':d['exact']/d['cases'] if d['cases'] else None,'unknown_precision':d['unknown_tp']/d['unknown_pred'] if d['unknown_pred'] else None,'unknown_recall':d['unknown_tp']/d['unknown_true'] if d['unknown_true'] else None}
        same(row,expected,'metric_recalculation')
    qrows=[]
    for rule in RULES:
        for split_name in ('all',*SPLITS):
            selected=[v for (r,w,e,s),v in quartets.items() if r==rule and (split_name=='all' or s==split_name)]
            require(all(set(v)==set(VIEWS) for v in selected),'quartet_views')
            qrows.append({'rule':rule,'split':split_name,'questions':len(selected),'all_four_exact':sum(all(t[0] for t in v.values()) for v in selected),'all_four_predictions_identical':sum(len({t[1] for t in v.values()})==1 for v in selected)})
    same(metrics['four_view_groups'],qrows,'quartet_metrics')
    same(metrics['input_lengths'],{v:{'min':min(a),'max':max(a),'sum':sum(a),'cases':len(a)} for v,a in lengths.items()},'length_metrics')
    require(metrics['slices_overlap'] is True,'slice_overlap_disclosure')
    # Counterfactuals use only independent oracle and raw token edits.
    controls={'NOTE_invariance':0,'other_entity_update_invariance':0,'higher_revision_switch':0,'cancel_restores':0,'max_revision_boundary_skipped':0}
    for (wid,entity),ids in v0.items():
        truth=truth_by_question[wid,entity];prefix=ids[:-3];query=ids[-3:]
        require(inspect(prefix+[11,88,95,8]+query)['truth']==truth,'NOTE_counterfactual');controls['NOTE_invariance']+=1
        other=(entity+1)%8;used={r['revision'] for r in worlds[wid]['records'] if r['entity']==other};fresh=next(r for r in range(64) if r not in used)
        require(inspect(prefix+[3,16+other,24+fresh,91,8]+query)['truth']==truth,'other_entity_counterfactual');controls['other_entity_update_invariance']+=1
        highest=max(r['revision'] for r in worlds[wid]['records'] if r['entity']==entity)
        if highest==63:controls['max_revision_boundary_skipped']+=1;continue
        revision=highest+1;value=0 if truth[1]==9 else (truth[1]-88+1)%8;new=[3,16+entity,24+revision,88+value,8]
        require(inspect(prefix+new+query)['truth']==[6,88+value,7,24+revision,2],'higher_revision_counterfactual');controls['higher_revision_switch']+=1
        require(inspect(prefix+new+[4,16+entity,24+revision,8]+query)['truth']==truth,'cancel_restores_counterfactual');controls['cancel_restores']+=1
    return {'passed':True,'worlds':1024,'cases':32768,'predictions':131072,'metric_rows':288,'four_view_groups':16,'counterfactuals':controls,'frozen_identity_checked':require_anchor,'training_steps':0,'model_forwards':0}
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);args=parser.parse_args()
    try:print(canonical(verify(args.directory)),flush=True)
    except (OSError,ValueError,KeyError,TypeError,AssertionError) as exc:parser.exit(1,f'{type(exc).__name__}: {exc}\n')
