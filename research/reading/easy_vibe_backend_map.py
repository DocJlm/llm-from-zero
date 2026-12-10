"""Check fixed appendix mappings. Reading itself is recorded in JSONL."""
from hashlib import sha1, sha256
import json
import re
from easy_vibe_locales import HERE, ROOT, save

LANGS = ['en', 'de-de', 'es-es', 'fr-fr', 'ja-jp', 'ko-kr', 'ar-sa', 'vi-vn']
TOPICS = [
    ('backend-languages', 49, 'languages',
     {3,49,151,190,286,409,515,558,656,669,736,784,906,1014,1374,1430,1432,1784,1818},
     {366,580,856,921,985,1046,1108}),
    ('backend-layered-architecture', 41, 'layers',
     {3,45,81,133,158,189,207,210,249,271,307,349,391,413,443,444,445,446,447,544,556,641,665,685,713,751,759,760,785},
     {19,28,472}),
    ('backend-project-architecture', 42, 'project',
     {4,17,18,19,33,35,36,309,672,729,735,745,751,906,907,908,909,910,933,934}, set()),
]
MANIFEST = json.loads((HERE.parent/'manifests/datawhalechina--easy-vibe.json').read_bytes())
INDEX = {r['path']:r for r in MANIFEST['files']}


def source(topic, lang):
    chapter = topic if '/' in topic else '4-server-and-backend/'+topic
    path = f'docs/{lang}/appendix/{chapter}.md'
    rec = INDEX[path]
    raw = (ROOT/'.references/datawhalechina/easy-vibe'/path).read_bytes()
    assert len(raw)==rec['bytes'] and sha256(raw).hexdigest()==rec['sha256']
    assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==rec['blob_sha']
    rows = [(i,s.strip()) for i,s in enumerate(raw.decode('utf8').splitlines(),1) if s.strip()]
    blocks, outside, current = [], [], None
    for n,s in rows:
        if s.startswith(chr(96)*3):
            if current is None:
                start, label, current = n, s[3:], []
            else:
                blocks.append((start, n, label, current))
                current = None
        elif current is None:
            outside.append((n,s))
        else:
            current.append((n,s))
    assert current is None
    widgets = {i:s for i,s in outside if re.fullmatch(r'<[A-Z]\w+(?:\s+[^<>]*)?/>',s)}
    urls = [u for i,s in outside for u in re.findall(r'\]\((.*?)\)',s)]
    external = [u for u in urls if u.startswith('http')]
    local = ['docs'+u+'.md' if u.startswith('/') else path.rsplit('/',1)[0]+'/'+u.removeprefix('./')
             for u in urls if not u.startswith('http')]
    assert all(u in INDEX for u in local)
    return rec, rows, blocks, outside, widgets, external, local


def kind(t):
    if t.startswith('#'): return 'h'+str(len(t)-len(t.lstrip('#')))
    if t.startswith('|'): return 'table'+str(t.count('|'))
    if t.startswith('<'): return 'html'
    if t.startswith(':::'): return 'container'
    if t.startswith('---'): return 'rule'
    if t.startswith('- '): return 'bullet'
    if re.match(r'^\d+\.',t): return 'ordered'
    return 'prose'


def check_change(n, a, b, label, messages):
    # Only the explicitly inspected message slots may vary outside comments.
    if n in messages:
        q = "'" if n in (366,1108) else '"'
        start = a.rindex(q,0,a.rindex(q))
        prefix, suffix = a[:start], a[a.rindex(q)+1:]
        assert b.startswith(prefix+q) and b.endswith(q+suffix), (n,a,b)
        literal = b[len(prefix):len(b)-len(suffix) if suffix else None]
        assert re.fullmatch(q+r'(?:\\.|[^\\'+q+'])*'+q,literal), (n,literal)
        if n==28: assert literal.count('{}')==1
    else:
        comment = '#' if label in ('ruby','python') else '//'
        assert comment in a and comment in b and a.partition(comment)[0]==b.partition(comment)[0], (n,a,b)


