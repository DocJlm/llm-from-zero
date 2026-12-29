"""Inventory drive-qualified Windows user directories in distributed ZIP payloads, in memory."""
from collections import Counter
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import re
import subprocess
import sys
from part11_proof import ROOT,HERE,digest,git,read,sha

SELF=Path(__file__).resolve()
PIN='2bd343f569c6c538bf3349387f832f2cab61ec5e'
CHART='docs/public/labs/archive-checksums.txt'
RX=re.compile(rb'(?i)[a-z]:[\\/]+users[\\/]+([^\\/\r\n"]{1,120})[\\/]')
MASK=re.compile(rb'_{1,120}')
FIELD='reader-ten-20261229.json'


def audit():
    chart=git(PIN,CHART)
    previous=read(HERE/FIELD)
    assert previous['released'] and not previous['uploaded']
    assert sha(chart)==previous['pages']['checksums']
    items=[line.split('  ',1) for line in chart.decode().splitlines()]
    assert len(items)==len(set(p for _,p in items))==201
    counts=Counter()
    hits={}
    def inspect(data,where,level):
        assert level<=12
        with ZipFile(BytesIO(data)) as z:
            for file in z.infolist():
                if file.is_dir():
                    continue
                counts['members']+=1
                raw=z.read(file)
                if raw.startswith(b'PK\x03\x04') and file.filename.lower().endswith('.zip'):
                    counts['nestedZip']+=1
                    inspect(raw,where,level+1)
                    continue
                # No usernames, absolute paths, log text or account fingerprints in the receipt.
                matches=RX.findall(raw)
                if not matches:
                    continue
                masked=sum(bool(MASK.fullmatch(x)) for x in matches)
                counts['masked']+=masked
                if masked==len(matches):
                    continue
                n=len(matches)-masked
                counts['unmasked']+=n
                counts['files']+=1
                row=hits.setdefault(where,Counter())
                row['occurrences']+=n
                row['members']+=1
                if level:
                    row['nested']+=1
                row['json']+=int(file.filename.endswith(('.json','.jsonl')))
    with subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for i,(key,path) in enumerate(items,1):
            assert path.startswith('labs/') and path.endswith('.zip')
            proc.stdin.write((PIN+':docs/public/'+path+'\n').encode())
            proc.stdin.flush()
            oid,kind,size=proc.stdout.readline().split()
            assert kind==b'blob'
            raw=proc.stdout.read(int(size))
            assert sha(raw)==key and proc.stdout.read(1)==b'\n'
            inspect(raw,path,0)
            del raw
            if i%40==0:print('checked',i,len(hits),flush=True)
        proc.stdin.close()
        assert proc.wait()==0
    return dict(author=PIN,chart=sha(chart),reader=previous['build']['source'],readerReceipt=digest(HERE/FIELD),
                driver=digest(SELF),packages=len(items),counts=counts,flagged=hits,uploaded=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    report=audit()
    dest=SELF.with_suffix('.json')
    if dest.exists():
        assert read(dest)==report
    else:
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write('\n')
    print(report['counts'],len(report['flagged']))
