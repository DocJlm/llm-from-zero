"""Independently recalculate the first part's executable and numerical examples."""
from fractions import Fraction
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import unicodedata
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / 'docs/zh-cn/course/01-understanding-models'
catalog = json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
by_id = {p['id']:p for p in catalog}
courses = sorted((p for p in catalog if p['kind']=='course'),key=lambda p:p['order'])
parts = {}
for part in range(1,18):
    entries = [p for p in courses if p['order']//100==part]
    assert [p['order'] for p in entries]==list(range(part*100+1,part*100+len(entries)+1)) and entries
    for page in entries:
        for prereq in page.get('prerequisites',[]):
            if 'id' in prereq:
                other = by_id[prereq['id']]
                if other['kind']=='course': assert other['order']<page['order']
    parts[part]=len(entries)
files={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(DOCS.glob('*.md'))}
assert len(files)==parts[1]==8
archive=ROOT/'docs/public/labs/first-four-labs/first-four-labs.zip'
runs=[]
with TemporaryDirectory() as tmp, ZipFile(archive) as z:
    z.extractall(tmp)
    entry,=Path(tmp).rglob('01-one-parameter/train.py')
    assert entry.read_bytes()==(ROOT/'labs/01-one-parameter/train.py').read_bytes()
    for start in (0,1,2,4):
        for rate in ('0.05','0.1','0.2','0.39','0.4','0.5'):
            for input_value in (3,5):
                args=[sys.executable,'-B',str(entry),'--weight',str(start),'--rate',rate,'--steps','4','--input',str(input_value),'--json']
                row=json.loads(subprocess.check_output(args,cwd=entry.parent))
                assert len(row['history'])==5
                eta=Fraction(rate)
                for t,point in enumerate(row['history']):
                    diff=(start-2)*(1-5*eta)**t
                    for key,want in [('weight',2+diff),('loss',Fraction(5,2)*diff**2),('gradient',5*diff)]:
                        assert isclose(point[key],float(want),abs_tol=1e-12), (key,start,eta,t)
                assert isclose(row['inference']['prediction'],float(2+diff)*input_value,abs_tol=1e-12)
                runs.append(dict(start=start,rate=rate,input=input_value,final_weight=point['weight'],prediction=row['inference']['prediction']))
example_data=json.loads((ROOT/'docs/.vitepress/theme/data/token-examples.json').read_bytes())
token_file = ROOT/'.references/starter-pythia-replay/hub/models--EleutherAI--pythia-70m/snapshots'/example_data['revision']/'tokenizer.json'
tokenizer=Tokenizer.from_file(str(token_file))
token_rows=[]
for e in example_data['examples']:
    value=e['text']
    ids=tokenizer.encode(value,add_special_tokens=False).ids
    assert ids==e['ids'] and len(value)==e['codepointCount'] and len(value.encode('utf8'))==e['byteCount']
    assert tokenizer.decode(ids,skip_special_tokens=False)==e['decodedTogether']==unicodedata.normalize('NFC',value)
    assert [tokenizer.decode([i],skip_special_tokens=False) for i in ids]==e['pieces']
    token_rows.append(dict(label=e['label'],ids=ids))
assert len(token_rows)==8
page=(DOCS/'model-size-and-openness.md').read_text('utf8')
gib=[f'{float(Fraction(10**9,2**30)*b):.2f}' for b in (4,2,1,Fraction(1,2))]
assert all(n+' GiB' in page for n in gib)
eval_page=(DOCS/'evidence-and-evaluation.md').read_text('utf8')
generalization=[]
for x in range(1,5):
    vals=[x,2*x,{1:2,2:4}.get(x,0),2*x,2*x+(x-1)*(x-2)]
    assert '| '+' | '.join(map(str,vals))+' |' in eval_page
    generalization.append(vals)
# A four-point run can distinguish these candidates but does not identify an arbitrary function.
report=dict(scope='Course ordering throughout. First part: selected arithmetic, eight fixed tokenizer examples and the packaged parameter-training CLI.',
            source_files=files,course_counts=parts,course_pages=len(courses),starter_zip_sha256=sha256(archive.read_bytes()).hexdigest(),
            cli_runs=runs,cli_states=len(runs)*5,tokenizer_sha256=sha256(token_file.read_bytes()).hexdigest(),
            tokenizer_revision=example_data['revision'],token_examples=token_rows,gib=gib,generalization=generalization)
(HERE/'part01-check.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(len(courses),len(runs),report['cli_states'],len(token_rows),gib)
