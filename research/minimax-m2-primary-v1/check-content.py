from pathlib import Path
import ast,hashlib,json,re,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
rows=[];links=0
for name,answers in [('model-candidate.md',6),('paper-candidate.md',6),('experiment-design.md',0)]:
 p=D/name;s=p.read_text(encoding='utf8');assert len(re.findall(r'^## ',s,re.M))==8 and s.count('<details>')==answers==s.count('</details>') and '\ufffd' not in s
 for target in re.findall(r'\]\(([^)]+)\)',s):
  if re.match(r'^(https?:|#)',target):continue
  assert (p.parent/target.split('#')[0]).resolve().is_file(),(name,target);links+=1
 rows.append({'path':p.relative_to(R).as_posix(),'sections':8,'answers':answers,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
g=(C/'github/README.md').read_text(encoding='utf8');h=(C/'hf/README.md').read_text(encoding='utf8');gb=g[g.index('# Meet MiniMax-M2'):];hb=h[h.index('# Meet MiniMax-M2'):]
addition='### Transformers\n\nWe recommend using [Transformers](https://github.com/huggingface/transformers) to serve MiniMax-M2.  Please refer to our [Transformers Deployment Guide](https://huggingface.co/MiniMaxAI/MiniMax-M2/blob/main/docs/transformers_deploy_guide.md) for more details.\n\n';assert addition in hb
assert hb.replace(addition,'').replace('**IMPORTANT:**','IMPORTANT:')==gb
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
result=D/'arithmetic-v1/results.json';old=result.read_bytes();r=json.loads(old);assert r['passed'] and r['finite_configurations']==1215 and len(r['closed_loop_lag_cases'])==45 and len(r['tree_cases'])==16
prov=json.loads((D/'arithmetic-v1/provenance.json').read_bytes());assert prov['script_sha256']==hashlib.sha256((D/'check-forge.py').read_bytes()).hexdigest() and prov['results_sha256']==hashlib.sha256(old).hexdigest()
rejects=[]
p=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'check-forge.py'),'--out',str(D/'arithmetic-v1')],capture_output=True);assert p.returncode!=0 and result.read_bytes()==old;rejects.append({'case':'existing_output','exit_code':p.returncode,'stderr':p.stderr.decode(errors='replace'),'result_unchanged':True})
with tempfile.TemporaryDirectory(prefix='零基础 M2 检查 ') as tmp:
 t=Path(tmp).resolve();assert t.parent==Path(tempfile.gettempdir()).resolve();out=t/'optimized'
 p=subprocess.run([sys.executable,'-O','-B','-X','utf8',str(D/'check-forge.py'),'--out',str(out)],capture_output=True);assert p.returncode!=0 and not out.exists();rejects.append({'case':'optimized_mode','exit_code':p.returncode,'stderr':p.stderr.decode(errors='replace'),'no_output_created':True});outside=str(t)
assert not Path(outside).exists()
report={'passed':True,'rows':rows,'local_links':links,'hf_readme_body_mapped_after_only_Transformers_section_and_IMPORTANT_emphasis':True,'script_AST_parsed':len(list(D.glob('*.py'))),'arithmetic_result_verified':True,'negative_CLI_checks':rejects,'outside_path':outside,'outside_temp_removed':True,'observed_successful_arithmetic_command':'.venv-resolution/Scripts/python.exe -B -X utf8 research/minimax-m2-primary-v1/check-forge.py --out research/minimax-m2-primary-v1/arithmetic-v1','command_exit_code':0,'provenance_note':'The original provenance command is reconstructed from sys.argv and omits interpreter flags; observed full command is recorded here.','new_model_training_GPU_calls':0}
(D/'content-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k not in ['rows','negative_CLI_checks']}))
