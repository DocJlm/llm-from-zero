from pathlib import Path
import argparse,hashlib,json,subprocess,sys
HERE=Path(__file__).resolve().parent
SOURCES=['ptq_plan_cli.py','ptq_cli.py','reservation_quant_pack.py','reservation_quant_read.py','reservation_ptq_calibrate.py','reservation_backend.py',
         'reservation_backend_queue.py','backend_queue_cli.py','reservation_backend_report.py','backend_report_cli.py','reservation_report.py','report_cli.py',
         'reservation_queue.py','reservation_model.py','reservation_io.py','reservation_infer.py','reservation_fusion.py','reservation_fusion_io.py','reservation_candidates.py','protocol_contract.py']
def sha(p):return hashlib.sha256((HERE/p).read_bytes()).hexdigest()
def build(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);commands=[]
    for seed in [17,29,43]:
        for kind in ['base','fusion']:
            model=f'runs/cpu-full-v1/sft-seed{seed}/model.pt' if kind=='base' else f'runs/fusion-full-seed{seed}/model.pt'
            quant=f'ptq-full-seed{seed}/{kind}'
            args=['ptq_cli.py','calibrate','--kind',kind,'--model',model,'--data','data-v2/full','--rows','64','--group-size','64','--out',quant]
            if kind=='fusion':args+=['--candidates',f'fusion-data-full-seed{seed}/train/candidates.jsonl']
            commands.append({'name':f'calibrate-{kind}-seed{seed}','argv':args})
            for label,bits in [('fp32',None),('int4',4),('int8',8)]:
                backend=kind if bits is None else 'ptq-'+kind;weights=model if bits is None else quant+f'/int{bits}/selected.qpack'
                for split in ['test','ood']:
                    inputs=f'data-v2/full/{split}/inputs.jsonl';queue=f'runs/ptq-full-seed{seed}/{kind}-{label}-{split}'
                    args=['backend_queue_cli.py','--backend',backend,'--model',weights,'--inputs',inputs,'--out',queue,'--batch-size','4']
                    if kind=='fusion':args+=['--candidates',f'fusion-data-full-seed{seed}/{split}/candidates.jsonl']
                    commands.append({'name':f'queue-{kind}-{label}-{split}-seed{seed}','argv':args})
                    commands.append({'name':f'report-{kind}-{label}-{split}-seed{seed}','argv':['backend_report_cli.py','score','--inputs',inputs,
                                     '--truth',f'data-v2/full/{split}/truth.jsonl','--responses',queue+'/responses.jsonl','--queue',queue,'--out',queue+'/report.json']})
    for kind in ['base','fusion']:
        for label in ['fp32','int4','int8']:
            for split in ['test','ood']:
                reports=[f'runs/ptq-full-seed{seed}/{kind}-{label}-{split}/report.json' for seed in [17,29,43]]
                commands.append({'name':f'aggregate-{kind}-{label}-{split}','argv':['backend_report_cli.py','aggregate','--reports',*reports,
                                 '--out',f'runs/ptq-full-seed17/{kind}-{label}-{split}/three-seed-aggregate.json']})
    files=['data-v2/full/manifest.json','data-v2/full/train/targets.jsonl','prepared-v2/full/vocabulary.json']+[f'data-v2/full/{split}/{file}.jsonl' for split in ['train','test','ood'] for file in (['inputs'] if split=='train' else ['inputs','truth'])]
    plan={'format':'reservation-ptq-full-plan-1','executed':False,'seeds':[17,29,43],'calibration_rows':64,'calibration_split':'training only','bits':[4,8],
          'group_size':64,'clip_candidates':[1.,.99,.95],'commands':commands,'sources':{p:sha(p) for p in SOURCES},'files':{p:sha(p) for p in files},
          'prerequisites':['completed CPU/F full-budget models and corresponding candidates','inspect completed_steps and validation records before interpreting full-budget comparisons'],
          'GPU_design':{'runtime_implemented':False,'current_decode_dtype':'FP32','native_low_bit_kernel_implemented':False,
                        'steps':['FP32 decoded-weight GPU baseline before changing kernels','fix input/output token counts and warmup for timing comparisons',
                                 'record packed bytes, scales, unquantized tensors, container and measured process/device memory separately',
                                 'for DDP calibrate on registered train rows, reduce summed error/count and broadcast one selected pack hash',
                                 'disjoint evaluation rows and identical selected pack on all ranks; preserve full denominator'],
                        'default_cloud_purchase':False},
          'scope':'executable CPU design; no full-data calibration/inference or GPU run is launched by building/listing the plan'}
    (out/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');return plan
if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True);b=s.add_parser('build');b.add_argument('--out',required=True)
    r=s.add_parser('run');r.add_argument('--plan',required=True);r.add_argument('--name',required=True);r.add_argument('--execute',action='store_true');a=p.parse_args()
    if a.command=='build':value=build(a.out);print(json.dumps({'executed':False,'commands':len(value['commands']),'calibration_rows':64,'native_low_bit_execution':False}))
    else:
        value=json.loads(Path(a.plan).read_text('utf8'))
        if value.get('format')!='reservation-ptq-full-plan-1':raise ValueError('unknown PTQ plan')
        for path,digest in {**value['sources'],**value['files']}.items():
            if sha(path)!=digest:raise ValueError('PTQ plan source/data changed: '+path)
        rows=[row for row in value['commands'] if row['name']==a.name]
        if len(rows)!=1:raise ValueError('unknown PTQ command')
        argv=[sys.executable,'-B','-X','utf8',*rows[0]['argv']]
        if a.execute:
            process=subprocess.run(argv,cwd=HERE)
            if process.returncode:raise SystemExit(process.returncode)
        print(json.dumps({'executed':a.execute,'argv':argv,'cwd':str(HERE)},ensure_ascii=False))
