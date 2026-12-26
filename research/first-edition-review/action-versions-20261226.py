"""Read the saved GitHub public action manifests and compare only the reviewed pin change."""
from base64 import b64decode
from hashlib import sha1,sha256
from pathlib import Path
import json
import re
import subprocess

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
INPUT=ROOT/'.references/actions-linked-20261226'
BASE='e06c4a5e89a3a18e9b324768f9a24fca1f070932'
FLOW='.github/workflows/pages.yml'
OLD='fc324d3547104276b827a68afc52ff2a11cc49c9'
NEW='184611a949513b20f61dfa428290541c8711cfdf'


def read(name):
    return json.loads((INPUT/(name+'.json')).read_bytes())


def source(name):
    meta=read(name)
    assert meta['encoding']=='base64'
    raw=b64decode(meta['content'])
    assert len(raw)==meta['size']
    assert sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==meta['sha']
    return raw


def action(name,tag_file,body_file,release,oid):
    info=read(tag_file)
    assert info['ref']=='refs/tags/'+release
    target=info['object']
    assert target['type']=='commit' and target['sha']==oid and re.fullmatch(r'[0-9a-f]{40}',oid)
    assert target['url']==f'https://api.github.com/repos/actions/{name}/git/commits/{oid}'
    body=source(body_file)
    assert read(body_file)['path']=='action.yml'
    return dict(action=name,tag=release,sha=oid,definition=sha256(body).hexdigest())


def verify():
    context=read('remote-config')
    assert context['full_name']=='DocJlm/llm-from-zero' and context['private'] and not context['has_pages']
    assert not context['archived'] and not context['disabled']
    assert read('remote-branches')==[dict(name='main',commit=BASE)]
    assert read('remote-workflow')==dict(total_count=1,rows=[dict(path=FLOW,state='active')])
    assert read('remote-policy')['enabled'] and read('remote-policy')['allowed_actions']=='all'
    assert read('remote-tags')==read('remote-releases')==read('remote-runs')['total_count']==0
    original=source('remote-remote-source')
    assert original==subprocess.check_output(['git','show',BASE+':'+FLOW],cwd=ROOT)
    latest=(ROOT/FLOW).read_bytes()
    before=('actions/upload-pages-artifact@'+OLD+' # v5.0.0').encode()
    after=('actions/upload-pages-artifact@'+NEW+' # v5.0.1').encode()
    assert original.count(before)==1 and original.replace(before,after)==latest
    actions=[]
    scan=r'^\s*uses: actions/([\w-]+)@([0-9a-f]{40}) # (v\d+\.\d+\.\d+)$'
    for name,oid,tag in re.findall(scan,latest.decode(),re.M):
        assert read(name+'-latest')['tag_name']==tag
        if name=='upload-pages-artifact':
            assert oid==NEW
            item=action(name,'update-tag','action-new-pin',tag,oid)
        else:
            item=action(name,name+'-tag',name+'-action',tag,oid)
        actions.append(item)
    assert [a['action'] for a in actions]==['checkout','upload-pages-artifact','deploy-pages']
    assert latest.count(b'uses:')==len(actions)
    prior=action('upload-pages-artifact','upload-pages-artifact-tag','upload-pages-artifact-action','v5.0.0',OLD)
    change=read('changes')
    assert change['base_commit']['sha']==OLD and change['commits'][-1]['sha']==NEW
    files=[x['filename'] for x in change['files']]
    assert [p for p in files if not p.startswith('.github/workflows/')]==['action.yml']
    left=source('upload-pages-artifact-action')
    right=source('action-new-pin')
    assert source('update')==right
    nested=[]
    old_line=None
    for body in (left,right):
        (tool,pin,version),=re.findall(scan,body.decode(),re.M)
        assert tool=='upload-artifact' and body.count(b'uses:')==1
        info=read('nested-'+version+'-git')
        assert info['object']['sha']==pin and info['object']['type']=='commit' and info['ref']=='refs/tags/'+version
        assert read('nested-'+version+'-releases')['tag_name']==version
        nested.append(dict(action=tool,sha=pin,tag=version))
        replacement=(pin+' # '+version).encode()
        if old_line:
            assert left.count(old_line)==1 and left.replace(old_line,replacement)==right
        old_line=replacement
    assert [r['tag'] for r in nested]==['v7.0.0','v7.0.1']
    pr=read('runtime-review')
    assert pr['merged'] and pr['number']==797 and '0.3.5' in pr['title']
    assert 'actions/upload-artifact/pull/797' in read('nested-v7.0.1-releases')['body']
    assert b"startsWith(github.ref_name, 'v')" in latest and b"visibility == 'public'" in latest
    assert b'workflow_dispatch:' in latest and b'push:' not in latest
    linter=ROOT/'.references/pages-publish-check-20261213/actionlint.exe'
    digest=sha256(linter.read_bytes()).hexdigest()
    assert digest=='54ca21be3de4c7cfa26914aa8b61bd76bf573ef3caac5f80d110558cdf241718'
    subprocess.run([str(linter),'-no-color',FLOW],check=True,cwd=ROOT)
    return dict(program=sha256(SELF.read_bytes()).hexdigest(),before=BASE,read_only=True,
                remote=dict(private=True,pages=False,actions_enabled=True,active=[FLOW],runs=0,
                            tags=0,releases=0,size_field=context['size']),
                original=sha256(original).hexdigest(),modified=sha256(latest).hexdigest(),
                direct=actions,previous=prior,upload_changes=files,nested=nested,change=pr['merge_commit_sha'],
                actionlint=digest,ran_workflow=False)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions')
    print(json.dumps(verify(),indent=2))
