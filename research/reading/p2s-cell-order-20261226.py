"""Reconcile the official feature branch with pinned teaching cells, in isolated CPython."""
from collections import Counter
from contextlib import redirect_stdout
from difflib import SequenceMatcher
from hashlib import sha1, sha256
from io import StringIO
from pathlib import Path
import ast
import builtins
import json
import re
import sys
import tomllib

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
BOOK = ROOT / 'research/manifests'
REF = ROOT / '.references/p2s-supplement-20261226'
REPO = 'datawhalechina/learn-python-the-smart-way-v2'
PRIOR = '9c683d7209e03a55fe6fba55a713c4cbfbd855f3'
PIN = '2f438c1aa5ad04309528230465b9e16b3516c0df'
DEPLOY = '701a8fa66f4a9b72d8be2f1f8f66c1545f64bcaa'
PINS = {
    'chapter_7-Lists_and_Tuples.ipynb': 'ad1a2b16b84d1dcba4832699cebe4e325cc996a11c932a335921b7f9d61081ed',
    'chapter_8_9-Sets_and_Dictionaries.ipynb': 'dbc095ed05798206df7d4e6346b856c775fd8545b0762c672c9c082a715a51c0',
    'chapter_10_11-Object_Oriented_Programming.ipynb': 'ae5017b8c472b66701041eb3068148d318e0a80a79b5c5f878486996d500c6de',
}
LEGACY = ((7,), (8, 9), (10, 11))
ERRORS = ({51:'ValueError', 92:'IndexError', 111:'TypeError'},
          {36:'TypeError', 38:'TypeError', 78:'TypeError', 83:'TypeError'},
          {14:'TypeError', 16:'AttributeError', 58:'AttributeError', 71:'AttributeError'})


def read(path):
    return json.loads(path.read_bytes())


def blob(raw):
    return sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()


def source(cell):
    return ''.join(cell['source'])


def digest(raw):
    return sha256(raw).hexdigest()


def inventory():
    index = read(BOOK/'datawhalechina--learn-python-the-smart-way-v2.json')
    assert index['commit']==PRIOR and index['repository']==REPO
    base = {r['path']:r for r in index['files']}
    parent = read(REF/'parent.json')
    assert parent['sha']==PIN and [r['sha'] for r in parent['parents']]==[PRIOR]
    tip,tree,other = [read(REF/(s+'.json')) for s in ['feature','tree','gh-pages']]
    assert all(not m['truncated'] for m in (tip,tree,other))
    assert tip['sha']==PIN and other['sha']==DEPLOY
    assert tree['sha']==parent['tree']['sha'] and tree['tree']==tip['tree']
    current = {r['path']:r for r in tree['tree'] if r['type']=='blob'}
    assert (len(base),len(current))==(126,131) and base.keys()<=current.keys()
    delta = sorted(k for k,r in current.items() if base.get(k,{}).get('blob_sha')!=r['sha'])
    assert set(delta)=={'.gitignore','.python-version','pyproject.toml','uv.lock'}|{'slides/'+k for k in PINS}
    updates=[]
    for k in delta:
        raw=(REF/Path(k).name).read_bytes()
        assert blob(raw)==current[k]['sha'] and len(raw)==current[k]['size']
        updates.append(dict(path=k,bytes=len(raw),sha256=digest(raw),blob=current[k]['sha'],
                            same_path_before=base.get(k,{}).get('blob_sha')))
    unchanged=[k for k in current if k.startswith('homework/') or
               k in ['docs/Schedule/schedule.md','LICENSE','resources/datawhale_wechat_qrcode.jpeg']]
    assert len(unchanged)==7 and not set(unchanged)&set(delta)
    assert (ROOT/'.references'/REPO/'LICENSE').read_bytes().startswith(b'Attribution-NonCommercial-ShareAlike 4.0')
    assert blob((ROOT/'.references'/REPO/'LICENSE').read_bytes())==current['LICENSE']['sha']
    d=tomllib.loads((REF/'pyproject.toml').read_text('utf8'))['project']
    lock=tomllib.loads((REF/'uv.lock').read_text('utf8'))
    assert (REF/'.python-version').read_text('utf8').strip()=='3.13'
    assert d['requires-python']==lock['requires-python']=='>=3.13'
    return dict(repository=REPO,commit=PIN,tree=tree['sha'],parent=PRIOR,
        publication_tree=dict(ref=DEPLOY,positions=len(other['tree']),notebooks=sum(
            t['path'].endswith('.ipynb') for t in other['tree'])),
        files=len(current),old_files=len(base),unchanged=len(base.keys() - set(delta)),
        retained={k:current[k]['sha'] for k in sorted(unchanged)},changed=updates,
        project=dict(python=d['requires-python'],dependencies=d['dependencies'],
                     lock_packages=len(lock['package']))),base


