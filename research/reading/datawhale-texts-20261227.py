"""Reconcile pinned reading notes and export relationships, without running upstream code."""
import ast
from collections import Counter, defaultdict
from hashlib import sha1, sha256
from importlib import import_module
import json
from pathlib import Path
import re
import sys
import warnings

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
REF = ROOT/'.references'
MANIFEST = ROOT/'research/manifests'
PIN = 'a17fe63854e40ed24280515bfecc008e480a5bd1'
AUX = SELF.with_name('datawhale-auxiliary-20261227.jsonl')
BOOKS = import_module('datawhale-notebooks-20261227')
MARKS = ['full_text_read', 'duplicate', 'non_tutorial', 'partial']
TYPES = {'.md', '.rst', '.py', '.sh', '.md.txt', '.rst.txt', '.pdf'}
MANUAL = {
    'models/Kimi-VL/01-Kimi-VL-对话助手/app/app.py':'models/Kimi-VL/01-Kimi-VL-对话助手.md',
    'models/Llama4/01-Llama4-对话助手/app/app.py':'models/Llama4/01-Llama4-对话助手/01-Llama4-对话助手.md',
    'models/MiniCPM-o/04-MiniCPM-0-2.6 Lora微调 参考代码/train.py':'models/MiniCPM-o/04-MiniCPM-0-2.6 Lora微调.md',
    'models/Qwen/07-Qwen-7B-Chat 接入langchain搭建知识库助手/LLM.py':'models/Qwen/07-Qwen-7B-Chat 接入langchain搭建知识库助手.md',
    'models/Qwen/07-Qwen-7B-Chat 接入langchain搭建知识库助手/creat_db.py':'models/Qwen/07-Qwen-7B-Chat 接入langchain搭建知识库助手.md',
    'models/Qwen2/benchmark_throughput.py':'models/Qwen1.5/benchmark_throughput.py',
    'content/选修-Finetuning Large Language Models/lamini安装使用教程.pdf':'content/选修-Finetuning Large Language Models/lamini安装使用教程.md',
}


def resolve(k, o, docs):
    r, p = k
    name = o.get('canonical_path') or o.get('duplicate_of') or o.get('canonical_read') or MANUAL.get(p)
    if isinstance(name, dict):
        repo = name.get('repository', r)
        assert name.get('commit', docs[repo]['commit']) == docs[repo]['commit']
        return repo, name['path']
    if not name:
        raise KeyError(k)
    item = name.split('#')[0]
    m = re.fullmatch(r'(datawhalechina/[^@]+)@([a-f0-9]{40})/(.*)', item)
    if m:
        repo, rev, path = m.groups()
        assert docs[repo]['commit'] == rev
        return repo, path
    return r, item.removeprefix(r+'/').removeprefix(r+':')


def digest(b):
    return sha256(b).hexdigest()


def blob(b):
    return sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()


def suffix(path):
    return next((s for s in ('.md.txt','.rst.txt') if path.lower().endswith(s)), Path(path).suffix.lower())


def index():
    groups, docs = BOOKS.sources()
    earlier = BOOKS.PIN
    diff = BOOKS.git('diff','--name-only',earlier,PIN,'--','research/datawhale-repos.json',
                     'research/manifests/datawhalechina--*','research/reading/*.jsonl').decode().splitlines()
    assert diff == ['research/reading/code-your-own-llm-tiers-20261227.jsonl']
    rows, count = BOOKS.logs(docs)
    for path in [ROOT/diff[0],AUX]:
        if path!=AUX:
            assert BOOKS.git('show',PIN+':'+diff[0])==path.read_bytes()
        for j,line in enumerate(path.read_text('utf8').splitlines(),1):
            item=json.loads(line)
            r=item['repository']
            assert item['commit']==docs[r]['commit']
            k=r,item['path']
            assert not rows.get(k)
            rows[k].append((item,path.name,j))
    return groups, docs, rows, count


def classify(k, rows):
    existing = rows.get(k,[])
    for status in MARKS:
        for item, _, _ in existing:
            if item['status']==status:
                return status, item
    return 'no-direct-note', None


def verify(k, source):
    data = (REF/k[0]/k[1]).read_bytes()
    assert blob(data)==source['blob_sha'] and len(data)==source['bytes'], k
    actual=digest(data)
    assert not source.get('sha256') or source['sha256']==actual, k
    return actual


def syntax(s):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',SyntaxWarning)
        tree=ast.parse(s)
    base=ast.dump(tree)
    n=0
    for node in ast.walk(tree):
        if isinstance(node,(ast.Module,ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)) and ast.get_docstring(node) is not None:
            del node.body[0]
            n+=1
    return base, ast.dump(tree), n, [[w.category.__name__,w.lineno] for w in caught]


def blocks():
    repo = REF/'datawhalechina/self-llm'
    out = {}
    for (source, target), no in zip(list(MANUAL.items())[:5], [4,4,8,11,10],strict=True):
        a = (repo/source).read_text('utf8')
        b = (repo/target).read_text('utf8')
        fence = list(re.finditer(r'(?ms)^```[^\n]*\n(.*?)^```',b))[no-1]
        one, two = syntax(a), syntax(fence[1])
        assert one[1]==two[1] and one[2]==two[2]
        assert (one[0]!=two[0]) == ('Kimi-VL/' in source)
        out[source]=dict(target=target, openingLine=b.count('\n',0,fence.start())+1,
                         sameAst=one[0]==two[0], sameAfterDocstrings=True, docstrings=one[2],
                         standaloneWarnings=one[3], blockWarnings=two[3])
    return out


