from pathlib import Path
import copy,hashlib,json,shutil,subprocess,sys,tempfile,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/138-prefix-requests';O=D/'outside-v1';assert not O.exists();O.mkdir()
meta=json.loads((D/'package.json').read_bytes());archive=R/meta['zip_path'];assert hashlib.sha256(archive.read_bytes()).hexdigest()==meta['sha256']
folder=Path(tempfile.mkdtemp(prefix='Lab138 中文 空格 '));assert not folder.resolve().is_relative_to(R.resolve())
report={'passed':False,'zip_sha256':meta['sha256'],'outside_path':str(folder),'commands':[],'orig_argv':sys.orig_argv}
try:
 with zipfile.ZipFile(archive) as z:
  assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
  z.extractall(folder)
 for item in meta['files']:assert hashlib.sha256((folder/item['path']).read_bytes()).hexdigest()==item['sha256']
 commands=[('arithmetic',['run.py','--out','output-arithmetic']),('data',['build-data.py','--out','output-data']),('data-check',['check-data.py','--data','output-data','--out','output-data-check']),('budget',['resource-budget.py','--out','output-budget']),('model',['check-model.py','--data','output-data','--out','output-model-check'])]
 for name,args in commands:
  argv=[sys.executable,'-B','-X','utf8',str(folder/args[0]),*args[1:]]
  p=subprocess.run(argv,cwd=folder,capture_output=True);(O/(name+'.log')).write_bytes(p.stdout+p.stderr)
  row={'name':name,'command':argv,'cwd':str(folder),'exit_code':p.returncode};report['commands'].append(row)
  (O/'progress.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
  print(json.dumps({'command':name,'exit_code':p.returncode}),flush=True);assert p.returncode==0,name
 pairs=[('output-arithmetic/results.json','arithmetic-v1/results.json'),('output-data-check/results.json','data-check-v1/results.json'),('output-budget/resource-estimates.json','design-budget-v1/resource-estimates.json'),('output-model-check/results.json','model-check-v3/results.json')]
 matches=[]
 for actual,expected in pairs:
  first=json.loads((folder/actual).read_bytes());second=json.loads((L/expected).read_bytes())
  # Only host paths/cleanup retries differ; retain them in full copied original results.
  for obj in [first,second]:obj.pop('orig_argv',None);obj.pop('checkpoint_cleanup',None)
  assert first==second,(actual,expected)
  destination=O/actual;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes((folder/actual).read_bytes())
  provenance=(folder/actual).with_name('provenance.json')
  if provenance.exists():destination.with_name('provenance.json').write_bytes(provenance.read_bytes())
  matches.append({'actual':actual,'reference':expected,'all_numeric_counts_restore_SHA_results_equal':True})
 for n in ['worlds.jsonl','requests.jsonl','vocabulary.json','MANIFEST.json']:assert (folder/'output-data'/n).read_bytes()==(L/'data-v1'/n).read_bytes()
 report.update(passed=True,comparisons=matches,data_bytes_exact=True,source_members_unchanged=all(hashlib.sha256((folder/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in meta['files']))
finally:
 assert folder.resolve().parent==Path(tempfile.gettempdir()).resolve() and folder.name.startswith('Lab138 中文 空格 ')
 cleanup=[]
 for attempt in range(6):
  try:shutil.rmtree(folder);break
  except PermissionError as e:
   cleanup.append(str(e))
   if attempt==5:raise
   time.sleep(0.2*(attempt+1))
 report['outside_removed']=not folder.exists();report['cleanup_transient_errors']=cleanup
 (D/'outside-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':report['passed'],'commands':len(report['commands']),'outside_removed':report['outside_removed']}))
