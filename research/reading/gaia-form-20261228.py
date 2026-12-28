"""Check four fixed paths against the visible GAIA form and public source. Never load evaluation data."""
import ast
import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import sys

HERE=Path(__file__).resolve().parent
SELF=Path(__file__).resolve()
ROOT=HERE.parents[1]
DATA=ROOT/'.references/datawhalechina/hello-agents'
REV='9f133d71362e77b3539f1514f31b9c101a545fec'
BASE='https://huggingface.co/spaces/gaia-benchmark/leaderboard/raw/'+REV+'/'
SOURCE='b4aca1af44b7a492b4bfdec5aa100d556c65db54'
PUBLIC={
    'content.py':'ff884de979b31c79f49ae060ee353f01893fa5f50d2b2c1a6d1b80265b6dadc8',
    'app.py':'3b5ae007d232951c3ed2505b862048f98b3b912314365256c3b0c106ae8cc579',
    'scorer.py':'0d44c07f3046eec521697c22e3eaca8719cc81e422a8eaf32695c5f22bdac6e2',
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def frozen():
    records=(HERE/'systems-corpus-coverage-audit.jsonl').read_text('utf8').splitlines()
    files=[]
    for n in (5500,5501,5755,5831):
        v=json.loads(records[n-1])
        assert v['repository']=='datawhalechina/hello-agents' and v['commit']==SOURCE
        p=DATA/v['path']
        assert p.resolve().is_relative_to(DATA.resolve())
        raw=p.read_bytes()
        assert len(raw)==v['bytes'] and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==v['blob_sha']
        files.append(dict(line=n,path=v['path'],blob=v['blob_sha'],bytes=len(raw),sha256=sha(raw)))
    return files


def two_examples(files):
    texts=[]
    for f in files[:2]:
        tree=ast.parse((DATA/f['path']).read_bytes())
        field,=[n.value for n in tree.body if isinstance(n,ast.Assign) and
                any(isinstance(x,ast.Name) and x.id=='GAIA_SYSTEM_PROMPT' for x in n.targets)]
        texts.append(ast.literal_eval(field))
    assert texts[0]==texts[1]
    normalized=' '.join(texts[0].split())
    assert len(normalized)==727
    conditions=[]
    for n in ast.walk(tree):
        if isinstance(n,ast.Compare) and isinstance(n.comparators[0],ast.Constant):
            lhs=ast.unparse(n.left)
            if 'exact_match_rate' in lhs:
                conditions.append([n.lineno,lhs,type(n.ops[0]).__name__,n.comparators[0].value])
    direct=[x for x in sorted(conditions) if x[2]=='Gt']
    labels=[x for x in sorted(conditions) if x[2]=='GtE']
    assert [v[-1] for v in direct]==[.6,.4]
    assert [v[-1] for v in labels]==[.6,.4,.4,.2,.2,.1]
    boundaries=[]
    for stage,threshold in enumerate([.6,.4],1):
        tests=[]
        for hits in range(11):
            r=hits/10
            tests.append([hits,r>threshold,r>=threshold])
        assert [a for a,b,c in tests if b!=c]==[int(10*threshold)]
        boundaries.append(dict(level=stage,passCount=sum(row[1] for row in tests),
                               firstPass=next(x for x,b,c in tests if b),firstHigh=next(x for x,b,c in tests if c)))
    return normalized,dict(conditions=sorted(conditions),tenItems=boundaries)


def fetch(prompt):
    values={}
    for f,h in PUBLIC.items():
        with urlopen(BASE+f,timeout=40) as response:
            data=response.read(60000)
        assert sha(data)==h
        values[f]=data.decode().splitlines()
    assert prompt==' '.join(values['content.py'][28].split())
    assert 'optional' in values['content.py'][33]
    checked='\n'.join(values['app.py'][149:185])
    assert "question_scorer(task['model_answer']" in checked and 'reasoning_trace' not in checked
    assert 'len(set(task_ids))' in checked
    assert 'def question_scorer(' in values['scorer.py'][28]
    return dict(commit=REV,hostedFiles=PUBLIC,equalAfterWhitespace=True)


def sample_files(files):
    lines=(DATA/files[2]['path']).read_text('utf8').splitlines()
    assert '12-4.png' in lines[1502] and 'reasoning_trace' in lines[1517]
    pattern=re.search(r'open\("([^"]+)"',lines[1512])[1]
    assert pattern=='evaluation_results/gaia_official/gaia_level1_result_*.jsonl'
    calls=[]
    with TemporaryDirectory(prefix='book-jsonlines-') as folder:
        work=Path(folder)
        symbol=work/pattern
        symbol.parent.mkdir(parents=True)
        for k in range(3):
            if k:
                actual=Path(str(symbol).replace('*',str(k)))
                record={'task_id':'demo-'+str(k),'model_answer':'4'}
                actual.write_text(json.dumps(record)+'\n','utf8')
            paths=sorted(work.glob(pattern))
            # On Windows the literal * can be invalid. POSIX may treat it as a filename.
            try:
                symbol.read_text('utf8')
            except OSError:
                literal=False
            else:literal=True
            assert not literal and len(paths)==k
            calls.append(dict(available=k,literalOpened=literal,uniqueMatch=len(paths)==1))
        row=json.loads(paths[0].read_bytes())
        assert set(row)=={'task_id','model_answer'} and row.get('reasoning_trace') is None
        try:row['reasoning_trace']
        except KeyError:pass
        else:raise AssertionError()
    assert not work.exists()
    return dict(paths=calls,optionalMissing=True,removed=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    assert sys.argv[1:] in [[],['--public-source']]
    dest=SELF.with_suffix('.json')
    files=frozen()
    text,comparisons=two_examples(files)
    remote=fetch(text) if sys.argv[1:] else json.loads(dest.read_bytes())['source']
    assert remote['hostedFiles']==PUBLIC and remote['commit']==REV
    result=dict(script=sha(SELF.read_bytes()),pin=SOURCE,documents=files,source=remote,
                normalizedLength=len(text),normalizedSHA256=sha(text.encode()),
                thresholds=comparisons,examples=sample_files(files),datasetRead=False,submitted=False)
    if not dest.exists() and sys.argv[1:]:
        with dest.open('xb') as stream:
            stream.write((json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode())
    assert result==json.loads(dest.read_bytes())
    print(len(text),comparisons['tenItems'],result['examples'])
