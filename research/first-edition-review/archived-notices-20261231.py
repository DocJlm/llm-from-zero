"""Check historical ZIP companions by exact content and test the reader's actual download."""
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import re
import subprocess
import sys
import part10_preview as pre
from part17_reader_zip import ROOT, read, digest

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
signal=import_module('signal-sources-20261230')
PIN='8d4ca3cb94c7931e0d18cb89a4f5278e29e0a591'
NOTICE='THIRD_PARTY_NOTICES.md'
PUBLIC='docs/public/'
CHART='docs/.vitepress/archived-notices.json'
PLAN='scripts/pages-downloads.json'


def git(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args],cwd=ROOT)


def sha(data):
    return sha256(data).hexdigest()


def review(folder):
    plan=read(ROOT/PLAN)
    mapping=read(ROOT/CHART)
    notice=(ROOT/NOTICE).read_bytes()
    book=(ROOT/'LICENSE.md').read_bytes()
    assert notice==(ROOT/'docs/public/notices/THIRD_PARTY_NOTICES.txt').read_bytes()
    assert sha(notice)==mapping['notice'] and sha(book)==mapping['book']
    assert b'](THIRD_PARTY_NOTICES.md)' in book
    table=(ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8')
    current={p:h for h,p in (r.split('  ',1) for r in table.splitlines())}
    assert len(current)==201
    entries={r['path']:r for r in mapping['archives']}
    assert len(entries)==len(mapping['archives'])==9 and len(plan['history'])==20
    # Only use the historical version if the complete ZIP and both declarations match.
    history=git('log','--no-renames','--raw','--no-abbrev','--format=%H',PIN,'--',
                *(PUBLIC+p for p in entries)).decode().splitlines()
    commits={}
    for line in history:
        if not line:continue
        if line.startswith(':'):
            meta,path=line.split(chr(9))
            _,mode,_,oid,action=meta.split()
            assert mode=='100644' and action=='A' and path not in commits
            commits[path]=revision,oid
        else:
            assert re.fullmatch('[a-f0-9]{40}',line)
            revision=line
    assert set(commits)=={PUBLIC+p for p in entries}
    family=lambda name:re.sub(r'-v\d+\.zip$','',name)
    evidence=[]
    checks=[]
    sample=None
    replacements=set()
    outer='labs/158-two-counter/two-counter-source-v2.zip'
    container=git('show',PIN+':'+PUBLIC+outer)
    assert sha(container)==current[outer]
    with ZipFile(BytesIO(container)) as z:
        inside={sha(z.read(k)):k for k in z.namelist() if k.endswith('.zip')}
        assert z.read(NOTICE)==notice
    for r in plan['history']:
        path=r['path']
        h=r['sha256']
        archive=git('show',PIN+':'+PUBLIC+path)
        assert len(archive)==r['bytes'] and sha(archive)==h
        with ZipFile(BytesIO(archive)) as z:
            assert not z.testzip()
            missing=[k for k in z.namelist() if Path(k).name in ('LICENSE','LICENSE.md','BOOK-LICENSE.md','BOOK-LICENSE.txt')
                     and z.read(k)==book and Path(k).with_name(NOTICE).as_posix() not in z.namelist()]
        note=entries.get(path)
        assert missing==([note['member']] if note else [])
        if note:
            introduced,oid=commits[PUBLIC+path]
            assert note['sha256']==h and git('cat-file','blob',oid)==archive
            assert git('show',introduced+':'+NOTICE)==notice
            assert git('show',introduced+':LICENSE.md')==book
            evidence.append(dict(**note,introduced=introduced,outer=inside.get(h)))
            if sample is None or len(archive)<len(sample[1]):sample=(path,archive)
        match,=[k for k in current if family(k)==family(path)]
        replacements.add(match)
        checks.append(dict(name=Path(path).name,kind='member' if h in inside else 'retired',
                           sha=h,member=note['member'] if note else None))
    assert sum(bool(e['outer']) for e in evidence)==3
    assert len(replacements)==18
    for p in sorted(replacements):
        checks.append(dict(name=Path(p).name,kind='current',sha=current[p],member=None))
    checks.append(dict(name='unknown',kind='unknown',sha='0'*64,member=None))
    path,data=sample
    renamed='copied.zip'
    (folder/renamed).write_bytes(data)
    small=dict(next(r for r in checks if r['sha']==sha(data)),input=renamed)
    changed=Path(path).name
    control=data+b'changed'
    (folder/changed).write_bytes(control)
    other=dict(name=changed,input=changed,kind='unknown',sha=sha(control),member=None)
    return checks,[small,other],evidence


def render(root):
    config=root/'.vitepress'
    theme=config/'theme'
    data=theme/'data'
    data.mkdir(parents=True)
    summary=json.loads(subprocess.check_output(['node','--input-type=module','-e',signal.EXPORT,str(data)],cwd=ROOT))
    assert summary['downloads']==201 and summary['distinct']==1951
    print('input counts',summary,flush=True)
    for name in ('lab-downloads','media-index'):
        (data/(name+'.data.js')).write_text(
            "import {readFileSync} from 'node:fs'\nexport default {load(){return JSON.parse(readFileSync("+
            json.dumps((data/(name+'.json')).as_posix())+"))}}\n",'utf8')
    for rel in signal.DIRECT:
        dst=theme/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes((ROOT/'docs/.vitepress/theme'/rel).read_bytes())
    for name in ('diffusion-images.json','diffusion-scores.json'):
        (config/name).write_bytes((ROOT/'docs/.vitepress'/name).read_bytes())
    for note in ['favicon.svg','notices/THIRD_PARTY_NOTICES.txt']:
        dst=root/'public'/note
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes((ROOT/'docs/public'/note).read_bytes())
    (theme/'index.js').write_text(pre.ENTRY,'utf8')
    (config/'config.mjs').write_text(pre.CONFIG.replace('第十编','历史包核对'),'utf8')
    (root/'notice.md').write_text("""# 实验下载核对

<script setup>
import LabDownloadCheck from './.vitepress/theme/components/LabDownloadCheck.vue'
</script>

<LabDownloadCheck />
""",'utf8')
    result=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',root.name],
                          cwd=ROOT,timeout=240,capture_output=True)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-1000:])
    return config/'dist',summary


