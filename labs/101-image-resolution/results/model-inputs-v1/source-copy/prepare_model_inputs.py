"""Prepare actual offline processor inputs and labels, with no pretrained model execution."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

import numpy as np

from pipeline import ContractError
from upstream import Backend
import model_io
from score_predictions import score

LAB=Path(__file__).resolve().parent;REPO=LAB.parents[1];INPUT=LAB/'model-inputs-v1'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def identity(path,root):
    data=path.read_bytes();return dict(path=path.relative_to(root).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def negative_input(entry,requests,targets):
    request=copy.deepcopy(requests[entry['base']]);target=copy.deepcopy(targets[entry['base']]);mutation=entry['mutation']
    if mutation=='drop_historical_image':request['image_order']=request['image_order'][1:]
    elif mutation=='reverse_image_order':request['image_order'].reverse()
    elif mutation=='assistant_contains_image':request['messages'][1]['content']=[dict(type='image',image_id='card-a')]
    elif mutation=='assistant_reserved_marker':request['messages'][1]['content']='<|image_pad|>'
    elif mutation=='unknown_image':
        request['messages'][0]['content'][0]['image_id']='unknown';request['image_order'][0]='unknown'
    elif mutation=='ends_with_assistant':request['messages'].append(dict(role='assistant',content='A1'))
    elif mutation=='unsupported_role':request['messages'][0]['role']='tool'
    elif mutation=='empty_target':target['answer']=''
    elif mutation=='reserved_target':target['answer']='<|vision_start|>'
    else:raise ValueError(mutation)
    return request,target


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--model-files',type=Path)
    args=parser.parse_args();output=Path(args.output)
    if not output.is_absolute():output=LAB/output
    output=output.resolve()
    if not output.is_relative_to(LAB/'results') or output==LAB/'results':parser.error('Output must be a child of lab results/.')
    if output.exists():parser.error('Output exists; choose a new directory.')
    for freeze in [INPUT/'freeze.json',LAB/'input-freeze.json']:
        for r in read(freeze)['files']:
            if identity(REPO/r['path'],REPO)!=r:raise RuntimeError('Frozen input changed: '+r['path'])
    output.mkdir(parents=True)
    for name in ['model_io.py','prepare_model_inputs.py','score_predictions.py','pipeline.py','upstream.py']:
        folder=output/'source-copy';folder.mkdir(exist_ok=True);shutil.copyfile(LAB/name,folder/name)
    shutil.copytree(INPUT,output/'input-copy')
    checks=[];records=[];batch_records=[]
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='running',checks=checks,records=records,
        batches=batch_records,model_weights=False,model_generation=False,gpu_used=False,video_processed=False)
    def check(name,condition,detail):
        checks.append(dict(name=name,passed=bool(condition),detail=detail));assert condition,name
    try:
        backend=Backend(REPO,args.model_files);report['backend']=backend.metadata
        assets=model_io.ModelAssets(REPO,INPUT);spec=read(INPUT/'spec.json')
        requests=read(INPUT/'requests.json');by_id={r['id']:r for r in requests};targets=read(INPUT/'targets.json')
        check('no_generation_blocks_in_fixed_template','{% generation' not in backend.processor.chat_template,
            'Use explicit checked spans; this does not assert an unexecuted assistant-mask API result.')
        cache={}
        for budget in spec['max_pixels']:
            for request in requests:
                key=request['id'];prompt=model_io.prepare_prompt(request,assets,backend,spec,budget)
                train=model_io.prepare_training(request,targets[key],prompt,assets,backend,spec,budget)
                folder=output/f'p{budget}'/key;folder.mkdir(parents=True)
                np.savez_compressed(folder/'prompt.npz',**prompt['arrays'])
                np.savez_compressed(folder/'training.npz',**train['arrays'],
                    labels_last_assistant=train['labels']['last_assistant'],labels_all_assistants=train['labels']['all_assistants'])
                write(folder/'prompt.json',prompt['metadata']);write(folder/'training.json',train['metadata'])
                values=train['arrays']['input_ids'];last=train['labels']['last_assistant'];all_labels=train['labels']['all_assistants']
                last_span=train['metadata']['assistant_spans'][-1]
                check(f'{key}-{budget}-label_regions',
                    np.all(last[:,:last_span['start']]==-100) and np.all(last[:,last_span['end_exclusive']:]==-100)
                    and np.array_equal(last[:,last_span['start']:last_span['end_exclusive']],values[:,last_span['start']:last_span['end_exclusive']])
                    and np.all(last[(values==151655)|(values==151652)|(values==151653)|(values==151644)]==-100),
                    dict(last_assistant_targets=int((last[:,1:]!=-100).sum()),all_assistant_targets=int((all_labels[:,1:]!=-100).sum())))
                if key.startswith('H'):
                    check(f'{key}-{budget}-history_supervision',int((all_labels!=-100).sum())>int((last!=-100).sum()),
                        'Historical authored assistant text is supervised only under all_assistants.')
                check(f'{key}-{budget}-asset_names_not_in_prompt',
                    all(image_id not in prompt['metadata']['raw_prompt'] for image_id in request['image_order']),
                    'Asset IDs/filenames may reveal truth; they remain metadata only.')
                records.append(dict(id=key,max_pixels=budget,input_tokens=prompt['metadata']['input_tokens'],
                    visual_tokens=prompt['metadata']['visual_tokens'],training_tokens=train['arrays']['input_ids'].shape[1],
                    supervised_counts=train['metadata']['supervised_counts'],image_order=request['image_order'],
                    prompt=identity(folder/'prompt.json',output),training=identity(folder/'training.json',output)))
                cache[(budget,key)]=(prompt,train)
            for label,ids in [('single_vs_history',['T01','H01']),('crop_vs_repeat',['U01','H04'])]:
                prompts=[cache[(budget,k)][0] for k in ids];trains=[cache[(budget,k)][1] for k in ids]
                for mode,items,side,policy in [('generation',prompts,'left',None),
                    ('training_last',trains,'right','last_assistant'),('training_all',trains,'right','all_assistants'),
                    ('training_left_check',trains,'left','last_assistant')]:
                    batch=model_io.collate(items,backend,side,policy)
                    folder=output/'batches';folder.mkdir(exist_ok=True);name=f'p{budget}-{label}-{mode}'
                    np.savez_compressed(folder/(name+'.npz'),**batch['arrays']);write(folder/(name+'.json'),batch['metadata'])
                    arrays=batch['arrays'];mask=arrays['attention_mask']
                    check(name+'-padding_and_positions',
                        all(np.array_equal(arrays['input_ids'][row,mask[row]==1],item['arrays']['input_ids'][0]) for row,item in enumerate(items))
                        and arrays['position_ids'].shape==(3,2,arrays['input_ids'].shape[1]),
                        dict(shape=list(arrays['input_ids'].shape),position_shape=list(arrays['position_ids'].shape),
                             rope_deltas=arrays['rope_deltas'].tolist()))
                    if policy:
                        expected=sum(int((item['labels'][policy][:,1:]!=-100).sum()) for item in items)
                        check(name+'-loss_denominator',np.all(arrays['labels'][mask==0]==-100)
                            and batch['metadata']['effective_targets']==expected,dict(expected=expected,actual=batch['metadata']['effective_targets']))
                    batch_records.append(dict(name=name,arrays=identity(folder/(name+'.npz'),output),metadata=batch['metadata']))
        rejection_results=[]
        for entry in read(INPUT/'negative-cases.json'):
            request,target=negative_input(entry,by_id,targets)
            try:
                prompt=model_io.prepare_prompt(request,assets,backend,spec,50176)
                model_io.prepare_training(request,target,prompt,assets,backend,spec,50176)
            except ContractError as error:actual=error.code
            else:actual='not_rejected'
            check(entry['id']+'-rejection',actual==entry['expected'],dict(actual=actual,expected=entry['expected']))
            rejection_results.append(dict(id=entry['id'],actual=actual,request=request,target=target))
        write(output/'negative-results.json',rejection_results)
        scores=[]
        for entry in read(INPUT/'score-reference.json'):
            actual=score(targets[entry['target']],entry['prediction'],entry.get('status','ok'),entry.get('finish_reason','eos'))
            wanted={k:v for k,v in entry.items() if k in ('eligible','strict','normalized','numeric','unit','image_id','abstention')}
            check(entry['id']+'-scoring',all(actual[k]==v for k,v in wanted.items()),dict(expected=wanted,actual=actual))
            scores.append(dict(id=entry['id'],result=actual,origin='authored scorer fixture; not model output'))
        write(output/'score-checks.json',scores)
        report['status']='passed';report['prepared_records']=len(records);report['batch_count']=len(batch_records)
    except Exception as error:
        report['status']='failed';report['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
    write(output/'report.json',report)
    write(output/'manifest.json',dict(files=[identity(p,output) for p in sorted(output.rglob('*')) if p.is_file()]))
    print(json.dumps(dict(status=report['status'],records=len(records),batches=len(batch_records),checks=len(checks),
        failure=report.get('failure'),report=str(output/'report.json')),ensure_ascii=False))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
