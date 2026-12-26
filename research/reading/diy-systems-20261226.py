"""Trace an unchanged requirements export across the course directory rename. No package installation."""
from collections import Counter,defaultdict
from hashlib import sha1,sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
import base64
import json
import os
import re
import subprocess
import sys
import tomllib
import zipfile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
MAN=ROOT/'research/manifests'
SNAP=ROOT/'.references'/SELF.stem
PROJECT='datawhalechina/diy-llm'
PIN='3afe8d3883167c1417d796f50c24e1f039f34a01'
MOVE='fe95c719eca4750f2970f2fda8c7a20a30b3ce21'
BEFORE='682eb1561b60c01f10ff0eeba42f4a7f056071cf'
DIR='coursework/assignment2-systems/'
OLD='coursework/Assignment2_System/'
NAMES=('pyproject.toml','requirements.txt','uv.lock')
WHEEL='uv-0.9.26-py3-none-win_amd64.whl'
WH='0315fc321f5644b12118f9928086513363ed9b29d74d99f1539fda1b6b5478ab'
EXE='adcd6ab39b136f2864c5ef2ed9d1665c27fdc3385694c48aa44b96d55f258c63'
LOCKS=['8eeca0482994b29854ec330083ef89e652722bb2','f7b4729894c611aaa2a62dd9524d78a335d6985e',
       'e2600e3dce72edb21af3c7f3c1fdfcc68eeb9b7f']
MANIFEST=MAN/'datawhalechina--diy-llm.json'
INDEX=json.loads(MANIFEST.read_bytes())
assert INDEX['repository']==PROJECT and INDEX['commit']==PIN
INDEX={r['path']:r for r in INDEX['files']}


def sha(data):
    return sha256(data).hexdigest()


def blob(data):
    return sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def provenance(data):
    return dict(bytes=len(data),blob=blob(data),sha256=sha(data))


def source(name):
    p=DIR+name
    data=(ROOT/'.references'/PROJECT/p).read_bytes()
    assert blob(data)==INDEX[p]['blob_sha'] and len(data)==INDEX[p]['bytes']
    return data


def get(route,name,fetch):
    cache=SNAP/name
    if not cache.exists() and fetch:
        payload=subprocess.check_output(['gh','api','repos/'+PROJECT+'/'+route])
        json.loads(payload)
        with cache.open('xb') as f:
            f.write(payload)
    return json.loads(cache.read_bytes())


def verify_tree(data,root_sha):
    # The Trees endpoint also accepts a commit as the lookup key. Recreate the tree object IDs explicitly.
    groups=defaultdict(list)
    ids={'':root_sha}
    for row in data['tree']:
        parent,_,name=row['path'].rpartition('/')
        if row['type']=='tree':
            ids[row['path']]=row['sha']
        mode=row['mode'].lstrip('0')
        order=name+('/' if row['type']=='tree' else '')
        record=(mode+' '+name).encode()+b'\0'+bytes.fromhex(row['sha'])
        groups[parent].append((order.encode(),record))
    assert ids.keys()==groups.keys()
    for path,entries in groups.items():
        b=b''.join(item for _,item in sorted(entries))
        assert sha1(b'tree '+str(len(b)).encode()+b'\0'+b).hexdigest()==ids[path]