def exercise(root,cli,output,route):
    folder=root/'output/playwright'
    folder.mkdir(parents=True)
    items,renamed,evidence=review(folder)
    url=f'http://127.0.0.1:{pre.http.PORT}/llm-from-zero/'
    args=dict(items=items,renamed=renamed,folder=folder.as_posix(),base=url,route=route)
    probe=root/'probe.js'
    probe.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(args)),encoding='utf8')
    with pre.http.serve(root,output):
        report=pre.http.cli_run.exercise(str(cli),probe)
    assert not report['errors'],report['errors'][:3]
    assert len(report['visits'])==82
    for width in (320,1280):
        rows=[row for row in report['visits'] if row['width']==width]
        assert [r['name'] for r in rows]==[item['name'] for item in items+renamed]
        assert sum(r['visible'] for r in rows if r['mode']=='hash')==9
        assert sum(r['visible'] for r in rows if r['mode']=='file')==1
        assert all(r['overflow']<=1 for r in rows)
    saved=report['saved']
    assert len(saved)==len(set(saved))==18
    assert all(Path(f).name==f and (folder/f).read_bytes()==(ROOT/NOTICE).read_bytes() for f in saved)
    shots={f.name:digest(f) for f in folder.glob('*.png')}
    assert len(shots)==4
    print('history',len(evidence),'visits',len(report['visits']),'downloads',len(saved),flush=True)
    return dict(rows=evidence,saved=saved,visits=report['visits'],errors=report['errors'],screens=shots)


def inputs():
    names=[SELF,JS,signal.SELF,pre.SELF,pre.base.SELF,ROOT/CHART,ROOT/PLAN,ROOT/'LICENSE.md',ROOT/NOTICE,
           ROOT/'scripts/experiment-notices.py',ROOT/'tests/support/download-data.mjs',
           ROOT/'tests/support/media-data.mjs',ROOT/'tests/lab-downloads.test.mjs',
           ROOT/'docs/.vitepress/theme/data/lab-downloads.data.js',
           *[ROOT/'docs/.vitepress/theme'/name for name in signal.DIRECT]]
    return {p.relative_to(ROOT).as_posix():digest(p) for p in names}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    before=inputs()
    with TemporaryDirectory(dir=ROOT,prefix='archive-notice-check-') as temp:
        work=Path(temp).resolve(strict=True)
        out,summary=render(work)
        results=exercise(work,Path(sys.argv[1]).resolve(strict=True),out,'notice')
    assert before==inputs() and not work.exists()
    evidence=dict(archivesAt=PIN,inputs=before,summary=summary,**results,fullSite=False,uploaded=False,removed=True)
    dest=SELF.with_suffix('.json')
    if sys.argv[2:]==['--save']:
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(evidence,f,ensure_ascii=False,indent=2)
            f.write('\n')
    saved=read(dest)
    for report in (evidence,saved):
        report['summary'].pop('omitted')
        report.pop('screens')
    assert saved==evidence
