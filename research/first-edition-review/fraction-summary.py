"""Cross-check provenance, search, transfer and link reports after a complete local rehearsal."""
from hashlib import sha1
from importlib import import_module
from urllib.parse import urlsplit
from pathlib import Path
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

PREFIX='fractions-'
proofs={}
def load(name):
    file=HERE/(PREFIX+name+'.json')
    proofs[name]=digest(file)
    return read(file)


def check(work):
    assert __debug__
    reviewed=load('checked')
    head=reviewed['commit']
    assert digest(HERE/'fraction-site.py')==reviewed['driver']
    assert all(digest(HERE/k)==v for k,v in reviewed['inputs'].items())
    packed=load('transport')
    manifest=packed['prepared']
    site=manifest['site']
    inventory=manifest['tree_deployed']
    reader=packed['reader']
    assert manifest['commit']==reader['commit']==head
    assert not any((manifest['uploaded'],manifest['deployable'],packed['uploaded'],reader['online']))
    assert manifest['rehearsal'] and manifest['tag']==reader['tag']=='first-edition-rehearsal'
    assert manifest['driver']==digest(HERE/'preview-transport.py')
    assert manifest['consumer']==digest(ROOT/'publishing/site_release.py')
    assert manifest['packer']==digest(HERE/'pages-payload.py')
    assert reader['checker']==digest(ROOT/'publishing/check_site.py')
    assert manifest['review_sha256']==proofs['checked']
    assert manifest['preview_sha256']==digest(work/'pages-preview.json')
    assert manifest['physical']['files']+manifest['mapped']['files']==manifest['logical']['files']
    assert inventory==packed['read_back']
    assert site['files']==inventory['files']==reader['checks']+packed['other']['files']
    assert site['bytes']==inventory['bytes']==sum(reader['bytes'].values())+packed['other']['bytes']
    assert site['local']==169 and site['remote']==manifest['release']['files']==29
    assert packed['transferred']==manifest['gzip_bytes']+manifest['release']['bytes']
    assert packed['local_http_responses']==1+site['remote']
    assert reader['transport']==manifest['gzip_sha256'] and manifest['gzip_bytes']>0
    assert packed['tests']==11
    assert packed['lint']==read(HERE/'reader-links-transport.json')['lint']
    for key,value in packed['files'].items():
        parent=ROOT/('.github/workflows' if key=='pages.yml' else 'publishing')
        assert digest(parent/key)==value
    entry=load('external')
    assert entry['commit']==head and entry['review']==proofs['checked']
    assert entry['source']==reviewed['added_external_placement']
    assert entry['fetch_driver']==digest(HERE/'weights-full-external.py')
    assert entry['driver']==digest(Path(__file__))
    assert entry['html']['found'] and entry['html']['status']==entry['raw']['status']==200
    assert entry['raw']['sha256']==digest(ROOT/'.references'/entry['local'])
    assert entry['blob']=='be79f5f7693ec33fe3ee498ca62af28e3d8bb33b'
    assert reviewed['visual']==dict(matching_sets=4,each=8,checked_states=224)
    excluded=manifest['excluded']
    assert set(excluded)=={'labs/145-expert-cache/.gitignore','labs/146-mode-boundaries/.gitignore'}
    for key,(size,sha) in excluded.items():
        f=ROOT/'docs/public'/key
        assert size==f.stat().st_size and digest(f)==sha
    logical=reviewed['pages']['local_build']['logical']
    assert site['files']+len(excluded)==logical['files']==manifest['logical']['files']
    assert site['bytes']+sum(pair[0] for pair in excluded.values())==logical['bytes']==manifest['logical']['bytes']
    assert load('postings')['pages']['verified']==load('postings')['normal']['verified']
    assert load('index')['added']==[load('search')['targets'][-1]['first']]
    return dict(commit=head,inputs=proofs,driver=digest(Path(__file__)),uploaded=False,release=False,
                restored=inventory,local_gets=reader['checks']+packed['other']['files'],
                verified_external_delta=1,visual=reviewed['visual'],http_bytes=packed['transferred'])


def external(proxy):
    assert __debug__
    reviewed=load('checked')
    source=reviewed['added_external_placement']
    url,fragment,article=source
    assert not fragment and article=='course-answer-verifiers'
    assert urlsplit(url).hostname=='github.com'
    local='datawhalechina/self-llm/models/Qwen3/10-Qwen3_8B_GRPO.ipynb'
    rev='e0fe14a35123f5cab6d32cb9e716b571bf0994cf'
    assert url=='https://github.com/'+local.replace('/models/',f'/blob/{rev}/models/')
    fetcher=import_module('weights-full-external')
    fetcher.pages[url]=Path(local).name
    html,_=fetcher.fetch(url,proxy)
    address=url.replace('github.com','raw.githubusercontent.com').replace('/blob/','/')
    raw,b=fetcher.fetch(address,proxy,True)
    assert html.get('found') and b,(html,raw)
    assert (ROOT/'.references'/local).read_bytes()==b
    blob=sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    assert blob=='be79f5f7693ec33fe3ee498ca62af28e3d8bb33b'
    write(HERE/(PREFIX+'external.json'),dict(commit=reviewed['commit'],source=source,review=proofs['checked'],
          fetch_driver=digest(HERE/'weights-full-external.py'),driver=digest(Path(__file__)),
          html=html,raw=raw,local=local,blob=blob))
    print(html['status'],raw['status'],blob)


if __name__=='__main__':
    if sys.argv[1]=='external':
        external(sys.argv[2] if len(sys.argv)>2 else None)
    else:
        result=check(Path(sys.argv[1]).resolve(strict=True))
        write(HERE/(PREFIX+'joined.json'),result)
        print(result)
