"""Run finite examples into a new directory. No packages or model downloads."""
from pathlib import Path
import argparse,datetime,hashlib,json,sys
from cases import inputs,SOURCE_FILES
from mechanisms import vision_budget,mask_grid,flow_schedule

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True)
    args=parser.parse_args();root=Path(__file__).resolve().parent;out=Path(args.out).resolve()
    if out.exists():parser.error('输出目录已存在；请指定一个新目录。')
    fixture=json.loads((root/'fixtures.json').read_bytes());spec=inputs(fixture)
    report={'schema':'seed-vision-results-v1','scope':fixture['scope'],
      'budgets':[{**r,'result':vision_budget(**r['params'])} for r in spec['budgets']],
      'masks':[{**r,'result':mask_grid(r['mode'],r['same_document'])} for r in spec['masks']],
      'schedules':[{**r,'result':flow_schedule(**r['params'])} for r in spec['schedules']]}
    raw=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    manifest={'schema':'seed-vision-run-v1','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
      'report_file':'results.json','report_sha256':hashlib.sha256(raw).hexdigest(),
      'sources':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in SOURCE_FILES},
      'execution':{'kind':'finite_original_math','model_calls':0,'training_updates':0,'GPU_runs':0,'python':sys.version.split()[0]}}
    out.mkdir(parents=True)
    (out/'results.json').write_bytes(raw)
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'status':'written','output':str(out),'budget_cases':len(report['budgets']),'mask_cases':len(report['masks']),
      'schedule_cases':len(report['schedules']),'model_calls':0},ensure_ascii=False))

if __name__=='__main__':main()
