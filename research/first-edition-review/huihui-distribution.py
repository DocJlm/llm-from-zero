"""Locate these two exact WAVs in the tracked tree and supported archives, without extracting files."""
from collections import Counter, defaultdict
from hashlib import sha1, sha256
from io import BytesIO
from pathlib import Path
import json
import subprocess
import sys
import tarfile
from zipfile import ZipFile
from part17_reader_zip import ROOT, HERE, digest, read, write

LAB = ROOT / 'labs/114-multimodal-evidence/material-b-v1'
PATTERNS = ('*.zip','*.whl','*.tar.gz','*.tgz','*.tar')
SUFFIXES = tuple(p[1:] for p in PATTERNS)


def main(commit, *, expect_ledger=True):
    git = lambda *args: subprocess.check_output(['git',*args],cwd=ROOT)
    rev = git('rev-parse',commit+'^{commit}').decode().strip()
    listing = git('ls-tree','-r','-z',rev)
    tree = {}
    for row in listing.split(b'\0'):
        if row:
            head, name = row.split(b'\t',1)
            mode, kind, obj = head.split()
            if kind == b'blob':
                tree[name.decode()] = obj.decode()
    review = read(LAB/'material-review-v2.json')
    synth = read(LAB/'speech-generation.json')
    assert not synth['network_used'] and not synth['microphone_used'] and not review['assistant_listened']
    assert review['public_TTS_redistribution_review']=='pending_final_release_audit'
    wanted, blobs = {}, {}
    by_size = defaultdict(list)
    for item in review['files']:
        raw = (ROOT/item['path']).read_bytes()
        h = sha256(raw).hexdigest()
        assert h == item['sha256'] and len(raw)==item['bytes']
        blobs[tree[item['path']]]=item['id']
        assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==tree[item['path']]
        wanted[h]=item['id']
        by_size[len(raw)].append(h)
    git('diff','--quiet',rev,'--',*PATTERNS)
    copies = {name:blobs[obj] for name,obj in tree.items() if obj in blobs}
    archives = defaultdict(list)
    for name,obj in tree.items():
        if name.lower().endswith(SUFFIXES):
            archives[obj].append(name)
    counts=Counter()
    skipped=[]
    def walk(stream,filename,chain):
        found=[]
        def inspect(name, size, reader):
            path=chain+[name]
            if size in by_size:
                h=sha256(reader()).hexdigest()
                if h in wanted:
                    found.append(dict(chain=path,clip=wanted[h],sha256=h))
            if name.lower().endswith(SUFFIXES):
                if size>128*1024**2 or len(path)>6:
                    skipped.append([filename,path,size])
                else:
                    found.extend(walk(BytesIO(reader()),name,path))
        if filename.lower().endswith(('.zip','.whl')):
            with ZipFile(stream) as z:
                counts['zip_or_wheel']+=1
                for entry in z.infolist():
                    if not entry.is_dir():
                        inspect(entry.filename,entry.file_size,lambda:z.read(entry))
        else:
            with tarfile.open(fileobj=stream,mode='r:*') as tar:
                counts['tar']+=1
                for entry in tar:
                    if entry.isfile():
                        inspect(entry.name,entry.size,lambda:tar.extractfile(entry).read())
        return found
    hits=[]
    for obj,names in sorted(archives.items()):
        with (ROOT/names[0]).open('rb') as stream:
            found=walk(stream,names[0],[])
        if found:
            hits.append(dict(blob=obj,archives=sorted(names),members=found))
    assert not skipped, skipped
    ledger='docs/public/labs/audio-frame-ledger/audio-frame-ledger.zip'
    assert ledger in tree
    if expect_ledger:
        assert any(ledger in r['archives'] for r in hits)
    else:
        assert not hits, hits
        assert not any(name.startswith('docs/') for name in copies)
        original=read(HERE/'huihui-distribution.json')
        assert original['review']==digest(LAB/'material-review-v2.json')
        assert copies=={k:v for k,v in original['direct'].items() if k.startswith('labs/114-')}
        assert len(copies)==8
        for name in copies:
            assert digest(ROOT/name) in wanted
        assert set(n for n in tree if n.startswith('docs/public/labs/audio-frame-ledger/'))=={ledger}
    textzip='docs/public/labs/evidence-transcripts/evidence-transcripts.zip'
    assert textzip in tree and tree[textzip] in archives
    assert not any(textzip in r['archives'] for r in hits)
    report=dict(commit=rev,review=digest(LAB/'material-review-v2.json'),generation=digest(LAB/'speech-generation.json'),
                scripts=digest(LAB/'speech-scripts.json'),direct=copies,archive_paths=sum(map(len,archives.values())),
                distinct_archives=len(archives),containers_visited=dict(counts),matches=hits,skipped=skipped,
                reader_tree_zips=sum(n.startswith('docs/public/') and n.endswith('.zip') for n in tree),
                scope='固定 Git 树。按原件内容识别散文件，核 ZIP、wheel、tar、tar.gz、tgz 的常规文件成员含嵌套容器。未识别改编码、截短、嵌入数据库或其它格式的音频，未扫描旧提交。')
    return report


if __name__=='__main__':
    assert __debug__
    out=Path(__file__).with_suffix('.json')
    if len(sys.argv)==3 and sys.argv[1]=='--write':
        report=main(sys.argv[2])
        write(out,report)
    else:
        assert len(sys.argv)==1
        saved=read(out)
        report=main(saved['commit'])
        assert report==saved
    print('loose',len(report['direct']),'archives',report['archive_paths'],'hits',sum(len(r['archives']) for r in report['matches']))
