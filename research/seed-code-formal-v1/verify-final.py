from pathlib import Path
import json,hashlib,re,subprocess,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;BASE='4f047011c9532d66d990d859b34b6c782a3b51ac'
def read(p):return json.loads((D/p).read_bytes())
for name in ['integrate-v1','catalog-v1','tests-v2','content-v1','preservation-v1','build-v2']:
    assert read(name+'.status.json')['exit_code']==0,name
assert '# pass 432' in (D/'tests-v2.log').read_text('utf8')
for name in ['browser-interactions-v2','browser-layout-v1','browser-search-v1','browser-reader-v2','browser-final-v1','browser-formulas-v1','browser-tables-v1','browser-runtime-final-v1']:
    assert read(name+'.json')['passed'],name
assert read('browser-layout-v1.json')['layout_combinations']==24
assert read('browser-layout-v1.json')['answers_opened']==18
assert len(read('browser-search-v1.json')['queries'])==6
assert read('browser-reader-v2.json')['code_copies']==2 and read('browser-reader-v2.json')['downloads']==1
assert read('served-check.json')['passed'] and read('visual-review.json')['passed']
assert read('browser-visual-stable-v1.json')['passed']
assert read('closure.json')['preview_closed'] and read('closure.json')['browser_closed']
for row in read('content-check.json')['pages']:assert hashlib.sha256((R/row['file']).read_bytes()).hexdigest()==row['sha256']
expected={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/seed-2x-agents.md','docs/zh-cn/course/08-data-pretraining/data-mixtures.md','docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines());assert changed==expected,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();new=(R/rel).read_bytes();at=old.index(b'\n')+1;assert new.startswith(old[:at]) and new.endswith(old[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
old=json.loads((D/'before/research/model-source-inbox.json').read_bytes());new=json.loads((R/'research/model-source-inbox.json').read_bytes())
for obj in [old,new]:obj['families']=[x for x in obj['families'] if x['family']!='Seed']
assert old==new
assert len(list((R/'docs/zh-cn').rglob('*.md')))==387
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'),filename=str(p))
links=[]
for p in [R/'research/reading/seed-code-formal-v1.md',D/'adoption-next.md']:
    text=p.read_text('utf8');assert '\ufffd' not in text
    for href in re.findall(r'\]\(([^)]+)\)',text):
        if href.startswith(('https:','http:','#')):continue
        assert (p.parent/href).is_file(),href;links.append(href)
out={'passed':True,'formal_content':380,'navigation':7,'node_tests':432,'layouts':24,'answers':18,'queries':6,'maintenance_links':len(links),'old_tracked_changes_only':sorted(changed),'non_Seed_inbox_preserved':True,'old_maintenance_bytes_preserved':True,'whole_goal_complete':False,'public_release':False}
(D/'verification-final.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(out,ensure_ascii=False,indent=2))
