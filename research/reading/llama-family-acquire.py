"""Acquire only explicit research files; downloading does not mark them read."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from urllib.request import Request,urlopen
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/'.references/llama-family'
CACHE.mkdir(parents=True,exist_ok=True)
DATE='2026-09-20'


def get(url,path,max_bytes=35_000_000):
    path=CACHE/path
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        blob=path.read_bytes()
        final=url
    else:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero source reading'}),timeout=45) as response:
            final=response.url
            blob=response.read(max_bytes+1)
        if len(blob)>max_bytes:raise ValueError('research file exceeds bound')
        with path.open('xb') as stream:stream.write(blob)
    return blob,dict(url=url,final_url=final,path=path.relative_to(ROOT).as_posix(),
                     sha256=sha256(blob).hexdigest(),bytes=len(blob),acquired=DATE,
                     reading_status='downloaded_not_read')


def paper(item):
    label,version=item
    _,absrecord=get(f'https://arxiv.org/abs/{version}',f'papers/{label}/abstract.html')
    blob,record=get(f'https://arxiv.org/pdf/{version}',f'papers/{label}/source.pdf')
    if not blob.startswith(b'%PDF-'):raise ValueError('not PDF')
    pdf=PdfReader(CACHE/'papers'/label/'source.pdf')
    for i,page in enumerate(pdf.pages,1):
        dest=CACHE/'papers'/label/f'page-{i:03}.txt'
        if not dest.exists():
            with dest.open('x',encoding='utf-8') as f:f.write(page.extract_text() or '')
    record.update(arxiv=version,pages=len(pdf.pages),metadata={str(k):str(v) for k,v in (pdf.metadata or {}).items()})
    return [absrecord,record]


def repository(repo):
    label=repo.rsplit('/',1)[1]
    git=Path('C:/Users/___________/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/git/cmd/git.exe')
    checkout=CACHE/'repos'/label/'git-metadata'
    if not (checkout/'.git').exists():
        subprocess.run([str(git),'clone','--depth=1','--filter=blob:none','--no-checkout','--single-branch',
                        '--branch','main',f'https://github.com/{repo}.git',str(checkout)],check=True,capture_output=True)
    commit=subprocess.check_output([str(git),'-C',str(checkout),'rev-parse','HEAD'],text=True).strip()
    raw_tree=subprocess.check_output([str(git),'-C',str(checkout),'ls-tree','-r','-z',commit])
    names=[]
    for entry in raw_tree.decode('utf-8').split('\0'):
        if not entry:continue
        metadata,name=entry.split('\t',1)
        if metadata.split()[1]=='blob':names.append(name)
    records=[]
    for filename,obj in [('head.json',dict(sha=commit,method='git shallow blobless clone without checkout')),
                         ('tree.json',dict(commit=commit,blob_paths=names))]:
        destination=CACHE/'repos'/label/filename
        encoded=(json.dumps(obj,indent=2)+'\n').encode('utf-8')
        if not destination.exists():
            with destination.open('xb') as stream:stream.write(encoded)
        records.append(dict(repository=repo,commit=commit,path=destination.relative_to(ROOT).as_posix(),
                            sha256=sha256(destination.read_bytes()).hexdigest(),bytes=destination.stat().st_size,
                            acquired=DATE,reading_status='metadata_only',url=f'https://github.com/{repo}/tree/{commit}'))
    selected=[name for name in names if name=='README.md' or name.endswith('/MODEL_CARD.md') or name=='MODEL_CARD.md']
    for name in selected:
        _,rec=get(f'https://raw.githubusercontent.com/{repo}/{commit}/{name}',f'repos/{label}/{commit}/{name}',5_000_000)
        rec.update(repository=repo,commit=commit,upstream_path=name)
        records.append(rec)
    return records


if __name__=='__main__':
    output=ROOT/'research/reading/llama-family-acquisition.json'
    if output.exists():raise FileExistsError(output)
    records=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        papers=list(pool.map(paper,[('llama-1-v1','2302.13971v1'),('llama-2-v2','2307.09288v2'),
                                    ('llama-3-v3','2407.21783v3'),('code-llama-v3','2308.12950v3')]))
        repos=list(pool.map(repository,['meta-llama/llama','meta-llama/llama3','meta-llama/codellama','meta-llama/llama-models']))
    for group in papers+repos:records.extend(group)
    with output.open('x',encoding='utf-8') as stream:
        json.dump(dict(date=DATE,records=records),stream,ensure_ascii=False,indent=2)
        stream.write('\n')
    print(json.dumps([dict(path=r['path'],commit=r.get('commit'),pages=r.get('pages'),sha256=r['sha256'])
                      for r in records if r.get('pages') or r['path'].endswith('head.json')],indent=2))
