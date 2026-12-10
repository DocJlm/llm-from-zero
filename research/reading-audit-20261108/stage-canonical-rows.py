"""Find prior Chinese reading notes for the pending easy-vibe routes in one committed queue."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
QUEUE = HERE.relative_to(ROOT).as_posix()+'/text-queue.json'
MANIFEST = 'research/manifests/datawhalechina--easy-vibe.json'


def git(*args, data=None):
    return subprocess.check_output(['git',*args],cwd=ROOT,input=data)


def load(rev,path):
    return json.loads(git('show',rev+':'+path))


def make(version):
    rev=git('rev-parse',version+'^{commit}').decode().strip()
    q,manifest=load(rev,QUEUE),load(rev,MANIFEST)
    idx={u['path']:u for u in manifest['files']}
    groups=defaultdict(list)
    for u in q['pending']:
        assert (u['repo'],u['commit'])==(manifest['repository'],manifest['commit'])
        path=u['path']
        assert u['blob']==idx[path]['blob_sha'] and u['bytes']==idx[path]['bytes']
        docs,lang,stage,rest=path.split('/',3)
        assert docs=='docs' and lang!='zh-cn' and stage in ('stage-1','stage-2','stage-3')
        groups['docs/zh-cn/'+stage+'/'+rest].append(lang)
    files=[]
    for row in git('ls-tree','-r','-z',rev,'--','research/reading').split(b'\0'):
        if row:
            head,name=row.split(b'\t',1)
            path=name.decode()
            if path.startswith('research/reading/easy-vibe') and path.endswith('.jsonl'):
                files.append((path,head.split()[-1]))
    batch=BytesIO(git('cat-file','--batch',data=b''.join(obj+b'\n' for _,obj in files)))
    evidence=defaultdict(list)
    for path,obj in files:
        actual,kind,size=batch.readline().split()
        assert actual==obj and kind==b'blob'
        lines=batch.read(int(size)).decode('utf-8-sig').splitlines()
        assert batch.read(1)==b'\n'
        for n,line in enumerate(lines,1):
            note=json.loads(line)
            key=note.get('path')
            if key in groups and note.get('commit')==manifest['commit'] and note.get('repository')==manifest['repository']:
                evidence[key].append(dict(path=path,line=n,status=note.get('status'),
                                          scoped=bool(note.get('read_scope') and note.get('knowledge_points')),
                                          row_sha256=sha256(line.encode()).hexdigest()))
    assert batch.read()==b''
    counts=Counter()
    rows=[]
    for key,langs in sorted(groups.items()):
        counts[key.split('/')[2]]+=len(langs)
        row=evidence[key]
        assert any(r['status']=='full_text_read' and r['scoped'] for r in row),key
        zh=idx[key]['blob_sha']
        identical=[l for l in langs if idx[key.replace('/zh-cn/',f'/{l}/',1)]['blob_sha']==zh]
        rows.append(dict(canonical=key,canonical_blob=zh,locales=sorted(langs),same_blob=identical,evidence=row))
    return dict(queue_revision=rev,queue_blob=git('rev-parse',rev+':'+QUEUE).decode().strip(),
                manifest_blob=git('rev-parse',rev+':'+MANIFEST).decode().strip(),source_commit=manifest['commit'],
                paths=sum(counts.values()),by_stage=dict(counts),routes=len(rows),rows=rows,new_reading_credit=0,
                scope='固定队列与固定台账按简中同名路径匹配。只提供已读原文的位置，不确认译文内容、练习完整性或资料仍适用。')


if __name__=='__main__':
    assert __debug__
    out=Path(__file__).with_suffix('.json')
    if len(sys.argv)==3 and sys.argv[1]=='--write':
        result=make(sys.argv[2])
        out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert len(sys.argv)==1
        saved=json.loads(out.read_bytes())
        result=make(saved['queue_revision'])
        assert saved==result
    print(result['paths'],result['routes'],result['by_stage'],sum(len(r['same_blob']) for r in result['rows']))