def older(base,chapter_numbers,cs):
    prior=[]
    origin=[]
    for num in chapter_numbers:
        k,=[p for p in base if p.startswith('slides/chapter_'+str(num)+'-')]
        raw=(ROOT/'.references'/REPO/k).read_bytes()
        assert blob(raw)==base[k]['blob_sha'] and len(raw)==base[k]['bytes']
        cells=json.loads(raw)['cells']
        prior.extend(cells)
        origin.append(dict(path=k,blob=blob(raw),cells=len(cells)))
    def seq(rows):
        return [(c['cell_type'],source(c)) for c in rows]
    # Cell source and kind must match exactly. One position can contribute only once.
    match=SequenceMatcher(None,seq(prior),seq(cs),autojunk=False)
    pairs=[(m.a+i+1,m.b+i+1) for m in match.get_matching_blocks() for i in range(m.size)]
    return dict(from_files=origin,exact_in_order=len(pairs),matching_nonblank=sum(
        bool(source(cs[j-1]).strip()) for _,j in pairs),
        matching_code=sum(cs[j-1]['cell_type']=='code' for _,j in pairs),
        changed_or_unaligned=len(cs)-len(pairs),
        alignment=digest(json.dumps(pairs).encode()))


class CellRun:
    """Only for the exact three reviewed inputs. This is not a general notebook runner."""
    def __init__(self):
        self.answers=iter(['北京','9','8','7','9','9','8','0'])
        def answer(prompt):
            text=next(self.answers)
            print(prompt+' '+text)
            return text
        allow='print type len list range sum min max tuple reversed sorted dict int str set isinstance super __build_class__'
        self.context={'__name__':'__main__','__builtins__':{k:getattr(builtins,k) for k in allow.split()}}
        self.context['__builtins__']['input']=answer

    def execute(self,cell):
        src=source(cell)
        parsed=ast.parse(src)
        assert not any(isinstance(n,(ast.Import,ast.ImportFrom,ast.Global,ast.Nonlocal)) for n in ast.walk(parsed))
        buf=StringIO()
        error=None
        try:
            with redirect_stdout(buf):
                exec(compile(parsed,'<review>','exec'),self.context)
        except (ValueError,IndexError,TypeError,AttributeError) as exc:
            error=(type(exc).__name__,str(exc))
        return buf.getvalue(),error


def compare(script,cell,number,out,err):
    outputs=cell.get('outputs',[])
    errors=[(e['ename'],e['evalue']) for e in outputs if e['output_type']=='error']
    assert errors==([err] if err else []),(script,number,err,errors)
    if err:
        assert not out and len(outputs)==1
        return 'exception'
    assert all(row['output_type']=='stream' and row['name']=='stdout' for row in outputs)
    if cell['execution_count'] is None:
        assert not outputs
        return 'no_saved_count'
    saved=''.join(''.join(row['text']) for row in outputs)
    if script==1 and number in (10,12,20,22,29):
        assert ast.literal_eval(saved)==ast.literal_eval(out)
        return 'set_elements'
    if script==1 and number in (24,30):
        assert sorted(saved.splitlines())==sorted(out.splitlines())
        return 'set_walk'
    if script==2 and number in (62,64):
        normalize=lambda s:re.sub('object at 0x[0-9a-fA-F]+','object at ADDRESS',s)
        assert normalize(out)==normalize(saved)
        return 'object_address'
    if script==1 and number in (41,43):
        assert saved==out,(number,repr(saved),repr(out))
        return 'simulated_input'
    if out!=saved:
        if (script,number)==(2,56):
            assert out=='False\n' and saved==out*2
        return 'different'
    return 'stdout' if saved else 'no_print'


