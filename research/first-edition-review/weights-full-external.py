"""Recheck public link additions in both full renders, and retry earlier proceedings timeouts."""
from datetime import datetime,timezone
from hashlib import sha1,sha256
import sys
from urllib.parse import urlsplit
import requests

from collections import Counter
from importlib import import_module
from pathlib import Path
from part17_reader_zip import HERE,ROOT,digest,read,write
scan=import_module('reader-link-http')
def count(folder,kind):
    return Counter((url,f,p) for url,uses in scan.links(folder,kind,read(scan.CAT)).items()
                   if not scan.own(url) for p,f in uses)


# Blob identities returned by GitHub's contents API for these four fixed refs.
code = {
    'https://github.com/huggingface/transformers/blob/v4.37.2/src/transformers/tokenization_utils.py':
        ('50a42b4bb5de52e53f5d400c449fc7730d36269b', 'tokenized_text.extend(self._tokenize(token))'),
    'https://github.com/huggingface/peft/blob/v0.11.1/src/peft/tuners/lora/model.py':
        ('6148bdcead73a828b5e9da59f812ab4f92edf616', 'target.update_layer('),
    'https://github.com/huggingface/peft/blob/v0.11.1/src/peft/tuners/lora/layer.py':
        ('f5848db1e940c45a8fe32eb26509ce014fb46103', 'self.lora_A[adapter_name]'),
    'https://github.com/usnistgov/trec_eval/blob/ba38899cbd4de0fb699b47f39b64ef1c107e4a5c/m_map_cut.c':
        ('a247239a78ea513b9cc4e8091c441c9060005e87', 'sum / (double) res_rels.num_rel'),
}
pages = {
    'https://huggingface.co/EleutherAI/pythia-70m/tree/de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852':'tokenizer.json',
    'https://huggingface.co/zai-org/chatglm3-6b/blob/e9e0406d062cdb887444fe5bd546833920abd4ac/tokenizer_config.json':'tokenizer_config.json',
    'https://huggingface.co/tencent/Hunyuan-A13B-Instruct/blob/290ddb9a56ed23c2c83a1c8081533e58925df952/config.json':'config.json',
    'https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Hunyuan-A13B-Instruct':'Hunyuan-A13B-Instruct',
}
for key in code:
    pages[key]=key.rsplit('/',1)[1]


def fetch(url,proxy,raw=False):
    assert scan.public(url) and urlsplit(url).hostname in {'github.com','huggingface.co','raw.githubusercontent.com'}
    record=dict(time=datetime.now(timezone.utc).isoformat(timespec='seconds'),url=url)
    try:
        with requests.Session() as s:
            s.trust_env=False
            if proxy:
                s.proxies.update(https=proxy)
            with s.get(url,timeout=(8,20),stream=True,allow_redirects=False) as response:
                record.update(status=response.status_code)
                if response.status_code!=200:
                    return record,None
                buf=bytearray()
                for chunk in response.iter_content(65536):
                    buf.extend(chunk)
                    if len(buf)>8<<20:
                        raise ValueError('response too large')
                record.update(bytes=len(buf),sha256=sha256(buf).hexdigest())
                if not raw:
                    record.update(marker=pages[url],found=pages[url].encode().lower() in buf.lower())
                return record,bytes(buf)
    except requests.RequestException as err:
        record['error']=type(err).__name__
        return record,None


def run(work,prior,proxy):
    assert __debug__
    def verify(folder,name):
        index = read(HERE/(name+'-index.json'))
        for kind in ['normal','pages']:
            assert digest(folder/(kind+'-preview.json'))==index['localPreview'][kind]
        return index['commit']
    head=verify(work,'weights')
    before=verify(prior,'graph-paths')
    assert read(HERE/'weights-index.json')['previous']==before
    old=count(prior,'normal')
    new=count(work,'normal')
    assert new==count(work,'pages')
    assert not old-new
    delta=new-old
    assert {url for url,f,p in delta}==set(pages) and delta.total()==11
    result=[]
    for url in sorted(pages):
        uses=[dict(lesson=p,fragment=f,count=n) for (u,f,p),n in delta.items() if u==url]
        row,_=fetch(url,proxy)
        row.update(uses=uses)
        if url in code:
            sha,token=code[url]
            raw=url.replace('github.com','raw.githubusercontent.com').replace('/blob/','/')
            meta,b=fetch(raw,proxy,True)
            row.update(raw=meta,expected_blob=sha)
            if b:
                meta['blob']=sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
                assert meta['blob']==sha
                lines=b.decode().splitlines()
                for item in uses:
                    marks=[int(k.lstrip('L')) for k in item['fragment'].split('-')]
                    assert 1<=marks[0]<=marks[-1]<=len(lines)
                    assert any(token in line for line in lines[marks[0]-1:marks[-1]])
                meta.update(lines=len(lines),fragment_verified=True)
        result.append(row)
        print(urlsplit(url).hostname,row.get('status'),row.get('found'),row.get('raw',{}).get('status'),flush=True)
    retry=import_module('joined-book-external')
    checks=[]
    for item in read(HERE/'graph-paths-external.json')['observations']:
        if item.get('error'):
            assert urlsplit(item['url']).hostname=='proceedings.neurips.cc'
            obs=retry.get(item['url'],proxy)
            obs.pop('markers',None)
            checks.append(obs)
    proof=dict(commit=head,previous=before,driver=digest(Path(__file__)),observations=result,
               prior_placements=old.total(),added_placements=delta.total(),retried=checks,
               previous_evidence=digest(HERE/'graph-paths-external.json'))
    write(HERE/'weights-external.json',proof)
    print('retried',[(o.get('status'),o.get('found'),o.get('same_pdf'),o.get('error')) for o in checks])


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else None)
