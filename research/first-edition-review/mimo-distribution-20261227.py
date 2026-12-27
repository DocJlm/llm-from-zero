"""Compare six fixed MiMo sources, the book's experiment and the actual HF listings."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
from importlib import import_module
from pathlib import Path
import json
import re
import subprocess
import sys
import requests
from part17_reader_zip import HERE,ROOT,digest,read

SELF=Path(__file__).resolve()
FILES=import_module('remaining-model-files-20261227')
PIN='81afd9c3d77db2d40e42677a614e011f521e755e'
HF=ROOT/'research/manifests/huggingface--mimo-7b.json'
GH=ROOT/'research/manifests/XiaomiMiMo--MiMo.json'
REVISIONS=['c47ff18753ada0c9e0c8c0dfe73233d75c4f77aa','e12faa1e06091f6690ef6ba13681dd2fbd6060d6',
           '09a0f1242777cc7f2a8caa26164ab32221fee05a','732bc55e9159c2f11dd049a700af0a3dbf916668',
           '99e157e0163ed365283d2d5b9769e19f3c8dce80']
LAB='labs/18-mimo-evidence'


def sha(data):return sha256(data).hexdigest()


def addition(repo,a,b):
    old,new=[x.decode('utf8').splitlines() for x in (a,b)]
    mark='## Use Restrictions'
    assert mark not in old and new.count(mark)==1
    split=new.index(mark)
    removed=[]
    if repo=='XiaomiMiMo/MiMo':
        assert old[269]=='' and old[270]=='## VI. Contact'
        removed.append(270)
        del old[269]
    assert '\n'.join(new[:split]).rstrip()=='\n'.join(old).rstrip(),repo
    appendix='\n'.join(new[split:]).strip()
    assert 'does not amend the applicable model licence' in appendix
    assert repo in appendix
    items=[ln for ln in new[split:] if ln.startswith('- ')]
    assert len(items)==7
    common=appendix.replace(repo,'MODEL').encode()
    return dict(firstLine=split+1,removedBlank=removed,items=len(items),normalized=sha(common),before=sha(a),after=sha(b))


def code():
    group=read(FILES.LIST)['items'][7]
    prior=read(GH)
    assert group['old']==prior['commit'] and group['repo']==prior['repository']=='XiaomiMiMo/MiMo'
    rows={r['path']:r for r in group['entries']}
    assert {p for p,r in rows.items() if r['old']!=r['later']}=={'README.md'}
    for r in prior['files']:
        if r['path'] in rows:
            assert rows[r['path']]['old']==r['blob_sha']
    license_data=FILES.blob(group['repo'],rows['LICENSE']['old'])
    assert sha(license_data)==next(x['sha256'] for x in prior['files'] if x['path']=='LICENSE')
    assert b'Apache License' in license_data and b'Version 2.0' in license_data
    old,new=[FILES.blob(group['repo'],rows['README.md'][k]) for k in ('old','later')]
    return dict(repo=group['repo'],old=group['old'],later=group['later'],fixedFiles=len(rows),
                licenseFile=sha(license_data),readme=addition(group['repo'],old,new))


def hf(row,later):
    repo=row['repository']
    assert repo.startswith('XiaomiMiMo/MiMo-7B-')
    old=row['commit']
    with requests.Session() as session:
        def listing(rev):
            resp=session.get('https://huggingface.co/api/models/'+repo+'/revision/'+rev+'?blobs=true',timeout=30)
            resp.raise_for_status()
            j=resp.json()
            assert j['sha']==rev and j['id']==repo and j['cardData']['license']=='mit'
            result={k['rfilename']:k for k in j['siblings']}
            assert len(result)==len(j['siblings']) and all('blobId' in k and 'size' in k for k in result.values())
            return result
        a,b=listing(old),listing(later)
        assert a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={'README.md'}
        for item in row['files']:
            p=ROOT/item['cache_path']
            data=p.read_bytes()
            assert item['sha256']==sha(data) and len(data)==item['bytes']
            assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==a[item['path']]['blobId']
        before=(ROOT/row['files'][0]['cache_path']).read_bytes()
        resp=session.get('https://huggingface.co/'+repo+'/raw/'+later+'/README.md',timeout=30)
        resp.raise_for_status()
        after=resp.content
        assert sha1(b'blob '+str(len(after)).encode()+b'\0'+after).hexdigest()==b['README.md']['blobId']
    assert all(re.search(rb'(?m)^license: mit\s*$',raw) for raw in [before,after])
    parts=sorted(p for p in a if p.endswith('.safetensors'))
    assert parts
    for p in parts:
        assert a[p]['lfs']['size']==a[p]['size'] and len(a[p]['lfs']['sha256'])==64
    idx=read(ROOT/next(x['cache_path'] for x in row['files'] if x['path']=='model.safetensors.index.json'))
    assert set(idx['weight_map'].values())==set(parts)
    def marker(rows):return sha(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
    return dict(repo=repo,old=old,later=later,cardLicense='mit',localFiles=len(row['files']),
                readme=addition(repo,before,after),files=len(a),oldList=marker(a),newList=marker(b),
                shardList=marker({k:a[k] for k in parts}),shards=len(parts),
                declaredBytes=idx['metadata']['total_size'],listedShardBytes=sum(a[k]['size'] for k in parts))


def main():
    code_repo=code()
    with ThreadPoolExecutor(max_workers=3) as pool:
        models=list(pool.map(hf,read(HF)['models'],REVISIONS))
    assert len(models)==5 and sum(x['localFiles'] for x in models)==35
    info=[code_repo,*models]
    print([(r['repo'],r.get('files'),r.get('shards'),r['readme']['firstLine'],r['readme']['normalized'][:10]) for r in info])
    assert len({r['readme']['normalized'] for r in info})==1
    files=subprocess.check_output(['git','ls-tree','-r','--name-only',PIN,'--',LAB],cwd=ROOT).decode().splitlines()
    assert sorted(Path(p).name for p in files)==['README.md','architecture.json','check_examples.py','mimo_evidence.py']
    assert all((ROOT/p).read_bytes()==subprocess.check_output(['git','show',PIN+':'+p],cwd=ROOT) for p in files)
    architecture=read(ROOT/LAB/'architecture.json')
    assert architecture['revision']==models[0]['old'] and architecture['model']==models[0]['repo']
    p=subprocess.run([sys.executable,'-B','-X','utf8',LAB+'/check_examples.py'],cwd=ROOT,capture_output=True,check=True)
    observed=re.findall(rb'^(test_[^ ]+) .* \.\.\. ok\r?$',p.stderr,re.M)
    assert observed and p.stderr.strip().endswith(b'OK')
    print('checks',len(observed))
    return dict(script=digest(SELF),author=PIN,prior=digest(FILES.LIST),fetch=digest(FILES.SELF),code=code_repo,
                ghManifest=digest(GH),hfManifest=digest(HF),models=models,localLab={p:digest(ROOT/p) for p in files},
                passed=[x.decode() for x in observed],downloadedWeights=False,ranModel=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    report=main()
    with SELF.with_suffix('.json').open('x',encoding='utf8') as file:
        json.dump(report,file,ensure_ascii=False,indent=2)
        file.write('\n')