def versions(fetch):
    if fetch:
        SNAP.mkdir(exist_ok=True)
    move=get('commits/'+MOVE,'move.json',fetch)
    assert move['sha']==MOVE and [p['sha'] for p in move['parents']]==[BEFORE]
    before=get('git/trees/'+BEFORE+'?recursive=1','before-tree.json',fetch)
    assert not before['truncated']
    def history(path,key,order):
        response=get('commits?'+urlencode(dict(path=path,sha=key,per_page=100)),order+path.split('/')[-1]+'.json',fetch)
        assert len(response)<100
        return response
    histories={}
    for name in NAMES:
        now=history(DIR+name,PIN,'history-')
        assert [r['sha'] for r in now]==[MOVE]
        item,=[r for r in move['files'] if r['filename']==DIR+name]
        earlier,=[r for r in before['tree'] if r['path']==OLD+name]
        assert item['status']=='renamed' and item['changes']==0 and item['previous_filename']==OLD+name
        assert item['sha']==earlier['sha']==blob(source(name))
        histories[name]=history(OLD+name,BEFORE,'before-')
    stages=histories['pyproject.toml'][::-1]
    assert [i['sha'] for i in stages[-3:]]==LOCKS
    assert len(stages)==5 and [i['sha'] for i in histories['uv.lock']]==[i['sha'] for i in stages[::-1]]
    assert [i['sha'] for i in histories['requirements.txt']]==LOCKS[:1]
    assert stages[-2]['parents'][0]['sha']==LOCKS[0]
    for i,row in enumerate(stages):
        rev=row['sha']
        tree=get('git/trees/'+rev+'?recursive=1','tree-'+rev+'.json',fetch)
        assert not tree['truncated'] and tree['sha'] in (rev,row['commit']['tree']['sha'])
        verify_tree(tree,row['commit']['tree']['sha'])
        raw={}
        for item in tree['tree']:
            if item['path'] not in [OLD+f for f in NAMES]:
                continue
            key=item['sha']
            p=SNAP/key
            if not p.exists() and fetch:
                a=get('git/blobs/'+key,'response-'+key+'.json',fetch)
                b=base64.b64decode(a['content'])
                assert a['sha']==blob(b)==key
                with p.open('xb') as f:
                    f.write(b)
            data=p.read_bytes()
            assert blob(data)==key and len(data)==item['size']
            raw[item['path'].split('/')[-1]]=data
        assert ('requirements.txt' in raw)==(i>=2)
        assert ('uv.lock' in raw)==(i!=1)
        yield rev,row['commit']['committer']['date'],raw


def executable(cache):
    assert not cache.is_relative_to(ROOT)
    wheel=(cache/WHEEL).read_bytes()
    assert sha(wheel)==WH
    with zipfile.ZipFile(cache/WHEEL) as archive:
        name,=[n for n in archive.namelist() if n.endswith('/uv.exe')]
        data=archive.read(name)
        assert sha(data)==EXE
    tool=cache/'uv.exe'
    if not tool.exists():
        with tool.open('xb') as f:
            f.write(data)
    assert tool.read_bytes()==data
    assert subprocess.check_output([tool,'--version'],cwd=cache).decode().strip()=='uv 0.9.26 (ee4f00362 2026-01-15)'
    return tool


def export(cache,tool,inputs):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('UV_','PIP_','CONDA_','VIRTUAL_ENV'))}
    env.update(UV_OFFLINE='1',UV_PYTHON_DOWNLOADS='never',
               UV_NO_CONFIG='1',UV_NO_CACHE='1',UV_FROZEN='1')
    with TemporaryDirectory(dir=cache) as tmp:
        d=Path(tmp)
        env['UV_CACHE_DIR']=str(d/'unused-cache')
        for name in ('pyproject.toml','uv.lock'):
            (d/name).write_bytes(inputs[name])
        cmd=[tool,'export','--format','requirements-txt']
        proc=subprocess.run(cmd,capture_output=True,env=env,cwd=d,check=True,timeout=45)
        assert proc.stderr==b'' and not (d/'.venv').exists()
        assert all((d/name).read_bytes()==inputs[name] for name in ('pyproject.toml','uv.lock'))
        return proc.stdout


