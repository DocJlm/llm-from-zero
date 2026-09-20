"""Acquire only public Gemma3n documents/configs; never model weights."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import urllib.request
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'.references/google-primary/gemma3n'


def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 research reader'})
    with urllib.request.urlopen(req,timeout=45) as response:return response.read(),response.geturl()


def main():
    DEST.mkdir(parents=True,exist_ok=True)
    records=[]
    pages={
        'overview':'https://ai.google.dev/gemma/docs/gemma-3n',
        'developer-guide':'https://developers.googleblog.com/en/introducing-gemma-3n-developer-guide/',
        'model-card':'https://ai.google.dev/gemma/docs/gemma-3n/model_card',
        'releases':'https://ai.google.dev/gemma/docs/releases',
    }
    for name,url in pages.items():
        raw,final=get(url);path=DEST/(name+'.html');path.write_bytes(raw)
        soup=BeautifulSoup(raw,'html.parser')
        body=soup.select_one('.devsite-article-body') or soup.select_one('.blocks-container') or soup.select_one('article') or soup.find('main')
        if body is None:raise RuntimeError('missing article')
        for node in body.select('script,style'):node.decompose()
        text=body.get_text('\n',strip=True)
        textpath=DEST/(name+'.txt');textpath.write_text(text,encoding='utf-8')
        imgs=[{'alt':x.get('alt',''),'src':x.get('src',''),'srcset':x.get('srcset','')} for x in body.select('img')]
        links=[{'text':x.get_text(' ',strip=True),'url':x.get('href')} for x in body.select('a[href]')]
        records.append({'kind':'web','name':name,'url':url,'final_url':final,
                        'snapshot_at':datetime.now(timezone.utc).isoformat(),
                        'html_sha256':hashlib.sha256(raw).hexdigest(),'html_path':path.relative_to(ROOT).as_posix(),
                        'text_sha256':hashlib.sha256(textpath.read_bytes()).hexdigest(),
                        'text_path':textpath.relative_to(ROOT).as_posix(),'text_chars':len(text),'images':imgs,'links':links})
    models=['gemma-3n-E2B','gemma-3n-E4B','gemma-3n-E2B-it','gemma-3n-E4B-it']
    for model in models:
        meta,_=get('https://huggingface.co/api/models/google/'+model)
        info=json.loads(meta);rev=info['sha'];directory=DEST/'hf'/model;directory.mkdir(parents=True,exist_ok=True)
        for name in ['README.md','config.json','generation_config.json','processor_config.json','preprocessor_config.json','chat_template.jinja']:
            url=f'https://huggingface.co/google/{model}/resolve/{rev}/{name}'
            entry={'kind':'hf','repository':'google/'+model,'commit':rev,'path':name,'url':url}
            try:
                raw,_=get(url);path=directory/name;path.write_bytes(raw)
                entry.update(local=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            except Exception as error:entry.update(error=str(error))
            records.append(entry)
    manifest=ROOT/'research/manifests/gemma3n-primary.json'
    manifest.write_text(json.dumps({'acquisition_only':True,'records':records},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'manifest':str(manifest),'pages':[(r['name'],r['text_chars'],len(r['images'])) for r in records if r['kind']=='web'],
                      'files':[(r['repository'],r['path'],r.get('bytes'),r.get('error')) for r in records if r['kind']=='hf']},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
