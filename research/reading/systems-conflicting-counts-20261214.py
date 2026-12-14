"""Count distinct records, compare pinned notices, check workflow references without running nodes."""
from collections import defaultdict
from io import BytesIO
import json
import pickletools
from zipfile import ZipFile
import yaml

from systems_attachment_evidence import Attachments,cache,media

IDS = [438,444,1800,2153,2154,4638,4788,4809,5473,5681,5998]
PREVIOUS = media.MAN/"systems-workbook-coverage-20261214.json"
PIN = "3c1c41f32f4aadddef598527f54e766461b61dd25567d5a7040c4a8068fead47"


def notices(b):
    lines = {i:b.raw(i).decode('utf-8-sig').splitlines() for i in [438,1800,4638,4788,4809,5473,5998]}
    assert lines[438][0].strip()=='Apache License' and 'Version 2.0' in lines[438][1]
    assert any('APPENDIX:' in s for s in lines[438])
    assert b.used[1800]['git']==b.used[4788]['git'] and b.raw(1800)==b.raw(4788)
    assert 'Attribution-NonCommercial-ShareAlike 4.0 International' in lines[1800][0]
    assert lines[1800][0] in lines[5998][0] and len(lines[5998])==14
    assert any('creativecommons.org/licenses/by-nc-sa/4.0/' in s for s in lines[5998])
    headers,bodies = set(),set()
    for i in (4638,4809,5473):
        assert lines[i][0]=='MIT License'
        intro,rest = ' '.join(' '.join(lines[i]).split()).split('Permission is hereby granted')
        headers.add(intro)
        bodies.add(rest)
    assert len(headers)==3 and len(bodies)==1
    return dict(line_counts={k:len(v) for k,v in lines.items()},identical_bytes=[1800,4788],
                shared_mit_body_after_whitespace_normalization=[4638,4809,5473])


def conversations(b):
    full = [json.loads(x) for x in b.raw(444).splitlines()]
    assert json.loads(b.raw(443))==full and json.loads(b.raw(442))==full[:100]
    assert 'dataset/huanhuan.json' in b.raw(446).decode()
    groups = defaultdict(set)
    for r in full:
        assert set(r)=={'instruction','input','output'} and r['input']==''
        groups[r['instruction']].add(r['output'])
    def rows(part):
        return {(r['instruction'],r['output']) for r in part}
    first,rest = rows(full[:100]),rows(full[100:])
    assert len(full)==3729 and len(first|rest)==3617 and len(groups)==3491
    assert sum(len(v)>1 for v in groups.values())==50
    assert len(first&rest)==2 and len({k for k,v in first}&{k for k,v in rest})==10
    return dict(rows=len(full),distinct_examples=len(first|rest),instructions=len(groups),
                multi_response=50,shared_instructions=10,shared_examples=2)


def workflow(b):
    with ZipFile(BytesIO(b.raw(5681))) as z:
        assert len(z.infolist())==2 and sum(x.file_size for x in z.infolist())==56664
        meta,g = sorted([yaml.safe_load(z.read(n)) for n in z.namelist()],key=len)
    assert all(meta['main'][v]==g[v] for v in ('name','id','icon'))
    nodes = g['nodes']
    assert [x['type'] for x in nodes]==['start','end','llm']+['plugin']*6
    lookup = {n['id']:i for i,n in enumerate(nodes)}
    assert len(lookup)==9
    links = [(lookup[e['source_node']],lookup[e['target_node']]) for e in g['edges']]
    assert len(links)==13
    assert set(links)=={(2,1)}|{(0,i) for i in range(3,9)}|{(i,2) for i in range(3,9)}
    fields = []
    for i in [1,2]:
        for item in nodes[i]['parameters']['node_inputs']:
            ref = item['input']['value']
            j = lookup[ref['ref_node']]
            field = ref['path']
            assert field in nodes[j]['parameters']['node_outputs'] and (j,i) in links
            fields.append((j,i,field))
    assert fields==[(2,1,'output'),(5,2,'articles'),(6,2,'articles'),(7,2,'articles'),
                    (8,2,'articles'),(4,2,'items'),(3,2,'items')]
    probe = fields[:]
    probe[2] = probe[1]
    assert len(probe)==7 and len(set(probe))==6
    assert all(k in nodes[j]['parameters']['node_outputs'] and (j,i) in links for j,i,k in probe)
    missing = {j for j,i in links if i==2}-{j for j,i,k in probe if i==2}
    assert missing=={6}
    return dict(node_order='zero based',edges=links,refs=fields,synthetic_missing=sorted(missing),
                yaml=yaml.__version__,external_calls=False)


def exports(b):
    p = media.MAN/'llm-deploy-export-20261214.json'
    assert media.digest(p.read_bytes())=='8135e5cebe7429fffe50d298313685eb5c3d34a81d8c8bbd9a7d340d96a37b80'
    e = media.read(p)['evidence']
    for i in (2153,2154):
        data = b.raw(i)
        row = b.used[i]
        prior = e['nonmedia']['files'][row['path']]
        assert prior==dict(size=len(data),blob=row['git'],sha256=row['sha256'])
    assert e['fixed']['input']==[1,3,384,640] and e['fixed']['output']==[1,15120,85]
    with ZipFile(BytesIO(data)) as z:
        assert z.testzip() is None
        assert sum(s.startswith('archive/data/') for s in z.namelist())==358
        stream = pickletools.genops(z.read('archive/data.pkl'))
        op,n,_ = next(stream)
        assert op.name=='PROTO' and n==2 and 1+sum(1 for _ in stream)==34297
    return dict(prior=p.name,prior_sha256=media.digest(p.read_bytes()),crc_ok=True,
                unpickled=False,reran_onnx=False)


def check(b):
    return dict(notices=notices(b),conversation=conversations(b),workflow=workflow(b),exports=exports(b))


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
