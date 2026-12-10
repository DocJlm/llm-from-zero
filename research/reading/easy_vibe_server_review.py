"""Verify manual notes against the frozen easy-vibe snapshot. No upstream code is run."""
import json
import re
import sys
from hashlib import sha256
from easy_vibe_backend_map import HERE, ROOT, LANGS, MANIFEST, INDEX, source, kind

# Canonical full reading file, line and the translated editions still to map at 426476b78.
SPECS = {
    'client-languages': (18, 2, LANGS),
    'cross-platform': (18, 3, LANGS),
    'domain-specific-languages': (39, 1, LANGS),
    'http-protocol': (10, 5, LANGS[4:]),
    'message-queues': (38, 1, LANGS),
    'request-journey': (12, 2, LANGS[1:]),
    'serialization': (12, 3, LANGS[4:]),
    'web-frameworks': (40, 1, LANGS),
    'caching': (43, 1, LANGS),
    # Pending keys for the data and system design appendices at c104e00ae.
    '5-data/data-governance': (9, 2, LANGS[1:]),
    '5-data/data-tracking': (21, 3, LANGS+['zh-tw']),
    '5-data/data-visualization': (18, 5, LANGS+['zh-tw']),
    '5-data/database-fundamentals': (44, 1, LANGS+['zh-tw']),
    '6-architecture-and-system-design/distributed-systems': (13, 3, LANGS+['zh-tw']),
    '6-architecture-and-system-design/high-availability': (13, 4, LANGS[1:]),
    '6-architecture-and-system-design/monolith-to-microservices': (13, 5, LANGS[1:]),
    '6-architecture-and-system-design/system-design-methodology': (13, 6, LANGS[1:]),
}


def ledger(topic):
    if '/' in topic:
        return HERE/f"easy-vibe-{topic.split('/')[-1]}-20261210.jsonl"
    return HERE/f'easy-vibe-server-{topic}-20261210.jsonl'


def canonical(topic):
    batch, line, _ = SPECS[topic]
    path = HERE/f'easy-vibe-root-{batch:02d}.jsonl'
    note = json.loads(path.read_text('utf-8-sig').splitlines()[line-1])
    record = source(topic,'zh-cn')[0]
    assert all(note[k]==MANIFEST[k] for k in ('repository','commit'))
    assert note['path']==record['path'] and note['status']=='full_text_read'
    assert note['read_scope'] and note['knowledge_points']
    return record, path.relative_to(ROOT).as_posix()+f'#L{line}'


def meta(topic,lang):
    base, reading = canonical(topic)
    rec = source(topic,lang)[0]
    return dict(repository=MANIFEST['repository'],commit=MANIFEST['commit'],path=rec['path'],
                bytes=rec['bytes'],blob_sha=rec['blob_sha'],canonical_path=base['path'],
                canonical_blob_sha=base['blob_sha'],canonical_reading=reading,status='duplicate',
                type='localized_translation',verification=ledger(topic).with_suffix('.json').relative_to(ROOT).as_posix())


