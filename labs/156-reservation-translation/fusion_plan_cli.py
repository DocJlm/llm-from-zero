from pathlib import Path
import argparse,hashlib,json,subprocess,sys
HERE=Path(__file__).resolve().parent
SOURCES=['fusion_plan_cli.py','fusion_audit_cli.py','candidate_cli.py','reservation_candidates.py','reservation_fusion_io.py','reservation_fusion.py',
         'reservation_fusion_train.py','fusion_train_cli.py','fusion_infer_cli.py','reservation_queue.py','queue_cli.py','reservation_model.py','reservation_io.py',
         'reservation_infer.py','reservation_train.py','reservation_score.py','protocol_contract.py']
def sha(p):return hashlib.sha256((HERE/p).read_bytes()).hexdigest()
def build(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);commands=[]
    for seed in [17,29,43]:
        root=f'fusion-data-full-seed{seed}';providers=[f'runs/cpu-full-v1/{mode}-seed{seed}/model.pt' for mode in ['teacher','sft','doff','don']]
        for split in ['train','validation','test','ood']:
            inputs=f'data-v2/full/{split}/inputs.jsonl';candidate_dir=root+'/'+split
            commands.append({'name':f'candidates-{split}-seed{seed}','argv':['candidate_cli.py','generate','--inputs',inputs,'--models',*providers,'--out',candidate_dir]})
            commands.append({'name':f'audit-{split}-seed{seed}','argv':['fusion_audit_cli.py','--inputs',inputs,'--candidates',candidate_dir+'/candidates.jsonl',
                             '--vocabulary','prepared-v2/full/vocabulary.json','--out',candidate_dir+'/input-audit.json','--input-limit','2048']})
        run=f'runs/fusion-full-seed{seed}'
        commands.append({'name':f'train-seed{seed}','argv':['fusion_train_cli.py','--data','data-v2/full','--vocabulary','prepared-v2/full/vocabulary.json',
                         '--train-candidates',root+'/train/candidates.jsonl','--validation-candidates',root+'/validation/candidates.jsonl','--out',run,
                         '--steps','1000','--seed',str(seed),'--batch-size','32','--microbatch','2','--eval-batch-size','4','--eval-every','50','--warmup','50']})
        for split in ['test','ood']:
            commands.append({'name':f'infer-{split}-seed{seed}','argv':['fusion_infer_cli.py','--model',run+'/model.pt','--inputs',f'data-v2/full/{split}/inputs.jsonl',
                             '--candidates',root+'/'+split+'/candidates.jsonl','--out',run+'/'+split]})
    plan={'format':'reservation-fusion-plan-1','executed':False,'seeds':[17,29,43],'fusion_steps_per_seed':1000,'planned_fusion_updates':3000,
          'requires':'completed four provider models from plans/cpu-full-v1, including the existing teacher quality gate for Doff/Don',
          'candidate_origin':'neural','candidate_count':4,'max_new_tokens_per_candidate':127,'fusion_input_limit':2048,'silent_truncation':False,
          'audit_required_before_training':True,'GPU_runtime_implemented':False,'commands':commands,
          'sources':{p:sha(p) for p in SOURCES},'vocabulary_sha256':sha('prepared-v2/full/vocabulary.json'),
          'files':{p:sha(p) for p in ['data-v2/full/manifest.json','data-v2/full/train/targets.jsonl','data-v2/full/validation/truth.jsonl']+
                   [f'data-v2/full/{split}/inputs.jsonl' for split in ['train','validation','test','ood']]},
          'scope':'three-seed full-data design; building/listing does not execute provider generation or training'}
    (out/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');return plan
if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True)
    b=s.add_parser('build');b.add_argument('--out',required=True)
    r=s.add_parser('run');r.add_argument('--plan',required=True);r.add_argument('--name',required=True);r.add_argument('--execute',action='store_true')
    a=p.parse_args()
    if a.command=='build':
        plan=build(a.out);print(json.dumps({'executed':False,'commands':len(plan['commands']),'planned_fusion_updates':3000}))
    else:
        plan=json.loads(Path(a.plan).read_text('utf8'))
        if plan.get('format')!='reservation-fusion-plan-1':raise ValueError('unknown plan')
        for path,digest in plan['sources'].items():
            if sha(path)!=digest:raise ValueError('fusion plan source changed: '+path)
        for path,digest in plan['files'].items():
            if sha(path)!=digest:raise ValueError('fusion plan data changed: '+path)
        if sha('prepared-v2/full/vocabulary.json')!=plan['vocabulary_sha256']:raise ValueError('fusion plan vocabulary changed')
        rows=[row for row in plan['commands'] if row['name']==a.name]
        if len(rows)!=1:raise ValueError('unknown planned command')
        argv=[sys.executable,'-B','-X','utf8',*rows[0]['argv']]
        if a.execute:
            proc=subprocess.run(argv,cwd=HERE)
            if proc.returncode:raise SystemExit(proc.returncode)
        print(json.dumps({'executed':a.execute,'argv':argv,'cwd':str(HERE)},ensure_ascii=False))
