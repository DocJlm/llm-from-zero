"""Exercise the real archive checker with the two new offline notes in a temporary VitePress page."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys
import wave

import part10_preview as pre
from part17_reader_zip import ROOT,read,digest

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
BASE='d3d37f15adee0d37a9a5db4118eb4f8b0ee65d70'
DIRECT=('components/LabDownloadCheck.vue','components/MediaSources.vue','components/DiffusionPreview.vue',
        'utils/lab-downloads.mjs','utils/diffusion-previews.mjs','utils/media-index.mjs')
INPUTS=['tests/support/media-data.mjs','tests/support/sparse-inputs.mjs','tests/media-index.test.mjs',
        'docs/.vitepress/theme/data/lab-downloads.data.js','docs/.vitepress/theme/data/media-index.data.js',
        'docs/.vitepress/media-packs.json','docs/.vitepress/theme/style.css',
        'docs/.vitepress/theme/data/study-controls.json','labs/169-chime-blocks/reference.json',
        'labs/169-chime-blocks/processor-results.json']
EXPORT="""import {packs,media,omitted} from './tests/support/media-data.mjs'
import {writeFileSync} from 'node:fs'
import {join} from 'node:path'
for(const [key,data] of Object.entries({'media-index':media,'lab-downloads':packs}))
  writeFileSync(join(process.argv[1],key+'.json'),JSON.stringify(data),{flag:'wx'})
console.log(JSON.stringify({omitted,downloads:packs.length,distinct:Object.keys(media.index).length}))"""


def blob(name):
    return subprocess.check_output(['git','--no-replace-objects','show',BASE+':'+name],cwd=ROOT)


def artifacts():
    rows=[]
    zips={}
    for family in ['study-controls','chime-blocks']:
        path='labs/'+family+'/'
        note=path+family+'-origin.txt'
        body=ROOT/'docs/public'/note
        assert body.read_bytes().startswith(b'\xef\xbb\xbf')
        text=body.read_text('utf-8-sig')
        doc=blob('docs/public/'+path+family+'.zip')
        with ZipFile(BytesIO(doc)) as z:
            members=[f for f in z.namelist() if f.endswith('.wav')]
            for name in ['LICENSE.md','THIRD_PARTY_NOTICES.md']:
                assert z.read(family+'/'+name)==(ROOT/name).read_bytes()
            labels={}
            if family=='study-controls':
                control=json.loads(z.read(family+'/'+INPUTS[-3]))['clips']
                assert control==read(ROOT/INPUTS[-3])['clips']
                assert z.read(family+'/labs/104-audio-inputs/overlap.py')==blob('labs/104-audio-inputs/overlap.py')
                labels={row['sha256']:(row['clip']+'.wav',24000) for row in control}
                assert len(labels)==len(members)==3
            else:
                assert not members
                for src in ('run.py','reference.json','processor-results.json'):
                    assert z.read(family+'/'+src)==blob('labs/169-chime-blocks/'+src)
                reference=json.loads(z.read(family+'/reference.json'))
                processed=json.loads(z.read(family+'/processor-results.json'))['cases']
                for ref,rec in zip(reference,processed,strict=True):
                    assert ref['case']==rec['case']
                    for file,h in zip(ref['files'],rec['wav_sha256'],strict=True):
                        label=(h[:16]+'.wav',file['samples'])
                        assert labels.setdefault(h,label)==label
                assert len(labels)==len(reference)==8
            for h,(name,frames) in labels.items():
                wav=blob('docs/public/'+path+name)
                assert sha256(wav).hexdigest()==h and text.count(h)==1 and name in text
                if members:
                    assert wav==z.read(family+'/docs/public/'+path+name)
                with wave.open(BytesIO(wav),'rb') as signal:
                    assert signal.getsampwidth()==2 and signal.getframerate()==16000
                    assert signal.getnchannels()==(2 if members else 1) and signal.getnframes()==frames
                    assert len(signal.readframes(frames))==frames*signal.getnchannels()*2
                rows.append(dict(name=name,family=family,path=path+name,sha=h,frames=frames,note=note))
            zips[family]=dict(sha256=sha256(doc).hexdigest(),wavMembers=len(members),note=digest(body))
    return rows,zips


def preview(root,items,cli):
    config=root/'.vitepress'
    theme=config/'theme'
    data=theme/'data'
    data.mkdir(parents=True)
    summary=json.loads(subprocess.check_output(['node','--input-type=module','-e',EXPORT,str(data)],cwd=ROOT))
    assert summary['downloads']==201 and summary['distinct']==1951
    print('input counts',summary,flush=True)
    for name in ('lab-downloads','media-index'):
        (data/(name+'.data.js')).write_text(
            "import {readFileSync} from 'node:fs'\nexport default {load(){return JSON.parse(readFileSync("+
            json.dumps((data/(name+'.json')).as_posix())+"))}}\n",'utf8')
    for rel in DIRECT:
        dst=theme/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes((ROOT/'docs/.vitepress/theme'/rel).read_bytes())
    for name in ('diffusion-images.json','diffusion-scores.json'):
        (config/name).write_bytes((ROOT/'docs/.vitepress'/name).read_bytes())
    for note in {'favicon.svg',*(row['note'] for row in items)}:
        dst=root/'public'/note
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes((ROOT/'docs/public'/note).read_bytes())
    (theme/'index.js').write_text(pre.ENTRY,'utf8')
    (config/'config.mjs').write_text(pre.CONFIG.replace('第十编','材料查找'),'utf8')
    resource=(ROOT/'docs/zh-cn/resources/index.md').read_text('utf8')
    label='<summary>提示音能查到，为什么在实验包里找不到 WAV？</summary>'
    assert resource.count(label)==1
    pos=resource.index(label)
    question=resource[resource.rindex('<details class="check-question">',0,pos):resource.index('</details>',pos)+10]
    assert all(('/'+row['note']) in question for row in items)
    (root/'notice.md').write_text("""# 检查文件