def reproduce(cs):
    def check(sequence):
        run=CellRun()
        statuses=[]
        for j in sequence:
            text,error=run.execute(cs[j-1])
            statuses.append(compare(0,cs[j-1],j,text,error))
        return statuses
    # Repeating one cell is sufficient to produce the two later saved outputs.
    deletion=check([77,78,78,80])
    joining=check([130,128,132])
    assert deletion==['stdout','different','stdout','stdout'] and joining==['stdout']*3
    return dict(drop_order=[77,78,78,80],drop_results=deletion,
                join_order=[130,128,132],join_results=joining)


def audit():
    manifest,base=inventory()
    runs=[]
    for script,filename in enumerate(PINS):
        raw=(REF/filename).read_bytes()
        if digest(raw)!=PINS[filename]:
            raise ValueError('Source changed, stop before execution')
        nb=json.loads(raw)
        cs=nb['cells']
        runner=CellRun()
        count=Counter()
        types=Counter(c['cell_type'] for c in cs)
        exceptions={}
        unmatched=[]
        mismatches=[]
        unrecorded=[]
        blanks=[]
        executed=0
        for j,c in enumerate(cs,1):
            if c['cell_type']!='code': continue
            if not source(c).strip():
                blanks.append(j)
                continue
            text,error=runner.execute(c)
            executed+=1
            result=compare(script,c,j,text,error)
            count[result]+=1
            if error:exceptions[j]=error[0]
            if result=='different':
                unmatched.append(j)
                saved=''.join(''.join(o['text']) for o in c['outputs'])
                mismatches.append(dict(position=j,execution=c['execution_count'],
                    lines=[len(s.splitlines()) for s in (text,saved)],
                    stdout=digest(text.encode()),stored=digest(saved.encode())))
                if script==0 and j==78:assert runner.context['item']==6 and runner.context['a']==[2,3,4,7,8]
                if script==0 and j==80:assert runner.context['item']==8 and runner.context['a']==[2,3,4,7]
                if script==0 and j==132:assert text.count('/')==4 and saved.count('/')==8
            if result=='no_saved_count':unrecorded.append(j)
        if script==1:assert next(runner.answers,None) is None
        print(filename,executed,count,unmatched,unrecorded,flush=True)
        assert exceptions==ERRORS[script] and unmatched==([78,80,132],[],[56])[script]
        report=dict(path='slides/'+filename,notebook_python=nb['metadata']['language_info']['version'],
            cells=len(cs),types=dict(types),stored_outputs=sum(len(c.get('outputs',[])) for c in cs),
            empty=blanks,executed=executed,outcomes=dict(count),changed=unmatched,differences=mismatches,
            exceptions=exceptions,without_execution_count=unrecorded,
            old=older(base,LEGACY[script],cs))
        if script==0:report['alternative']=reproduce(cs)
        runs.append(report)
    assert sum(len(r['exceptions']) for r in runs)==11 and sum(r['executed'] for r in runs)==126
    return dict(**manifest,program=digest(SELF.read_bytes()),python=sys.version.split()[0],
        execution='fresh CPython namespace per notebook, source order, continue after checked exceptions',
        notebooks=runs)


if __name__=='__main__':
    if not __debug__ or not sys.flags.isolated or not sys.flags.no_site:
        raise SystemExit('Use python -I -S -B -X utf8 with assertions enabled')
    result=audit()
    raw=json.dumps(result,indent=2,ensure_ascii=False).encode()+b'\n'
    report=BOOK/SELF.with_suffix('.json').name
    if report.exists() and report.read_bytes()!=raw:
        raise ValueError('Preserving earlier results. Check Python version and program.')
    if not report.exists():
        report.write_bytes(raw)
    print(digest(raw))
