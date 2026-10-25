from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;A=R/'docs/public/labs/156-reservation-translation'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
existing=list(Path(tempfile.gettempdir()).glob('llm-zero-translation156-formal-*'))
assert len(existing)==1,'Expected the first package-check directory; do not select an unrelated extraction'
outside=existing[0]
with zipfile.ZipFile(A/'translation-source-v1.zip') as z:
 assert z.testzip() is None
 assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
 assert (outside/'package-manifest.json').exists()
manifest=json.loads((outside/'package-manifest.json').read_text('utf8'))
for row in manifest['files']:
 p=outside/row['path'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
for mode in ['cpu-full-v1','fusion-full-v2','ptq-full-v1']:
 plan=json.loads((outside/'plans'/mode/'plan.json').read_text('utf8'))
 for path,digest in {**plan.get('sources',{}),**plan.get('files',{})}.items():assert sha(outside/path)==digest,path
command=[sys.executable,'-B','-X','utf8','score_cli.py','--inputs','scorer-package-v2/inputs.jsonl','--truth','scorer-package-v2/truth.jsonl','--responses','scorer-package-v2/controls.jsonl','--out','scored-controls']
complete=json.loads((outside/'scored-controls/summary.json').read_text('utf8'))
assert complete==json.loads((D/'outside-scorer-v1.log').read_text('utf8'))
summary=complete['summary']
assert summary['total']==8 and summary['joint_rate']==.75 and summary['missing']==1
result={'passed':True,'outside':str(outside),'members':len(manifest['files'])+1,'original_file_hashes':len(manifest['files']),
 'plans_source_data_match':3,'scorer':summary,'neural_calls':0,'new_training':False,'full_plans_executed':False,'inference_package_unchanged':sha(A/'ptq-package-v1.zip')==sha(R/'labs/156-reservation-translation/ptq-package-v1.zip'),
 'first_check_failure':'scorer succeeded, verification harness expected flat summary instead of nested summary; retained log, checked the same extraction without rerunning scoring'}
(D/'package-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({k:v for k,v in result.items() if k!='scorer'},ensure_ascii=False))
