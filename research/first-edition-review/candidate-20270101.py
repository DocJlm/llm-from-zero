"""Check selected publication evidence against the actual screened Git snapshot."""
from collections import Counter
from hashlib import sha1,sha256
from importlib import import_module
from pathlib import Path
import json
import re
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
source=import_module('reader-transfer-20270101-source')
git=source.git
OUT=SELF.with_suffix('.json')
THEME='docs/.vitepress/theme/'
MANIFEST='research/manifests/datawhalechina--easy-vibe.json'


def hash_bytes(b):return sha256(b).hexdigest()


def snapshot(repo,tip):
    entries=source.edition.run.p.step.files(repo,tip)
    assert len(entries)==128129
    table=json.loads(git(repo,'show',tip+':research/easy-vibe-import.json'))
    head=['package.json','docs/zh-cn/index.md','docs/zh-cn/resources/memory-ledger.md',
          'LICENSE.md','THIRD_PARTY_NOTICES.md',THEME+'index.js','research/easy-vibe-import.json',MANIFEST]
    head+=sorted({f['destination'] for f in table['files']})
    notices=[k for k in entries if k.startswith('docs/public/notices/') and k.endswith('.txt')]
    courses=[k for k in entries if re.fullmatch('docs/zh-cn/course/[^/]+/[^/]+[.]md',k)]
    assert len(courses)==180 and len(notices)==9
    paths=sorted(set(head+notices+courses))
    data=git(repo,'cat-file','--batch',data=''.join(entries[k][1]+'\n' for k in paths).encode())
    pos,files=0,{}
    for path in paths:
        line=data.index(b'\n',pos)
        key,typ,size=data[pos:line].decode().split()
        assert key==entries[path][1] and typ=='blob'
        pos=line+1
        content=data[pos:pos+int(size)]
        assert sha1(b'blob '+size.encode()+b'\0'+content).hexdigest()==key
        pos+=len(content)
        assert data[pos]==10
        pos+=1
        files[path]=content
    assert pos==len(data)
    return files,courses,notices


def compare(repo,tip):
    files,courses,notices=snapshot(repo,tip)
    def text(path):return files[path].decode('utf-8-sig')
    def require(path,*tokens):assert all(v in text(path) for v in tokens),path
    note=read(source.segments.RECEIPT)
    assert note['build']['source']==tip and note['served']['source']==tip and note['released']
    table=json.loads(files['research/easy-vibe-import.json'])
    manifest=json.loads(files[MANIFEST])
    items={f['path']:f for f in manifest['files']}
    assert table['commit']==manifest['commit']=='130e9b75b28b524e8cc74e615fd9733a4e2b330d'
    assert table['repository']=='https://github.com/'+manifest['repository']
    upstream=ROOT/'.references'/manifest['repository']
    def original(p):
        raw=(upstream/p).read_bytes()
        assert len(raw)==items[p]['bytes']
        assert sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==items[p]['blob_sha']
        return raw
    assert json.loads(original('package.json'))['license']==table['license']=='CC-BY-NC-SA-4.0'
    assert b'creativecommons.org/licenses/by-nc-sa/4.0/' in original('README.md')
    rows=[]
    for f in table['files']:
        old=original(f['source'])
        assert hash_bytes(old)==f['original_sha256']
        new=files[f['destination']]
        rows.append(dict(source=f['source'],reader=f['destination'],initial=hash_bytes(old),
                         current=hash_bytes(new),same=(old==new)))
    assert len(rows)==9 and sum(r['same'] for r in rows)==4
    assert len(set(r['reader'] for r in rows))==8
    for before,after in (('LICENSE.md','BOOK-LICENSE.txt'),('THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.txt')):
        assert files[before]==files['docs/public/notices/'+after]
    require('THIRD_PARTY_NOTICES.md',table['commit'],table['repository'],'CC BY-NC-SA 4.0','LearningHome.vue')
    require('LICENSE.md','CC BY-NC-SA 4.0','THIRD_PARTY_NOTICES.md')
    for key,value in note['pages']['credits'].items():
        if key.startswith('notices/'):assert hash_bytes(files['docs/public/'+key])==value
    package=json.loads(files['package.json'])
    deps={**package['dependencies'],**package['devDependencies']}
    assert {'vue','vitepress','katex'}<=deps.keys()
    require(THEME+'index.js','vitepress/theme','Layout.vue','Layout,','./upstream.css',
            'LearningHome.vue','ChapterIntroduction.vue','katex/dist/katex.min.css')
    require('docs/zh-cn/index.md','<LearningHome')
    require(THEME+'Layout.vue','./components/ReadingProgress.vue','<ReadingProgress')
    require(THEME+'components/ReadingProgress.vue','../utils/readingBookmark.js')
    require(THEME+'components/ChapterIntroduction.vue','../composables/useI18n.js','../locales/chapter-introduction/index.js')
    require('docs/zh-cn/resources/memory-ledger.md','CPU','单卡','多卡','KV cache','LoRA','ZeRO')
    seen={}
    for key in courses:
        pre=text(key).split('---',2)[1]
        number=int(re.search(r'^order: (\d+)\s*$',pre,re.M)[1])
        assert int(key.split('/')[3].split('-')[0])==number//100
        assert number not in seen
        seen[number]=key
    visits={}
    for w in (320,1280):
        records=[note['browser'][f'courses-{w}-{i}']['visits'] for i in range(4)]
        assert all(not group['errors'] for group in records)
        rows1=[row for group in records for row in group['visits']]
        assert all(row[1]==w for row in rows1)
        assert Counter(row[0] for row in rows1)==Counter(seen.keys())
        visits[str(w)]=len(rows1)
    groups=note['routes']['groups']
    assert {str(k):v for k,v in Counter(n//100 for n in seen).items()}=={k:r['lessons'] for k,r in groups.items()}
    assert sum(g['goals'] for g in groups.values())==note['coverage']['review']['goals']==906
    controls=[]
    for name in ('library','existing','memory'):
        item=note['browser'][name]['visits']
        assert not item['errors'] and sorted(v['width'] for v in item['controls'])==[320,1280]
        for row in item['controls']:
            assert row['heading']==row['returned'] and row['initial']==row['restored'] and row['removed']
            controls.append([name,row['width']])
    return dict(program=digest(SELF),evidence=digest(source.segments.RECEIPT),reader=tip,table=table['commit'],
                inspected=len(files),hashes={p:hash_bytes(files[p]) for p in sorted(files) if p not in courses},
                imports=rows,lessons=len(seen),courses=hash_bytes(json.dumps(
                [[n,p,hash_bytes(files[p])] for n,p in sorted(seen.items())],ensure_ascii=False).encode()),
                groups=groups,visits=visits,samples=controls,
                directIntroductions=sum('<ChapterIntroduction' in text(path) for path in courses),online=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    source.edition.run.h.b.repo.last.shell()
    work=Path(sys.argv[1]).resolve(strict=True)
    repo,plan,_=source.verify(work)
    result=compare(repo,plan['reader'])
    if not OUT.exists():write(OUT,result)
    assert result==read(OUT)
    print('verified',result['inspected'],result['lessons'],result['visits'],result['directIntroductions'])