def run():
    groups, docs, rows, count = index()
    lookup = {(r,f['path']):f for r,d in docs.items() for f in d['files']}
    selected = {k:f for k,f in lookup.items() if suffix(k[1]) in TYPES}
    assert len(selected)==5907
    native=defaultdict(list)
    for k,f in selected.items():
        if suffix(k[1]) in ('.md','.rst'):
            native[k[0],f['blob_sha']].append(k)
    direct, kinds, final = Counter(), defaultdict(Counter), Counter()
    md_records=defaultdict(dict)
    paths=defaultdict(list)
    exports, chains = [], []
    extra = set()
    for k,f in sorted(selected.items()):
        r,path = k
        kind=suffix(path)
        actual=verify(k,f)
        status, item = classify(k, rows)
        marks=[]
        for rec,filename,line in rows.get(k,[]):
            if rec.get('sha256'):
                assert rec['sha256']==actual,k
            if rec.get('blob_sha'):
                assert rec['blob_sha']==f['blob_sha'],k
            marks.append([filename,line,rec['status']])
        direct[status]+=1
        kinds[kind][status]+=1
        target = k
        if status=='no-direct-note':
            assert kind=='.md.txt' and r=='datawhalechina/thorough-pytorch' and f['bytes']>0
            peers = native[r,f['blob_sha']]
            target = next((p for p in peers if p[1]=='source/'+path.removeprefix('docs/_sources/')[:-4]),None)
            if not target:
                assert len(peers)==1, k
                target=peers[0]
            assert (REF/r/path).read_bytes()==(REF/target[0]/target[1]).read_bytes()
            exports.append([path,target[1],classify(target,rows)[0]])
        else:
            assert item['read_scope'] and any(item.get(v) for v in
                ('knowledge_points','writing_observations','technical_caveats','observation')), k
        trace=[]
        if target!=k:
            trace.append(k)
        depth=0
        while True:
            state, note = classify(target,rows)
            assert state!='no-direct-note' and target not in trace,(k,trace,target)
            trace.append(target)
            if state!='duplicate':
                break
            depth+=1
            target=resolve(target,note,docs)
            meta=lookup[target]
            if note.get('canonical_blob_sha'):
                assert note['canonical_blob_sha']==meta['blob_sha']
            if target not in selected:
                extra.add(target)
        if depth>1:
            chains.append([p for _,p in trace])
        assert state in ('full_text_read','non_tutorial','partial')
        if status=='duplicate':
            final[state]+=1
        terminal=[[h,n] for entry,h,n in rows[target] if entry['status']==state]
        assert terminal
        paths[r].append([path,actual,status,marks,trace[1:],state,terminal])
        if kind=='.md':
            md_records[r][path]=state
    for k in sorted(extra):
        assert suffix(k[1])=='.ipynb'
        verify(k,lookup[k])
    assert len(exports)==65 and direct['partial']==1
    chapter='datawhalechina/thorough-pytorch'
    folder='第七章/index.md'
    a=(REF/chapter/'docs/_sources'/(folder+'.txt')).read_text('utf8').splitlines()
    b=(REF/chapter/'source'/folder).read_text('utf8').splitlines()
    assert b[:7]+b[8:]==a and b[7]=='7.5 使用SwanLab可视化训练过程'
    key=chapter,'source/第七章/'+b[7]+'.md'
    assert classify(key,rows)[0]=='full_text_read'
    notes={}
    for r,entries in sorted(paths.items()):
        notes[r]=dict(commit=docs[r]['commit'],group=groups[r],count=len(entries),
            byStatus=dict(Counter(x[2] for x in entries)),markdownEnds=dict(Counter(md_records[r].values())),
            identity=digest(json.dumps(entries,ensure_ascii=False,separators=(',',':')).encode()))
    summary=dict(program=digest(SELF.read_bytes()),loader=digest(Path(BOOKS.__file__).read_bytes()),
        basis=BOOKS.PIN, upto=PIN, originalLogs=count, supplement=AUX.name, supplementDigest=digest(AUX.read_bytes()),
        paths=len(selected), bytes=sum(f['bytes'] for f in selected.values()), distinctBlobs=len({f['blob_sha'] for f in selected.values()}),
        direct=dict(direct), byType={k:dict(v) for k,v in kinds.items()}, mappedTo=dict(final), extraNotebooks=len(extra),
        multiHop=chains, literalCopies=exports, codeBlocks=blocks(), perRepository=notes,
        published=False, executedUpstream=False)
    return summary,paths


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result,paths = run()
    out=MANIFEST/(SELF.stem+'.json')
    if out.exists():
        assert json.loads(out.read_bytes())==result
    elif len(sys.argv)==1:
        with out.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,indent=2,ensure_ascii=False)
            stream.write('\n')
    if len(sys.argv)==3:
        repo,p=sys.argv[1:]
        item,=[x for x in paths[repo] if x[0]==p]
        print(json.dumps(item,ensure_ascii=False))
    elif len(sys.argv)==1:
        print(result['direct'],result['mappedTo'],result['extraNotebooks'])
    else:
        raise SystemExit('Use no arguments or supply repository and path')
