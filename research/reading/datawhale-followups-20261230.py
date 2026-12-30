"""Link later observations to a frozen path table. Never rewrite the historical grades."""
from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
import json
from pathlib import Path

PIN='93c1ff4131883aa282f494c29757005219af7ca8'
TRACE='research/manifests/visible-and-sent-20261228.json'
PREFIX='research/reading/'
KEYS=('repository','commit','path','blob_sha','bytes','sha256')


def verify_record(item, files, versions):
    repo,path=item['repository'],item['path']
    if versions.get(repo)!=item['commit'] or (repo,path) not in files:
        raise ValueError('补查对象与原仓库、提交或路径不符')
    original=files[repo,path]
    if any(item[k]!=original[k] for k in ('blob_sha','bytes')):
        raise ValueError('文件对象或长度不符 '+path)
    if original.get('sha256') not in (None,item['sha256']):
        raise ValueError('材料摘要不符 '+path)
    if len(item['sha256'])!=64 or any(c not in '0123456789abcdef' for c in item['sha256']):
        raise ValueError('摘要格式不符 '+path)
    return repo,path


def verify_media(item, raw):
    if sha256(raw).hexdigest()!=item['followup_sha256']:
        raise ValueError('原补查记录已变更')
    where=item['location']
    if where.startswith('line '):
        line=int(where.split()[1])
        if line<1: raise ValueError('行号须从一算起')
        record=json.loads(raw.splitlines()[line-1])
        if not all(item[k]==record[k] for k in KEYS) or record['status']!='partial':
            raise ValueError('原位置与分文件记录不对应')
        return None
    data=json.loads(raw)
    group,field=where.split('.',1)
    digest=item['sha256']
    if group=='observed':
        row=data[group][field]
        assert data['commit']==item['commit'] and row['path']==item['path'] and row['sha256']==digest
        return 'rag-arrows-20261227','按固定图号核可见部分与原图结构。密集标签、遮挡、边界与嵌入动图分别注明。'
    if group=='sources':
        assert field==item['path'] and data['revision']==item['commit'] and data[group][field]==digest
        return 'base-crop-zero-20261226','补查 PDF 绘图边界及第 413 页算例。600 页阅读范围另记，裁出和黑图部分未补写。'
    if group=='observations':
        row,=[q for q in data[group] if q['id']==field]
        assert row['sha256']==digest and row['elapsed_ms']>=row['period']>0
        return 'sglang-playback-20261226','按原时长播放后抽帧，核关键时点。播放记录不等于逐张审阅浏览器采样。'
    raise ValueError('未知证据位置 '+where)


def collect(git,start,summary,status,files,previous):
    @cache
    def frozen(name):
        return git('show',PIN+':'+name)
    versions={key:value['commit'] for key,value in summary['repositories'].items()}
    assert len(files)==summary['pathCount'] and files.keys()==status.keys()
    history=json.loads(frozen(TRACE))
    assert history['previous']==previous and history['statusChanges']==0
    assert history['driver']==sha256(frozen(PREFIX+'visible-and-sent-20261228.py')).hexdigest()
    pending={(r,p):refs for r,p,refs in summary['partialOnly']}
    old={}
    rows=defaultdict(list)
    identities={}
    def remember(item):
        key=verify_record(item,files,versions)
        identity={k:item[k] for k in KEYS}
        assert identities.setdefault(key,identity)==identity
        return key
    for item in history['followups']:
        key=remember(item)
        assert key not in old and pending[key]==item['prior'] and status[key]=='partial'
        old[key]=(item['followup'],item['location'])
        media=verify_media(item,frozen(item['followup']))
        if media:
            stem,scope=media
            note=PREFIX+stem+'.md'
            assert frozen(note)
            rows[key].append(dict(note=note,ledger=item['followup'],location=item['location'],
                                  scope=scope,kind='supplement'))
    assert old.keys()==pending.keys() and len(old)==15
    additions=git('diff','--name-status','--no-renames',start,PIN,'--',PREFIX+'*.jsonl')
    files_added=0
    counts=Counter()
    for line in additions.decode().splitlines():
        action,path=line.split('\t',1)
        if Path(path).parent.as_posix()!=PREFIX.rstrip('/'): continue
        assert action=='A'
        files_added+=1
        note=path[:-6]+'.md'
        assert frozen(note)
        for n,raw in enumerate(frozen(path).splitlines(),1):
            item=json.loads(raw)
            key=remember(item)
            assert item['read_scope'].strip() and item['observation'].strip()
            assert item['status'] in ('partial','full_text_read')
            if path.endswith('/companion-flow-20261228.jsonl'):
                origin,num=item['prior'].split('#L')
                source=json.loads(frozen(PREFIX+origin).splitlines()[int(num)-1])
                assert source['status']=='partial' and all(source[k]==item[k] for k in KEYS)
                receipt=json.loads(frozen(PREFIX+'companion-flow-20261228.json'))
                assert receipt['notes']==sha256(frozen(path)).hexdigest()
            record=dict(note=note,ledger=path,location='line '+str(n),scope=item['read_scope'],
                        kind=item['status'],observation=item['observation'])
            rows[key].append(record)
            counts[item['status']]+=1
    assert files_added==7 and counts=={'partial':18,'full_text_read':13}
    assert len(rows)==len(identities)==37
    for key,address in old.items():
        assert sum((r['ledger'],r['location'])==address for r in rows[key])==1
    totals=Counter(status[key] for key,items in rows.items() for row in items if row['kind']=='full_text_read')
    assert totals=={'full_text_read':11,'no-direct-note':2}
    assert sum(r['kind']=='supplement' for items in rows.values() for r in items)==7
    results={k:dict(source=identities[k],records=records) for k,records in rows.items()}
    return results,dict(pin=PIN,paths=len(results),historicalPartial=len(old),addedLogs=files_added,
                        addedRows=dict(counts),fullByOldStatus=dict(totals),mediaLocators=7,statusChanges=0)


def verify_sources(records,roots,blob):
    """Optional, strictly local. Check every matching copy without materializing missing files."""
    counts=Counter()
    for (repo,path),info in sorted(records.items()):
        data=info['source']
        copies=0
        for root in roots:
            candidate=root/repo/path
            if not candidate.exists():continue
            if not candidate.is_file() or candidate.resolve(strict=True)!=candidate or not candidate.is_relative_to(root):
                raise ValueError('快照路径异常 '+path)
            raw=candidate.read_bytes()
            if len(raw)!=data['bytes'] or sha256(raw).hexdigest()!=data['sha256'] or blob(raw)!=data['blob_sha']:
                raise ValueError('快照文件不符 '+path)
            copies+=1
        if not copies:raise FileNotFoundError(repo+'/'+path)
        counts.update(paths=1,copies=copies,bytes=data['bytes'])
    return dict(counts)
