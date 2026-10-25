"""Frozen plans, request registries and fixed-denominator reports. This module never trains a model."""
from pathlib import Path
import collections,hashlib,json,platform,importlib.metadata
from counter_io import canonical,digest,read_jsonl,write_json,write_jsonl,input_hash,policy,TOKENS
from independent_score import score_one,expected

def grid():
    result={'U':policy()}
    for b in [0,16,32,64]:
        result['S-'+str(b)]=policy('S',b);result['F-'+str(b)]=policy('F',b);result['H-'+str(b)]=policy('H',max_new_tokens=b)
    return result
def label_for(p):
    matches=[name for name,value in grid().items() if value==p]
    if len(matches)!=1:raise ValueError('policy outside registered report grid')
    return matches[0]
def prepare(data_root,profile,out):
    if profile not in ('diagnostic','full'):raise ValueError('profile')
    data=Path(data_root);out=Path(out);out.mkdir(parents=True,exist_ok=False);registry=[];seen=set();tasks=[]
    for split in ['test','length_ood','combination_ood']:
        for t in read_jsonl(data/profile/split/'inputs.jsonl'):
            if t['id'] in seen:raise ValueError('duplicate evaluation input id')
            seen.add(t['id']);tasks.append(t);registry.append({'id':t['id'],'input_hash':input_hash(t),'split':split,'length':len(t['operations'])})
    for t in read_jsonl(data/'interventions/inputs.jsonl'):
        if t['id'] in seen:raise ValueError('intervention overlaps primary id')
        seen.add(t['id']);tasks.append(t);registry.append({'id':t['id'],'input_hash':input_hash(t),'split':'intervention','length':len(t['operations'])})
    requests=[{'request_id':label+'::'+t['id'],'task':t,'policy':p} for label,p in grid().items() for t in tasks]
    write_jsonl(out/'requests.jsonl',requests);write_jsonl(out/'registry.jsonl',registry);write_jsonl(out/'inputs.jsonl',tasks)
    pairs=json.loads((data/'interventions/pairs.json').read_text(encoding='utf8'));write_json(out/'pairs.json',pairs)
    write_json(out/'manifest.json',{'profile':profile,'inputs':len(tasks),'requests':len(requests),'conditions':13,'intervention_pairs':16,
       'request_sha256':hashlib.sha256((out/'requests.jsonl').read_bytes()).hexdigest(),'data_manifest_sha256':hashlib.sha256((data/'manifest.json').read_bytes()).hexdigest(),
       'primary_denominator':len(tasks)-32,'intervention_denominator':32,'training_executed':False})
    return requests

