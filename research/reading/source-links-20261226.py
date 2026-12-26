"""Verify preserved link locations without contacting gated endpoints or running notebooks."""
from collections import Counter
from hashlib import sha1, sha256
from pathlib import Path
import json
import re

import fitz

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
REF = ROOT/'.references'
RECORD = ROOT/'research/manifests'


def read(path):
    return json.loads(path.read_bytes())


def blob(b):
    return sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()


def pinned(source, path):
    row, = [f for f in source['files'] if f['path']==path]
    data = (REF/source['repository']/path).read_bytes()
    assert (len(data),blob(data),sha256(data).hexdigest())==(row['bytes'],row['blob_sha'],row['sha256'])
    return data


def homework():
    prefix = 'Homework/HW10_AdversarialAttack/'
    notebook = prefix+'HW10-AdversarialAttack.ipynb'
    handout = prefix+'HW10.pdf'
    blank = prefix+'readme.md'
    src = read(RECORD/'datawhalechina--leedl-tutorial.json')
    assert src['commit']=='42006a081f7bd9b977bd830cc6baa9c83b1dfa07'
    nb, pdf = pinned(src,notebook), pinned(src,handout)
    work = REF/'leedl-source-history-20261226'
    prior,added,removed = [read(work/(k+'.json')) for k in ('intro','upload','removed')]
    assert added['sha']=='baf385f34b42fa8d5db025f572a0a35ebd905896'
    assert [x['sha'] for x in read(work/'history.json')]==[added['sha']]
    assert [x['sha'] for x in read(work/'recent.json')]==[removed['sha'],added['sha'],prior['sha']]
    assert [p['sha'] for p in added['parents']]==[prior['sha']]
    assert [p['sha'] for p in removed['parents']]==[added['sha']]
    earlier = read(work/'firsttree.json')
    assert earlier['sha']==prior['sha'] and not earlier['truncated']
    assert [(r['path'],r['size'],r['sha']) for r in earlier['tree'] if r['path'].startswith(prefix)]==[
        (blank,1,blob(b'\n'))]
    assert not {blob(nb),blob(pdf)} & {r['sha'] for r in earlier['tree']}
    def changes(commit):
        return sorted((f['filename'],f['status'],f['sha']) for f in commit['files'])
    assert changes(prior)==[(blank,'added',blob(b'\n'))]
    assert changes(added)==[(notebook,'added',blob(nb)),(handout,'added',blob(pdf))]
    assert changes(removed)==[(blank,'removed',blob(b'\n'))]
    raw = json.loads(nb)
    cells = raw['cells']
    kinds = Counter(c['cell_type'] for c in cells)
    empty = [i for i,c in enumerate(cells) if not ''.join(c['source']).strip()]
    assert kinds==dict(markdown=15,code=19) and empty==[32,33]
    assert set(raw['metadata'])=={'kernelspec','language_info'}
    assert not any('colab.research.google.com/drive/' in ''.join(c['source']) for c in cells)
    other = (REF/'leedl-vision-20261213/hw10.pdf').read_bytes()
    hashes = read(RECORD/'leedl-vision-20261213.json')['pdf']['10']
    links = {}
    for key,body in [('fixed',pdf),('course',other)]:
        assert sha256(body).hexdigest()==hashes[key]
        with fitz.open(stream=body,filetype='pdf') as document:
            assert len(document)==31
            links[key]=[(n,item['uri']) for n,p in enumerate(document,1) for item in p.get_links()
                        if 'colab.research.google.com/drive/' in item.get('uri','')]
    assert pdf!=other
    assert links['course']==links['fixed']==[(23,'https://colab.research.google.com/drive/1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO?usp=sharing')]
    return dict(source=src['commit'],commits=[dict(commit=v['sha'],date=v['commit']['committer']['date'],
                files=changes(v)) for v in [prior,added,removed]],earlier_entries=len(earlier['tree']),
                cells=dict(kinds),empty_zero_based=empty,distinct_pdfs=True,pdf_links=links)


def schedule():
    src = read(RECORD/'datawhalechina--learn-python-the-smart-way-v2.json')
    assert src['commit']=='9c683d7209e03a55fe6fba55a713c4cbfbd855f3'
    data = pinned(src,'docs/Schedule/schedule.md')
    links = [(i,url) for i,line in enumerate(data.decode().splitlines(),1) for url in
             re.findall(r'https://(?:hydro.ac/d/datawhale_p2s/homework/[a-f0-9]+|blog.csdn.net/limafang/article/details/\d+)',line)]
    assert [i for i,_ in links]==[7,8,9,10,11,12,30]
    folder = REF/src['repository']/'external'
    first = read(folder/'fetch-manifest.json')
    second = read(REF/'leedl-public-notebooks-20261211/hydro-recheck.json')
    assert [r['url'] for r in first]==[url for _,url in links]
    assert [r['url'] for r in second]==[url for _,url in links[:-1]]
    table = []
    payloads = set()
    for (line,url),row in zip(links,first,strict=True):
        assert row['final_url']==url and Path(row['path']).name==row['path']
        body = (folder/row['path']).read_bytes()
        lf = body.replace(b'\r\n',b'\n')
        assert sha256(lf).hexdigest()==row['sha256'] and len(lf)==row['bytes']
        record = dict(line=line,url=url,old_http=row['http_status'],listed_bytes=len(lf),
                      saved_bytes=len(body),crlf=body.count(b'\r\n'),lf_matches=True)
        if line<30:
            assert row['http_status']==403 and b'IP Address Blocked' in body
            assert len(body)==309 and len(lf)==302
            payloads.add(lf)
            later = second[line-7]
            assert later['status']==200 and later['title']=='Cerberus Challenge' and later['final']==url
            record.update(later_utc=later['utc'],later_http=later['status'],later_title=later['title'])
        else:
            assert body==lf and len(body)==2233 and row['http_status']==521
        table.append(record)
    assert len(payloads)==1
    return dict(source=src['commit'],schedule_blob=blob(data),links=table,distinct_denial_pages=len(payloads))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    print(json.dumps(dict(driver=sha256(SELF.read_bytes()).hexdigest(),homework=homework(),
                          schedule=schedule(),new_full_reads=0),indent=2,ensure_ascii=False))
