"""Validate exact ZIP membership, relative reading links and independent outside-folder CPU runs."""
from pathlib import Path
import hashlib,json,posixpath,re,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm45-formal-v1/package-check-v1';O.mkdir(exist_ok=False)
shutil.copyfile(__file__,O/Path(__file__).name)
sha=lambda b:hashlib.sha256(b).hexdigest();read=lambda p:json.loads(p.read_bytes())
spec=read(R/'research/glm45-formal-v1/package-v1.json');archive=R/spec['archive'];assert sha(archive.read_bytes())==spec['sha256']
temp_parent=Path(tempfile.gettempdir()).resolve();temporary=Path(tempfile.mkdtemp(prefix='glm45-读者包-',dir=temp_parent)).resolve()
assert temporary.is_relative_to(temp_parent) and temporary.name.startswith('glm45-读者包-')
runs=[];links=[]
try:
 with zipfile.ZipFile(archive) as z:
  names=z.namelist();assert len(names)==len(set(names))==spec['members'];assert z.testzip() is None
  assert all((temporary/n).resolve().is_relative_to(temporary) and not n.startswith(('/', '.references/')) for n in names)
  manifest=json.loads(z.read('MANIFEST.json'));assert {x['path'] for x in manifest['files']}==set(names)-{'MANIFEST.json'}
  for item in manifest['files']:
   b=z.read(item['path']);assert len(b)==item['bytes'] and sha(b)==item['sha256']
  for n in names:
   if n.endswith('.md'):
    for link in re.findall(r'\]\(([^)]+)\)',z.read(n).decode('utf-8')):
     if link.startswith(('http:','https:','/','#')):continue
     target=posixpath.normpath(posixpath.join(posixpath.dirname(n),link.split('#')[0]));assert target in names,(n,link);links.append({'file':n,'target':target})
  z.extractall(temporary)
 script=temporary/'labs/129-glm45-reward-gradients/run.py';cpu=read(R/'labs/129-glm45-reward-gradients/results/cpu-v1/report.json')
 for label,theta in [('default','0'),('shifted','0.4')]:
  out=temporary/('新 结果-'+label);command=[sys.executable,'-B','-X','utf8',str(script),'--theta',theta,'--out',str(out)]
  p=subprocess.run(command,cwd=temporary,capture_output=True,timeout=90);assert p.returncode==0,p.stderr
  report=read(out/'report.json');assert report['backward_calls']==report['scalar_gradient_ascent_updates']==14 and report['language_model_updates']==0
  expected=cpu if theta=='0' else read(R/'research/glm45-primary-v1/gradient-check-v1/shifted-report.json')
  assert report['rows']==expected['rows']
  (O/f'{label}-report.json').write_bytes((out/'report.json').read_bytes());(O/f'{label}.stdout.bin').write_bytes(p.stdout);(O/f'{label}.stderr.bin').write_bytes(p.stderr)
  runs.append({'label':label,'exit_code':p.returncode,'rows':14})
  saved=sha((out/'report.json').read_bytes());refused=subprocess.run(command,cwd=temporary,capture_output=True,timeout=90)
  assert refused.returncode==2 and sha((out/'report.json').read_bytes())==saved
  (O/f'{label}-existing.stderr.bin').write_bytes(refused.stderr)
finally:
 assert temporary.is_relative_to(temp_parent) and temporary.name.startswith('glm45-读者包-');shutil.rmtree(temporary)
before=read(R/'research/glm45-formal-v1/lab-before.json');changed=[];unchanged=0
for row in before:
 actual=sha((R/row['path']).read_bytes())
 if actual!=row['sha256']:changed.append(row['path'])
 elif not row['path'].endswith(('README.md','RESEARCH-DESIGN-V1.md')):unchanged+=1
assert changed==['labs/129-glm45-reward-gradients/README.md'] and unchanged==5
report={'passed':True,'archive_sha256':spec['sha256'],'members':len(names),'local_markdown_links':links,'runs':runs,
 'successful_CPU_runs':2,'expected_refusals':2,'backward_calls':28,'scalar_updates':28,'language_model_updates':0,'gpu_runs':0,
 'scientific_originals_unchanged':5,'original_lab_changes':changed,'temporary_removed':not temporary.exists()}
(O/'report.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));print(json.dumps({k:v for k,v in report.items() if k!='local_markdown_links'}))