def summaries(requests,records,registry,pairs):
    reg={r['id']:r for r in registry};known={r['request_id']:r for r in requests}
    if len(known)!=len(requests) or len(reg)!=len(registry):raise ValueError('duplicate registry identity')
    byid={};duplicates=set();unknown=[]
    for n,r in enumerate(records):
        key=r.get('request_id') if isinstance(r,dict) else None
        if not isinstance(key,str) or key not in known:unknown.append(n);continue
        if key in byid:duplicates.add(key)
        else:byid[key]=r.get('response')
    details=[];groups=collections.defaultdict(list)
    for r in requests:
        task=r['task'];meta=reg.get(task['id'])
        if meta is None or meta['input_hash']!=input_hash(task) or meta['length']!=len(task['operations']):raise ValueError('registry input mismatch')
        label=label_for(r['policy']);result=score_one(task,byid.get(r['request_id']),r['policy'])
        if r['request_id'] in duplicates:result.update(success=False,error='duplicate request response')
        row={'request_id':r['request_id'],'condition':label,'split':meta['split'],'length':meta['length'],'result':result};details.append(row)
        groups[(label,meta['split'],'all')].append(row);groups[(label,meta['split'],str(meta['length']))].append(row)
    valid=not duplicates and not unknown
    def aggregate(rows):
        audits=[x['result']['audit'] for x in rows if x['result']['audit'] is not None]
        return {'denominator':len(rows),'successes':sum(x['result']['success'] for x in rows),'success_rate':sum(x['result']['success'] for x in rows)/len(rows) if valid else None,
          'format_successes':sum(x['result']['format_ok'] for x in rows),'known_generated_tokens':sum(a['counts']['generated_tokens'] for a in audits),'unmeasured_rows':len(rows)-len(audits),
          'known_thinking_tokens':sum(a['counts']['thinking_tokens'] for a in audits),'known_forced_tokens':sum(a['counts']['forced_tokens'] for a in audits),
          'known_prefill_tokens':sum(a['counts']['prefill_tokens'] for a in audits),'missing_or_invalid_rows':sum('error' in x['result'] for x in rows)}
    grouped=[{'condition':k[0],'split':k[1],'length':k[2],**aggregate(v)} for k,v in sorted(groups.items())]
    lookup={x['request_id']:x for x in details};paired=[]
    task_map={r['task']['id']:r['task'] for r in requests}
    for pair in pairs:
        ka=label_for(pair['policy_a'])+'::'+pair['a'];kb=label_for(pair['policy_b'])+'::'+pair['b']
        if ka not in lookup or kb not in lookup:raise ValueError('registered pair request missing')
        a=lookup[ka]['result'];b=lookup[kb]['result'];correct=bool(a['success'] and b['success']);complete=bool(a['format_ok'] and b['format_ok'])
        actual_change=(expected(task_map[pair['a']])['final']!=expected(task_map[pair['b']])['final'])
        if actual_change!=pair['expected_final_change']:raise ValueError('intervention expectation')
        observed=(a['audit']['answer']!=b['audit']['answer']) if complete else None
        ra=byid.get(ka);rb=byid.get(kb)
        raw_equal=([e['token_id'] for e in ra['events'] if e['kind']=='generated']==[e['token_id'] for e in rb['events'] if e['kind']=='generated']) if isinstance(ra,dict) and isinstance(rb,dict) and 'events' in ra and 'events' in rb else None
        paired.append({'pair_id':pair['pair_id'],'kind':pair['kind'],'expected_answer_change':actual_change,'both_complete':complete,'both_correct':correct,
                       'observed_answer_change':observed,'raw_generated_ids_equal':raw_equal,'a':ka,'b':kb})
    return {'submission_valid':valid,'registered_requests':len(requests),'source_kinds':dict(collections.Counter(x.get('source_kind','unknown') for x in byid.values() if isinstance(x,dict))),
      'missing_responses':sum(x not in byid for x in known),'duplicate_request_ids':sorted(duplicates),'unknown_response_rows':unknown,
      'groups':grouped,'pairs':paired,'details':details,'claims':{'unseen_training_prompt_budgets':[16,32],'rename_XY_unseen_in_training':True,
      'combination_OOD_length_confound':True,'raw_output_changes_are_not_semantic_success':True}}

def aggregate_seeds(expected_seeds,run_reports,signature):
    known={}
    for report in run_reports:
        seed=report.get('seed')
        if type(seed) is not int or seed not in expected_seeds or seed in known:raise ValueError('unexpected/duplicate seed')
        if report.get('profile')!='full' or report.get('completed_steps')!=2000 or report.get('total_steps')!=2000 or report.get('plan_signature')!=signature:raise ValueError('full run proof/plan mismatch')
        results=report.get('results',{})
        if not results or any(type(v.get('denominator')) is not int or v['denominator']<=0 or type(v.get('successes')) is not int or not 0<=v['successes']<=v['denominator'] for v in results.values()):raise ValueError('seed result metrics')
        known[seed]=report
    missing=[s for s in expected_seeds if s not in known]
    mean=None
    if not missing:
        keys=set(next(iter(known.values()))['results'])
        if any(set(r['results'])!=keys for r in known.values()):raise ValueError('seed result keys')
        mean={k:sum(r['results'][k]['successes']/r['results'][k]['denominator'] for r in known.values())/len(known) for k in sorted(keys)}
    return {'expected_seeds':expected_seeds,'completed_full_seeds':sorted(known),'missing_seeds':missing,'mean_success_rate':mean,'full_comparison_complete':not missing}

