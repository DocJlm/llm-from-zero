"""Resolve two same-name files against their own directories. Never install their dependencies."""
from collections import Counter
from pathlib import Path
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.specifiers import SpecifierSet

import systems_detached_media as cache
from systems_media_evidence import D, rows, digest, read
from systems_image_batch import ImageBatch

REPO = 'datawhalechina/llm-universe'
PRIOR = '808f50713f7384a5565ec7b2fe1b654a81132595cf0e90e66838219f7d3eb4b1'
PINS = {
    'langchain-0.3.0':'faa2460fe06f3abae0a9b0d35a5707df026977a6f80bd7ae3d669d250f4200a3',
    'langchain-0.1.11':'041a1667669b5471de8e8bd0b83756ba7bbc461233cfdb01b340fa6cd90ec00b',
    'langchain-community-0.0.29':'36b38b7810566769dbde24359b1553e82c233b4fa1c2b989bed3fdc42d495778',
    'langchain-community-0.3.0':'8746dd173597ca245c9a535f043f72705ec133655dbb3f9102c12d468c9ebec9',
    'langchain-openai-0.2.0':'9f73dc73f18824b5a85cdf19849be06762f54e8798c396931128bf95ad018757',
    'langchain-openai-0.1.1':'ac28713067249ef00c54f1da736257fe1be095c74791206920883eaffcfb54b0',
    'langchain-chroma-0.1.4':'9b437cdf9bce124acf26fdbd83a00cc51cd5524c6844c158762a1617a6891216',
}


def parse(text):
    result = {}
    counts = Counter()
    for line in text.splitlines():
        if not line.strip():
            continue
        req = Requirement(line)
        key = canonicalize_name(req.name)
        spec, = req.specifier
        assert spec.operator=='==' and not req.marker and not req.url
        assert result.setdefault(key,spec.version)==spec.version
        counts[key]+=1
    return result,{k:v for k,v in counts.items() if v>1}


def metadata(pins, versions):
    results = []
    for item,expected in sorted(PINS.items()):
        raw = cache.cache_root()/'.references'/Path(__file__).stem/(item+'.json')
        assert digest(raw.read_bytes())==expected,item
        info = read(raw)['info']
        name,version = canonicalize_name(info['name']),info['version']
        assert item==name+'-'+version
        owner, = [k for k,v in pins.items() if v.get(name)==version]
        deps = [Requirement(t) for t in info['requires_dist']]
        matches = []
        for python in versions:
            rule, = [r for r in deps if canonicalize_name(r.name)=='langchain-core' and
                     (r.marker is None or r.marker.evaluate({'python_version':'.'.join(python.split('.')[:2])}))]
            allowed = {k:v['langchain-core'] in rule.specifier for k,v in pins.items()}
            matches.append(dict(python=python,accepts_python=python in SpecifierSet(info['requires_python']),
                                spec=str(rule.specifier),accepts_core=allowed))
            if python=='3.11':
                assert allowed[owner] and sum(allowed.values())==1
        results.append(dict(url=f'https://pypi.org/pypi/{name}/{version}/json',sha256=expected,
                            owner=owner,python_requires=info['requires_python'],checks=matches))
    return results


if __name__=='__main__':
    with cache.detached():
        rows_by_id = dict(enumerate(rows(D/'systems-corpus-media-audit.jsonl'),1))
        reps = [1307,1308,1309,1310,1311,1312,1313,1314,1315,1316,1337,1342,1344,1345,1346,1347,1348,1367,1375,1377,1378,1379,1380,1381,1382,1383,1384,1385,1386,1387,1388,1389,1390,1391,1392,1393,1394,1395,1396,1397]
        include = {rows_by_id[i]['blob_sha'] for i in reps}
        expected = [i for i,r in rows_by_id.items() if r['blob_sha'] in include and
                    r['repository']==REPO and r['reading_status']=='unrecorded']
        assert len(expected)==110 and sum(bool(rows_by_id[i].get('source_references')) for i in expected)==76
        batch = ImageBatch(__file__,'llm-universe-dialogue-20261214',PRIOR,expected,repo=REPO)
        base,first = parse(batch.document(r'requirements\.txt'))
        c7,second = parse(batch.document(r'notebook/C7 .*/requirements\.txt'))
        assert not first and second=={'chromadb':2} and len(base)==16 and len(c7)==25
        overlap = sorted(set(base)&set(c7))
        assert len(overlap)==12 and [k for k in overlap if base[k]==c7[k]]==['python-dotenv']
        displayed = {'fastapi':'0.110.0','gradio':'4.20.0','ipython':'8.22.2'}
        assert all(name not in base and c7[name]==v for name,v in displayed.items())
        records = metadata(dict(root=base,chapter7=c7),['3.8.18','3.11'])
        urls = {r['url'] for r in records}
        assert len(urls)==7
        proof = dict(duplicate=second,intersection={k:[base[k],c7[k]] for k in overlap},
                     screenshot_metadata=displayed,requirements=records,installed=False,
                     opened_cloud=False,cache=digest(Path(cache.__file__).read_bytes()))
        batch.finish(proof,expected_unique=40)