def map_edition(k, lang, observation):
    topic, root_id, slug, sample, messages = TOPICS[k]
    base, _, blocks, prose, tags, urls, links = source(topic,'zh-cn')
    rec, rows, fences, outside, widgets, external, local = source(topic,lang)
    assert list(tags.values())==list(widgets.values()) and urls==external and len(links)==len(local)
    actual = len(outside)
    if lang=='vi-vn' and k==0:
        j = next(i for i,(n,t) in enumerate(outside) if n==1209)
        t = outside[j][1]
        assert t.startswith('---## 6.2') and [n for n,s in prose[j:j+2]]==[1216,1218]
        outside[j:j+1] = [(1209,'---'),(1209,t[3:])]
    selected, alignment, numbers = set(observation), [], []
    assert sample <= dict(prose).keys()
    for (i,s),(j,t) in zip(prose,outside,strict=True):
        assert kind(s)==kind(t), (lang,i,j,s,t)
        alignment.append([i,j])
        if re.findall(r'\d+',s)!=re.findall(r'\d+',t):
            numbers.append(j)
        if i in sample or s.startswith('## '): selected.add(j)
    selected.update(numbers)
    details = []
    for (a,b,name,u),(c,d,label,v) in zip(blocks,fences,strict=True):
        assert name==label
        diagram = name in ('','text')
        if len(u)!=len(v):
            assert diagram
            changed = [i for i,t in v]
        else:
            changed = []
            for (n,s),(j,t) in zip(u,v,strict=True):
                if s==t: continue
                if not diagram: check_change(n,s,t,label,messages)
                changed.append(j)
        if slug=='project' and diagram and a!=892:
            # Directory tree annotations were aligned mechanically. The ledger
            # counts only explicitly sampled tree rows, even if a label changed.
            for (i,s),(j,t) in zip(u,v,strict=True):
                assert s.partition('#')[:2]==t.partition('#')[:2]
        else:
            selected.update([i for i,t in v] if k==0 and diagram else changed)
        details.append(dict(cn=[a,b,len(u)],edition=[c,d,len(v)],label=name,
                            changed_or_reflowed=changed))
    if lang=='en': selected = set(dict(rows))
    assert selected <= dict(rows).keys()
    return dict(path=rec['path'],sha256=rec['sha256'],last=rows[-1][0],nonempty=len(rows),
                outside=actual,aligned=len(alignment),pairs_sha256=sha256(json.dumps(alignment).encode()).hexdigest(),
                numeric_changes=numbers,widgets=widgets,external_targets=len(external),local_targets=local,
                fences=details,reviewed_nonempty=sorted(selected))


def verify(k):
    topic, root_id, slug, sample, messages = TOPICS[k]
    note = HERE/f'easy-vibe-backend-{slug}-20261210.jsonl'
    original = HERE/f'easy-vibe-root-{root_id}.jsonl'
    cn = json.loads(original.read_text('utf-8-sig').splitlines()[0])
    base = source(topic,'zh-cn')[0]
    assert cn['path']==base['path'] and cn['status']=='full_text_read' and cn['knowledge_points']
    notes = [json.loads(s) for s in note.read_text('utf8').splitlines()]
    editions = {}
    for lang,n in zip(LANGS,notes,strict=True):
        assert all(n[key]==cn[key]==MANIFEST[key] for key in ('repository','commit'))
        assert n['status']=='duplicate' and n['type']=='localized_translation'
        assert n['canonical_reading']==original.relative_to(ROOT).as_posix()+'#L1'
        assert all(n['canonical_'+key]==base[key] for key in ('path','blob_sha'))
        assert n['observation'] and n['observation_lines']
        info = map_edition(k,lang,n['observation_lines'])
        assert all(n[key]==INDEX[info['path']][key] for key in ('path','bytes','blob_sha'))
        assert n['verification']==note.with_suffix('.json').relative_to(ROOT).as_posix()
        assert str(len(info['reviewed_nonempty']))+' 个非空行' in n['read_scope']
        editions[lang] = info
    save(note,dict(commit=cn['commit'],canonical_sha256=base['sha256'],sample_cn=sorted(sample),
                   notes_sha256=sha256(note.read_bytes()).hexdigest(),editions=editions))


if __name__=='__main__':
    assert __debug__
    for k in range(len(TOPICS)): verify(k)