def check_export(data,project,lock):
    from packaging.requirements import Requirement
    lines=data.decode().splitlines()
    assert lines[0].startswith('# This file was autogenerated') and lines[1].strip()=='#    uv export --format requirements-txt'
    assert lines[2]=='-e .'
    root,=[r for r in lock['package'] if r['source']==dict(editable='.')]
    assert root['name']==project['name']
    direct=sorted(Requirement(s).name for s in project['dependencies'])
    assert direct==sorted(r['name'] for r in root['dependencies'])
    assert set(project['dependencies'])=={e['name']+e['specifier'] for e in root['metadata']['requires-dist']}
    expected=defaultdict(set)
    for row in lock['package']:
        for edge in row.get('dependencies',[]):
            expected[edge['name']].add(row['name'])
    blocks={}
    files=set()
    comments=2
    entries=[r for r in lock['package'] if 'registry' in r['source']]
    versions={r['name']:r['version'] for r in entries}
    assert len(versions)==len(entries)==len(lock['package'])-1
    by_name={r['name']:r for r in entries}
    pos=3
    while pos<len(lines):
        left=pos
        assert lines[pos].endswith(' \\')
        spec=Requirement(lines[pos][:-2])
        name=spec.name
        assert name in by_name and name not in blocks
        assert str(spec.specifier)=='=='+versions[name]
        pos+=1
        values=[]
        while lines[pos].startswith('    --hash='):
            match=re.fullmatch(r'    --hash=sha256:([a-f0-9]{64})( \\)?',lines[pos])
            assert match and match[1] not in files
            values.append(match[1])
            files.add(match[1])
            pos+=1
            if not match[2]:
                break
        source_files=list(by_name[name].get('wheels',[]))
        if 'sdist' in by_name[name]:
            source_files.append(by_name[name]['sdist'])
        assert values and len(source_files)==len(values)
        assert {'sha256:'+h for h in values}=={e['hash'] for e in source_files}
        via=[]
        while pos<len(lines) and lines[pos].startswith('    #'):
            fields=lines[pos][5:].split()
            if fields[0]=='via':
                fields=fields[1:]
            assert len(fields)<=1
            via.extend(fields)
            comments+=1
            pos+=1
        assert sorted(via)==sorted(expected[name]),(name,via,sorted(expected[name]))
        if spec.marker:
            assert set(re.findall(r'\b[a-z_]+\b(?= (?:==|!=))',str(spec.marker)))<={
                'implementation_name','sys_platform','platform_machine'}
        blocks[name]=dict(spec=spec,values=values,first=left+1,last=pos)
    assert set(blocks)==versions.keys() and len(lines)==comments+len(blocks)+len(files)+1
    systems={}
    for platform,cpu in [('win32','AMD64'),('linux','x86_64'),('linux','aarch64'),('darwin','arm64')]:
        env=dict(implementation_name='cpython',sys_platform=platform,platform_machine=cpu)
        active=sorted(n for n,b in blocks.items() if not b['spec'].marker or b['spec'].marker.evaluate(env))
        systems[platform+'-'+cpu]=dict(pins=len(active),nvidia=sum(n.startswith('nvidia-') for n in active),
                                       triton='triton' in active)
    report=dict(lines=len(lines),direct=direct,pins=len(blocks),marked=sum(bool(b['spec'].marker) for b in blocks.values()),
                hashes=len(files),comments=comments,via_edges=sum(map(len,expected.values())),targets=systems,
                sha256=sha(data),file_count={k:len(v['values']) for k,v in sorted(blocks.items())})
    return report,blocks


def probe(cache,metadata,requirements):
    # Only the two reviewed text files are present. No upstream code, no downloaded packages.
    from importlib.metadata import version
    assert version('pip')=='25.3'
    with TemporaryDirectory(dir=cache) as tmp:
        root=Path(tmp)
        known={'requirements.txt':requirements,'pyproject.toml':metadata}
        for name,content in known.items():
            (root/name).write_bytes(content)
        cmd=['-B','-I','-X','utf8','-m','pip','--isolated','--disable-pip-version-check','--no-cache-dir',
             'install','--no-index','--dry-run','--ignore-installed','--no-deps','--no-build-isolation','-r','requirements.txt']
        proc=subprocess.run([sys.executable,*cmd],cwd=root,capture_output=True,timeout=60)
        assert proc.returncode==1
        assert all(t in proc.stderr for t in (b'editable requirement',b'requirements.txt (line 3)',
                   b'cannot be installed when requiring hashes',b'no single file to hash'))
        assert {f.name:f.read_bytes() for f in root.iterdir()}==known
    return dict(pip=version('pip'),args=cmd,exit=1,line=3,editable_rejected_in_hash_mode=True,
                files_unchanged=True,sha256=sha(requirements))


