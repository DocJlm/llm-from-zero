"""Audit the actual lines read against the pinned operations appendix. Never execute its samples."""
from difflib import SequenceMatcher
from hashlib import sha1, sha256
import json
import posixpath
import re
import sys

from easy_vibe_backend_map import HERE, ROOT, LANGS, MANIFEST, INDEX, kind

FOLDER = 'appendix/7-infrastructure-and-operations/'
SPECS = {
    'ci-cd': (47, 1, LANGS+['zh-tw']),
    'cloud-iam': (45, 1, LANGS+['zh-tw']),
    'cloud-platforms': (32, 1, LANGS+['zh-tw']),
    'cloud-storage-cdn': (48, 1, LANGS+['zh-tw']),
    'docker-containers': (17, 1, LANGS[1:]),
    'gateway-proxy': (46, 1, LANGS+['zh-tw']),
    'incident-response': (17, 3, LANGS[1:]),
    'infrastructure-as-code': (17, 5, LANGS[1:]),
    'kubernetes': (17, 2, LANGS[1:]),
    'linux-basics': (17, 6, LANGS+['zh-tw']),
    'load-balancing-gateway': (32, 3, LANGS+['zh-tw']),
    'monitoring-logging': (32, 2, LANGS+['zh-tw']),
}


def ledger(topic):
    return HERE/f'easy-vibe-ops-{topic}-20261210.jsonl'


def href(path, target):
    if target.startswith('https://') or target.startswith('http://'):
        return dict(external=target)
    name = 'docs'+target if target.startswith('/') else posixpath.join(posixpath.dirname(path),target)
    name = posixpath.normpath(name)
    if target.endswith('/'):
        name += '/index.md'
    elif not name.endswith('.md'):
        name += '.md'
    return dict(target=target, candidate=name, in_manifest=name in INDEX)


def source(topic,lang):
    path = f'docs/{lang}/{FOLDER}{topic}.md'
    file = INDEX[path]
    raw = (ROOT/'.references/datawhalechina/easy-vibe'/path).read_bytes()
    assert len(raw)==file['bytes'] and sha256(raw).hexdigest()==file['sha256']
    assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==file['blob_sha']
    rows = {i:t.strip() for i,t in enumerate(raw.decode().splitlines(),1) if t.strip()}
    marks, heads, fences, tags, links = [], [], [], [], []
    start = None
    for n,t in rows.items():
        if t.startswith(chr(96)*3):
            if start is None:
                start = n
            else:
                fences.append([start,n,rows[start][3:]])
                start = None
        elif start is None:
            if t.startswith(('# ','## ')):
                heads.append(n)
            if re.fullmatch(r'<[A-Z]\w+(?:\s+[^<>]*)?/>',t):
                tags.append([n,t])
            for link in re.findall(r'\]\((.*?)\)',t):
                links.append(dict(line=n,**href(path,link)))
        marks.append(('fence' if t.startswith(chr(96)*3) else 'body' if start else kind(t)))
    assert start is None and heads[0]==1
    return file,rows,marks,dict(headings=heads,fences=fences,widgets=tags,links=links)


def canonical(topic):
    batch,line,_ = SPECS[topic]
    file = HERE/f'easy-vibe-root-{batch:02d}.jsonl'
    record = json.loads(file.read_text('utf-8-sig').splitlines()[line-1])
    assert record['status']=='full_text_read' and record['knowledge_points'] and record['read_scope']
    assert all(record[k]==MANIFEST[k] for k in ('repository','commit'))
    assert record['path']==source(topic,'zh-cn')[0]['path']
    return file.relative_to(ROOT).as_posix()+f'#L{line}'


def meta(topic,lang):
    base = source(topic,'zh-cn')[0]
    item = source(topic,lang)[0]
    return dict(repository=MANIFEST['repository'],commit=MANIFEST['commit'],path=item['path'],
                bytes=item['bytes'],blob_sha=item['blob_sha'],canonical_path=base['path'],
                canonical_blob_sha=base['blob_sha'],canonical_reading=canonical(topic),status='duplicate',
                type='localized_translation',verification=ledger(topic).with_suffix('.json').relative_to(ROOT).as_posix())


def structure(topic,lang):
    _,cn,kinds,_ = source(topic,'zh-cn')
    item,rows,marks,info = source(topic,lang)
    # Structural bounds only. Repeated rows can line up in several ways.
    delta = []
    if kinds!=marks:
        seq = SequenceMatcher(None,kinds,marks,autojunk=False)
        for op,a,b,c,d in seq.get_opcodes():
            if op=='equal':
                continue
            def span(keys):
                return [keys[0],keys[-1],len(keys)] if keys else []
            delta.append([span(list(cn)[a:b]),span(list(rows)[c:d])])
    info.update(sha256=item['sha256'],last=max(rows),nonempty=len(rows),shape_changes=delta)
    return info


def verify(topic):
    path = ledger(topic)
    notes = [json.loads(s) for s in path.read_text('utf8').splitlines()]
    editions = {}
    for lang,n in zip(SPECS[topic][2],notes,strict=True):
        assert all(n[k]==v for k,v in meta(topic,lang).items())
        info = structure(topic,lang)
        rows = source(topic,lang)[1]
        seen = n['reviewed_nonempty']
        assert seen==sorted(set(seen)) and set(seen)<set(rows)
        assert set(info['headings'])<=set(seen)
        assert n['observation'] and n['observation_lines'] and set(n['observation_lines'])<=set(seen)
        assert f'{len(seen)} 个非空行' in n['read_scope']
        info['reviewed_text_sha256'] = sha256('\n'.join(rows[i] for i in seen).encode()).hexdigest()
        editions[lang] = info
    base,rows,_,layout = source(topic,'zh-cn')
    result = dict(commit=MANIFEST['commit'],canonical_reading=canonical(topic),canonical_sha256=base['sha256'],
                  canonical=dict(**layout,nonempty=len(rows)),notes_sha256=sha256(path.read_bytes()).hexdigest(),
                  editions=editions)
    raw = (json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    output = path.with_suffix('.json')
    if '--write' in sys.argv:
        output.write_bytes(raw)
    else:
        assert output.read_bytes()==raw, topic
    print(topic,len(notes),[len(n['reviewed_nonempty']) for n in notes])


if __name__=='__main__':
    assert __debug__
    args = [a for a in sys.argv[1:] if a!='--write']
    for topic in args or [t for t in SPECS if ledger(t).is_file()]:
        verify(topic)
