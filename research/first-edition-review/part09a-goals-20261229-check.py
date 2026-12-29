"""Check objectives 901 and 902 against the fixed CPU trace and the local VitePress build."""
from hashlib import sha256
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json
import math
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = 'part09a-goals-20261229'
REVISION = '39d77b6541e7a915fdc97bca5fafb3ed5a0baa1d'
NODE = 'node --test --test-reporter=tap --test-concurrency=2 tests/compare-lengths.test.mjs tests/course-directory.test.mjs tests/lab-directory.test.mjs'.split()


def read(label):
    return json.loads((HERE / (PREFIX + '-' + label + '.json')).read_bytes())


def check_ledger(source, inputs):
    table = []
    for line in source.splitlines():
        if not line.startswith('| ['):
            continue
        item, goal, task, answer = line[2:-2].split(' | ')
        assert len(task) >= 9 and len(answer) >= 18, item
        table.append((item, goal))
    for link in re.findall(r'\]\(([^)]+)\)', source):
        assert link.startswith('https://') or (HERE / link).is_file(), link
    catalog = json.loads((ROOT / 'docs/.vitepress/theme/data/catalog.json').read_bytes())
    ordered = sorted((c for c in catalog if c['kind'] == 'course' and c['order'] in (901,902)),
                     key=lambda c: c['order'])
    assert [c['order'] for c in ordered] == list(range(901, 903))
    expected = []
    for page in ordered:
        path = 'docs/zh-cn/' + page['slug'] + '.md'
        assert path in inputs
        raw = (ROOT / path).read_text('utf8')
        goals = re.split(r'\n\S',raw.split('goals:\n')[1],maxsplit=1)[0].splitlines()
        assert goals == ['  - ' + g for g in page['goals']], path
        for number, goal in enumerate(page['goals'], 1):
            expected.append((f"[{page['order']}.{number}](../../{path})", goal))
    assert table == expected and len(table) == 8


def frozen_files(names):
    # Match the published author revision, index and any checked-out working files.
    # Read sparse files directly from Git, without populating the checkout.
    def git(*args, data=None):
        return subprocess.check_output(['git',*args],input=data,cwd=ROOT)
    index={}
    for item in git('ls-files','--stage','-t','-z').decode().split('\0')[:-1]:
        meta,name=item.split('\t',1)
        if name in names:
            flag,mode,key,stage=meta.split()
            assert flag in {'H','S'} and stage=='0' and mode in {'100644','100755'}
            index[name]=flag,key
    assert index.keys()==names
    out=BytesIO(git('cat-file','--batch',data=''.join(f'{REVISION}:{name}\n' for name in index).encode()))
    for name,(flag,key) in index.items():
        oid,kind,n=out.readline().decode().split()
        assert kind=='blob' and key==oid,name
        blob=out.read(int(n))
        assert out.read(1)==b'\n'
        path=ROOT/name
        if flag=='H' or path.exists():
            assert path.read_bytes()==blob,name
        yield name,blob
    assert out.read()==b''


def verify(lab,site):
    assert site['released'] and lab['released'] and site['fixtureOnly'] and not site['uploaded']
    assert not site['errors'] and len(site['links'])==4
    arc=lab['archive']
    sources=['diy-llm-scaling-counts-20261210','scaling-trace-20261210']
    names=set(site['inputs'])|set(lab['pages'])|{arc['path']}
    names.update('research/reading/'+s+ext for s in sources for ext in ['.py','.json'])
    names.update('research/first-edition-review/'+PREFIX+end for end in
                 ['-labs.py','-labs.json','-site.py','-site.js','-site.json'])
    names.update(p for p in NODE if p.startswith('tests/'))
    files=dict(frozen_files(names))
    def sha(name):
        return sha256(files[name]).hexdigest()
    for key in (site['inputs'],lab['pages']):
        assert all(sha(name)==v for name,v in key.items())
    assert sha('research/first-edition-review/'+PREFIX+'-labs.py')==lab['driver']
    assert sha(arc['path'])==arc['sha256'] and len(files[arc['path']])==arc['bytes']
    with ZipFile(BytesIO(files[arc['path']])) as z:
        assert z.testzip() is None
        root='architecture-experiments/labs/41-architecture-scaling/'
        folder=root+'runs/2026-09-20-cpu-v1/'
        assert sha256(z.read(root+'budgets.py')).hexdigest()==lab['lab']
        assert sha256(z.read(folder+'surface.csv')).hexdigest()==lab['surface']['csv']
        raw=z.read(folder+'report.json')
        assert sha256(raw).hexdigest()==lab['report']
        report=json.loads(raw)
    assert [v['parameters'] for v in lab['cases']]==[684,750,828,768]
    assert [v['matrix'] for v in lab['cases']]==[606,606,750,690]
    for c,r in zip(lab['cases'],report['architectures'],strict=True):
        assert c['parameters']==r['actual_unique_count'] and c['tied']==r['embedding_head_same_object']
        assert c['weights']==r['storage']['weight_bytes'] and c['adam']==r['storage']['fp32_adam_four_arrays_bytes']
        for row in c['rows']:
            for phase in ('forward','backward'):
                shapes=row[phase]['shapes']
                for size,k in [(4,'projection'),(5,'core')]:
                    assert row[phase][k]==sum(2*math.prod(shape) for shape in shapes if len(shape)==size)
                    assert row['backward'][k]==2*row['forward'][k]
        assert c['rows'][1]['forward']['core']==r['compute']['forward_dense_attention_core_flops']
        assert c['rows'][1]['forward']['projection']==r['compute']['forward_projection_matmul_flops']
    assert lab['surface']['points']==601 and lab['surface']['best']==341
    assert len(lab['listings'])==7 and lab['listings'][4]['stdout'][-1]=='函数值之差 0.0000007955'
    a,b=[json.loads(files['research/reading/'+s+'.json']) for s in sources]
    assert a['commit']==b['commit']=='3afe8d3883167c1417d796f50c24e1f039f34a01'
    assert a['counts'][0]['reported_non_embedding']==b['implied_parameters']==61830912 and b['records']==3556
    assert len(site['visits'])==8 and len(site['states'])==40
    for w in (320,1280):
        assert sorted(k for width,k,name,n,h in site['links'] if
                      width==w and 'docs/public/'+name==arc['path'] and n==arc['bytes'] and h==arc['sha256'])==[901,902]
        for px in (17,22):
            assert [k for width,size,k,d in site['visits'] if (width,size)==(w,px) and d<=1]==[901,902]
            rows=[[901,'exercise',px==17]]
            for c in lab['cases']:
                left,right=c['rows']
                def total(row):
                    return sum(row[part][k] for part in ('forward','backward') for k in ('projection','core'))
                for mode,steps in [('tokens',200),('steps',100)]:
                    rows.append([901,c['model'],mode,100*total(right)-steps*total(left)])
            rows.append([902,'exercise',px==17])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==rows


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    site,lab=map(read,('site','labs'))
    check_ledger((HERE/(PREFIX+'.md')).read_text('utf8'),set(site['inputs']) & set(lab['pages']))
    verify(lab,site)
    if '--node' in sys.argv:
        subprocess.run(NODE,cwd=ROOT,check=True)
    print('901-902, 8 goals, 7 snippets, 8 forward/backward pairs, 8 views, 40 states, 4 downloads')
