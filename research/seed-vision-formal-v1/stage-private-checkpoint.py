from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base='98b4ce5d13c536a28a2249d139c41d394a3ddfe1'
def git(*args):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==base
e=json.loads((D/'final-evidence-v2.json').read_bytes())
for row in e['final_source_files']:
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
assert e['functional_checks_passed'] and not e['runtime_gate_closed'] and not e['public_release']
assert json.loads((D/'seal-v1.status.json').read_bytes())['exit_code']==0
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/.vitepress/theme/components/VisionBudgetLab.vue','docs/.vitepress/theme/components/BagelMechanismLab.vue',
 'docs/.vitepress/theme/components/seed-vision-lab.css','docs/.vitepress/theme/utils/seed-vision.mjs','tests/seed-vision.test.mjs',
 'docs/zh-cn/models/seed-vision.md','docs/zh-cn/papers/seed-vl.md','docs/zh-cn/papers/bagel.md',
 'docs/zh-cn/course/16-multimodal/unified-multimodal.md','docs/zh-cn/course/16-multimodal/video-time-evidence.md',
 'docs/zh-cn/labs/unified-multimodal.md','labs/113-unified-multimodal/README.md',
 'labs/113-unified-multimodal/seed-vision-v1','docs/public/labs/seed-vision',
 'research/seed-vision-formal-v1','research/reading/seed-vision-formal-v1.md',
 'research/manifests/seed-vision-formal-v1.json','research/seed-vision-formal-acceptance-v1.json',
 'output/playwright/seed-vision-formal-v1']
existing=git('diff','--cached','--name-only','-z').decode('utf-8').rstrip('\0')
assert not existing or all(any(n==p or n.startswith(p+'/') for p in paths) for n in existing.split('\0'))
git('add','--',*paths)
names=git('diff','--cached','--name-only','-z').decode('utf-8').rstrip('\0').split('\0')
assert all(any(n==p or n.startswith(p+'/') for p in paths) for n in names)
assert not any(n.startswith(('.references/','node_modules/','.venv')) or n.endswith(('auth.json','.pt','.safetensors')) for n in names)
assert not git('diff','--name-only').strip(),'Unstaged tracked modification remains'
raw_log_exceptions=['research/seed-vision-formal-v1/'+n for n in ['browser-close-v1.log','browser-close-v2.log','browser-reader-v1.log']]
subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',
 *[':(exclude)'+p for p in raw_log_exceptions]],cwd=R,check=True)
largest=sorted([{'path':n,'bytes':(R/n).stat().st_size} for n in names],key=lambda x:x['bytes'],reverse=True)[:8]
assert largest[0]['bytes']<50*1024*1024
assert not git('ls-files','.references').strip()
out={'passed':True,'baseline':base,'paths_before_this_report':len(names),'scope':paths,'largest_files':largest,
 'whitespace_check':'source check passes with cr-at-eol; three verbatim tool logs retain their trailing empty lines',
 'verbatim_tool_log_exceptions':raw_log_exceptions,'source_snapshots_not_staged':True,
 'runtime_warning_open':True,'public_release':False}
p=D/'staging-check.json'
with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',p.relative_to(R).as_posix())
print(json.dumps({'staged_paths':len(names)+1,'largest_bytes':largest[0]['bytes'],'whitespace_check':'passed','public_release':False}))