<script setup>
import LabDownloadCheck from './.vitepress/theme/components/LabDownloadCheck.vue'
</script>

## 核对下载 {#check-lab-zip}

<LabDownloadCheck />

"""+question+"\n",'utf8')
    result=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',root.name],
                         cwd=ROOT,timeout=240,capture_output=True)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-1300:])
    output=config/'dist'
    dest=root/'output/playwright'
    dest.mkdir(parents=True)
    cfg=dict(base=f'http://127.0.0.1:{pre.http.PORT}/llm-from-zero/',items=items,folder=dest.as_posix())
    probe=root/'test.js'
    probe.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),encoding='utf8')
    with pre.http.serve(root,output):
        visits=pre.http.cli_run.exercise(str(cli),probe)
    assert not visits['errors'],visits['errors'][:4]
    got=visits['visits']
    assert len(got)==22 and {(v['width'],v['file']) for v in got}=={(w,r['name']) for w in (320,1280) for r in items}
    files={}
    for row in got:
        assert row['overflow']<=1
        if name:=row['saved']:
            assert Path(name).name==name
            original=ROOT/'docs/public'/row['credit']
            assert (dest/name).read_bytes()==original.read_bytes()
            files[name]=digest(original)
    assert len(files)==4
    assert len(visits['exercises'])==2
    return dict(lookup=summary,visits=got,downloads=files,errors=visits['errors'],exercises=visits['exercises'])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    inputs=[ROOT/key for key in INPUTS]+[ROOT/'docs/zh-cn/resources/index.md',pre.SELF,pre.base.SELF,SELF,JS]+[ROOT/'docs/.vitepress/theme'/f for f in DIRECT]
    before={f.relative_to(ROOT).as_posix():digest(f) for f in inputs}
    items,archives=artifacts()
    with TemporaryDirectory(prefix='signal-check-',dir=ROOT) as folder:
        outcome=preview(Path(folder),items,Path(sys.argv[1]).resolve(strict=True))
        assert before=={f.relative_to(ROOT).as_posix():digest(f) for f in inputs}
    assert not Path(folder).exists()
    report=dict(source=BASE,inputs=before,items=items,archives=archives,**outcome,uploaded=False,
                speechGenerated=False,fullSite=False,removed=True)
    file=SELF.with_suffix('.json')
    if sys.argv[2:]==['--save']:
        with file.open('x',encoding='utf8',newline='\n') as out:
            json.dump(report,out,ensure_ascii=False,indent=2)
            out.write('\n')
    stored=read(file)
    for rec in (report,stored):
        rec['lookup'].pop('omitted')
    assert stored==report
    print('checked',len(items),len(outcome['visits']),len(outcome['downloads']),'removed')
