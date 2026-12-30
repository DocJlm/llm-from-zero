"""Exercise just the DE comparison section and evaluation download on the production renderer."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from unittest.mock import patch
from part11_proof import ROOT,HERE,git,read,digest,sha
import part10_preview as site
import sys, time, json, subprocess

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')
pin='ddc3efe667072978ebd6883cbdcc62be75e242ac'
name='denoising-diagnostics'
path='docs/public/labs/'+name+'/'+name+'.zip'
raw=git(pin,path)
assert sha(raw)+'  '+path[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
course=ROOT/'docs/zh-cn/course/16-multimodal/latent-image-generation.md'
component=ROOT/'docs/.vitepress/theme/components/DenoisingDiagnostics.vue'
data=ROOT/'docs/.vitepress/theme/data/denoising-diagnostics.json'
script=ROOT/'labs/109-latent-image-generation/b_saved_diagnostics.py'
js=SELF.with_suffix('.js')
text=course.read_text('utf8')
section=text[text.index('<DenoisingDiagnostics />'):text.index('#### 同一张图，给了条件')]
def snapshot():
    return {k.relative_to(ROOT).as_posix():digest(k) for k in [SELF,js,site.SELF,component,data,script,course]}
before=snapshot()
code=dict(file=script.name,bytes=script.stat().st_size,sha256=digest(script))
archive=dict(path=path,bytes=len(raw),sha256=sha(raw))
with TemporaryDirectory(dir=ROOT,prefix='study10-') as folder:
    work=Path(folder)
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(site.ENTRY,'utf8')
    (work/'.vitepress/config.mjs').write_text(site.CONFIG.replace('第十编','第十六编'),'utf8')
    (work/'index.md').write_text("""<script setup>
import DenoisingDiagnostics from '../docs/.vitepress/theme/components/DenoisingDiagnostics.vue'
</script>

# 从保存的权重核对八个噪声水平

"""+section,'utf8')
    dest=work/'public/labs'/name
    dest.mkdir(parents=True)
    (dest/(name+'.zip')).write_bytes(raw)
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    with ZipFile(BytesIO(raw)) as z:
        for split in read(data):
            p=dest/(split+'.png')
            p.write_bytes(z.read(name+'/docs/public/labs/'+name+'/'+p.name))
            assert p.read_bytes()==git(pin,'docs/public/labs/'+name+'/'+p.name)
    build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],cwd=ROOT,capture_output=True,timeout=210)
    if build.returncode:raise RuntimeError((build.stdout+build.stderr).decode('utf8','replace')[:1340])
    dist=work/'.vitepress/dist'
    out=work/'output/playwright'
    out.mkdir(parents=True)
    port=site.http.PORT+16
    config=dict(base=f'http://127.0.0.1:{port}/llm-from-zero/',folder=out.as_posix(),table=read(data),code=code,archive=archive)
    program=work/'exercise.js'
    program.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),'utf8')
    with patch.object(site.http,'PORT',port),site.http.serve(work,dist):
        r=site.http.cli_run.exercise(str(Path(sys.argv[1]).resolve(strict=True)),program)
    assert not r['errors'] and len(r['checks'])==384 and len(r['links'])==4 and len(list(out.glob('*.png')))==4
    assert snapshot()==before
    if '--hold' in sys.argv:
        print(out.as_posix(),flush=True)
        for _ in range(300):
            if (work/'done').exists():break
            time.sleep(1)
assert not work.exists()
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(dict(scope='diagnostics section only',pin=pin,inputs=before,script=code,archive=archive,released=True,**r),f,ensure_ascii=False,indent=2)
        f.write('\n')
print(len(r['checks']),'observations released')
