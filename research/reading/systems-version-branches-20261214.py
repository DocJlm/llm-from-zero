"""Inspect configuration structure and evaluate the explicit version branches. Do not install packages."""
from collections import Counter,defaultdict
from configparser import ConfigParser
from importlib.metadata import version
from pathlib import Path
import tomllib
from xml.etree import ElementTree as ET

from packaging.markers import Marker
from packaging.specifiers import SpecifierSet

from systems_attachment_evidence import Attachments,cache,media

IDS = [1,60,92,99,139,170,212,215,437,1799,1979,1981,1982,1987,1993,1994,2024,2228,
       2371,2713,3186,3191,4142,4172,4248,4271,4279,4308,4326,4332,4378,4502,4528,4580,
       4604,4637,4662,4682,4707,4727,4729,4783,4785,4787,4789,4824,4876,4882,4884,4917,
       4956,5021,5049,5051,5092,5107,5186,5229,5248,5273,5279,5295,5472,5535,5555,5585,
       5587,5619,5620,5621,5996,5997]
PREVIOUS = media.MAN/"systems-conflicting-counts-20261214.json"
PIN = "a3f2ec56debdfcd00346e67e88eeb09fc8a8561ee6195f036b440c4533d9c033"


def locked(text):
    data = tomllib.loads(text)
    requires = data['requires-python']
    names = defaultdict(list)
    for pkg in data['package']:
        names[pkg['name']].append(pkg)
    multiple = {name:values for name,values in names.items() if len(values)>1}
    per_version = {}
    for v in ['3.10.0','3.11.0','3.12.0','3.13.0']:
        if v not in SpecifierSet(requires):
            continue
        active = {}
        for name,values in multiple.items():
            matches = []
            for item in values:
                conditions = item['resolution-markers']
                assert conditions and all('python_full_version' in c for c in conditions)
                if any(Marker(c).evaluate({'python_full_version':v}) for c in conditions):
                    matches.append(item['version'])
            chosen, = matches
            active[name]=chosen
        per_version[v]=active
    return dict(requires=requires,entries=len(data['package']),names=len(names),duplicates=per_version)


def check(b):
    tables = {}
    for i in IDS:
        name = Path(b.rows[i]['path']).name
        text = b.raw(i).decode('utf-8-sig')
        lines = text.splitlines()
        active = [v.strip() for v in lines if v.strip() and not v.strip().startswith('#')]
        if name=='uv.lock':
            result = locked(text)
        elif name=='.gitignore':
            result = dict(lines=len(lines),active=len(active),exceptions=sum(v.startswith('!') for v in active))
        elif name.startswith('mvnw'):
            result = dict(markers=text.count('distributionUrl'))
        elif name=='Dockerfile':
            c = Counter(v.split()[0] for v in active)
            result = {k:c[k] for k in ('FROM','COPY','RUN')}
        elif name=='pytest.ini':
            fields = ConfigParser(interpolation=None)
            fields.read_string(text)
            result = list(fields['pytest'])
        elif name=='.gitattributes':
            assert all(s.endswith('eol=lf') for s in active)
            result = len(active)
        elif name=='.editorconfig':
            assert active==['root = true','[*]','charset = utf-8']
            result = len(active)
        elif name=='sources_full.opml':
            tree = ET.fromstring(text)
            all_items = list(tree.iter('outline'))
            items = [item.attrib['xmlUrl'] for item in all_items if 'xmlUrl' in item.attrib]
            assert len(items)==len(set(items))==24 and len(all_items)==27
            result = dict(outlines=len(all_items),items=len(items),grouping=len(all_items)-len(items))
        elif name=='run_daily.ps1':
            assert active[-1]=='& $python $main' and any('if' in s and '$python' in s for s in active)
            guide = b.raw(4725).decode('utf-8-sig')
            assert 'run_daily.ps1' in guide and 'sources_full.opml' in guide
            result = dict(guide_reference=True,ran=False)
        elif name=='.dockerignore':
            assert {'docs/','*.md','frontend/node_modules/'}<=set(active)
            result = len(active)
        else:
            assert name=='nginx.conf'
            c = Counter(v.split()[0] for v in active)
            result = {k:c[k] for k in ('server','location','proxy_pass','try_files')}
        tables[i]=result
    assert tables[4884]==dict(server=1,location=2,proxy_pass=1,try_files=1)
    assert tables[5620]==1 and tables[5996]==8
    assert 'markers' in tables[5279] and 'testpaths' in tables[4876]
    assert b.raw(1981)==b.raw(1993) and b.raw(1982)==b.raw(1994)
    assert sum('active' in x for x in tables.values() if isinstance(x,dict))==46
    locks = [i for i,v in tables.items() if isinstance(v,dict) and 'entries' in v]
    assert len(locks)==9
    assert [i for i in locks if tables[i]['entries']>tables[i]['names']]==[4308,5049,5585]
    for i in (4308,5049,5585):
        for v,s in tables[i]['duplicates'].items():
            expected = dict(networkx='3.4.2',numpy='2.2.6') if v=='3.10.0' else dict(
                networkx='3.5',numpy=('2.3.5' if i==5049 else '2.3.4'))
            assert s==expected
    return dict(packaging=version('packaging'),inventory=tables,
                objects=len({b.used[i]['git'] for i in IDS}),installed=False,ran_project=False)


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
