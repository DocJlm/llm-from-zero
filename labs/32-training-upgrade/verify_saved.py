"""Independent CPU arithmetic and saved-state audit; never rewrites formal runs."""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import torch
from torch.nn import functional as F

import training_upgrade as lab

SAVED = lab.HERE / 'outputs/formal-20260920'


def independent_logits(ids, positions, weights, config):
    """Recompute in float64 from the saved float32 weights, without module.forward."""
    weights = {name: value.double() for name, value in weights.items()}
    width, heads = config['width'], config['heads']
    def affine(x, name):
        y = x @ weights[name+'.weight'].T
        return y + weights[name+'.bias'] if name+'.bias' in weights else y
    def norm(x, name):
        mean = x.mean(-1, keepdim=True)
        variance = ((x-mean)**2).mean(-1, keepdim=True)
        return (x-mean)/torch.sqrt(variance+1e-5)*weights[name+'.weight']+weights[name+'.bias']
    x = weights['tokens.weight'][ids] + weights['positions.weight'][positions]
    batch, length = ids.shape
    for index in range(config['layers']):
        base = f'blocks.{index}.'
        pieces = affine(norm(x, base+'norm1'), base+'qkv').chunk(3, -1)
        q,k,v = [p.reshape(batch,length,heads,width//heads).transpose(1,2) for p in pieces]
        scores = q @ k.transpose(-2,-1)/math.sqrt(width//heads)
        scores = scores.masked_fill(torch.ones(length,length,dtype=torch.bool).triu(1), -torch.inf)
        joined = (scores.softmax(-1)@v).transpose(1,2).reshape(batch,length,width)
        x = x + affine(joined,base+'out')
        up = affine(norm(x,base+'norm2'),base+'up')
        x = x + affine(up*0.5*(1+torch.erf(up/math.sqrt(2))),base+'down')
    return affine(norm(x,'norm'),'head')


def reconstruct(documents, vocabulary, config, weights, split):
    lookup = {token:i for i,token in enumerate(vocabulary)}
    values, unknown_values, known_values, by_doc = [], [], [], []
    with torch.no_grad():
        for row in documents:
            if row['split'] != split:
                continue
            sequence = [2]+[lookup.get(c,1) for c in row['text']]+[3]
            doc_values=[]
            for position in range(1,len(sequence)):
                base=max(0,position-config['position_capacity'])
                start=max(base,position-config['history_limit'])
                inputs=torch.tensor([sequence[start:position]])
                positions=torch.tensor([list(range(start-base,position-base))])
                scores=independent_logits(inputs,positions,weights,config)[0,-1]
                loss=float(torch.logsumexp(scores,-1)-scores[sequence[position]])
                values.append(loss);doc_values.append(loss)
                (unknown_values if sequence[position]==1 else known_values).append(loss)
            by_doc.append({'id':row['id'],'targets':len(doc_values),'nll_sum':math.fsum(doc_values)})
    return {'targets':len(values),'mean_nll':math.fsum(values)/len(values),
            'unknown_targets':len(unknown_values),'known_mean_nll':math.fsum(known_values)/len(known_values),
            'unknown_mean_nll':math.fsum(unknown_values)/len(unknown_values) if unknown_values else None,'documents':by_doc}


def verify(directory):
    directory=Path(directory).resolve()
    torch.set_num_threads(1)
    comparison=json.loads((directory/'comparison.json').read_text(encoding='utf-8'))
    documents=[json.loads(line) for line in lab.DATA.read_text(encoding='utf-8').splitlines()]
    vocab=lab.SPECIALS+sorted({c for row in documents if row['split']=='train' for c in row['text']})
    assert len(vocab)==283
    results,reports,states={},{},{}
    for limit in (8,32):
        arm=directory/f'context{limit}'
        for name,expected in json.loads((arm/'sha256.json').read_text(encoding='utf-8')).items():
            assert lab.sha(arm/name)==expected
        report=json.loads((arm/'report.json').read_text(encoding='utf-8'))
        state=lab.load(arm/'last.pt')
        assert report['identity']['script_sha256']==lab.sha(lab.HERE/'training_upgrade.py')
        assert report['identity']['data_sha256']==lab.sha(lab.DATA)
        assert report['vocabulary']==vocab
        assert report['step']==state['step']==200
        assert sum(r['valid_targets'] for r in report['history'])==3192
        assert report['parameters']==44608
        assert report['cuda_peak_allocated_bytes'] is None and report['cuda_peak_reserved_bytes'] is None
        best=min(report['evaluations'],key=lambda r:r['development']['mean_nll'])
        assert best['step']==state['best']['step']==report['best']['step']
        arm_results={}
        for key,split,weights,expected in (
            ('last_train','train',state['model'],report['evaluations'][-1]['train']),
            ('last_development','development',state['model'],report['evaluations'][-1]['development']),
            ('best_development','development',state['best']['model'],best['development'])):
            actual=reconstruct(documents,vocab,report['config'],weights,split)
            assert actual['targets']==expected['targets']
            assert actual['unknown_targets']==expected['unk_targets']
            assert math.isclose(actual['mean_nll'],expected['mean_nll'],abs_tol=3e-5,rel_tol=0), (actual,expected)
            actual['absolute_difference_from_fp32_batched']=abs(actual['mean_nll']-expected['mean_nll'])
            arm_results[key]=actual
        results[str(limit)]=arm_results
        reports[limit],states[limit]=report,state
    a,b=reports[8],reports[32]
    assert a['initial_parameter_hash']==b['initial_parameter_hash']
    assert [r['indices'] for r in a['history']]==[r['indices'] for r in b['history']]
    assert [r['valid_targets'] for r in a['history']]==[r['valid_targets'] for r in b['history']]
    assert all(a['config'][k]==b['config'][k] for k in a['config'] if k!='history_limit')
    for arm in comparison['arms']:
        r=reports[arm['history_limit']]
        assert arm['final']==r['evaluations'][-1] and arm['best']==r['best']
    # Execute a genuine disk 77+123 continuation, preserving the fixed schedule.
    trainer=lab.Trainer(lab.Config(**b['config']));trainer.start();trainer.warmup();trainer.train_until(77)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        lab.save(tmp/'prefix',trainer,trainer.report())
        path=tmp/'prefix/last.pt'
        saved=lab.load(path)
        resumed=lab.Trainer.restore(saved);resumed.warmup();resumed.train_until(200)
        restored=resumed.checkpoint()
        original=states[32]
        assert restored.keys()==original.keys()
        differences=[key for key in original if key!='runtime' and not lab.equal(original[key],restored[key])]
        assert not differences, f"Resumed training state differs in {differences}"
        archived_runtime,current_runtime=original['runtime'],restored['runtime']
        assert archived_runtime.keys()==current_runtime.keys()
        for key in archived_runtime:
            if key!='python':
                assert archived_runtime[key]==current_runtime[key], f"Different runtime field: {key}"
        assert archived_runtime['python'].split('.')[:2]==current_runtime['python'].split('.')[:2]
        repeated=lab.Trainer.restore(saved);repeated.train_until(78)
        assert repeated.history[-1]==b['history'][77]
        command=[sys.executable,'-X','utf8',str(lab.HERE/'training_upgrade.py'),'--resume',str(path),
                 '--until-step','78','--output','new-cwd-run']
        process=subprocess.run(command,cwd=tmp,capture_output=True,text=True,encoding='utf-8',check=True)
        assert json.loads(process.stdout)['step']==78
        assert lab.equal(lab.load(tmp/'new-cwd-run/last.pt'),repeated.checkpoint())
        rejected=subprocess.run(command,cwd=tmp,capture_output=True,text=True,encoding='utf-8')
        assert rejected.returncode==2 and 'already exists' in rejected.stderr
    return {'status':'passed','device_executed':'cpu','cuda_available':torch.cuda.is_available(),'cuda_executed':False,
            'python_versions':{'archive':archived_runtime['python'],'replay':current_runtime['python']},
            'comparison_sha256':lab.sha(directory/'comparison.json'),'independent_float64_recomputation':results,
            'resume':'disk 77+123 matches every formal32 training-state field; runtime versions recorded separately; repeated restore and foreign-cwd78 agree',
            'checks':['SHA/data/config/source','same parameter init/target order/update counts','independent single-target windows and positions',
                      'independent float64 functional decoder/NLL versus fp32 saved result','best selection','GPU memory fields null',
                      'actual disk restore/full optimizer and RNG equality','foreign cwd CLI/new output refusal'],
            'scope':'no CUDA or bf16 training executed; float64 arithmetic tolerance3e-5 for fp32 batched result; not a general benchmark'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,default=SAVED)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=verify(args.run)
    if args.output:lab.write_json(args.output,result)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