def align(topic,lang):
    _, _, blocks, prose, tags, urls, local = source(topic,'zh-cn')
    rec, rows, trans, other, widgets, links, relatives = source(topic,lang)
    assert list(tags.values())==list(widgets.values()) and local==relatives
    def target(url):
        return re.sub(r'^https://developer\.mozilla\.org/(zh-CN|de|es|fr|ja|ko)/docs/Web/HTTP$',
                      'MDN/HTTP',url)
    assert list(map(target,urls))==list(map(target,links))
    exceptions = []
    if (topic,lang)==('client-languages','ko-kr'):
        assert dict(prose)[3].startswith('::: tip') and dict(other)[3]==':::'
        prose = [r for r in prose if r[0]!=3]
        exceptions.append(dict(cn=[3],target=[],reason='missing opening container'))
    if (topic,lang)==('message-queues','fr-fr'):
        assert dict(prose)[53]=='**餐厅叫号系统**' and 'tickets' in dict(other)[53]
        prose = [r for r in prose if r[0]!=53]
        exceptions.append(dict(cn=[51,53],target=[53],reason='analogy title merged into heading'))
    mapping, numbers, headings = [], [], []
    for (i,s),(j,t) in zip(prose,other,strict=True):
        assert kind(s)==kind(t), (topic,lang,i,j,s,t)
        mapping.append([i,j])
        if re.findall(r'\d+',s)!=re.findall(r'\d+',t): numbers.append(j)
        if s.startswith('## '): headings.append(j)
    fences = []
    for (a,b,label,src),(c,d,langtag,dst) in zip(blocks,trans,strict=True):
        assert label==langtag, (topic,lang,a,c)
        changed = ([j for j,t in dst] if len(src)!=len(dst) else
                   [j for (i,s),(j,t) in zip(src,dst,strict=True) if s!=t])
        fences.append(dict(cn=[a,b,len(src)],target=[c,d,len(dst)],label=label,changes_or_reflow=changed))
    tokens = lambda s:set(re.findall('[A-Za-z][A-Za-z0-9]*',s.lower()))
    shared = [[i,j,len(tokens(s)&tokens(t))] for (i,s),(j,t) in zip(prose,other,strict=True)
              if tokens(s)&tokens(t)]
    return dict(path=rec['path'],sha256=rec['sha256'],last=rows[-1][0],nonempty=len(rows),
                outside=len(other),exceptions=exceptions,shared_ascii_positions=len(shared),
                alignment_sha256=sha256(json.dumps(mapping).encode()).hexdigest(),
                headings=headings,numeric_changes=numbers,widgets=widgets,links=links,fences=fences), mapping, rows


def inspected(topic,lang,scope,observation):
    info,pairs,rows = align(topic,lang)
    available = dict(rows).keys()
    assert observation and set(observation)<=available
    if scope['mode']=='full':
        assert lang=='en'
        seen = set(available)
    else:
        assert scope['mode']=='selected'
        mapping = dict(pairs)
        seen = {mapping[i] for i in scope['cn_sample']}
        if scope['headings']: seen.update(info['headings'])
        if scope['numeric_changes']: seen.update(info['numeric_changes'])
        if scope.get('fence_bodies'):
            for _,_,_,body in source(topic,lang)[2]:
                seen.update(n for n,t in body)
        if scope['fence_changes']:
            for fence in info['fences']: seen.update(fence['changes_or_reflow'])
        seen.update(scope['additional'])
        assert seen<available and set(observation)<=seen, (topic,lang,set(observation)-seen)
    info['reviewed_nonempty'] = sorted(seen)
    return info


def verify(topic):
    path = ledger(topic)
    base, reading = canonical(topic)
    notes = [json.loads(line) for line in path.read_text('utf8').splitlines()]
    editions = {}
    for lang,n in zip(SPECS[topic][2],notes,strict=True):
        assert all(n[k]==v for k,v in meta(topic,lang).items())
        assert n['observation'] and n['observation_lines']
        info = inspected(topic,lang,n['selection'],n['observation_lines'])
        assert f"{len(info['reviewed_nonempty'])} 个非空行" in n['read_scope']
        editions[lang] = info
    result = dict(commit=MANIFEST['commit'],canonical_reading=reading,canonical_sha256=base['sha256'],
                  notes_sha256=sha256(path.read_bytes()).hexdigest(),editions=editions)
    raw = (json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    output = path.with_suffix('.json')
    if '--write' in sys.argv:
        output.write_bytes(raw)
    else:
        assert output.read_bytes()==raw, topic
    print(topic,len(notes),[len(r['reviewed_nonempty']) for r in editions.values()])


if __name__=='__main__':
    assert __debug__
    args = [a for a in sys.argv[1:] if a!='--write']
    for item in args or [t for t in SPECS if ledger(t).is_file()]:
        verify(item)
