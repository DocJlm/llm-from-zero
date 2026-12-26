"""Compare full files, match project paths, and check attribution anchors. Never load a model."""
from collections import Counter, defaultdict
from hashlib import sha1, sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryFile
from zipfile import ZipFile
import json
import re
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='7c7a17e5a8c105d55911b267639a4bb02fa09aa6'
PUBLIC=ROOT/'docs/public'
CHECKS='docs/public/labs/archive-checksums.txt'
PLAN='scripts/pages-downloads.json'
REVIEW=import_module('publication-content-20261214')
HISTORY={
    'lab133/README.md': '955e3567ea1852577f60bdb5862dd483672d32c3',
    '151-preserve-edits/README.md': '7613ebc5cd9605fceeb182edc287748f1cb46a2b',
    '152-turning-boat/README.md': '5af882028ad2257e06e07c2c12dbe49fe2e6e59d'
}
SOURCES={
    'indexpool-v1.zip': 28,
    'inference-cpu-record.zip': 274,
    'meta-step.zip': 4,
    'parallel-pairs.zip': 5,
    'preserve-edits-complete-cpu-v1.zip': 5223,
    'ptq-package-v1.zip': 25,
    'scorer-package-v2.zip': 9,
    'turning-boat-complete-cpu-v1.zip': 19382
}


def git(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args], cwd=ROOT)


def frozen(path):
    data=(ROOT/path).read_bytes()
    assert data==git('show',PIN+':'+path),path
    return data


def sha(b):
    return sha256(b).hexdigest()


def oid(b):
    h=sha1(f'blob {len(b)}\0'.encode())
    h.update(b)
    return h.hexdigest()


def read_blobs(keys):
    # Feed names using a temporary stream, not a second checkout.
    keys=sorted(set(keys))
    with TemporaryFile() as stream:
        stream.write(('\n'.join(keys)+'\n').encode())
        stream.seek(0)
        with subprocess.Popen(['git','--no-replace-objects','cat-file','--batch','--buffer'],
                              cwd=ROOT,stdin=stream,stdout=subprocess.PIPE) as proc:
            for h in keys:
                actual,kind,length=proc.stdout.readline().decode().split()
                assert (actual,kind)==(h,'blob') and int(length)<128*1024**2
                data=proc.stdout.read(int(length))
                assert oid(data)==h and proc.stdout.read(1)==b'\n'
                yield h,data
            assert proc.wait()==0


def inventory():
    projects=json.loads(frozen('research/datawhale-repos.json'))
    by_id=defaultdict(list)
    versions={}
    for group in projects['groups'].values():
        for repo in group:
            data=json.loads(frozen('research/manifests/datawhalechina--'+repo+'.json'))
            assert data['repository']=='datawhalechina/'+repo and data['tree_complete']
            versions[repo]=data['commit']
            for f in data['files']:
                by_id[f['blob_sha']].append((repo,f['path'],f['bytes']))
    paths={}
    by_blob=defaultdict(list)
    for line in git('ls-tree','-rz',PIN).rstrip(b'\0').split(b'\0'):
        head,name=line.decode('utf8').split('\t',1)
        mode,kind,h=head.split()
        assert kind=='blob' and name not in paths
        paths[name]=h
        by_blob[h].append(name)
    assert len(versions)==29
    matched={}
    imports=json.loads(frozen('research/easy-vibe-import.json'))
    for h,b in read_blobs(by_blob.keys() & by_id.keys()):
        if not b:
            matched[h]=dict(bytes=0,paths=len(by_blob[h]),meaning='empty')
            continue
        if b==b'{}':
            meaning='empty JSON object'
        elif b'Apache License' in b[:100]:
            meaning='license text'
            assert all('apache' in p.lower() for p in by_blob[h])
        else:
            meaning='easy-vibe'
            repo,source,size=by_id[h][0]
            assert repo=='easy-vibe' and versions[repo]==imports['commit']
            row,=[r for r in imports['files'] if r['source']==source]
            assert row['original_sha256']==sha(b)
            assert row['destination'] in by_blob[h]
            assert all(p==row['destination'] or p.endswith('/before/'+row['destination']) for p in by_blob[h])
        for r,p,n in by_id[h]:
            assert n==len(b)
            if n>2:
                assert (ROOT/'.references/datawhalechina'/r/p).read_bytes()==b
        matched[h]=dict(bytes=len(b),paths=by_blob[h],meaning=meaning,
                        source=[list(row) for row in by_id[h]],sha256=sha(b))
    assert Counter(x['meaning'] for x in matched.values())=={
        'empty':1,'empty JSON object':1,'license text':1,'easy-vibe':4}
    return by_id,paths,dict(versions=versions, inputs=sum(map(len,by_id.values())), different=len(by_id),
                             tree=len(paths), blobs=len(by_blob), matches=matched)