def run(cache,fetch):
    from importlib.metadata import version
    assert version('packaging')=='23.2'
    tool=executable(cache)
    raw_pin=source('requirements.txt')
    records=[]
    prior={}
    for rev,date,raw in versions(fetch):
        project=tomllib.loads(raw['pyproject.toml'].decode())['project']
        entry=dict(commit=rev,time=date,files={k:provenance(v) for k,v in sorted(raw.items())},
                   project=project['name'],declarations=len(project.get('dependencies',[])))
        records.append(entry)
        if rev not in LOCKS:
            continue
        assert raw_pin==raw['requirements.txt']
        lock=tomllib.loads(raw['uv.lock'].decode())
        exported=export(cache,tool,raw)
        assert export(cache,tool,raw)==exported
        report,blocks=check_export(exported,project,lock)
        rising=sorted(blocks.keys()-prior.keys())
        for n,v in prior.items():
            assert blocks[n]['spec']==v['spec'] and blocks[n]['values']==v['values']
        added={k:len(blocks[k]['values']) for k in rising} if prior else {}
        report.update(added_pins=added,same_as_shipped=exported==raw_pin,
                      dry_run=probe(cache,raw['pyproject.toml'],exported))
        entry['exported']=report
        prior=blocks
    assert all(source(n)==raw[n] for n in NAMES)
    runs=[r['exported'] for r in records if 'exported' in r]
    assert [(r['lines'],r['pins'],r['hashes'],r['same_as_shipped']) for r in runs]==[
        (759,82,551,True),(849,84,633,False),(864,87,639,False)]
    assert runs[1]['added_pins']=={'pillow':62,'torchvision':20}
    assert runs[2]['added_pins']=={'iniconfig':2,'pluggy':2,'pytest':2}
    nb='cs336_systems/作业2.ipynb'
    cells=json.loads(source(nb))['cells']
    assert len(cells)==31
    observed={}
    for k,term in [('torchvision','from torchvision import'),('pytest','pytest tests/')]:
        positions=[[i,j] for i,c in enumerate(cells,1) for j,line in enumerate(''.join(c['source']).splitlines(),1)
                   if term in line]
        observed[k]=positions
    assert observed=={'torchvision':[[14,14],[18,5]],'pytest':[[20,37],[28,23]]}
    assert 'uv run pytest' in source('test_and_make_submission.sh').decode().splitlines()[3]
    result=dict(repository=PROJECT,pin=PIN,rename=MOVE,parent=BEFORE,manifest=sha(MANIFEST.read_bytes()),
                frozen_inputs_probe=probe(cache,source('pyproject.toml'),raw_pin),
                script=sha(SELF.read_bytes()),revisions=records,
                uses=dict(notebook=provenance(source(nb)),cells=observed,submission=provenance(source('test_and_make_submission.sh'))),
                tool=dict(uv='0.9.26',wheel=WH,binary=EXE,packaging=version('packaging'),exports=6),
                scope='All export lines and lock artifact hashes. Markers evaluated, no environment installation or course tests.')
    out=MAN/(SELF.stem+'.json')
    text=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    if out.exists() and '--record' not in sys.argv:
        assert out.read_bytes()==text
    else:
        out.write_bytes(text)
    print([(r['pins'],r['hashes'],r['same_as_shipped']) for r in runs])
    print(runs[-1]['targets'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<2 or set(sys.argv[2:])-{'--fetch','--record'}:
        raise SystemExit('CACHE_WITH_VERIFIED_WHEEL [--fetch] [--record]')
    run(Path(sys.argv[1]).resolve(strict=True),'--fetch' in sys.argv)
