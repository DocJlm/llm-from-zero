"""Trace five remaining experiment-page entries from the old path inventory."""
from importlib import import_module
import sys

from part17_reader_zip import HERE,digest,read

prior=import_module('voice-pairs-20261228-versions')
historical=prior.site.index
PIN='f674def797b188358f139dbf457398e29c9184ff'
PROGRAMS={'gate-gradient':'gate-gradient','mode-146':'mode-triples','mode-147':'mode-triples',
          'counter-weights':'counter-weights','residual-frames':'residual-frames'}
INDEX='experiment-entries-20261228'


def audit():
    seen,rest,revised=prior.audit()
    before,after=[read(HERE/(INDEX+'-'+suffix+'.json')) for suffix in ['before','after']]
    assert before['program']==after['program']==digest(HERE/(INDEX+'.mjs'))
    assert before['source']==after['source']==prior.site.END
    versions={row['path']:row for row in after['checked']}
    assert len(versions)==6 and before['titles']==after['titles']==560
    assert all(r['rank']==1 for r in after['rows'])
    for row in before['checked']:
        k=row['path']
        assert versions[k]['questions']==row['questions']==6
        assert row['before']==versions[k]['before'] and row['after']==versions[k]['after']
    assert versions['docs/zh-cn/labs/reference-voice.md']['after']==revised['docs/zh-cn/labs/reference-voice.md']
    packages=set()
    helper=digest(HERE/'lab_archive_20261228.py')
    for stem,program in PROGRAMS.items():
        name=stem+'-20261228'
        review=read(HERE/(name+'.json'))
        assert review['author']==PIN and review['released'] is True
        assert review['program']==digest(HERE/(program+'-20261228.py')) and review['helper']==helper
        entry=review['results']
        for record in ([entry['pack']] if 'pack' in entry else entry['packs'].values()):
            assert record['archive'] not in packages
            packages.add(record['archive'])
        [(path,original)]=review['pages'].items()
        key=path.removeprefix('docs/zh-cn/').removesuffix('.md')
        assert key in rest and key not in seen
        assert historical.page_sha(historical.BASE,path)==historical.page_sha(PIN,path)==versions[path]['before']==original
        assert versions[path]['after']!=original
        seen[key]=(name,INDEX+'-after')
        rest.remove(key)
        revised[path]=versions[path]['after']
    for key in ('1-26-4','2-3-5'):
        data=read(HERE/('fit-compare-'+key+'-20261228.json'))
        assert data['author']==PIN and data['helper']==helper and data['program']==digest(HERE/'fit-compare-20261228.py')
        assert data['results']['pack']['archive'] in packages
    assert len(packages)==8
    assert len(seen)==52 and sum(k.startswith('labs/') for k in seen)==24
    assert len(rest)==34 and all(k.startswith('papers/') for k in rest)
    print('8 packages checked, 24 lab and 28 paper records located, 34 papers to trace')
    return seen,rest,revised


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('unexpected arguments')
    seen,rest,_=audit()
    if sys.argv[1:]:
        for key in rest:print(key)
    else:
        for key,(review,version) in sorted(seen.items()):print(key,review,version)
