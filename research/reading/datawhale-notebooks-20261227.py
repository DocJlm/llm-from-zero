"""Align notebook and exercise path records on frozen snapshots, without executing them or assigning reading credit."""
import ast
import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
OUT = ROOT/'research/manifests'/(HERE.stem+'.json')
PIN = '5d8c50f7e9a79b3a886f618c66d93089470aec70'
FULL, DUP = 'full_text_read', 'duplicate'
OTHER = {'non_tutorial', 'non_tutorial_source_inspected'}


def git(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args],cwd=ROOT)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()


def frozen(path):
    data = (ROOT/path).read_bytes()
    assert data == git('show', PIN+':'+path), path
    return json.loads(data)


def sources():
    plan = frozen('research/datawhale-repos.json')
    groups = {plan['owner']+'/'+s:g for g,ls in plan['groups'].items() for s in ls}
    docs = {r:frozen('research/manifests/'+r.replace('/','--')+'.json') for r in groups}
    assert len(docs) == 29 and all(d['repository']==r and d['tree_complete'] for r,d in docs.items())
    return groups, docs


def logs(docs):
    # Address recorded lines at PIN even if a later handoff appended to a file.
    tree = git('ls-tree','-lrz',PIN,'--','research/reading')
    rows = collections.defaultdict(list)
    selected = 0
    proc = subprocess.Popen(['git','--no-replace-objects','cat-file','--batch'],cwd=ROOT,
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for entry in tree.rstrip(b'\0').split(b'\0'):
            meta, filename = entry.decode().split('\t',1)
            if not re.fullmatch(r'research/reading/[^/]+\.jsonl',filename):
                continue
            selected += 1
            mode,kind,h,n = meta.split()
            assert kind == 'blob'
            proc.stdin.write(h.encode()+b'\n')
            proc.stdin.flush()
            assert proc.stdout.readline().split() == [h.encode(),b'blob',n.encode()]
            body = proc.stdout.read(int(n))
            assert len(body)==int(n) and proc.stdout.read(1)==b'\n' and blob(body)==h
            for j,line in enumerate(body.decode('utf-8-sig').splitlines(),1):
                if not line.strip():
                    continue
                rec = json.loads(line)
                if not isinstance(rec,dict):
                    continue
                r = rec.get('repository')
                if r not in docs or rec.get('commit')!=docs[r]['commit'] or not rec.get('path'):
                    continue
                if rec.get('status') not in {FULL, DUP, *OTHER, 'partial'}:
                    continue
                rows[r,rec['path'].replace('\\','/')].append((rec,Path(filename).name,j))
    finally:
        proc.stdin.close()
        assert proc.wait()==0
    return rows, selected


def lecture(k,rows):
    records = [rec for rec in rows[k] if rec[0]['status']!='partial']
    assert records and len({rec[0]['status'] for rec in records})==1, k
    obj = records[0][0]
    assert obj.get('read_scope'), k
    if obj['status']==FULL:
        assert obj.get('observation') or all(obj.get(field) for field in
            ('knowledge_points','writing_observations','technical_caveats')), k
    return obj


def read_local(k, lookup):
    repo,path = k
    source = lookup[k]
    raw = (ROOT/'.references'/repo/path).read_bytes()
    assert len(raw)==source['bytes'] and blob(raw)==source['blob_sha'], k
    if source.get('sha256'):
        assert sha(raw)==source['sha256'], k
    return raw


def source(cell):
    return ''.join(cell['source'])


def unpack(k, raw):
    text = raw.decode('utf-8-sig')
    if k[1].endswith('/pamdla-MindEchoAgent/main.ipynb'):
        assert len(raw)==159 and not text.strip().startswith('{')
        assert len(ast.parse(text).body)==3
        return 'python', []
    if k[1].endswith('/bichchibui5-hub-EmailSmartAssistant/EmailSmartAssistant.ipynb'):
        head,i = json.JSONDecoder().raw_decode(text)
        tail = text[i:].strip()
        assert tail.startswith(',')
        extra = json.loads('['+tail[1:]+']')
        assert len(head['cells'])==7 and len(extra)==18
        return 'extra objects', head['cells']+extra
    return 'cells', json.loads(text)['cells']


def named_task(path):
    return bool(re.search(r'(?i)(homework|exercise|/hw\d|assignment|练习|作业|习题)',path)
                and path.lower().endswith(('.md','.ipynb','.py','.pdf','.rst','.md.txt','.rst.txt')))


def target(k, rec, gemma, rows, lookup):
    repo,path = k
    other = rec.get('duplicate_of') or rec.get('canonical_path') or gemma.get(path)
    assert other, k
    base = (repo,other.split('#')[0])
    assert base in lookup and base!=k, (k,base)
    status = {o['status'] for o,_,_ in rows[base]}
    assert FULL in status, (base,status)
    if rec.get('canonical_blob_sha'):
        assert rec['canonical_blob_sha']==lookup[base]['blob_sha']
    return base, other


def inventory():
    groups, docs = sources()
    lookup = {(r,f['path']):f for r,d in docs.items() for f in d['files']}
    rows, nlogs = logs(docs)
    report = {r:dict(group=g, commit=docs[r]['commit'], files=[]) for r,g in groups.items()}
    mapping = frozen('research/reading/systems-gemma4-reuse-audit.json')['comparisons']
    gemma = {'models/'+o['right']:'models/'+o['left'] for o in mapping}
    alltypes = collections.Counter()
    allstatus = collections.Counter()
    taskstatus = collections.Counter()
    formats = collections.Counter()
    overlap = 0
    total = 0
    for k, f in sorted(lookup.items()):
        repo,path = k
        book = path.lower().endswith('.ipynb')
        task = named_task(path)
        if not (book or task):
            continue
        raw = read_local(k,lookup)
        obj = lecture(k,rows)
        status = obj['status']
        marks = []
        for item,filename,line in rows[k]:
            if item.get('blob_sha'):
                assert item['blob_sha']==f['blob_sha'], k
            if item.get('sha256'):
                assert item['sha256']==sha(raw), k
            marks.append([filename,line,item['status']])
        row = dict(path=path, sha256=sha(raw), status=status, namedTask=task, notes=marks)
        if status==DUP:
            base,other = target(k,obj,gemma,rows,lookup)
            row['referTo'] = other
            twin = read_local(base,lookup)
            row['sameBytes'] = raw == twin
            if book and base[1].endswith('.ipynb'):
                left = unpack(k,raw)[1]
                right = unpack(base,twin)[1]
                if other.endswith('#cells-16-29'):
                    assert len(left)==14
                    right=right[16:30]
                row['sameCellSources'] = [(c['cell_type'],source(c)) for c in left]==[
                    (c['cell_type'],source(c)) for c in right]
        if task:
            taskstatus[status] += 1
        if task and book:
            overlap += 1
        if book:
            total += len(raw)
            allstatus[status] += 1
            fmt,cells = unpack(k,raw)
            types = collections.Counter(c['cell_type'] for c in cells)
            assert set(types) <= {'markdown','code','raw'}
            assert all(isinstance(source(c),str) for c in cells)
            alltypes.update(types)
            formats[fmt] += 1
            row.update(format=fmt, cells=dict(types))
            if '_Reserved_' in path:
                if '/72_Reserved_' in path:
                    assert '多模型部署对比项目' in source(cells[0]) and status==FULL
                else:
                    assert status=='non_tutorial' and '预留' in source(cells[0])
        report[repo]['files'].append(row)
    return dict(commit=PIN, script=sha(HERE.read_bytes()), logFiles=nlogs, assignedNewReading=False,
                notebooks=dict(status=dict(allstatus), formats=dict(formats), cells=dict(alltypes), bytes=total),
                namedTasks=dict(status=dict(taskstatus), overlap=overlap), sources=report)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result = inventory()
    print(result['logFiles'], result['notebooks'], result['namedTasks'])
    if OUT.is_file():
        assert result==json.loads(OUT.read_bytes())
    else:
        with OUT.open('x', encoding='utf8', newline='\n') as stream:
            json.dump(result,stream,ensure_ascii=False,indent=1)
            stream.write('\n')
