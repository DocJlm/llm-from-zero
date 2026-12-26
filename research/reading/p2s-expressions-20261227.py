"""Cross-check public P2S notes, specific frozen cells and independent Python probes.
Never execute downloaded programs, expressions, links or embedded widgets.
"""
from collections import Counter
from hashlib import sha1, sha256
from pathlib import Path
from textwrap import dedent
import ast
import json
import numbers
import platform
import re
import warnings

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
MAN = HERE.parent / 'manifests'
REPO = 'datawhalechina/learn-python-the-smart-way-v2'
PIN = '9c683d7209e03a55fe6fba55a713c4cbfbd855f3'
RAW = BASE / '.references/p2s-notes-20261227/chapters.json'
COURSE = BASE / '.references' / REPO
PROOF = MAN / 'p2s-conditions-20261227.json'
REPORT = MAN / 'p2s-expressions-20261227.json'
SELECT = [[42,45],[20,39,40,42,50,54],[72,93,98],[16,41,63,64],[41,47,49],[64,79,81,104,113,114]]


def sha(raw):
    return sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def blocks(s):
    """Keep line numbers in the returned content, not in the website's generated HTML."""
    code = []
    opening = None
    for i, line in enumerate(s.splitlines(), 1):
        if not line.strip().startswith('```'):
            if opening: code.append(line)
            continue
        if opening is None:
            opening = (i,line.strip()[3:])
        else:
            assert line.strip() == '```'
            yield *opening, dedent('\n'.join(code))
            opening, code = None, []
    assert opening is None


def sources():
    manifest = read(MAN / 'datawhalechina--learn-python-the-smart-way-v2.json')
    assert manifest['repository']==REPO and manifest['commit']==PIN
    files = {row['path']:row for row in manifest['files']}
    notes, provenance = read(RAW), read(PROOF)
    assert len(notes)==len(provenance['pages'])==len(SELECT)==6
    rows = []
    for number,(note,prior,chosen) in enumerate(zip(notes,provenance['pages'],SELECT,strict=True),1):
        body = note['body']
        assert note['url']==prior['source'] and note['asOf']==prior['asOf']
        assert sha(body.encode())==prior['textSha256']
        book, = (COURSE/'slides').glob(f'chapter_{number}-*.ipynb')
        rel = book.relative_to(COURSE).as_posix()
        raw = book.read_bytes()
        blob = sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert (len(raw),blob)==(files[rel]['bytes'],files[rel]['blob_sha'])
        cells = read(book)['cells']
        focus = {i:''.join(cells[i]['source']) for i in chosen}
        snippets = list(blocks(body))
        diagnostics = []
        for line,lang,src in snippets:
            if lang not in ('py','python'):continue
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore',SyntaxWarning)
                    compile(src,'<note>','exec',dont_inherit=True)
            except SyntaxError as err:
                diagnostics.append([line,err.lineno,type(err).__name__])
        if number==2:
            assert 'crash() or yes()' in body and '# print(crash() or yes())' in focus[42]
            assert 'numbers.Number' in focus[54]
        if number==3:
            direct = [s for n,lang,s in snippets if 'In g, x =' in s]
            assert len(direct)==1
            loose = [n for n in ast.parse(direct[0]).body if isinstance(n,ast.Return)]
            assert len(loose)==2
            assert not any(isinstance(n,ast.Return) for n in ast.parse(focus[72]).body)
        if number==4:
            assert 'and 99' in focus[63] and 'if x > 0:' in focus[64]
        if number==5:
            assert 'range(200)' in focus[47] and 'range(5)' not in focus[47]
            assert 'for i in range(5):' in body
        if number==6:
            assert 's[4:-1]' not in focus[64] and 's[4:]' in focus[64] and '[4:-1]' in body
            assert 'enuerate(' in body and 'def p(' in focus[104] and '\nef p(test)' in body
        rows.append(dict(chapter=number,url=note['url'],asOf=note['asOf'],contentSha256=prior['textSha256'],
                         lines=len(body.split('\n')),imageTags=body.count('<image '),markdownImageLinks=body.count('!['),
                         fences=Counter(s[1] for s in snippets),syntaxLocations=diagnostics,
                         notebook=rel,blob=blob,cellCount=len(cells),
                         selected={str(i):sha(t.encode()) for i,t in focus.items()}))
    return rows


def probes():
    logged = []
    def right():
        logged.append('called')
        return 9
    operands = []
    for v in [None,0,0.0,False,'','0',-1,7]:
        logged.clear()
        a = v and right()
        n = len(logged)
        b = v or right()
        assert len(logged)==1 and n==int(bool(v))
        operands.append(dict(value=v,truth=bool(v),whenAnd=a,whenOr=b))
    assert type(2j) is complex and isinstance(True,numbers.Number) and type(True) is not int
    assert divmod(-4,3)==(-2,2) and type(5.0//3) is float
    branch_differences=[]
    for x in range(-4,5):
        y='old'
        if x>0:y=99
        z=(x>0) and 99
        if y!=z:branch_differences.append(x)
    assert branch_differences==[-4,-3,-2,-1,0]
    counts=[]
    for j in range(5):
        row=[]
        for n in range(200):
            if n%3==0:continue
            if n==8:break
            row.append(n)
        counts.append(row)
    assert counts==[[1,2,4,5,7]]*5
    failures=0
    for n in range(9):
        s='甲乙丙丁戊己庚辛'[:n]
        for i in range(n+1):
            assert s[i:]==s[i:len(s)]
            failures+=int(s[i:]!=s[i:-1])
    assert failures==36
    example='甲 乙\t丙'.split()
    assert example==['甲','乙','丙'] and '分数'.find('失')==-1 and '分数'[-1]=='数'
    return dict(operandValues=operands,branchDifferences=branch_differences,loopRows=counts,
                positiveStepSlices=45,changedWithMinusOne=failures,words=example)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run without -O')
    result=dict(notebookCommit=PIN,previous=sha(PROOF.read_bytes()),observations=sources(),
                independent=probes(),python=platform.python_version(),upstreamExecuted=False,
                program=sha(Path(__file__).read_bytes()))
    for r in result['observations']:
        print(r['chapter'],r['lines'],r['fences'],r['syntaxLocations'])
    encoded=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    if REPORT.exists():assert encoded==REPORT.read_bytes()
    else:
        with REPORT.open('xb') as stream:stream.write(encoded)
