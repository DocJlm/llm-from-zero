"""Trace frozen Datawhale duplicates to earlier evidence. Never promote a reading status."""
from argparse import ArgumentParser
from hashlib import sha1
import ast
import difflib
import warnings
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
A=ROOT/'research/reading-audit-20261108'
R=ROOT/'research/reading'
M=ROOT/'research/manifests'
REPORT=M/(SELF.stem+'.json')


def read(f):
    return json.loads(f.read_bytes())


def sha(raw):
    return sha256(raw).hexdigest()


def fingerprint(values):
    return sha(json.dumps(values,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())


def key(r):
    return tuple(r.get(k) for k in ('repository','commit','path'))


refs={}
for s in read(M/'datawhale-gitlinks-20261211.json')['sources']:
    name=M/(s['repo'].replace('/','--')+'.json')
    assert sha256(name.read_bytes()).hexdigest()==s['manifest_sha256']
    m=read(name)
    for p in m['files']:
        refs[(m['repository'],m['commit'],p['path'])]=p
groups={'.md':'text','.mdx':'text','.rst':'text','.ipynb':'nb','.pdf':'pdf'}
wanted={k:groups[Path(k[2]).suffix.lower()] for k in refs if Path(k[2]).suffix.lower() in groups}
wanted.update({key(r):'support' for r in read(A/'exercise-companions.json')['rows']})
notes=('knowledge_points','writing_observations','technical_caveats','observation','teaching_observation')


def full(row):
    return row.get('status')=='full_text_read' and bool(row.get('read_scope') or row.get('scope')) and any(row.get(k) for k in notes)


records=defaultdict(list)
local={}
for f in sorted(R.glob('*.jsonl')):
    for n,line in enumerate(f.read_text('utf-8-sig').split('\n'),1):
        if 'datawhalechina/' not in line:continue
        r=json.loads(line)
        if not isinstance(r,dict): continue
        k=key(r)
        if not all(isinstance(x,str) for x in k) or k not in refs: continue
        loc=f.name+'#L'+str(n)
        records[k].append(loc)
        local[loc]=r

commits={k[0]:k[1] for k in refs}


def target_key(k,r):
    raw=r.get('canonical_path') or r.get('duplicate_of') or r.get('canonical_read') or ''
    repo,commit=k[:2]
    if isinstance(raw,dict):
        repo=raw['repository']
        commit=raw.get('commit',commits[repo])
        raw=raw['path']
    if raw.startswith('datawhalechina/'):
        m=re.match('(datawhalechina/[^:@/]+)(?:@([0-9a-f]{40}))?[:/](.*)',raw)
        if m:repo,commit,raw=m[1],m[2] or commits[m[1]],m[3]
    path=raw.split('#')[0]
    return (repo,commit,path),raw.partition('#')[2]


def stamp(k):
    return k[0].split('/')[1]+':'+k[2]

# A few old notes identify the parent by description or in a separate cell audit.
# Use these bounded mappings only when the original status line is still present.

SPECIAL={
    'systems-batch98-pdf-source-boundaries.jsonl#L3': 'content/选修-Finetuning Large Language Models/lamini安装使用教程.md',
    'systems-batch97-sample-data-provenance.jsonl#L2':'data_base/knowledge_db/easy_rl/强化学习入门指南.txt',
    'systems-batch39-self01.jsonl#L5':'models/Kimi-VL/01-Kimi-VL-对话助手.md',
    'systems-batch40-self01.jsonl#L6':'models/Llama4/01-Llama4-对话助手/01-Llama4-对话助手.md',
    'systems-batch40-self01.jsonl#L7':'models/Llama4/01-Llama4-对话助手/01-Llama4-对话助手.md',
    'systems-batch41-self01.jsonl#L7':'models/MiniCPM-o/04-MiniCPM-0-2.6 Lora微调.md',
    'systems-batch43-self01.jsonl#L18':'models/Qwen/07-Qwen-7B-Chat 接入langchain搭建知识库助手.md',
    'systems-batch43-self01.jsonl#L19':'models/Qwen/07-Qwen-7B-Chat 接入langchain搭建知识库助手.md',
    'systems-batch45-self01.jsonl#L9':'models/Qwen1.5/benchmark_throughput.py'
}
gemma=read(R/'systems-gemma4-reuse-audit.json')
for line,row in zip([9,11],gemma['comparisons'],strict=True):
    loc='systems-batch36-self03.jsonl#L'+str(line)
    assert local[loc]['path']=='models/'+row['right']
    SPECIAL[loc]='models/'+row['left']


def direct(k,loc):
    r=local[loc]
    if r.get('ledger'):
        loc=r['ledger']+'#L'+str(r['ledger_line'])
        assert key(local[loc])==k and local[loc]['status']=='duplicate'
        assert all(local[loc].get(tag)==value for tag,value in r.items() if tag not in ('ledger','ledger_line'))
        r=local[loc]
    q,fragment=target_key(k,r)
    if not q[2]:
        q=k[0],k[1],SPECIAL[loc]
    return q,fragment


pairs={k:[l for l in locs if local[l].get('status')=='duplicate'] for k,locs in records.items()}
pairs={k:locs for k,locs in pairs.items() if locs}
mapping={k:direct(k,v[0]) for k,v in pairs.items()}


def chase(k):
    path=[k]
    while k in pairs:
        k=mapping[k][0]
        assert k not in path
        path.append(k)
    return path


def raw(k):
    return (ROOT/'.references'/k[0]/k[2]).read_bytes()


def chunks(data):
    return re.findall(r'(?ms)^[ \t]*```([^\n]*)\n(.*?)^[ \t]*```[ \t]*$',data.decode('utf8').replace('\r',''))


def terminal(k):
    good=[p for p in records[k] if full(local[p])]
    other=[p for p in records[k] if local[p].get('status') in ('non_tutorial','non_tutorial_source_inspected')]
    assert bool(good)!=bool(other),stamp(k)
    return ('scoped_full',good) if good else ('non_tutorial',other)


def trace(term):
    # Include the indirect path, not just the last filename.
    rows=[]
    extra=[]
    copied=Counter()
    counts=Counter()
    table=defaultdict(Counter)
    forks=[]
    for k,v in sorted(pairs.items()):
        path=chase(k)
        end=path[-1]
        parent,section=mapping[k]
        assert all(direct(k,x)==(parent,section) for x in v)
        tag,evidence=terminal(end)
        status=Counter()
        for loc in v:
            r=local[loc]
            assert r.get('read_scope')
            for field in ('blob_sha','sha256','bytes'):
                if field in r and field in refs[k]:
                    assert r[field]==refs[k][field],loc
            if 'canonical_blob_sha' in r:
                assert refs[parent]['blob_sha']==r['canonical_blob_sha']
            if 'canonical_reading' in r:
                pointer=r['canonical_reading'].split('/')[-1]
                assert pointer in records[parent]
                first=local[pointer]['status']
                status[first]+=1
                if first=='partial_text_read':
                    assert local[pointer]['read_scope'] and max(r['canonical_selected'])<=770
                    assert pointer=='easy-vibe-root-72.jsonl#L1' and evidence==['easy-vibe-root-73.jsonl#L1']
                    extra.append(dict(alias=loc,original=pointer,continuation=evidence[0],selected=r['canonical_selected']))
                else:
                    assert pointer in evidence
        if k[0].endswith('/easy-vibe'):
            copied['with_pointer' if status else 'path_only']+=1
        identical=refs[k]['blob_sha']==refs[parent]['blob_sha']
        table[k[0]][tag]+=1
        table[k[0]]['same_blob' if identical else 'different_blob']+=1
        counts[tag]+=1
        if len(path)>2:
            forks.append([stamp(t) for t in path])
        item=dict(path=[stamp(t) for t in path],same_blob=identical,section=section,
            alias_lines=v,terminal=tag,terminal_lines=evidence)
        if term and term.casefold() in stamp(k).casefold():
            print(json.dumps(item,ensure_ascii=False))
        rows.append(item)
    return dict(total=len(rows),by_repository=dict(table),placement=Counter(wanted.get(k,'outside') for k in pairs),
             disposition=counts,paths_sha256=fingerprint(rows),chains=forks,
             easy_vibe=copied,continuations=extra)


def comparisons():
    code={}
    part={}
    for loc,expected in SPECIAL.items():
        k=key(local[loc])
        to,section=mapping[k]
        assert to[2]==expected and not section
        a,b=raw(k),raw(to)
        if k[2].endswith('.json'):
            doc=json.loads(a)
            words=''.join(b.decode('utf8').split())
            assert ''.join(doc['text'].split())==words
            assert ''.join(''.join(s['text'].split()) for s in doc['segments'])==words
            part['transcript']=dict(segments=len(doc['segments']),characters_without_spaces=len(words))
        if k[2].endswith('.ipynb'):
            original,=[v for v in gemma['comparisons'] if k[2]=='models/'+v['right']]
            assert original['left_sha256']==sha(b) and original['right_sha256']==sha(a)
            rows=original['cells']
            changes=[]
            texts=0
            for i,(x,y,r) in enumerate(zip(json.loads(b)['cells'],json.loads(a)['cells'],rows,strict=True)):
                assert r['cell']==i and x['cell_type']==y['cell_type']
                same=x['source']==y['source']
                assert same==r['source_exact']
                texts+=same
                xout,yout=[json.dumps(c.get('outputs',[]),ensure_ascii=False,sort_keys=True) for c in (x,y)]
                assert (xout==yout)==r['outputs_exact'] and xout.replace('Gemma3','Gemma4')==yout
                if xout!=yout:
                    changes.append(i)
            part[loc]=dict(cells=len(rows),same_source=texts,changed_outputs=changes)
        if not to[2].endswith('.md') or not k[2].endswith(('.py','.html')):
            continue
        block={'systems-batch39-self01.jsonl#L5':4,'systems-batch40-self01.jsonl#L6':4,
         'systems-batch40-self01.jsonl#L7':5,'systems-batch41-self01.jsonl#L7':8,
         'systems-batch43-self01.jsonl#L18':10,'systems-batch43-self01.jsonl#L19':11}[loc]
        lang,src=chunks(b)[block-1]
        raw_text=a.decode('utf8')
        left,right=raw_text.splitlines(),src.splitlines()
        info=dict(block=block,lang=lang,same_lines=left==right,
            opcodes=[list(row) for row in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes()
                     if row[0]!='equal'])
        if lang=='python':
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',SyntaxWarning)
                s,t=ast.parse(raw_text),ast.parse(src)
            info['same_ast']=ast.dump(s)==ast.dump(t)
            if not info['same_ast']:
                assert loc=='systems-batch39-self01.jsonl#L5'
                x,y=[next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)
              and (ast.get_docstring(n) or '').startswith('清理模型响应中的特殊')) for tree in (s,t)]
                assert x.name==y.name and ast.get_docstring(x)!=ast.get_docstring(y)
                info['different_docstring']=[x.body[0].lineno,y.body[0].lineno]
                x.body[0]=y.body[0]
                assert ast.dump(s)==ast.dump(t)
        else:
            assert lang=='html' and len(info['opcodes'])==3
        code[loc]=info
    k,=[k for k,(t,f) in mapping.items() if f=='cells-16-29']
    a=json.loads(raw(k))['cells']
    b=json.loads(raw(mapping[k][0]))['cells'][16:30]
    same_code=[]
    for i,(x,y) in enumerate(zip(a,b,strict=True)):
        assert x['cell_type']==y['cell_type']
        if x['cell_type']=='code':
            assert x['source']==y['source']
            same_code.append([i,i+16])
    part['overlap']=dict(count=len(a),same_code=same_code)
    return dict(nonpath=SPECIAL,comparisons=part,blocks=code)


