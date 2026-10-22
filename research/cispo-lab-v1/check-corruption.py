from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/137-cispo-weights';results=[]
with tempfile.TemporaryDirectory(prefix='零基础 Lab137 数据拒绝 ') as tmp:
 t=Path(tmp).resolve();assert t.parent==Path(tempfile.gettempdir()).resolve() and not t.is_relative_to(R)
 for name,guard in [('swapped_splits','rank<1010'),('duplicate_example_id',"len({x['example_id']"),('long_replaced_with_short',"decoded[0]=='WORK'")]:
  data=t/name;shutil.copytree(L/'data-v1',data)
  filename='worlds.jsonl' if name=='swapped_splits' else 'sft-examples.jsonl';p=data/filename;rows=[json.loads(x) for x in p.read_text(encoding='utf8').splitlines()]
  if name=='swapped_splits':rows[0]['split'],rows[1010]['split']=rows[1010]['split'],rows[0]['split']
  elif name=='duplicate_example_id':rows[1]['example_id']=rows[0]['example_id']
  else:rows[1]['response_ids']=rows[0]['response_ids']
  p.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for x in rows),encoding='utf8')
  manifest=json.loads((data/'MANIFEST.json').read_bytes())
  for row in manifest['files']:
   if row['path']==filename:row.update(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
  (data/'MANIFEST.json').write_text(json.dumps(manifest)+'\n',encoding='utf8');out=t/('no-output-'+name)
  proc=subprocess.run([sys.executable,'-B','-X','utf8',str(L/'check-data.py'),'--data',str(data),'--out',str(out)],capture_output=True)
  error=proc.stderr.decode('utf8',errors='replace');assert proc.returncode!=0 and guard in error and not out.exists(),error
  results.append({'case':name,'exit_code':proc.returncode,'self_reported_file_SHA_updated':True,'semantic_guard':guard,'output_not_created':True,'error':error})
 outside=str(t)
assert not Path(outside).exists()
(D/'corruption-check.json').write_text(json.dumps({'passed':True,'cases':results,'outside_path':outside,'outside_removed':True,'original_data_unchanged':True},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'semantic_rejections':len(results),'outside_removed':True}))