def runtime():return {'torch':importlib.metadata.version('torch'),'python':platform.python_version(),'threads':1,'device':'cpu','dtype':'float32'}

def full_run_proof(report,plan_path,training_run,queue_state,request_path,records,seed):
    from neural_state import load_state,tree_hash
    from neural_train import validate_state,SOURCES
    from prefix_queue import load_checkpoint,validate_state as validate_queue,signature,requests,result_path,load_json
    plan=json.loads(Path(plan_path).read_text(encoding='utf8'));lab=Path(__file__).resolve().parent;run=Path(training_run);queue=Path(queue_state).parent
    if plan['format']!='two-counter-full-plan-v1' or digest(plan['locks'])!=plan['plan_signature'] or plan['runtime']!=runtime():raise ValueError('plan identity/runtime')
    if seed not in plan['seeds']:raise ValueError('plan seed')
    for name,expected_hash in plan['locks']['sources'].items():
        if hashlib.sha256((lab/name).read_bytes()).hexdigest()!=expected_hash:raise ValueError('plan source changed')
    for name,expected_hash in plan['locks']['data_files'].items():
        if hashlib.sha256((lab/name).read_bytes()).hexdigest()!=expected_hash:raise ValueError('plan data changed')
    config_name=f'full-sft-seed{seed}.json';config_path=lab/'configs'/config_name
    if hashlib.sha256(config_path.read_bytes()).hexdigest()!=plan['locks']['configs'][config_name]:raise ValueError('plan config changed')
    config=json.loads(config_path.read_text(encoding='utf8'));state=load_state(run/'checkpoint.pt')
    if state['step']!=2000 or config['total_steps']!=2000 or config['profile']!='full' or config['seed']!=seed:raise ValueError('full training not complete')
    locked={'data':{split+'/'+name:plan['locks']['data_files']['data-v1/full/'+split+'/'+name] for split in ['train','validation'] for name in ['inputs.jsonl','truth.jsonl']},
       'sources':{n:plan['locks']['sources'][n] for n in SOURCES},'vocabulary':list(TOKENS),'conditioning':config['conditioning'],'runtime':runtime()}
    validate_state(state,config,locked,8192,256)
    export=load_state(run/'inference.pt')
    if export['weights_hash']!=tree_hash(state['best']['weights']) or export['trained_step']!=state['best']['step'] or tree_hash(export['weights'])!=export['weights_hash']:raise ValueError('selected export mismatch')
    req=requests(request_path);full_tasks=[];split_map={}
    for split in ['test','length_ood','combination_ood','intervention']:
        path=lab/'data-v1/interventions/inputs.jsonl' if split=='intervention' else lab/'data-v1/full'/split/'inputs.jsonl'
        for task in read_jsonl(path):full_tasks.append(task);split_map[task['id']]=split
    wanted=[{'request_id':label+'::'+task['id'],'task':task,'policy':p} for label,p in grid().items() for task in full_tasks]
    if req!=wanted:raise ValueError('full request coverage mismatch')
    req_map={r['request_id']:r for r in req}
    if not report['submission_valid'] or any(r['split']!=split_map[req_map[r['request_id']]['task']['id']] for r in report['details']):raise ValueError('full report registry mismatch')
    pair_source=json.loads((lab/'data-v1/interventions/pairs.json').read_text(encoding='utf8'))
    if [p['pair_id'] for p in report['pairs']]!=[p['pair_id'] for p in pair_source]:raise ValueError('full pair coverage mismatch')
    q=validate_queue(load_checkpoint(queue_state),req,signature(run/'inference.pt',request_path),queue)
    if q['cursor']!=len(req) or records!=[load_json(result_path(queue,i)) for i in range(len(req))]:raise ValueError('full inference not complete or output changed')
    return {**report,'seed':seed,'profile':'full','completed_steps':2000,'total_steps':2000,'plan_signature':plan['plan_signature'],
       'results':{g['condition']+'/'+g['split']:{'successes':g['successes'],'denominator':g['denominator']} for g in report['groups'] if g['length']=='all'},
       'full_run_evidence':{'checkpoint_sha256':hashlib.sha256((run/'checkpoint.pt').read_bytes()).hexdigest(),'selected_step':state['best']['step'],'weights_hash':export['weights_hash'],'queue_state_sha256':hashlib.sha256(Path(queue_state).read_bytes()).hexdigest()}}

