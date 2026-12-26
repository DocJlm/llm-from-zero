"""Compare frozen bilingual figure references, then test a local display decision on verified book inputs."""
from collections import Counter, defaultdict
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json

import systems_media_evidence as m
import systems_detached_media as cache

NAME = Path(__file__).stem
PRIOR = m.MAN/'all-in-rag-setup-20261226.json'
CHECK = '1d5329b5d80330f44dd9fbb97e393c17d042761fb9c137b7f335bc50d3c801d9'
REPO = 'datawhalechina/hello-agents'
BASE = 'https://raw.githubusercontent.com/datawhalechina/Hello-Agents/main/'
ROOT = m.D.parents[1]
LAB = 'labs/85-structured-output'
ARCHIVE = 'docs/public/labs/application-retrieval/application-retrieval.zip'


def figures():
    assert m.digest(PRIOR.read_bytes())==CHECK
    old = m.read(PRIOR)['progress']
    c = m.Corpus()
    assert m.progress(list(old['notes']),c.media)==old
    current = NAME+'.jsonl'
    notes = m.rows(m.D/current)
    after = m.progress([*old['notes'],current],c.media)
    assert len(notes)==75 and after['outside']==162
    groups, source, direct, order = defaultdict(list),{},Counter(),defaultdict(list)
    def document(name):
        if name not in source:
            source[name]=c.document(REPO,name)
        return source[name]
    assert b'by-nc-sa/4.0/' in document('README.md')
    for note in notes:
        i=note['row']
        r=c.media[i]
        assert r['repository']==REPO and r['commit']=='b4aca1af44b7a492b4bfdec5aa100d556c65db54'
        m.original(r)
        links=[]
        for ref in r['source_references']:
            path=ref['path']
            raw=document(path)
            if path.startswith('docs/chapter5/'):
                # Bind main-based URLs to this fixed checkout, without claiming a fresh fetch.
                needle='src="'+BASE+r['path']+'"'
                j,=[j for j,line in enumerate(raw.decode().splitlines(),1) if needle in line]
                order[path].append((j,i))
                links.append(dict(path=path,line=j,kind='main_url_mapped_to_fixed_path'))
                direct['chapter']+=1
            else:
                ref,=m.anchors(raw,path,r['path'])
                links.append(dict(path=path,line=ref['line'],kind='relative'))
                direct['relative']+=1
        assert len(links)==(1 if i<2361 else 2 if 2483<=i<=2547 else 4)
        groups[r['blob_sha']].append(dict(row=i,refs=links))
    images=[]
    for oid,locations in groups.items():
        chosen=locations[0]['row']
        meta=m.picture(m.verified(c.media[chosen]))
        assert all(c.media[loc['row']]['bytes']==meta['bytes'] for loc in locations)
        images.append(dict(representative=chosen,blob=oid,**meta,locations=locations))
    assert len(groups)==68 and sum(len(image['locations'])==2 for image in images)==7
    assert [r['representative'] for r in images if r['encoding']!='PNG']==[2274]
    assert next(r['encoding'] for r in images if r['representative']==2274)=='JPEG'
    assert direct=={'chapter':130,'relative':19}
    sequences={}
    for name,hits in order.items():
        seq=[i for _,i in sorted(hits)]
        assert sorted(seq)==list(range(2483,2548))
        sequences[name]=seq
        english='Chapter5-' in name
        checks={1093:'"shouldReply": true',1095:'"body"',1136:'$json.output',1139:'n8n-12',1146:'n8n-13'}
        for j,part in checks.items():
            assert part in document(name).decode().splitlines()[j-1-(4 if english else 0)]
    zh,en=sequences.values()
    assert zh==en and zh!=sorted(zh)
    return dict(images=images,sources=list(c.used.values()),refs=direct,reading_order=sequences,
                positions_different_from_filename_order=sum(a!=b for a,b in zip(zh,sorted(zh))),
                progress=after)


def preview(check):
    # Only a synthetic, explicitly eligible input can reach the positive branch here.
    if type(check.get('deliverable')) is not bool:
        return 'invalid'
    if check['deliverable'] is not True:
        return 'hold'
    return 'eligible'


def replay():
    expected=['eligible','hold','invalid','invalid','invalid','invalid','invalid','invalid']
    tests=[preview({'deliverable':v}) for v in (True,False,'true','false',1,0,None)]+[preview({})]
    assert tests==expected
    bundle=ROOT/ARCHIVE
    sums=(ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines()
    expected_sum,=[line.split('  ')[0] for line in sums if line.endswith('  '+ARCHIVE.removeprefix('docs/public/'))]
    assert expected_sum==m.digest(bundle.read_bytes())
    inputs=['validate.py','requirements.txt','fixtures.jsonl','schema.json','task.json','expectations.json']
    with TemporaryDirectory() as tmp,ZipFile(bundle) as pack:
        folder=Path(tmp)
        hashes={}
        for name in inputs:
            entry='application-retrieval/'+LAB+'/'+name
            assert pack.namelist().count(entry)==1
            body=pack.read(entry)
            assert (ROOT/LAB/name).read_bytes()==body
            hashes[name]=m.digest(body)
            (folder/name).write_bytes(body)
        packages={}
        for row in (folder/'requirements.txt').read_text('utf8').splitlines():
            name,pin=row.split('==')
            assert version(name)==pin
            packages[name]=pin
        spec=spec_from_file_location('local_check',folder/'validate.py')
        mod=module_from_spec(spec)
        spec.loader.exec_module(mod)
        _,task,validator,rows=mod.load_sources(folder)
        wanted={r['case_id']:r for r in m.read(folder/'expectations.json')['cases']}
        states,checks=Counter(),[]
        for row in rows:
            key=row['case_id']
            result=mod.inspect_answer(row['raw_text'].encode(),row['protocol_event'],validator,task)
            state=result['application_state']
            assert state==wanted[key]['application_state'] and result['deliverable'] is False
            assert preview(result)=='hold'
            states[state]+=1
            checks.append(dict(case=key,state=state,deliverable=result['deliverable']))
        assert set(wanted)=={c['case'] for c in checks} and len(checks)==len(wanted)
        assert next(c for c in checks if c['case']=='F01')['state']=='needs_human_review'
        return dict(package=ARCHIVE,sha256=m.digest(bundle.read_bytes()),inputs=hashes,
                    packages=packages,cases=checks,states=states,local_policy=tests,actions_executed=0)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with cache.detached():
        result=figures()
    result.update(previous=dict(file=PRIOR.name,sha256=CHECK),inputs={REPO:m.tree(REPO)[0]},
                  script=m.digest(Path(__file__).read_bytes()),table=m.digest(m.TABLE.read_bytes()),
                  helpers={Path(x.__file__).name:m.digest(Path(x.__file__).read_bytes()) for x in (m,cache)},
                  pillow=version('pillow'),lab=replay())
    (m.MAN/(NAME+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result['refs'],result['positions_different_from_filename_order'],result['progress']['paths'],
          result['progress']['outside'],result['lab']['states'])
