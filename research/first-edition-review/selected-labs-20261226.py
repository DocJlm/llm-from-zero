"""Read only the requested version of the book from its canonical remote, in a disposable clone."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
REMOTE="https://github.com/DocJlm/llm-from-zero.git"
FOUR="labs/04-practice-audit"
ONE="labs/01-one-parameter"
SMALL=ROOT/"docs/public/labs/first-four-labs/first-four-labs.zip"
GIT=["git","-c","http.version=HTTP/1.1","-c","protocol.version=2"]
CLONE=["clone","--depth","1","--filter=blob:none","--sparse","--branch","main","--no-tags",REMOTE,"llm-labs"]
BASE=dict(os.environ,GIT_TERMINAL_PROMPT="0",GCM_INTERACTIVE="never")
OFFLINE=dict(BASE,GIT_ALLOW_PROTOCOL="file",GIT_NO_LAZY_FETCH="1")


def run(cwd,*args,online=False):
    cmd=GIT+list(args)
    if not online:
        cmd.insert(1,"--no-lazy-fetch")
    p=subprocess.run(cmd,cwd=cwd,capture_output=True,timeout=180,env=BASE if online else OFFLINE)
    if p.returncode:
        raise RuntimeError(args[0],p.returncode,p.stderr.decode('utf8','replace')[-380:])
    assert b"filtering not recognized" not in p.stderr
    return p.stdout


def probe(work,pin):
    # Packet trace is read in memory, not written into the book or progress logs.
    check=subprocess.run(GIT+["ls-remote",REMOTE,"refs/heads/main"],env=dict(BASE,GIT_TRACE_PACKET='1'),
                         cwd=work,capture_output=True,timeout=45,check=True)
    assert check.stdout.split()==[pin.encode(),b"refs/heads/main"]
    assert any(b"fetch=" in x and b"filter" in x and b"shallow" in x for x in check.stderr.splitlines())


def tracked(root):
    result={}
    for r in run(root,"ls-tree","-rz","HEAD").split(b'\0')[:-1]:
        head,path=r.split(b'\t',1)
        mode,kind,oid=head.decode().split()
        assert kind=="blob" and mode in ("100644","100755")
        result[path.decode()]=oid
    return result


def leaf_sizes(folder):
    return sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())


def sha(data):
    return sha256(data).hexdigest()


def measure(root,tree,label,wanted,cache):
    assert not run(root,"status","--porcelain")
    dirs=run(root,"sparse-checkout","list").decode().splitlines()
    assert sorted(dirs)==sorted(wanted)
    paths=[r for r in run(root,"ls-files","-t","-z").decode().split('\0') if r]
    assert len(paths)==len(tree) and {r[:2] for r in paths}=={'H ','S '}
    shown={r[2:] for r in paths if r.startswith('H ')}
    files={p for p in tree if '/' not in p or any(p.startswith(d+'/') for d in wanted)}
    assert shown==files
    present={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '.git' not in p.relative_to(root).parts}
    assert present==shown
    reader={}
    for path in sorted(shown):
        data=(root/path).read_bytes()
        assert data==run(root,"cat-file","blob",tree[path])
        reader[path]=len(data)
    missing={r[1:] for r in run(root,'rev-list','--objects','--all','--missing=print').decode().splitlines()
             if r.startswith('?')}
    known={tree[p] for p in tree if '/' not in p or any(p.startswith(d+'/') for d in cache)}
    assert missing==set(tree.values())-known
    rows=run(root,'cat-file','--batch-all-objects','--batch-check=%(objecttype) %(objectname)').decode().splitlines()
    counts=Counter(s.split()[0] for s in rows)
    assert counts['commit']==1 and {r.split()[1] for r in rows if r.startswith("blob ")}==known
    levels=sorted(p for p in shown if '/' in p)
    report=dict(step=label,directories=dirs,visible=len(shown),skipped=len(tree)-len(shown),visible_labs=levels,
        files_bytes=sum(reader.values()),git_bytes=leaf_sizes(root/'.git'),pack_bytes=sum(
        p.stat().st_size for p in (root/'.git/objects/pack').glob('*.pack')),local=counts,
        missing=len(missing),unfetched=sha('\n'.join(sorted(missing)).encode()))
    print(label,len(files),counts,report['missing'],report['files_bytes'],report['git_bytes'],flush=True)
    return report


def exercises(root):
    scripts=[[FOUR+"/audit.py"],[FOUR+"/audit.py","--learner","小林"],
             [ONE+"/train.py","--steps","4","--rate","0.1","--input","3"]]
    checks=[]
    for i,args in enumerate(scripts):
        if not (root/args[0]).is_file():
            continue
        assert (root/args[0]).read_bytes()==(ROOT/args[0]).read_bytes()
        p=subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=root,env=OFFLINE,
                         capture_output=True,check=True,timeout=12)
        assert not p.stderr
        if i<2:
            answer=json.loads(p.stdout)['summary']
            assert answer==[dict(record_count=4,total_correct=28,total_questions=40,met_count=2,accuracy=.7),
                            dict(record_count=2,total_correct=18,total_questions=20,met_count=2,accuracy=.9)][i]
        else:
            answer=p.stdout.decode().splitlines()[-1]
            assert answer=="inference: 1.875000 * 3 = 5.625000"
        checks.append(dict(args=args,result=answer,output_sha256=sha(p.stdout)))
    return checks


def test(temp,pin):
    probe(temp,pin)
    run(temp,*CLONE,online=True)
    root=temp/CLONE[-1]
    assert run(root,'rev-parse','HEAD').decode().strip()==pin
    assert run(root,'rev-parse','--is-shallow-repository').strip()==b'true'
    assert run(root,'rev-list','--count','HEAD').strip()==b'1'
    assert run(root,'remote','get-url','origin').decode().strip()==REMOTE
    for key,want in [('core.sparseCheckout','true'),('core.sparseCheckoutCone','true'),
                     ('remote.origin.promisor','true'),('remote.origin.partialclonefilter','blob:none')]:
        assert run(root,'config','--get',key).decode().strip()==want
    assert not (root/'.git/objects/info/alternates').exists()
    tree=tracked(root)
    records=[measure(root,tree,"root",[],[])]
    run(root,"sparse-checkout","set",FOUR,online=True)
    records.append(measure(root,tree,"one-lab",[FOUR],[FOUR]))
    assert not (root/ONE).exists()
    raw=exercises(root)
    assert len(raw)==2
    absent=subprocess.run(GIT+["--no-lazy-fetch","cat-file","-e",tree[ONE+"/train.py"]],cwd=root,env=OFFLINE,capture_output=True)
    assert absent.returncode!=0
    run(root,"sparse-checkout","add",ONE,online=True)
    records.append(measure(root,tree,"both",[FOUR,ONE],[FOUR,ONE]))
    selected=exercises(root)
    assert len(selected)==3 and selected[:2]==raw
    assert sha(SMALL.read_bytes())+'  '+SMALL.relative_to(ROOT/'docs/public').as_posix() in (
        ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines()
    compared={}
    with ZipFile(SMALL) as z:
        for path in records[-1]['visible_labs']:
            filename,=[v for v in z.namelist() if v==path or v.endswith('/'+path)]
            data=(root/path).read_bytes()
            assert data==z.read(filename)==(ROOT/path).read_bytes()
            compared[path]=sha(data)
    # The following two operations touch only a clean clone inside TemporaryDirectory.
    assert not run(root,"status","--porcelain")
    run(root,"sparse-checkout","set",FOUR)
    records.append(measure(root,tree,"narrowed",[FOUR],[FOUR,ONE]))
    assert not (root/ONE).exists()
    run(root,"cat-file","-e",tree[ONE+"/train.py"])
    run(root,"sparse-checkout","add",ONE)
    records.append(measure(root,tree,"restored",[FOUR,ONE],[FOUR,ONE]))
    assert exercises(root)==selected and not run(root,'status','--porcelain')
    assert len(set(row["unfetched"] for row in records[-3:]))==1
    return dict(source=pin,url=REMOTE,commands=[CLONE],date=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                git=run(root,"version").decode().strip(),python=sys.version.split()[0],program=sha(HERE.read_bytes()),
                tracked=len(tree),distinct_blobs=len(set(tree.values())),shape=records,first_probe=absent.returncode,
                exercises=selected,small=dict(size=SMALL.stat().st_size,sha256=sha(SMALL.read_bytes()),members=compared))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or not re.fullmatch('[a-f0-9]{40}',sys.argv[1]):
        raise SystemExit("Provide a full remote main commit and a scratch directory. Keep assertions enabled.")
    with TemporaryDirectory(dir=Path(sys.argv[2]).resolve(strict=True),prefix='select-labs-') as temp:
        report=test(Path(temp),sys.argv[1])
    assert not Path(temp).exists()
    HERE.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
