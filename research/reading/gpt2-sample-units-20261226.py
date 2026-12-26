"""Compare frozen GPT-2 generation files without printing, executing or republishing sample text."""
from collections import Counter
from datetime import datetime
from hashlib import sha1, sha256
from itertools import combinations, groupby
from pathlib import Path
import json
import re
import subprocess
import sys
import unicodedata

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
DATA=ROOT/'.references/gpt-release-check-20261226'
TARGET=ROOT/'research/manifests'/SELF.with_suffix('.json').name
PINS=[
 'e3e1ad5b7a55c1b9aa3ac9e67023f62d3f314f26',
 'f46b1dd93ca3106dbf8204ad3d1d90dc7a8aaf62',
 '0503b1b24969ccbaf93a5d05f2c2588dabff1c46',
 'b5ef71a922efc2357f2e668182a58d80414c7e03',
 'dd75299dfec802cc0ee8b7bcc7ac4c2d05622bf8',
 'f35fa1d920e9d2d0690f66d03aa3f76b3c59230e',
 'fbae7db92a722d85b8ab058a6076d22963dc8ce9',
 'd98291d2ae0761eff6d12f0e4e52e93c7e847eb2',
]
FILES=['gpt-2-samples/'+p+q+'.txt' for p in ('conditional','unconditional') for q in ('','-t07','-topk40')]
MARK=re.compile(rb'^={40} SAMPLE ([1-9]\d*) ={40}\n',re.M)
ANSWER=re.compile(rb'^={20} COMPLETION ([1-9]\d*) ={20}\n',re.M)
API='repos/openai/gpt-2/'


def source(key,path,options=()):
    dest=DATA/key
    if not dest.exists():
        if '--fetch' not in sys.argv:
            raise SystemExit('Missing optional source. Run with --fetch and the GitHub CLI to obtain the pinned text.')
        raw=subprocess.check_output(['gh','api',*options,API+path],timeout=120)
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:
            f.write(raw)
    return dest.read_bytes()


def catalog():
    args=('--jq','[.[]|{id:.sha,time:.commit.committer.date,subject:(.commit.message|split("\\n")[0])}]')
    times={row['id']:row['time'] for row in json.loads(source(
        'code.json','commits?until=2019-11-10T00:00:00Z&per_page=100',args))}
    dates=[times[h] for h in PINS]
    assert dates==sorted(dates) and all(d.endswith('Z') for d in dates)
    assert [datetime.strptime(d,'%Y-%m-%dT%H:%M:%SZ').date().isoformat() for d in dates]==[
        '2019-02-14']*2+['2019-05-03']*3+['2019-08-20']+['2019-11-05']*2
    trees=[]
    for pin in PINS:
        record=json.loads(source('tree-'+pin[:6]+'.json','git/trees/'+pin+'?recursive=1'))
        assert record['sha']==pin and not record['truncated']
        trees.append({v['path']:v for v in record['tree'] if v['type']=='blob'})
    return times,trees


def check_source(raw,row):
    oid=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert oid==row['sha'] and len(raw)==row['size']


def parse(data,conditional):
    starts=list(MARK.finditer(data))
    assert starts and starts[0].start()==0
    assert [int(m[1]) for m in starts]==list(range(1,len(starts)+1))
    pairs=[]
    for i,m in enumerate(starts):
        block=data[m.end():starts[i+1].start() if i+1<len(starts) else len(data)]
        cuts=list(ANSWER.finditer(block))
        assert len(cuts)==int(conditional)
        if cuts:
            cut=cuts[0]
            assert cut[1]==m[1] and block[:cut.start()].strip()
            prompt,output=block[:cut.start()],block[cut.end():]
        else:
            prompt,output=b'',block
        assert output.strip()
        pairs.append((prompt,output))
    return pairs


def normalized(b):
    return ' '.join(unicodedata.normalize('NFKC',b.decode('utf8')).casefold().split())