def lists(paths):
    raw=frozen(CHECKS)
    plan=json.loads(frozen(PLAN))
    active={p:h for h,p in (row.split('  ',1) for row in raw.decode('utf-8-sig').splitlines() if row)}
    retired={row['path']:row['sha256'] for row in plan['history']}
    release={row['path']:row['sha256'] for row in plan['release']}
    assert len(active)==200 and len(retired)==20 and len(release)==29
    assert not active.keys() & retired.keys() and release.items()<=active.items()
    assert set(active)|set(retired)=={p.removeprefix('docs/public/') for p in paths
        if p.startswith('docs/public/labs/') and p.endswith('.zip')}
    return active,retired,release


def scan(items, source, paths):
    counts, formats = Counter(), Counter()
    sizes={r[0][2] for r in source.values()}
    hits=[]
    summary=sha256()
    def visit(data, trail):
        kind=REVIEW.archive_type([trail[-1]],data)
        if not kind:
            return
        assert len(trail)<=6
        formats[Path(trail[-1]).suffix.lower()]+=1
        seen=set()
        for name,n,b in REVIEW.entries(kind,data):
            assert name not in seen and len(b)==n
            seen.add(name)
            counts[len(trail)]+=1
            summary.update(json.dumps([trail,name,n,sha(b)],separators=(',',':')).encode()+b'\n')
            if n in sizes and n:
                key=oid(b)
                if key in source:
                    assert b==b'\n' or b'Apache License' in b[:100]
                    hits.append(dict(trail=trail+[name],bytes=n,upstreamBlob=key,sha256=sha(b)))
            if not n:
                counts['empty']+=1
            if REVIEW.archive_type([name],b):
                visit(b, trail+[name])
    for path,h in sorted(items.items()):
        raw=(PUBLIC/path).read_bytes()
        assert sha(raw)==h and oid(raw)==paths['docs/public/'+path]
        visit(raw,[path])
    return dict(outer=len(items), byDepth={str(k):v for k,v in counts.items()}, containers=dict(formats),
                exactNonempty=hits,digest=summary.hexdigest())


def project_path(zip_name,member):
    if zip_name=='indexpool-v1.zip':
        return 'labs/133-index-pool/'+member.removeprefix('lab133/')
    if zip_name in ('ptq-package-v1.zip','scorer-package-v2.zip'):
        return 'labs/156-reservation-translation/'+Path(zip_name).stem+'/'+member
    if zip_name in ('meta-step.zip','parallel-pairs.zip'):
        return member
    return 'labs/'+member


def check_earlier(name,raw,path):
    commit=HISTORY[name]
    git('merge-base','--is-ancestor',commit,PIN)
    original=git('show',commit+':'+path)
    expected=original
    if name.startswith('lab133/'):
        earlier='配套[GLM候选讲解](../../research/glm53-primary-v1/model-candidate.md)、[配置与缓存伴读](../../research/glm53-pipeline-v1/pipeline-study.md)'.encode()
        link='方法背景见[GLM Flash官方介绍](https://z.ai/blog/glm-5.3-flash)'.encode()
        assert original.count(earlier)==1
        expected=original.replace(earlier,link)
    assert raw==expected,name
    return dict(commit=commit,source=path,sha256=sha(original),shipped=sha(raw))


