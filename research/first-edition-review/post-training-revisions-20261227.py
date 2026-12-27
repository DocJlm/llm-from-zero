"""Check three pinned files and the saved Hunyuan announcement. Keep only hashes and findings."""
from hashlib import sha1,sha256
from pathlib import Path
import json
import subprocess

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
CLAUDE='6ac324c75ae4c1e52c222b0a4c7ad10a2269a6f6'
SOURCE='repos/anthropics/claude-constitution/contents'
HUNYUAN='docs/public/labs/147-state-budget/references/lineage-review.json'


def sha(data):
    return sha256(data).hexdigest()


def check():
    rows=json.loads(subprocess.check_output(['gh','api',SOURCE+'?ref='+CLAUDE]))
    official={}
    for item in rows:
        path=item['path']
        if path not in ('20260120-constitution.md','20261221-constitution.md','CHANGELOG.md'):
            continue
        raw=subprocess.check_output(['gh','api',SOURCE+'/'+path+'?ref='+CLAUDE,
                                     '-H','Accept: application/vnd.github.raw+json'])
        assert len(raw)==item['size']
        assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['sha']
        lines=raw.decode().splitlines()
        consulted=[]
        if path=='CHANGELOG.md':
            assert '~~and grading~~' in lines[24] and '~~stories and~~' in lines[25]
            consulted=[25,26]
        if path=='20261221-constitution.md':
            assert 'generating training data' in lines[76]
            assert 'Our approach to training Claude' in lines[431]
            assert 'predicting whole documents' in lines[435]
            assert 'conversations and agentic tasks' in lines[436]
            assert 'reinforcement learning' in lines[437]
            consulted=[77,432,436,437,438]
        official[path]=dict(oid=item['sha'],sha256=sha(raw),bytes=len(raw),checkedLines=consulted)
    assert len(official)==3
    prior=json.loads((ROOT/HUNYUAN).read_bytes())
    def find(node):
        if isinstance(node,list):
            for row in node:yield from find(row)
        if isinstance(node,dict):
            if node.get('when')=='2026-06-22' and node.get('old_platform_full_shutdown'):
                yield node
            for sub in node.values():yield from find(sub)
    event,=find(prior)
    assert event['old_platform_full_shutdown']=='2026-09-30'
    saved=event['evidence']
    path=ROOT/saved['path']
    assert path.relative_to(ROOT).as_posix()=='.references/hunyuan-turbos-primary-v1/official/retirement.decoded.html'
    raw=path.read_bytes()
    assert len(raw)==saved['bytes']==333911 and sha(raw)==saved['sha256']
    text=path.with_suffix('.txt').read_bytes()
    lines=text.decode().splitlines()
    assert lines[23]=='旧版本模型下线迁移公告' and '2026-05-20' in lines[24]
    assert '2026 年 6 月 22 日 00:00' in lines[36] and '9 月 30 日' in lines[37]
    names=[lines[i-1] for i in range(45,126,4)]
    assert len(set(names))==21 and all(k.encode() in raw for k in names)
    fields={key:sum(n.startswith(key) for n in names) for key in ('hunyuan-2.0-','hunyuan-t1-','hunyuan-turbos-')}
    assert list(fields.values())==[3,8,10]
    assert lines[128]=='hunyuan-turbo-latest'
    assert all(lines[i-1]=='hy3-preview' for i in range(47,128,4))
    links=json.loads(SELF.with_name('model-source-links-20261227.json').read_bytes())
    old,=[r for r in links['records'] if r['url']=='https://cloud.tencent.com/document/product/1729/131925']
    assert old['final']=='https://cloud.tencent.com/document/product/1823/131382' and old['status']==200
    return dict(program=sha(SELF.read_bytes()),revision=CLAUDE,materials=official,
        serviceNotice=dict(source=HUNYUAN,record=sha((ROOT/HUNYUAN).read_bytes()),evidence=saved,decodedText=sha(text),
                  checkedRows=[45,125,4],counts=fields,nextRow=129,formerly=old['url'],now=old['final'],
                  receipt=sha(SELF.with_name('model-source-links-20261227.json').read_bytes())))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    proof=check()
    output=SELF.with_suffix('.json')
    if not output.exists():output.write_bytes((json.dumps(proof,indent=2)+'\n').encode())
    assert json.loads(output.read_bytes())==proof
    print(proof['serviceNotice']['counts'])
