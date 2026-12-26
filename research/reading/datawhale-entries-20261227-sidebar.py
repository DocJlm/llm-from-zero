"""Check literal sidebar links against the six pinned trees. Read no scripts or external pages."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path
from urllib.parse import unquote,urlsplit
import json
import posixpath
import re

SELF=Path(__file__).resolve()
source=import_module('datawhale-sites-20261227')
ledger=import_module('datawhale-texts-20261227')
first=SELF.with_name('datawhale-entries-20261227.json')


def verify():
    docs=source.files()
    entries=json.loads(first.read_bytes())['items']
    _,fixed,rows,_=ledger.index()
    books=[k.split('/')[0] for k,v in entries.items() if v['docsify']]
    assert len(books)==6
    def inspect(n):
        doc=docs[n]
        repo=doc['repository']
        assert doc['commit']==fixed[repo]['commit']==entries[n+'/docs/index.html']['commit']
        path='docs/_sidebar.md'
        files={r['path']:r for r in doc['files']}
        meta=files[path]
        raw=source.load(doc,meta)
        source.verify(raw,meta)
        assert meta['blob_sha']==entries[n+'/docs/index.html']['entries'][path]
        text=raw.decode('utf-8-sig')
        links=[]
        for j,line in enumerate(text.splitlines(),1):
            if '](' not in line:continue
            items=re.findall(r'\[([^]]+)\]\(([^)]+)\)',line)
            assert len(items)==line.count('](')
            for title,addr in items:
                url=urlsplit(addr)
                if url.scheme or url.netloc:
                    links.append(dict(line=j,link=addr,method='external'))
                    continue
                part=unquote(url.path)
                target=posixpath.normpath('docs/'+part.lstrip('/'))
                if not target.startswith('docs/'):
                    links.append(dict(line=j,link=addr,method='outside_docs'))
                    continue
                direct=target in files
                if not direct and not target.endswith('.md') and target+'.md' in files:
                    target+='.md'
                if target not in files:
                    links.append(dict(line=j,link=addr,method='missing',path=target))
                    continue
                key=(repo,target)
                status,ref=ledger.classify(key,rows)
                notes=[[name,i] for r,name,i in rows.get(key,[]) if r['status']==status]
                links.append(dict(line=j,link=addr,method='exact' if direct else 'suffix',path=target,
                                   blob=files[target]['blob_sha'],status=status,notes=notes))
        assert len(links)==text.count('](')
        return n,dict(commit=doc['commit'],sha256=source.sha(raw),blob=meta['blob_sha'],bytes=len(raw),
                      links=links,targets=len(set(x['path'] for x in links if 'blob' in x)),
                      methods=dict(Counter(x['method'] for x in links)),
                      marks=dict(Counter(x.get('status','unchecked') for x in links)))
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=dict(pool.map(inspect,books))
    return dict(program=source.sha(SELF.read_bytes()),ledger=source.sha(Path(ledger.__file__).read_bytes()),
                source=source.sha(first.read_bytes()),books=results,executedUpstream=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    summary=verify()
    for n,v in summary['books'].items():
        print(n,len(v['links']),v['targets'],v['methods'],v['marks'])
        for x in v['links']:
            if x['method']!='exact' or not x.get('notes'):print(x['line'],x['method'],x['link'])
    dest=SELF.with_suffix('.json')
    if dest.exists():
        assert summary==json.loads(dest.read_bytes())
    else:
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(summary,f,ensure_ascii=False,indent=2)
            f.write('\n')
