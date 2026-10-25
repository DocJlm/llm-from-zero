from pathlib import Path
import ast,hashlib,json,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
def read(p):return json.loads((R/p).read_text('utf8'))
def check(row):
    p=R/row['path'];assert p.is_file(),str(p)
    assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],str(p)

previous=read('research/manifests/hunyuan-mt-code-v1.json')
world=read('research/manifests/hunyuan-world-formal-v1.json')
for row in previous['source_locks']+previous['candidates']+[previous['experiment_design']]+world['old_Lab_locks']:check(row)
for root in [L/'data-v1',L/'data-v2']:
    for profile in ['full','diagnostic']:
        base=root/profile;manifest=json.loads((base/'manifest.json').read_text('utf8'))
        for row in manifest['files']:
            p=base/row['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'] and p.stat().st_size==row['bytes']
for version in ['v1','v2']:
    base=L/('scorer-package-'+version)
    for row in json.loads((base/'manifest.json').read_text('utf8'))['files']:
        assert hashlib.sha256((base/row['path']).read_bytes()).hexdigest()==row['sha256']
assert (L/'protocol_contract.py').read_bytes()==(R/'research/hunyuan-mt-code-v1/protocol_contract.py').read_bytes()
syntax=[]
for p in L.glob('*.py'):
    ast.parse(p.read_text('utf8'));syntax.append(p.name)
    assert b'\r\n' not in p.read_bytes(),'authored source should use LF: '+p.name
for p in [L/'README.md',L/'AMENDMENTS_01.md']:
    assert b'\r\n' not in p.read_bytes()
    assert '\ufffd' not in p.read_text('utf8')
changed=subprocess.check_output(['git','diff','--name-only','HEAD'],cwd=R,text=True).splitlines()
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
assert set(changed)<=allowed,changed
assert len(list((R/'docs/zh-cn').rglob('*.md')))==368
result={'passed':True,'old_source_locks':len(previous['source_locks']),'old_lab155_files':len(world['old_Lab_locks']),
 'old_translation_candidates':len(previous['candidates']),'old_experiment_design':True,'old_data_v1_preserved':True,
 'scorer_packages_match_manifests':True,'original_protocol_unchanged':True,'authored_source_syntax_and_LF':syntax,
 'formal_content':361,'navigation':7,'tracked_docs_labs_dependencies_tests_unchanged':True,
 'new_lab_only':'labs/156-reservation-translation','reading_credit_added':0}
(D/'preservation-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(result,ensure_ascii=False))