def verify_members(path,paths):
    key=Path(path).name
    with ZipFile(PUBLIC/path) as z:
        names=[n for n in z.namelist() if not n.endswith('/')]
        assert len(names)==len(set(names))==SOURCES[key]
        counts=Counter(Path(n).suffix.lower() for n in names)
        result=dict(path=path, files=len(names), types=dict(counts))
        if key=='inference-cpu-record.zip':
            run=json.loads(SELF.with_name('record-clients-20261227.json').read_bytes())
            assert run['archive']['sha256']==sha((PUBLIC/path).read_bytes())
            assert run['program']==sha(SELF.with_name('record-clients-20261227.py').read_bytes())
            assert set(counts)=={'.txt','.body','.log','.json'} and run['replay']['exchanges']==106
            assert len(run['replay']['responses'])==27 and run['summary']['quality']==[1,2,1,2]
            result['recordReview']=sha(SELF.with_name('record-clients-20261227.json').read_bytes())
            return result
        checks=defaultdict(list)
        for member in names:
            p=project_path(key,member)
            if member in HISTORY:
                result['earlier']=check_earlier(member,z.read(member),p)
            elif member!='lab133/MANIFEST.json':
                checks[paths[p]].append(member)
        for h,raw in read_blobs(checks):
            for member in checks[h]:
                assert z.read(member)==raw,member
        result['atSamePath']=sum(map(len,checks.values()))
        result['differentAtThosePaths']=len(checks)
        if key=='indexpool-v1.zip':
            doc=json.loads(z.read('lab133/MANIFEST.json'))
            assert doc['contains_original_synthetic_data_and_weights'] and not doc['contains_upstream_snapshots']
            assert len(doc['files'])==27
            assert {r['member'] for r in doc['files']}==set(names)-{'lab133/MANIFEST.json'}
            for entry in doc['files']:
                member=entry['member']
                assert entry['source_path']==project_path(key,member)
                raw=z.read(member)
                assert len(raw)==entry['bytes'] and sha(raw)==entry['member_sha256']
                change=member in HISTORY
                assert entry['modified_for_standalone_links']==change
                assert entry['source_sha256']==(result['earlier']['sha256'] if change else sha(raw))
            result['manifestMembers']=len(doc['files'])
        if key in ('ptq-package-v1.zip','scorer-package-v2.zip'):
            doc=json.loads(z.read('manifest.json'))
            assert {r['path'] for r in doc['files']}==set(names)-{'manifest.json'}
            assert len(doc['files'])==len(names)-1
            for entry in doc['files']:
                raw=z.read(entry['path'])
                assert len(raw)==entry['bytes'] and sha(raw)==entry['sha256']
            result['manifestMembers']=len(doc['files'])
        return result


def cross_check(active):
    def archive(name):
        path,=[p for p in active if Path(p).name==name]
        return ZipFile(PUBLIC/path)
    with archive('ptq-package-v1.zip') as a, archive('scorer-package-v2.zip') as b:
        overlap=sorted(set(a.namelist())&set(b.namelist()))
        assert overlap==['README.md','audit_entry.py','inputs.jsonl','manifest.json','protocol_contract.py']
        same=[name for name in overlap if a.read(name)==b.read(name)]
        assert same==['protocol_contract.py']
        aa,bb=[z.read('inputs.jsonl').splitlines() for z in (a,b)]
        assert len(aa)==16 and len(bb)==8 and not set(aa)&set(bb)
        left,right=[list(map(json.loads,rows)) for rows in (aa,bb)]
        assert left[:8]==right
        assert all(json.dumps(json.loads(row),ensure_ascii=False,separators=(',',':')).encode()==aa[i] for i,row in enumerate(bb))
        def identities(data):
            pairs=[(r['id'],r['instruction_lang']) for r in data]
            assert len(set(pairs))==len(pairs)
            return pairs
        def ids(z,name):
            return identities(map(json.loads,z.read(name+'.jsonl').splitlines()))
        assert identities(left)==ids(a,'candidates') and identities(right)==ids(b,'truth')
        assert 'truth.jsonl' not in a.namelist() and ids(b,'controls')==identities(right)[:7]
        return dict(sharedNames=overlap,identicalFiles=same,ptq=len(left),scoring=len(right),
                    sameRawRows=0,commonParsedPrefix=8,handControls=7)


def main():
    source,paths,inventory_report=inventory()
    print('tree',inventory_report['tree'],inventory_report['inputs'],flush=True)
    active,old,release=lists(paths)
    baseline=git('show',PIN+':docs/public/notices/experiment-packages.txt').decode('utf-8-sig')
    eight=re.findall(r'教材路径  ([^\n]+)\n  查来源记录',baseline)
    assert len(eight)==8 and {Path(p).name for p in eight}==SOURCES.keys()
    items={}
    for p in eight:
        assert p in active
        checks=verify_members(p,paths)
        items[Path(p).name]=dict(**checks, sha256=active[p],release=p in release)
        print(Path(p).name, checks['files'], flush=True)
    common=cross_check(active)
    scans={name:scan(group,source,paths) for name,group in [('active',active),('retired',old)]}
    assert [len(scans[key]['exactNonempty']) for key in ('active','retired')]==[2,0]
    return dict(program=sha(SELF.read_bytes()), archiveReader=sha(Path(REVIEW.__file__).read_bytes()),
                commit=PIN, inventory=inventory_report, checks=sha(frozen(CHECKS)), plan=sha(frozen(PLAN)),
                sources=items, crossCheck=common, archives=scans)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=main()
    out=SELF.with_suffix('.json')
    if out.exists():
        assert json.loads(out.read_bytes())==result
    else:
        with out.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2,ensure_ascii=False)
            f.write('\n')
    print(result['crossCheck'])
