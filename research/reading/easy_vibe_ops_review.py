"""Check appendix reading notes against the pinned files, without executing them."""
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


SEVEN = [l for l in LANGS if l not in ('en','fr-fr')]+['zh-tw']
AI = {
    'ai-agents': ('-03', 2, LANGS+['zh-tw']),
    'ai-capability-dictionary': ('-dictionary', 1, LANGS),
    'ai-history': ('-03', 6, LANGS+['zh-tw']),
    'ai-native-app-design': ('-02', 2, SEVEN),
    'ai-protocols': ('-02', 4, LANGS+['zh-tw']),
    'context-engineering': ('-03', 1, SEVEN),
    'llm-principles': ('', 2, SEVEN),
    'multimodal-models': ('-03', 5, SEVEN),
    'neural-networks': ('', 4, SEVEN),
    'prompt-engineering': ('-02', 3, LANGS+['zh-tw']),
}
assert SPECS.keys().isdisjoint(AI)
SPECS.update(AI)

SIX = [lang for lang in LANGS if lang not in ('en','fr-fr')]
ENGINEERING = {
    'code-quality-refactoring': ('-08', 1, SIX),
    'design-patterns': ('-08', 2, SIX),
    'security-thinking': ('-07', 3, SIX),
}
assert SPECS.keys().isdisjoint(ENGINEERING)
SPECS.update(ENGINEERING)


def ledger(topic):
    if topic in ENGINEERING:
        return HERE/f'easy-vibe-engineering-{topic}-20261210.jsonl'
    if topic in AI:
        return HERE/f'easy-vibe-ai-{topic}-20261210.jsonl'
    return HERE/f'easy-vibe-ops-{topic}-20261210.jsonl'


def href(path, target):
    if target.startswith('https://') or target.startswith('http://'):
        return dict(external=target)
    name = 'docs'+target if target.startswith('/') else posixpath.join(posixpath.dirname(path),target)
    name = posixpath.normpath(name)
    if '/8-artificial-intelligence/' in path and posixpath.splitext(name)[1]:
        return dict(target=target, candidate=name, in_manifest=name in INDEX)
    if target.endswith('/'):
        name += '/index.md'
    elif not name.endswith('.md'):
        name += '.md'
    return dict(target=target, candidate=name, in_manifest=name in INDEX)


def source(topic,lang):
    section = 'appendix/8-artificial-intelligence/' if topic in AI else FOLDER
    if topic in ENGINEERING:
        section = 'appendix/9-engineering-excellence/'
    path = f'docs/{lang}/{section}{topic}.md'
    file = INDEX[path]
    raw = (ROOT/'.references/datawhalechina/easy-vibe'/path).read_bytes()
    assert len(raw)==file['bytes'] and sha256(raw).hexdigest()==file['sha256']
    assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==file['blob_sha']
    rows = {i:t.strip() for i,t in enumerate(raw.decode().splitlines(),1) if t.strip()}
    marks, heads, fences, tags, links = [], [], [], [], []
    start = None
    for n,t in rows.items():
        width = len(t)-len(t.lstrip(chr(96)))
        boundary = width>=3 and (start is None or (width>=opening and not t[width:].strip()))
        if boundary:
            if start is None:
                start,opening = n,width
            else:
                fences.append([start,n,rows[start][opening:]])
                start = None
        elif start is None:
            if t.startswith(('# ','## ')):
                heads.append(n)
            if re.fullmatch(r'<[A-Z]\w+(?:\s+[^<>]*)?/>',t):
                tags.append([n,t])
            for link in re.findall(r'\]\((.*?)\)',t):
                links.append(dict(line=n,**href(path,link)))
        marks.append('fence' if boundary else 'body' if start else kind(t))
    assert start is None
    if topic=='ai-history':
        assert rows[1]==rows[4]=='---' and rows[heads[0]].startswith('# ') and heads[0] in (6,7)
    else:
        assert heads[0]==1
    return file,rows,marks,dict(headings=heads,fences=fences,widgets=tags,links=links)


def canonical(topic):
    batch,line,_ = SPECS[topic]
    suffix = batch if isinstance(batch,str) else f'-{batch:02d}'
    file = HERE/f'easy-vibe-root{suffix}.jsonl'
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
    if topic=='ai-capability-dictionary':
        # The heading hierarchy has been dropped in some editions. Check order
        # of shared acronyms and mixed-case labels independently of headings.
        def terms(body):
            return [(n,w) for n,s in body.items() for w in re.findall('[A-Za-z][A-Za-z0-9-]*',s)
                    if len(w)>2 and (w.isupper() or any(c.isupper() or c.isdigit() for c in w[1:]))]
        left,right=terms(cn),terms(rows)
        seq=SequenceMatcher(None,[s for _,s in left],[s for _,s in right],autojunk=False)
        pairs=[(left[i+k][0],right[j+k][0]) for i,j,size in seq.get_matching_blocks() for k in range(size)]
        info['term_alignment']=dict(source=len(left),target=len(right),matched=len(pairs),
                                    ranges=[[pairs[i],pairs[min(i+99,len(pairs)-1)]] for i in range(0,len(pairs),100)],
                                    pairs_sha256=sha256(json.dumps(pairs).encode()).hexdigest())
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
