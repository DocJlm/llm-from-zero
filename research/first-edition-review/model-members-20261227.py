"""Check selected textbook file paths below the fourteen GitHub directories. Metadata only."""
from importlib import import_module
from pathlib import Path
from urllib.parse import unquote
import re
import time
from collections import Counter, defaultdict
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
BASE=ROOT/'research/manifests'
SOURCE=HERE/'model-directories-20261227.json'
API=import_module('model-artifacts-20261227')
SCOPE={
 13:'minimax-m3-primary-v1',
 14:'minimax-m2-primary-v1 minimax-m2-code-v1',
 15:'minimax-music3-primary-v1',
 16:'hunyuan-audio-code-v1 hunyuan-audio-primary-v1',
 17:'hunyuan-3d-code-v1 hunyuan-3d-paint-v1 hunyuan-3d-primary-v1',
 18:'hunyuan-3d-code-v1 hunyuan-3d-pbr-v1 hunyuan-3d-primary-v1',
 19:'hunyuan-mt-code-v1 hunyuan-mt-primary-v1',
 20:'XiaomiMiMo--MiMo',21:'olmo-core olmo-core-stage2',
 22:'minimax-h3-primary-v1',23:'minimax-music3-primary-v1',
 24:'hunyuan-dense-a13b-code-v1',25:'mistral-early-code-v1',26:'glmv-primary-v1'}
SUFFIXES={'.py','.txt','.md','.sh','.toml','.yaml','.yml','.json','.jsonl','.pdf','.ipynb','.jinja'}
SPECIAL={'README.md','LICENSE','Notice','NOTICE','LICENSE.txt','Notice.txt','README_CN.md','README_zh_cn.md'}


def scope(i,r):
    paths=defaultdict(list)
    versions={}
    expected={}
    for stem in SCOPE[i].split():
        manifest=BASE/(stem+'.json')
        versions[stem]=digest(manifest)
        raw=manifest.read_text('utf8')
        assert i==24 or r['old'] in raw
        linked=re.findall(r'https://(?:raw\.githubusercontent\.com|github\.com)/'+re.escape(r['repo'])+
                          r'/(?:blob/|raw/)?'+r['old']+r'/([^"?#\n]+)',raw,flags=re.I)
        for k in linked:
            p=unquote(k)
            if r['path'] and not p.startswith(r['path']+'/'):continue
            if Path(p).suffix in SUFFIXES or p in SPECIAL:
                paths[p].append(stem)
        if i==20:
            for entry in read(manifest)['files']:
                if Path(entry['path']).suffix in SUFFIXES or entry['path'] in SPECIAL:
                    paths[entry['path']].append(stem)
                    expected[entry['path']]=entry['blob_sha']
        if i==25:
            for entry in read(manifest)['code_files']:
                if entry['commit']==r['old']:
                    paths[entry['repository_path']].append(stem)
                    expected[entry['repository_path']]=entry['blob_sha']
        if i==24:
            for entry in read(manifest)['local_source_inventory']:
                local=entry['path']
                assert 'transformers4.57.3/models/hunyuan_v1_' in local
                p='src/transformers/'+local.split('transformers4.57.3/')[1]
                paths[p].append(stem)
    for p in r['differences']:
        if p in SPECIAL and r['differences'][p]['old']:
            paths[p].append('changed root documentation')
    assert paths and all(not p.startswith('/') and '..' not in p.split('/') for p in paths)
    return {k:sorted(set(v)) for k,v in sorted(paths.items())},versions,expected


def get(repo,key):
    for attempt in range(3):
        try:
            response=API.github('repos/'+repo+'/git/trees/'+key+'?recursive=1')
            assert not response['truncated'] and response['tree'] and API.OID.fullmatch(response['sha'])
            time.sleep(.55)
            return {e['path']:e['sha'] for e in response['tree'] if e['type']=='blob'}
        except ValueError:
            if attempt==2:raise
            time.sleep(3)


def trees(i,r,side,paths):
    if i==24:
        files={}
        for stem in sorted({k.rsplit('/',1)[0] for k in paths}):
            obj=r['differences'][stem][side]
            assert obj['kind']=='dir'
            files.update({stem+'/'+k:v for k,v in get(r['repo'],obj['id']).items()})
        return files
    if i in (22,23):
        # The previous receipt already contains the file IDs for edited direct children.
        from urllib.parse import quote
        data=API.github('repos/'+r['repo']+'/contents/'+quote(r['path'])+'?ref='+r[side])
        listing=sorted([x['path'],x['sha'],x['type']] for x in data)
        import json
        assert API.digest(json.dumps(listing).encode())==r[side+'Listing']
        return {x['path']:x['sha'] for x in data if x['type']=='file'}
    return get(r['repo'],r[side])


def main():
    records=read(SOURCE)['records']
    assert set(SCOPE)=={i for i,r in enumerate(records) if r['service']=='github'}
    findings=[]
    totals=Counter()
    for i in SCOPE:
        row=records[i]
        paths,versions,expected=scope(i,row)
        a,b=[trees(i,row,side,paths) for side in ('old','later')]
        assert paths.keys()<=a.keys(),(i,paths.keys()-a.keys())
        assert all(a[p]==v for p,v in expected.items())
        results=[]
        for p,origin in paths.items():
            state='unchanged' if b.get(p)==a[p] else ('changed' if p in b else 'absent')
            results.append(dict(path=p,origin=origin,old=a[p],later=b.get(p),state=state,
                      equalOtherPaths=sorted(k for k,v in b.items() if v==a[p] and p!=k)))
        counts=Counter(x['state'] for x in results)
        totals.update(counts)
        print(i,dict(counts),flush=True)
        findings.append(dict(repo=row['repo'],old=row['old'],later=row['later'],versions=versions,
                             counts=counts,entries=results))
    result=dict(driver=digest(SELF),input=digest(SOURCE),items=findings,counts=totals)
    print(dict(totals),flush=True)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,result)
    assert read(out)==result


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    main()
