"""Verify the metadata endpoint, the alternative paper and both publisher titles separately."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import requests
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
papers=import_module('reading-sources-20261227')
MODELS=HERE/'model-directories-20261227.json'
ORIGINAL=ROOT/'research/reading/history-eliza-20261212.json'
ACCESS=ROOT/'research/reading/history-eliza-access-20261212.json'
DOI='https://doi.org/10.1145/365153.365168'
LINK='https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf'
FIRST='https://www.kimi.com/news/kimi-k3-2-flash'
SECOND='https://api-docs.deepseek.com/news/news261214/'


def fetch(client,url,limit):
    with client.get(url,stream=True,timeout=(10,40)) as response:
        assert response.status_code==200 and response.url==url
        block=bytearray()
        for piece in response.iter_content(65536):
            block.extend(piece)
            assert len(block)<=limit
        return bytes(block)


def main():
    pages,_=papers.records()
    ref=pages['papers/eliza']
    assert ref['originalUrl']==DOI and ref['sources'][0]['url']==LINK
    earlier=read(ORIGINAL)['paper']
    assert earlier['pdf']==LINK and earlier['physical_pages']==10
    release=pages['papers/flash-task-time']
    assert [r['url'] for r in release['sources'][:2]]==[FIRST,SECOND]
    data,=[s['url'] for s in pages['papers/minimax-music3']['sources'] if '/api/models/' in s['url']]
    sources=read(MODELS)['records']
    snapshot,=[r for r in sources if r['repo']=='MiniMaxAI/MiniMax-Music3']
    assert data=='https://huggingface.co/api/models/'+snapshot['repo']+'/revision/'+snapshot['old']+'?blobs=true'
    previous=read(ACCESS)['entries'][0]
    with TemporaryDirectory() as tmp,requests.Session() as session:
        session.headers['User-Agent']='llm-from-zero bibliography verification/1.0'
        api=json.loads(fetch(session,data,1_000_000))
        assert api['id']==snapshot['repo'] and api['sha']==snapshot['old']
        parts=sorted([r['rfilename'],r['blobId'],r['size']] for r in api['siblings'])
        assert len(parts)==88 and sha256(json.dumps(parts).encode()).hexdigest()==snapshot['oldListing']
        pdf=fetch(session,LINK,2_000_000)
        assert pdf.startswith(b'%PDF-') and len(pdf)==earlier['bytes'] and sha256(pdf).hexdigest()==earlier['sha256']
        with session.get(DOI,allow_redirects=False,stream=True,timeout=25) as resp:
            assert resp.status_code==previous['status']==302 and previous['url']==DOI
            assert resp.headers['Location']==previous['target']
        titles=[papers.links.probe(session,u,Path(tmp),limit=393216,tag='-title') for u in (FIRST,SECOND)]
        assert all(t['status']==200 and t['outcome']=='html_title' for t in titles)
    assert not Path(tmp).exists()
    record=dict(driver=digest(SELF),metadata=dict(url=data,repo=api['id'],revision=api['sha'],
               files=len(parts),listing=snapshot['oldListing'],prior=digest(MODELS)),
               doi=DOI,redirect=previous['target'],doiResponse=previous['status'],redirectOnly=True,
               copy=dict(url=LINK,sha256=sha256(pdf).hexdigest(),bytes=len(pdf),prior=digest(ORIGINAL)),
               jointTitle=release['originalTitle'],publisher=titles,temporaryRemoved=True)
    print(record['copy']['bytes'],record['metadata']['files'],[t['title'] for t in titles])
    dest=SELF.with_suffix('.json')
    assert not dest.exists()
    write(dest,record)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
