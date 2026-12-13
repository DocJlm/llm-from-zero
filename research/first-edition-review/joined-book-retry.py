"""Keep the two proceedings timeouts and retry just those exact links."""
from importlib import import_module
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit

from part17_reader_zip import HERE,digest,read,write
checker = import_module('joined-book-external')


def run(proxy):
    assert __debug__
    original = HERE/'graph-paths-external.json'
    prior = read(original)
    assert prior['driver']==digest(HERE/'joined-book-external.py')
    todo = [item for item in prior['observations'] if item.get('error')]
    assert len(todo)==2 and all(a['error']=='ReadTimeout' and urlsplit(a['url']).hostname=='proceedings.neurips.cc' for a in todo)
    checks=[]
    for row in todo:
        for conn in [None,proxy]:
            if conn is None and checks and checks[-1]['url']==row['url']:
                break
            obs=checker.get(row['url'],conn)
            pages=obs.pop('markers',[])
            obs['route']='proxy' if conn else 'direct'
            if pages:
                assert all(pages[n-1] for n in row['page_targets'])
                obs.update(checked_pages=row['page_targets'])
            checks.append(obs)
            print(obs,flush=True)
            time.sleep(3)
            if obs.get('status') is not None:
                break
    write(HERE/'graph-paths-external-retry.json',dict(commit=prior['commit'],prior=digest(original),
          driver=digest(Path(__file__)),observations=checks))


if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)>1 else None)
