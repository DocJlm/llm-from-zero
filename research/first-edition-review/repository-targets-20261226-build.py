"""Review the links against the actual isolated candidate, without retaining a second checkout."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import shutil
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

SELF = Path(__file__).resolve()
base_review = import_module("notebook-order-20261226-build")
repo, prev, prior = base_review.repo, base_review.prev, base_review.prior
step, trial, git = base_review.step, base_review.trial, base_review.git
previous = read(Path(base_review.__file__).with_name("notebook-order-20261226.json"))
PIN = "925136b45ffe38333cf9f7c7f880a2f147c6f0b3"
START = previous["source"]
ANCHOR = repo.ANCHOR
LABS = "docs/zh-cn/course/12-training-systems/"
PATTERN = re.compile(r"https://github.com/DocJlm/llm-from-zero/blob/([a-f0-9]{40})/([A-Za-z0-9/_.-]+)")


def old_paths(root, ids, tip):
    """These old reader-facing links use two original private commit identifiers."""
    result = []
    for title in ["training-memory-lifecycle", "training-profiling", "activation-recompute"]:
        key = LABS + title + ".md"
        source = git(root, "show", START + ":" + key).decode()
        assert source.encode() == git(ROOT, "show", base_review.PIN + ":" + key)
        latest = git(root, "show", tip + ":" + key).decode()
        for rev, path in PATTERN.findall(source):
            original = git(ROOT, "show", rev + ":" + path)
            current = git(root, "show", tip + ":" + path)
            assert rev not in ids and original == current
            assert "/blob/main/" + path in latest and rev not in latest
            result.append(dict(page=title, old=rev, file=path, length=len(current),
                               sha256=sha256(current).hexdigest()))
    assert len(result) == 5 and len({r["file"] for r in result}) == 4
    assert len({r["old"] for r in result}) == 2
    return result


def extend(root, logs, old):
    current, names, snapshot = base_review.extend(root, logs, old)
    assert snapshot == previous["build"]["tail"] and snapshot["source"] == START
    base_ids = repo.reachable(root, START)
    changes = step.history.transitions(git(ROOT, *step.history.RAW[:-1], base_review.PIN+".."+PIN))
    assert [len(group) for _, group in changes] == [10, 8] and changes[-1][0] == PIN
    names |= {p for _, group in changes for p, *_ in group}
    address = prev.source.contact()
    deny = prev.source.needles(address)
    masks = step.history.variants(step.history.scan.local_paths(step.history.source.profile()))
    with TemporaryDirectory(dir=logs, prefix="files-") as scratch:
        blobs, stats = trial.delta(Path(scratch), changes, {}, set())
        assert stats["field_files"] == 0
        assert not any(prev.source.matched(p.read_bytes(), deny) for p in blobs.values())
        ids = {oid:trial.identify("blob", p.read_bytes()) for oid,p in blobs.items()}
        trial.store_files(root, "blob", {ids[k]:p for k,p in blobs.items()})
    git(root, "read-tree", START)
    left, right = base_review.PIN, START
    pairs=[]
    for rev,group in changes:
        request=[]
        for path,oldmode,before,mode,after in group:
            assert path.split('/')[0] in {'docs','HANDOFF.md','tests','research','publishing'}
            assert mode=='100644' and after in ids and not step.history.matches(path.encode(),masks)
            if before==trial.ZERO:
                assert path not in current
            else:
                want=ids.get(before,before)
                if path in ('HANDOFF.md',) and before not in ids:
                    tools=trial.tree_trial.trial.prior
                    masked,n=tools.replace_home(git(ROOT,'cat-file','blob',before),tools.masks(Path(step.history.source.profile())))
                    assert n>0
                    want=trial.identify('blob',masked)
                assert current[path]==(oldmode,want),path
            assert ids[after]==after or path in ('HANDOFF.md',)
            current[path]=(mode,ids[after])
            request.append((mode+' '+ids[after]+'\t'+path+'\0').encode())
        git(root,'update-index','-z','--index-info',data=b''.join(request))
        tree=git(root,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        data=prev.last.mask.render(raw,address,right,deny,tree)
        assert not step.history.matches(data,masks) and data.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        identifier=git(root,'hash-object','-w','-t','commit','--stdin',data=data).decode().strip()
        assert trial.identify('commit',data)==identifier
        left,right=rev,identifier
        pairs.append([left,right])
    git(root,'update-ref',ANCHOR,right,START)
    assert step.files(root,right)==current
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert len(prev.source.validate(root,right,prev.source.MASK))==1791
    reachable=repo.reachable(root,right)
    assert reachable==trial.inventory(root).keys() and base_ids<reachable
    assert not set(prev.source.validate(ROOT,PIN,address))&reachable
    for oid,kind,data in trial.raw_items(root,reachable-base_ids):
        assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny)
    git(root,'fsck','--connectivity-only','--no-reflogs','--no-progress')
    assert sha256(git(root,'show',right+':.github/workflows/pages.yml')).hexdigest()==prior['build']['tail']['workflow']
    git(root,'read-tree','--empty')
    record=dict(source=right,private=PIN,pairs=pairs,entries=len(current),total=len(reachable),
                added=len(reachable-base_ids),commits=1791,stats=stats,base=START)
    record["replacements"] = old_paths(root, reachable, right)
    names.update(r["file"] for r in record["replacements"])
    return current,names,record


def build(base,packs,old,logs):
    logs.mkdir(exist_ok=True)
    assert not list(logs.iterdir())
    assert read(packs/'verified.json')==read(Path(repo.__file__).with_suffix('.json'))
    assert old.parent==packs and logs.parent==packs and old!=logs
    assert shutil.disk_usage(logs).free>5_000_000_000
    with TemporaryDirectory(dir=logs,prefix='payload-') as stage_name:
        stage=Path(stage_name)
        with repo.isolated(base,packs) as (root,assembly,ids):
            assert ids==repo.reachable(root,assembly['tip'])
            files,names,detail=extend(root,logs,old)
            print('extended',detail['source'],detail['entries'],flush=True)
            sample=base_review.checkout(root,old,files,names,detail['source'])
            print('checked out',sample['selected'],flush=True)
            write(logs/'selection.json',sample)
            def run(key,argv,extra=None):
                return prev.command(root,logs,key,argv,extra)
            npm=shutil.which('npm.cmd')
            assert npm and not (root/'node_modules').exists()
            lock=read(root/'package-lock.json')['packages']
            assert digest(root/'package-lock.json')==prior['build']['runs']['install']['lock']
            tasks={}
            tasks['install']=run('install',[npm,'ci','--offline','--ignore-scripts','--registry=https://registry.npmjs.org','--no-audit','--no-fund'])
            installed=read(root/'node_modules/.package-lock.json')['packages']
            assert len(installed)==249
            for k,v in installed.items():
                assert (lock[k]['version'],lock[k]['integrity'])==(v['version'],v['integrity'])
            tasks['catalog']=run('catalog',['node','scripts/build-catalog.mjs'])
            prev.verify(root,detail['source'])
            tasks['node']=run('node',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
            lines=(logs/'node.log').read_text('utf8').splitlines()
            assert all('# '+s in lines for s in ['tests 745','pass 745','fail 0','cancelled 0','skipped 0','todo 0'])
            tasks['publish']=run('publish',[sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','publishing'])
            assert 'Ran 22 tests' in (logs/'publish.log').read_text('utf8')
            tasks['bundle']=run('bundle',['node','--max-old-space-size=4864','--max-semi-space-size=8',
                'scripts/stage-pages.mjs',prev.PREVIEW],dict(LLM_BOOK_REVIEW_DIR=str(stage),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
            site,=stage.glob('pages-*')
            manifest=read(site/'manifest.json')
            assert manifest['tag']==prev.PREVIEW and not manifest['uploaded'] and len(manifest['release'])==29
            tasks['prepare']=run('prepare',[sys.executable,'-B','-X','utf8','publishing/prepare.py',str(site),'--source',
                detail['source'],'--out',str(stage/'package')])
            receipt=read(stage/'package/receipt.json')
            assert receipt['commit']==detail['source'] and receipt['rehearsal'] and not receipt['uploaded']
            assert receipt['site']['pages']==560 and receipt['site']['local']==171 and receipt['site']['remote']==29
            assert receipt['gzip_sha256']==digest(stage/'package'/receipt['package'])
            assert receipt['repository']['routes'] > 560 and not receipt['repository']['fixed_revisions']
            prev.verify(root,detail['source'])
            mark=dict(source=detail['source'],manifest=digest(site/'manifest.json'))
            assert receipt['manifest_sha256']==mark['manifest']
            record=dict(**mark,driver=digest(SELF),tail=detail,checkout=sample,results=tasks,receipt=receipt,uploaded=False)
            write(stage/'build.json',record)
            (logs/'root.txt').write_text(str(site),'utf8')
        assert not root.exists()
        write(logs/'build.json',record)
        prev.wait(logs,'verified.json',mark,30)
    assert not stage.exists()
    result = read(logs/"verified.json")
    assert result["build"] == record and result["uploaded"] is False
    return result


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    repo.last.shell()
    base,packs,old = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    with TemporaryDirectory(dir=packs,prefix="targets-925136b45-") as work:
        print(Path(work).name,flush=True)
        result=build(base,packs,old,Path(work))
    assert not Path(work).exists()
    write(SELF.with_name(SELF.stem.removesuffix("-build")+".json"),result)
