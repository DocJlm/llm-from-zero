"""Prepare final-answer-free inputs and exercise authored decoder/scoring fixtures."""
import argparse
import copy
from datetime import datetime,timezone
import json
import shutil
import traceback

import numpy as np

from audit import AuditError,load_bundle,digest,strict_json
from run import LAB,ROOT,DATA,identity,save,verify_freeze
from model_inputs import Encoder,require
from generation_io import project_request,prepare_prompt,check_budget,decode_sequences,generation_array_inputs
from score_predictions import targets_from_bundle,score_one,score_dataset


def exercise(name,action,expected_error=None):
    try:
        detail=action();return dict(id=name,passed=expected_error is None,actual='accepted',expected_error=expected_error,detail=detail)
    except AuditError as error:
        return dict(id=name,passed=error.code==expected_error,actual=error.code,expected_error=expected_error,where=error.where,details=error.details)
    except Exception as error:
        return dict(id=name,passed=False,actual=type(error).__name__,expected_error=expected_error,message=str(error),traceback=traceback.format_exc())


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);args=parser.parse_args()
    out=(LAB/args.out).resolve()
    if not out.is_relative_to(LAB/'results') or out==LAB/'results' or out.exists():parser.error('--out must be a new Lab results directory')
    frozen=verify_freeze();bundle=load_bundle(DATA)
    spec=strict_json((LAB/'evaluation-spec-v1.json').read_text(encoding='utf-8'));score_spec=strict_json((LAB/'scoring-cases-v1.json').read_text(encoding='utf-8'))
    prepared=LAB/spec['source_encoding']
    if identity(prepared/'report.json')['sha256']!=spec['source_report_sha256']:parser.error('prior encoding report changed')
    old_manifest={x['path']:x for x in strict_json((prepared/'manifest.json').read_text(encoding='utf-8'))['files']};used={}
    def prior(path,as_arrays=False):
        actual=identity(path);require(old_manifest[actual['path']]==actual,'E_INPUT_IDENTITY',str(path));used[actual['path']]=actual
        if as_arrays:
            with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
        return strict_json(path.read_text(encoding='utf-8'))
    out.mkdir(parents=True);(out/'source-copy').mkdir()
    for name in ['prepare_evaluation.py','generation_io.py','score_predictions.py','model_inputs.py','audit.py','run.py','evaluation-spec-v1.json','scoring-cases-v1.json','encoding-spec-v2.json']:
        shutil.copyfile(LAB/name,out/'source-copy'/name)
    report=dict(status='running',started_utc=datetime.now(timezone.utc).isoformat(),checks=[],input_freeze=frozen,
        model_generation=False,model_forward=False,fixture_kind=spec['scoring_suite_kind'],prior_report=identity(prepared/'report.json'))
    save(out/'report.json',report)
    def record_result(result):report['checks'].append(result);print(result['id'],result['actual'],result['passed'],flush=True)
    try:
        encoding_spec=strict_json((LAB/'encoding-spec-v2.json').read_text(encoding='utf-8'))
        encoder=Encoder(dict(assets=bundle['assets'],annotations=bundle['annotations']),DATA,encoding_spec)
        from transformers import GenerationConfig
        generation=GenerationConfig(**spec['generation']);generation.validate()
        save(out/'generation-config.json',generation.to_dict());save(out/'environment.json',encoder.metadata)
        records={r['id']:r for r in bundle['records']};requests={k:project_request(r) for k,r in records.items()};prompts={};prefix_checks=[];image_checks=[]
        for key,request in requests.items():
            item=prepare_prompt(encoder,request,spec);prompts[key]=item;folder=out/'prompts'/key;folder.mkdir(parents=True)
            save(folder/'request.json',request);save(folder/'trace.json',item['metadata']);np.savez_compressed(folder/'arrays.npz',**item['arrays'])
            old=prior(prepared/'solo'/key/'arrays.npz',True);old_meta=prior(prepared/'solo'/key/'trace.json');start=old_meta['assistant_spans'][-1]['start']
            prefix_checks.append(dict(id=key,prompt_tokens=item['metadata']['input_tokens'],old_assistant_start=start,
                matches=np.array_equal(item['arrays']['input_ids'],old['input_ids'][:,:start])))
            image_checks.append(dict(id=key,matches=all(np.array_equal(item['arrays'][k],old[k]) for k in ['pixel_values','image_grid_thw']) and
                np.array_equal(item['arrays']['position_ids'],old['position_ids'][:,:,:start])))
        print('Saved39 actual generation-only prompts',flush=True)
        targets=targets_from_bundle(bundle);target_map={t['id']:t for t in targets}
        target_file=dict(input_freeze=frozen,targets=targets,targets_digest=digest(targets),not_model_inputs=True)
        save(out/'targets.json',target_file)
        require(len(targets)==spec['record_count'],'E_EXPECTATION','target count')
        require({s:sum(t['split']==s for t in targets) for s in spec['split_counts']}==spec['split_counts'],'E_EXPECTATION','split count')
        batch_ids=spec['mixed_left_batch'];items=[prompts[k] for k in batch_ids]
        mixed=encoder.process([x['metadata']['raw_text'] for x in items],[x['metadata']['image_order'] for x in items],'left')
        np.savez_compressed(out/'mixed-left-batch.npz',**mixed)
        mixed_detail=[];pc=gc=0
        for row,(key,item) in enumerate(zip(batch_ids,items)):
            mask=mixed['attention_mask'][row].astype(bool);a=item['arrays'];npix=len(a['pixel_values']);ngrid=len(a['image_grid_thw'])
            matches=np.array_equal(mixed['input_ids'][row,mask],a['input_ids'][0]) and np.array_equal(mixed['position_ids'][:,row,:][:,mask],a['position_ids'][:,0,:]) and np.array_equal(mixed['pixel_values'][pc:pc+npix],a['pixel_values']) and np.array_equal(mixed['image_grid_thw'][gc:gc+ngrid],a['image_grid_thw'])
            mixed_detail.append(dict(id=key,prompt_tokens=int(mask.sum()),batch_width=mixed['input_ids'].shape[1],matches=matches,patch_interval=[pc,pc+npix],grid_interval=[gc,gc+ngrid]))
            pc+=npix;gc+=ngrid
        save(out/'mixed-left-trace.json',mixed_detail)
        def input_case(case):
            key=case['id'];request=copy.deepcopy(requests['G01-R3'])
            if key=='I01':require(all(x['matches'] for x in prefix_checks),'E_PREFIX_IDENTITY',key);return prefix_checks
            if key=='I02':require(all(x['matches'] for x in image_checks),'E_VISUAL_ASSOCIATION',key);return image_checks
            if key=='I03':request['answer']='must not enter generation';prepare_prompt(encoder,request,spec)
            elif key=='I04':request['messages']=copy.deepcopy(records['G01-R3']['messages']);prepare_prompt(encoder,request,spec)
            elif key=='I05':request=copy.deepcopy(requests['G02-R4']);request['image_order'].reverse();prepare_prompt(encoder,request,spec)
            elif key in ['I06','I07']:
                length=prompts['G01-R3']['metadata']['input_tokens'];limit=length+64-(key=='I07');check_budget(length,64,limit);return dict(length=length,reserve=64,limit=limit)
            elif key=='I08':
                require(all(x['matches'] for x in mixed_detail),'E_BATCH_IDENTITY',key)
                require(set(generation_array_inputs(prompts['T01-R1']['arrays']))=={'input_ids','attention_mask'},'E_REQUEST_SCHEMA','pure text generation arguments')
                require(set(generation_array_inputs(mixed))=={'input_ids','attention_mask','pixel_values','image_grid_thw'},'E_REQUEST_SCHEMA','mixed generation arguments')
                return mixed_detail
            elif key=='I09':
                changed=copy.deepcopy(records['G01-R3']);changed['messages'][-1]['content']='Unrelated changed answer.';changed['evidence']=[]
                require(project_request(changed)==requests['G01-R3'],'E_REQUEST_SCHEMA','projection depends on answer or evidence')
                return dict(projected_request_unchanged=True,model_prompt_uses_projected_messages_only=True)
        for case in spec['prompt_cases']:record_result(exercise(case['id'],lambda:input_case(case),case.get('error')))
        endings=[]
        for key in batch_ids:endings.append(encoder.tokenizer.encode(records[key]['messages'][-1]['content'],add_special_tokens=False)+[151645])
        max_suffix=max(map(len,endings));suffix=np.array([x+[151643]*(max_suffix-len(x)) for x in endings],dtype=np.int64)
        full=np.concatenate([mixed['input_ids'],suffix],axis=1);np.savez_compressed(out/'authored-full-generation-fixture.npz',full_sequences=full,input_ids=mixed['input_ids'])
        def decode_case(case):
            key=case['id'];inputs=mixed['input_ids'];actual=full.copy()
            if key=='D02':actual[0,0]=151644
            elif key=='D03':actual=np.concatenate([inputs,np.full((len(inputs),64),55,dtype=np.int64)],axis=1)
            elif key=='D04':actual=np.concatenate([inputs,np.full((len(inputs),1),55,dtype=np.int64)],axis=1)
            elif key=='D05':actual[0,inputs.shape[1]+len(endings[0])]=55
            elif key=='D06':actual[0,inputs.shape[1]]=151655
            elif key=='D07':actual=inputs.copy()
            elif key=='D08':actual=actual[:-1]
            elif key=='D09':actual=np.concatenate([inputs,np.full((len(inputs),65),55,dtype=np.int64)],axis=1)
            elif key=='D10':actual[0,inputs.shape[1]]=max(encoder.tokenizer.get_vocab().values())+1
            folder=out/'decode-cases';folder.mkdir(exist_ok=True);np.savez_compressed(folder/(key+'.npz'),full_sequences=actual,input_ids=inputs)
            decoded=decode_sequences(actual,inputs,encoder.tokenizer,spec['generation'])
            if key=='D01':
                require(all(r['text']==records[k]['messages'][-1]['content'] and r['finish_reason']=='eos' and r['input_width']==inputs.shape[1] for k,r in zip(batch_ids,decoded)),'E_EXPECTATION',key)
            if key=='D03':require(all(r['finish_reason']=='length' and r['generated_tokens']==64 for r in decoded),'E_EXPECTATION',key)
            save(folder/(key+'.json'),dict(kind=spec['scoring_suite_kind'],rows=decoded));return decoded
        for case in spec['decode_cases']:record_result(exercise(case['id'],lambda:decode_case(case),case.get('error')))
        score_rows=[]
        for case in score_spec['cases']:
            prediction=dict(id=case['record'],status=case.get('status','ok'),finish_reason=case.get('finish_reason','eos'),text=case['text'])
            actual=score_one(target_map[case['record']],prediction)
            differences={k:dict(expected=v,actual=actual.get(k)) for k,v in case['expected'].items() if actual.get(k)!=v}
            row=dict(id=case['id'],passed=not differences,actual='matched' if not differences else 'mismatch',expected=case['expected'],score=actual,differences=differences)
            score_rows.append(row);record_result(row)
        save(out/'scoring-case-results.json',dict(kind=spec['scoring_suite_kind'],cases=score_rows))
        gold=[dict(id=r['id'],status='ok',finish_reason='eos',text=r['messages'][-1]['content']) for r in bundle['records']]
        gold_scores=score_dataset(targets,gold)
        require(gold_scores['summary']['successful']==39 and gold_scores['summary']['raw_exact_normal']==39,'E_EXPECTATION','all frozen canonical answers')
        save(out/'canonical-answer-scores.json',dict(kind=spec['scoring_suite_kind'],**gold_scores))
        aggregate=spec['aggregate_case'];preds=[p for p in gold if p['id'] not in aggregate['omit']]
        for mutation in aggregate['mutations']:
            row=next(p for p in preds if p['id']==mutation['id']);row.update(mutation)
        scores=score_dataset(targets,preds);expected=aggregate['expected']
        for key,value in expected.items():
            observed={k:v['successful'] for k,v in scores['by_split'].items()} if key=='split_success' else scores['summary'][key]
            require(observed==value,'E_EXPECTATION','aggregate '+key,expected=value,actual=observed)
        save(out/'authored-predictions.json',dict(kind=spec['scoring_suite_kind'],targets_digest=digest(targets),rows=preds))
        save(out/'aggregate-scores.json',dict(kind=spec['scoring_suite_kind'],**scores));record_result(dict(id='Q33_aggregate_denominators',passed=True,actual='matched',detail=scores['summary']))
        for name,mutation,code in [
            ('Q34_duplicate_id',lambda:[copy.deepcopy(preds[0]),copy.deepcopy(preds[0])],'E_PRED_ID'),
            ('Q35_unknown_id',lambda:[dict(id='not-registered',status='ok',finish_reason='eos',text='x')],'E_PRED_ID'),
            ('Q36_status_mismatch',lambda:[dict(id='G01-R1',status='error',finish_reason='eos',text='x')],'E_PRED_SCHEMA')]:
            record_result(exercise(name,lambda:score_dataset(targets,mutation()),code))
        require(verify_freeze()==frozen,'E_INPUT_MUTATION','after evaluation')
        report.update(status='passed' if all(x['passed'] for x in report['checks']) else 'failed',prompt_count=len(prompts),
            prompt_token_range=[min(x['metadata']['input_tokens'] for x in prompts.values()),max(x['metadata']['input_tokens'] for x in prompts.values())],
            canonical_authored_successes=39,aggregate_authored_summary=scores['summary'],input_comparison_files=list(used.values()))
    except Exception as error:
        report['status']='failed';report['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());print(traceback.format_exc(),flush=True)
    report['finished_utc']=datetime.now(timezone.utc).isoformat();save(out/'report.json',report)
    save(out/'manifest.json',dict(files=[identity(p) for p in sorted(out.rglob('*')) if p.is_file()],excludes_self=True))
    print(json.dumps(dict(status=report['status'],checks=len(report['checks']),passed=sum(x['passed'] for x in report['checks']),failure=report.get('failure')),ensure_ascii=False),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