def measure(data,conditional):
    pairs=parse(data,conditional)
    assert len(pairs)==500
    counts=dict(records=len(pairs),different_outputs=len({y for x,y in pairs}),
                different_stripped=len({y.strip() for x,y in pairs}),
                different_pairs=len(set(pairs)))
    if not conditional:
        return counts,set()
    prompts={x for x,y in pairs}
    runs=[list(g) for k,g in groupby(pairs,lambda row:row[0])]
    assert len(runs)==len(prompts)==125 and all(len(g)==4 for g in runs)
    distinct=[len({y for x,y in g}) for g in runs]
    assert sum(distinct)==counts['different_outputs']==counts['different_pairs']
    assert len({normalized(p) for p in prompts})==125
    counts.update(prompts=len(prompts),copies=4,first_prompt_bytes=len(pairs[0][0]),
                  answers_per_prompt=dict(sorted(Counter(distinct).items())),
                  repeated_groups=[[i*4+1,num] for i,num in enumerate(distinct) if num<4])
    return counts,prompts


def run():
    times,trees=catalog()
    inputs=[]
    def blob(i,path):
        row=trees[i][path]
        h=row['sha']
        raw=source('file-'+h,'git/blobs/'+h,('-H','Accept: application/vnd.github.raw+json'))
        check_source(raw,row)
        inputs.append(dict(revision=i,path=path,blob=h,bytes=len(raw),sha256=sha256(raw).hexdigest()))
        return raw
    texts=[blob(i,'README.md').decode('utf8') for i in range(len(PINS))]
    assert '117M' in texts[1] and '345M' in texts[2] and '774M' in texts[5]
    assert 'original parameter counts were wrong' in texts[5]
    assert texts[6]==texts[7] and 'gpt-2-samples' in texts[3] and 'gpt-2-samples' not in texts[4]
    labels=[]
    for i in [2,5,6]:
        raw=blob(i,'DEVELOPERS.md')
        labels.append([v.decode() for v in re.findall(rb'^python3 download_model\.py (\d+M)$',raw,re.M)])
    assert labels==[['117M','345M'],['124M','355M','774M'],['124M','355M','774M','1558M']]
    for i in [2,3]:
        assert set(n for n in trees[i] if n.startswith('gpt-2-samples/'))==set(FILES)
    assert all(n not in trees[4] for n in FILES)
    assert all(trees[2][n]['sha']==trees[3][n]['sha'] for n in FILES)
    assert blob(0,'gpt2-samples.txt')==blob(1,'gpt2-samples.txt')==blob(3,FILES[3])
    results={}
    sets=[]
    for i,name in enumerate(FILES):
        results[name],prefixes=measure(blob(3,name),i<3)
        if i<3:
            sets.append(prefixes)
    for fn in (lambda x:x,normalized):
        rows=[{fn(x) for x in prompts} for prompts in sets]
        assert len(set.union(*rows))==375
        assert all(not left&right for left,right in combinations(rows,2))
    assert [r['different_outputs'] for r in results.values()]==[488,492,494,500,500,500]
    assert results[FILES[0]]['repeated_groups']==[[93,1],[137,1],[145,1],[377,2],[425,3]]
    demo=b'='*40+b' SAMPLE 1 '+b'='*40+b'\nP\n'+b'='*20+b' COMPLETION 1 '+b'='*20+b'\nA\n'
    assert parse(demo,True)==[(b'P\n',b'A\n')]
    rejected=0
    for bad in [demo+demo,demo.replace(b'COMPLETION 1',b'COMPLETION 2'),
                demo.replace(b'P\n',b''),demo.replace(b'A\n',b''),demo.replace(b'COMPLETION',b'ANSWER')]:
        try:
            parse(bad,True)
        except AssertionError:
            rejected+=1
    assert rejected==5
    return dict(program=sha256(SELF.read_bytes()).hexdigest(),repository='openai/gpt-2',
                timeline=[dict(id=h,utc=times[h]) for h in PINS],commands=labels,
                source_files=inputs,measurements=results,files=6,rows=3000,
                conditional_exact_prompts=375,exact_pairwise_overlap=[0,0,0],
                normalized_pairwise_overlap=[0,0,0],negative_tests=rejected,
                generated=False,quality_evaluation=False,raw_text_republished=False)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--fetch']):
        raise SystemExit('Enable Python assertions, optional --fetch')
    receipt=run()
    raw=(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n').encode()
    if TARGET.exists():
        assert TARGET.read_bytes()==raw
    else:
        with TARGET.open('xb') as f:
            f.write(raw)
    print(receipt['rows'],receipt['conditional_exact_prompts'],receipt['exact_pairwise_overlap'])
