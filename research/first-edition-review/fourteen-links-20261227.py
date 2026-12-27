"""Check the network targets for four revised lessons, keeping no downloaded page."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urldefrag
import json
import time
import requests
from part17_reader_zip import HERE,read,digest

SELF=Path(__file__).resolve()
EXAMPLES=HERE/'channels-and-steps-20261227.json'
sweep=import_module('reading-sources-20261227').links


def run():
    groups=read(EXAMPLES)['newReferences']
    names=[u for group in groups.values() for u in group]
    targets=sorted(set(urldefrag(x).url for x in names))
    assert len(names)==14 and len(targets)==12
    results={}
    with TemporaryDirectory() as tmp,requests.Session() as client:
        client.headers['User-Agent']='llm-from-zero reading references check/1.0'
        for url in targets:
            trials=[]
            for attempt in range(3):
                row=sweep.probe(client,url,Path(tmp),limit=393216,tag='-title-'+str(attempt))
                trials.append(row)
                if row['outcome']=='html_title':break
                time.sleep(3)
            results[url]=trials
            print(row['outcome'],row.get('status'),str(row.get('title'))[:83],flush=True)
            time.sleep(.6)
    assert not Path(tmp).exists()
    return dict(program=digest(SELF),prior=digest(EXAMPLES),probe=digest(Path(sweep.__file__)),
                placements=len(names),unique=len(results),scope='HTML titles without fragments',
                checked=results,released=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use assertions')
    data=run()
    with SELF.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write('\n')
