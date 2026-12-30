"""Check every fixed requirement and platform filter without resolving or installing packages."""
from hashlib import sha1,sha256
from pathlib import Path
import json,re,subprocess,sys,tomllib
import packaging
from packaging.markers import Marker
from packaging.requirements import Requirement

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
REPO='datawhalechina/diy-llm'
PIN='3afe8d3883167c1417d796f50c24e1f039f34a01'
SUB='coursework/assignment2-systems/'
THREE=('sys_platform','platform_machine','implementation_name')


def sha(blob):
    return sha256(blob).hexdigest()


def check():
    manifest=json.loads(subprocess.check_output(['git','show','HEAD:research/manifests/datawhalechina--diy-llm.json'],cwd=ROOT))
    assert manifest['commit']==PIN
    rows={r['path']:r for r in manifest['files']}
    inputs={}
    def get(name):
        path=SUB+name
        data=(ROOT/'.references'/REPO/path).read_bytes()
        blob=sha1(b'blob '+str(len(data)).encode()+bytes([0])+data).hexdigest()
        assert blob==rows[path]['blob_sha'] and len(data)==rows[path]['bytes']
        inputs[name]=dict(bytes=len(data),blob=blob,sha256=sha(data))
        return data.decode()
    project=tomllib.loads(get('pyproject.toml'))['project']
    lines=get('requirements.txt').splitlines()
    lock=tomllib.loads(get('uv.lock'))
    names={row['name']:row for row in lock['package']}
    assert len(names)==len(lock['package'])==88
    root=project['name']
    direct={Requirement(n).name for n in project['dependencies']}
    assert direct=={x['name'] for x in names[root]['dependencies']} and len(direct)==8
    assert project['requires-python']==lock['requires-python']=='>=3.12'
    assert lines[2]=='-e .' and names[root]['source']=={'editable':'.'}
    report,required,unique={}, {}, set()
    i=3
    while i<len(lines):
        first=i+1
        assert lines[i].endswith(' '+chr(92))
        spec=Requirement(lines[i][:-1].strip())
        key=spec.name
        assert key not in required and str(spec.specifier)=='=='+names[key]['version']
        required[key]=spec
        i+=1
        values=[]
        while lines[i].startswith('    --hash='):
            text=lines[i].strip()
            if text.endswith(chr(92)):text=text[:-1].strip()
            else:assert lines[i+1].startswith('    #')
            assert re.fullmatch(r'--hash=sha256:[0-9a-f]{64}',text)
            values.append(text.removeprefix('--hash='))
            i+=1
        assert len(values)==len(set(values)) and values and unique.isdisjoint(values)
        unique.update(values)
        record=names[key]
        artifacts=record.get('wheels',[])+([record['sdist']] if 'sdist' in record else [])
        assert sorted(values)==sorted(x['hash'] for x in artifacts),key
        via=[]
        while i<len(lines) and lines[i].startswith('    #'):
            parent=lines[i].split('#',1)[1].strip().removeprefix('via').strip()
            if parent:via.append(parent)
            i+=1
        assert via and all(key in {a['name'] for a in names[p].get('dependencies',[])} for p in via)
        report[key]=dict(first=first,last=i,hashes=len(values),via=via)
    assert i==len(lines)==759 and len(report)==82 and len(unique)==551
    missing={'pytest','torchvision','pillow','pluggy','iniconfig'}
    assert set(names)-set(required)-{root}==missing
    old=direct-set(missing)
    assert len(old)==6
    markers={str(t.marker) for t in required.values() if t.marker}
    markers.update(e['marker'] for r in names.values() for e in r.get('dependencies',[]) if 'marker' in e)
    for text in markers:
        # Restrict the check to explicit fields. Nothing is inferred from the current host.
        words=set(re.findall('[a-z_]+',re.sub(r"""['"][^'"]*['"]""",'',text)))
        assert words<=set(THREE)|{'and','or'}
    byPlatform={}
    for system,machine in [('linux','x86_64'),('linux','aarch64'),('win32','AMD64'),('darwin','arm64')]:
        env=dict(zip(THREE,(system,machine,'cpython')))
        eligible={k for k,v in required.items() if not v.marker or v.marker.evaluate(env)}
        def indirect(seeds):
            todo=list(seeds)
            found=set()
            while todo:
                k=todo.pop()
                if k in found:continue
                found.add(k)
                for edge in names[k].get('dependencies',[]):
                    if 'marker' not in edge or Marker(edge['marker']).evaluate(env):
                        todo.append(edge['name'])
            return found
        assert indirect(old)==eligible
        active=indirect(direct)
        assert active-eligible==missing and eligible<=active
        byPlatform[system+' '+machine]=dict(export=len(eligible),latestLock=len(active),
             hashes=sum(report[k]['hashes'] for k in eligible),excluded=sorted(required.keys()-eligible))
    assert [r['export'] for r in byPlatform.values()]==[78,62,61,63]
    assert [r['latestLock'] for r in byPlatform.values()]==[83,67,66,68]
    assert len(set(byPlatform['linux aarch64']['excluded'])-set(byPlatform['linux x86_64']['excluded']))==16
    return dict(source=PIN,inputs=inputs,program=sha(SELF.read_bytes()),declarations=len(required),
                hashFields=len(unique),comments=sum('#' in line for line in lines),
                unconditional=sum(x.marker is None for x in required.values()),
                extra=sorted(missing),environment=byPlatform,packages=report,installed=False,artifactsFetched=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    result=check()
    out=SELF.with_suffix('.json')
    if sys.argv[1:]==['--record']:
        with out.open('xb') as f:f.write((json.dumps(dict(result,packaging=packaging.__version__),indent=2)+'\n').encode())
    saved=json.loads(out.read_bytes())
    assert saved.pop('packaging') and saved==result
    print(result['hashFields'],result['comments'],result['unconditional'])
    for name,row in result['environment'].items():print(name,row['export'],row['latestLock'],row['hashes'])
