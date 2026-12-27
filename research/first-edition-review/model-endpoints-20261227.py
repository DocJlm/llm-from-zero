"""Join a frozen link sweep with targeted retries, rendered article headings and site anchors."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import requests

probe=import_module('model-source-links')
SELF=Path(__file__).resolve()
HERE=SELF.parent
REPORT=HERE/'model-source-links-20261227.json'
BROWSER=HERE/'model-source-browser-20261227.json'
PIN='ad67eb2fbf4556eb50a940974fdcfd0a66fa8e3a'


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def check(site):
    data=json.loads(REPORT.read_bytes())
    assert data['input']==PIN and data['script']==sha(Path(probe.__file__)) and data['temporaryRemoved']
    assert sha(probe.CATALOG)==data['catalog_sha256']
    assert subprocess.check_output(['git','show',PIN+':docs/.vitepress/theme/data/catalog.json'],cwd=probe.ROOT)==probe.CATALOG.read_bytes()
    assert data['urls']==len(data['records'])==447 and data['citations']==462
    retries=[]
    with TemporaryDirectory(dir=probe.ROOT/'.references',prefix='models-recheck-') as temp, requests.Session() as client:
        client.headers['User-Agent']='llm-from-zero source link verification/1.0'
        for i,item in enumerate(data['records']):
            current=item.get('title_check',item)
            if current['outcome'] not in ('html_title','pdf_prefix','html_prefix_without_title'):
                print(current['outcome'],item['url'],flush=True)
                new=probe.probe(client,item['url'],Path(temp),limit=393216,tag='-title')
                print(new['outcome'],new.get('title'),flush=True)
                retries.append(dict(position=i,original=current['outcome'],retry=new))
                assert new.get('status') in (200,206)
                data['records'][i]=dict(new,citations=item['citations'])
    assert not Path(temp).exists()
    browser=json.loads(BROWSER.read_bytes())
    assert browser['script_sha256']==sha(HERE/'model-source-browser.js') and browser['temporaryRemoved']
    no_title={k['url'] for k in data['records'] if k.get('title_check',k)['outcome']=='html_prefix_without_title'}
    assert no_title=={v['url'] for v in browser['items']} and len(no_title)==4
    for v in browser['items']:
        assert v['url']==v['final'] and v['title']==v['heading'] and v['http']==200
        labels={'glm-5.1':'GLM-5.1','glm-5.2':'GLM-5.2','glm-5.3':'GLM-5.3','glm-5.3-flash':'GLM-5.3-Flash'}
        assert v['heading'].split(':',1)[0]==labels[v['url'].split('/')[-1]] and v['text_length']>10000
    counts=probe.Counter(k.get('title_check',k)['outcome'] for k in data['records'])
    assert set(counts)=={'pdf_prefix','html_title','html_prefix_without_title'}
    rendered=probe.verify_rendered(site/'pages',report=data)
    assert rendered['placements']==462 and rendered['model_pages']==103
    parent=site.parent
    build=json.loads((parent/'build.json').read_bytes())
    assert build['private']==PIN and build['manifest']==sha(site/'manifest.json') and not build['uploaded']
    return dict(program=sha(SELF),input=PIN,source=build['source'],manifest=build['manifest'],sweep=sha(REPORT),
                renderedTitles=sha(BROWSER),results=counts,retries=retries,rendered=rendered,temporaryRemoved=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions')
    site,=Path(sys.argv[1]).resolve(strict=True).glob('pages-*')
    record=check(site)
    print(record['results'],record['rendered'])
    with SELF.with_suffix('.json').open('x',encoding='utf8') as target:
        json.dump(record,target,ensure_ascii=False,indent=2)
        target.write('\n')
