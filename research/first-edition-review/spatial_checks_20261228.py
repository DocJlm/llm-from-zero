"""Read one frozen reader bundle or interactive fixture from Git into a short-lived workspace."""
from pathlib import Path
from tempfile import TemporaryDirectory
import re,subprocess
from paper_inputs_20261228 import ROOT,read,digest,blob
import lab_archive_20261228 as z


def seed(pin,kind):
    lab={'spatial':'155-doorway-world','video':'152-turning-boat'}[kind]
    tag='seed-'+kind
    with TemporaryDirectory(prefix=tag+'-') as tmp:
        w=Path(tmp).resolve()
        archive=z.extract(w,lab+'/'+tag+'-v1',tag+'/'+tag+'-v1.zip')
        assert archive['archive']==z.sha(blob(pin,'docs/public/'+archive['path']))
        for cmd in (['verify_saved.py','reference-run'],['run.py','--out','outputs/my-run'],['verify_saved.py','outputs/my-run']):
            z.call(w,*cmd,stdlib=True)
        out=w/'outputs/my-run'
        summary=read(out/'summary.json')
        assert not any(summary[k] for k in ('model_calls','training_runs','GPU_runs'))
        assert (summary['groups'],summary['published_numeric_cells'])=={'spatial':(18,498),'video':(11,2008)}[kind]
        copies={p.name:digest(p) for p in out.iterdir() if p.name!='manifest.json'}
        assert copies and all(digest(w/'reference-run'/name)==h for name,h in copies.items())
    assert not Path(tmp).exists()
    return dict(archive=archive,summary=summary,replayed=copies,reader=digest(Path(z.__file__)),released=True)


def component(pin,name):
    number={'star-surface':154,'doorway-world':155}[name]
    test='tests/'+name+'.test.mjs'
    paths=[test,'docs/.vitepress/theme/utils/'+name+'.mjs',f'docs/public/labs/{number}-{name}/interactive/']
    def git(*args,**kw):
        return subprocess.check_output(['git','--no-replace-objects',*args],cwd=ROOT,**kw)
    names=git('ls-tree','-r','--name-only',pin,'--',*paths).decode().splitlines()
    assert all(re.fullmatch(r'[a-zA-Z0-9_./-]+',k) and not Path(k).is_absolute() and '..' not in Path(k).parts for k in names)
    raw=git('cat-file','--batch',input=''.join(pin+':'+n+'\n' for n in names).encode())
    with TemporaryDirectory(prefix='spatial-') as temp:
        root=Path(temp).resolve()
        i=0
        for name in names:
            j=raw.index(b'\n',i)
            _,kind,length=raw[i:j].split()
            assert kind==b'blob'
            i=j+1+int(length)
            p=root/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(raw[j+1:i])
            assert raw[i]==10
            i+=1
        assert i==len(raw)
        run=subprocess.run(['node','--test','--test-reporter=tap',test],cwd=root,capture_output=True)
        s=run.stdout.decode()
        assert run.returncode==0 and '# fail 0' in s and '# skipped 0' in s,s[:720]
        tests=int(re.search(r'# pass (\d+)',s)[1])
        assert tests>0
    assert not Path(temp).exists()
    return dict(driver=digest(Path(__file__)),files=len(names),identity=z.sha(raw),tests=tests,released=True)