def make_plan(lab,out):
    lab=Path(lab);out=Path(out);out.mkdir(parents=True,exist_ok=False);rel='labs/158-two-counter';prepared=rel+'/full-runs-v1/prepared';jobs=[]
    source_names=['run_layer.py','run_layer_cli.py','prefix_queue.py','prefix_queue_cli.py','queue_control.py','counter_io.py','budget_controller.py','independent_score.py',
      'neural_model.py','neural_data.py','neural_infer.py','neural_state.py','neural_train.py','neural_train_cli.py']
    locked={'sources':{n:hashlib.sha256((lab/n).read_bytes()).hexdigest() for n in source_names},
      'data_files':{p.relative_to(lab).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((lab/'data-v1').rglob('*')) if p.is_file()},
      'configs':{f'full-sft-seed{s}.json':hashlib.sha256((lab/f'configs/full-sft-seed{s}.json').read_bytes()).hexdigest() for s in [17,29,43]}}
    signature=digest(locked)
    jobs.append({'kind':'prepare','argv':['python','-B',rel+'/run_layer_cli.py','prepare','--data',rel+'/data-v1','--profile','full','--out',prepared]})
    for seed in [17,29,43]:
        run=rel+f'/full-runs-v1/seed{seed}';queue=rel+f'/full-queues-v1/seed{seed}';report=rel+f'/full-reports-v1/seed{seed}.json'
        jobs += [{'kind':'train','seed':seed,'argv':['python','-B',rel+'/neural_train_cli.py','--config',rel+f'/configs/full-sft-seed{seed}.json','--data',rel+'/data-v1','--out',run,'--until','2000']},
          {'kind':'queue','seed':seed,'argv':['python','-B',rel+'/prefix_queue_cli.py','run','--model',run+'/inference.pt','--requests',prepared+'/requests.jsonl','--out',queue]},
          {'kind':'report','seed':seed,'argv':['python','-B',rel+'/run_layer_cli.py','report','--requests',prepared+'/requests.jsonl','--responses',queue+'/responses.jsonl','--registry',prepared+'/registry.jsonl','--pairs',prepared+'/pairs.json','--out',report,
            '--training-run',run,'--queue-state',queue+'/state.json','--seed',str(seed),'--plan',out.as_posix()+'/plan.json']}]
    jobs.append({'kind':'aggregate','argv':['python','-B',rel+'/run_layer_cli.py','aggregate','--plan',out.as_posix()+'/plan.json','--reports',rel+'/full-reports-v1','--out',rel+'/full-summary-v1.json']})
    plan={'format':'two-counter-full-plan-v1','working_directory':'project root','plan_signature':signature,'locks':locked,'runtime':runtime(),'seeds':[17,29,43],'total_steps_each':2000,
      'global_batch':32,'microbatch':2,'warmup':100,'eval_every':100,'commands':jobs,'command_count':len(jobs),
      'execution_status':'not_executed_full_training','scope':'Three full CPU SFT runs, validation-selected export,13 conditions over512 primary plus32 intervention inputs; no automatic execution or GPU cost',
      'run_report_metadata_requirement':'Aggregate input requires seed/profile/full completion2000/plan signature/results. Diagnostic reports never establish full-run completion.'}
    write_json(out/'plan.json',plan);return plan