def audit(term):
    assert len(refs)==15434 and len(wanted)==5016 and len(commits)==29
    assert all(k in records for k in wanted)
    assert all(not any(full(local[x]) for x in records[k]) for k in pairs)
    assert all(len({r[1] for r in refs if r[0]==repo})==1 for repo in commits)
    end={chase(k)[-1] for k in pairs}
    sources=set(pairs)|end
    assert len(pairs)==2058 and len(end)==659
    stats=trace(term)
    evidence={x:local[x] for k in sources for x in records[k] if local[x].get('status') in
           ('duplicate','full_text_read','non_tutorial','non_tutorial_source_inspected','partial_text_read','partial')}
    return sources,dict(program=sha(SELF.read_bytes()),manifest=sha((M/'datawhale-gitlinks-20261211.json').read_bytes()),
       gemma=sha((R/'systems-gemma4-reuse-audit.json').read_bytes()),evidence=fingerprint(evidence),
       aliases=sum(map(len,pairs.values())),targets=len(end),terminal_types=Counter(terminal(k)[0] for k in end),
       mapping=stats,new_full_reads=0)


def physical(sources):
    files=[]
    for k in sorted(sources):
        meta=refs[k]
        data=raw(k)
        h=sha(data)
        assert len(data)==meta['bytes'] and h==meta.get('sha256',h),stamp(k)
        assert sha1(('blob %d\0'%len(data)).encode()+data).hexdigest()==meta['blob_sha'],stamp(k)
        files.append([*k,meta['blob_sha'],h,len(data)])
    return dict(paths=len(files),bytes=sum(r[-1] for r in files),inventory=fingerprint(files),
             different_objects=len({r[-3] for r in files}),special=comparisons())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--find',help='Show the matching duplicate paths and evidence lines')
    parser.add_argument('--files',action='store_true',help='Also read the data in .references')
    parser.add_argument('--write',action='store_true',help='Create the original audit record')
    args=parser.parse_args()
    sources,report=audit(args.find)
    if args.files or args.write:
        report['physical']=physical(sources)
    if args.write:
        with REPORT.open('x',encoding='utf8',newline='\n') as out:
            json.dump(report,out,ensure_ascii=False,indent=2)
            out.write('\n')
    saved=read(REPORT)
    assert all(saved[k]==v for k,v in report.items())
    print(report['mapping']['total'],report['aliases'],report['targets'],report['mapping']['disposition'])
