"""Frozen SFT prompt/target construction. Inference never imports this training-only module."""
from pathlib import Path
import torch
from counter_io import TOKENS,TOKEN_ID,read_jsonl,unique_tasks,input_hash,encode_input,policy,token_ids,digest

CONDITIONING_VERSION='four-pairs-equal-trace-direct-v1'
CONDITIONS=('U-trace','S64-trace','U-direct','S0-direct')

def targets(truth,style):
    final=truth['final'];states=truth['states']
    if not isinstance(final,list) or len(final)!=3 or any(type(x) is not int or not 0<=x<10 for x in final):raise ValueError('training final digits')
    if not isinstance(states,list) or any(not isinstance(s,list) or len(s)!=2 or any(type(x) is not int or not 0<=x<10 for x in s) for s in states):raise ValueError('training trace digits')
    names=[]
    if style=='trace':
        names=['THINK']
        for a,b in states:names+=['STATE',str(a),str(b),'SEP']
        names+=['ENDTHINK']
    elif style!='direct':raise ValueError('target style')
    result=token_ids(names+['ANSWER',*map(str,final),'EOS'])
    if len(result)>256:raise ValueError('target limit')
    return result

def examples(task,truth):
    if truth['id']!=task['id'] or truth['input_hash']!=input_hash(task) or len(truth['states'])!=len(task['operations']):raise ValueError('supervision identity')
    out=[]
    for label in CONDITIONS:
        p=policy('S',64) if label=='S64-trace' else policy('S',0) if label=='S0-direct' else policy()
        style=label.split('-')[-1];target=targets(truth,style);prompt=encode_input(task,p)
        if len(prompt)+len(target)>512:raise ValueError('combined context limit')
        out.append({'id':task['id'],'input_hash':input_hash(task),'condition':label,'policy':p,'prompt':prompt,'target':target})
    return out

def dataset(root,split):
    root=Path(root);tasks=read_jsonl(root/split/'inputs.jsonl');truths=read_jsonl(root/split/'truth.jsonl');unique_tasks(tasks)
    byid={t['id']:t for t in truths}
    if len(byid)!=len(truths) or set(byid)!={t['id'] for t in tasks}:raise ValueError('supervision ids')
    records=[record for task in tasks for record in examples(task,byid[task['id']])]
    return tasks,records

def collate(records):
    if not records:raise ValueError('empty batch')
    lengths=[len(r['prompt'])+len(r['target'])-1 for r in records];maximum=max(lengths)
    if maximum>=512:raise ValueError('training context bound')
    x=torch.full((len(records),maximum),TOKEN_ID['PAD'],dtype=torch.long)
    y=torch.full_like(x,-100);mask=torch.zeros_like(x,dtype=torch.bool)
    for i,r in enumerate(records):
        full=r['prompt']+r['target'];n=len(full)-1;start=len(r['prompt'])-1
        x[i,:n]=torch.tensor(full[:-1],dtype=torch.long);mask[i,:n]=True
        y[i,start:n]=torch.tensor(r['target'],dtype=torch.long)
    expected=sum(len(r['target']) for r in records)
    if int(y.ne(-100).sum())!=expected:raise AssertionError('loss denominator')
    return x,y,mask,expected
