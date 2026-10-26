"""Adapt our already checked research scripts; no upstream code is copied."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
L=R/'labs/151-preserve-edits/seed-image-v1';L.mkdir(parents=True,exist_ok=True)
rows=[]
for label,folder,script,result in [('primary','seed-image-primary-v1','check-finite-mechanisms.py','finite-checks-v1.json'),
                                  ('support','seed-image-support-v1','check-mechanisms.py','finite-checks-v2.json')]:
    src=R/'research'/folder;raw=(src/script).read_bytes();text=raw.decode('utf-8')
    text=text.replace("'numeric-fixtures.json'",f"'fixtures-{label}.json'")
    if label=='primary':
        assert 'import hashlib,json,math' in text
        text=text.replace('import hashlib,json,math','import hashlib,json,math,sys')
        text=text.replace("(ROOT/'finite-checks-v1.json').open",'Path(sys.argv[1]).open')
    else:
        old="(D/(sys.argv[1] if len(sys.argv)>1 else 'finite-checks-v2.json')).open"
        assert old in text;text=text.replace(old,'Path(sys.argv[1]).open')
    for name,content in [(f'checks_{label}.py',text.encode()),(f'fixtures-{label}.json',(src/'numeric-fixtures.json').read_bytes()),
                         (f'expected-{label}.json',(src/result).read_bytes())]:
        with (L/name).open('xb') as f:f.write(content)
        rows.append({'path':(L/name).relative_to(R).as_posix(),'bytes':len(content),'sha256':hashlib.sha256(content).hexdigest()})
with (D/'companion-adaptation.json').open('x',encoding='utf-8') as f:
    json.dump({'original_project_scripts_only':True,'changes':['local fixture filenames','explicit exclusive output file argument'],
               'source_reading_credit':0,'files':rows},f,ensure_ascii=False,indent=2);f.write('\n')
print('Prepared two original check modules, fixed fixtures and known-answer records.')
