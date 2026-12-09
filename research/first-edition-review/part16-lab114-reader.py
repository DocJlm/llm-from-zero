"""Use the production site in Chromium, then inspect the real downloads offline."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

common=import_module('part16-lab109-step-reader')
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ENTRY='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/multimodal-evidence-assistant'
LAB=Path('labs/114-multimodal-evidence')
DIST=ROOT/'docs/.vitepress/dist/labs/114-evidence'
DATA=ROOT/'docs/.vitepress/theme/data/evidence-asr.json'
LEGACY=ROOT/'output/playwright/evidence1618-formal/widgets.js'
SHOTS=ROOT/'output/playwright/part16-evidence'
MANIFEST=HERE/'part16-lab114-bundle.json'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def browser(cli,base,width):
    work=base/str(width)
    work.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    legacy=LEGACY.read_text(encoding='utf8').replace('output/playwright/evidence1618-formal/',work.resolve().as_posix()+'/')
    script=r"""async page=>{
      const errors=[], values=[];
      page.evidenceQA={errors};
      page.on('pageerror',e=>errors.push(e.message));
      page.on('response',r=>{if(r.status()>=400 && r.url().startsWith('http://127.0.0.1:4267/'))errors.push(r.status()+' '+r.url())});
      await page.setViewportSize({width:WIDTH,height:900});
      await page.goto(ENTRY+'#transcript-context');
      const box=page.locator('.evidence-transcript')
      const b=name=>box.getByRole('button',{name,exact:true});
      const input=box.getByLabel('查找引文',{exact:true});
      const status=box.locator('.matches');
      const eq=(x,y,key)=>{if(x!==y)throw Error(key+' '+JSON.stringify([x,y]))};
      await box.locator('mark').waitFor();
      const panels=await (LEGACY)(page);
      if(!panels.passed || panels.checks.length!==7)throw Error('original panels '+JSON.stringify(panels));
      for(const [id,label,qs] of [['B5','原讲解',['6除以9','6除以90億','6除以','6除以九']],
                                 ['B6','更正说明',['6改為期','6改為七','12','9']]]){
        await b(label).click();
        eq(await box.locator('.reference').count(),0,'hidden');
        await b('对照整段听核文字').click();
        eq(await b('收起听核文字').getAttribute('aria-expanded'),'true','aria');
        for(const q of [...qs,'','問題','<img>','🟠',' ']){
          if(qs.includes(q))await b(q).click();
          else await input.fill(q);
          eq(await input.inputValue(),q,'value');
          const item=await box.evaluate(el=>{
            if(el.scrollWidth>el.clientWidth+1||document.documentElement.scrollWidth>innerWidth+1)throw Error('overflow');
            const text=s=>el.querySelector(s).textContent;
            return {raw:text('.transcript'),reference:text('.reference-text'),status:text('.matches'),
                    marked:[...el.querySelectorAll('mark')].map(x=>x.textContent),window:text('.basis')};
          });
          values.push({id,q,...item});
        }
        await b(qs[0]).click();
        await page.setViewportSize({width:WIDTH,height:1550});
        await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}));
        await box.screenshot({path:SHOTS+'/transcript-'+id+'-WIDTH.png',animations:'disabled'});
        await page.setViewportSize({width:WIDTH,height:900});
        await b('收起听核文字').click();
      }
      await b('复位').click();
      eq(await input.inputValue(),'6除以9','reset');
      await b('6除以90億').focus();await page.keyboard.press('Enter');
      eq(await input.inputValue(),'6除以90億','keyboard');
      await page.getByRole('link',{name:'下载并复算这两次引用',exact:true}).click();
      await page.waitForURL('**/labs/multimodal-evidence-assistant#transcript-reader');
      const files=[];
      for(const label of ['下载转写核对练习包','本地安装包','版本带做练习包']){
        const [dl]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:label,exact:true}).click()]);
        const name=dl.suggestedFilename();
        if(!/^[a-z0-9.-]+\.zip$/.test(name))throw Error('archive');
        await dl.saveAs(WORK+'/'+name);
        files.push(name);
      }
      await page.getByRole('link',{name:'逐字引用练习',exact:true}).click();
      await page.waitForURL('**/course/16-multimodal/multimodal-evidence-assistant#transcript-context');
      return {values,checks:panels.checks,errors,files};
    }""".replace('WIDTH',str(width)).replace('ENTRY',json.dumps(ENTRY)).replace('SHOTS',json.dumps(
        SHOTS.as_posix())).replace('WORK',json.dumps(work.resolve().as_posix())).replace('LEGACY',legacy)
    path=work/'reader.js'
    path.write_text(script,encoding='utf8')
    cmd=['node',cli,'-s=read114-'+str(width)]
    try:
        subprocess.run(cmd+['open',ENTRY],check=True,capture_output=True,timeout=120)
        proc=subprocess.run(cmd+['--raw','run-code','--filename',str(path.resolve())],capture_output=True,timeout=360)
        (work/'reader.log').write_bytes(proc.stdout+b'\n'+proc.stderr)
        if proc.returncode or not proc.stdout.strip().startswith(b'{'):
            raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[:1300])
        data=json.loads(proc.stdout)
    finally:
        subprocess.run(cmd+['close'],capture_output=True,timeout=60)
    assert not data['errors'],data['errors']
    assert len(data['values'])==18
    cases=common.read(DATA)
    for row in data['values']:
        c=cases[row['id']]
        assert row['raw']==c['transcript'] and row['reference']==c['reference']
        quote=row['q']
        positions = [i for i in range(len(row['raw'])) if quote and row['raw'].startswith(quote,i)]
        assert row['marked']==[quote]*len(positions),row
        if positions:
            assert all(f'[{i}, {i+len(quote)})' in row['status'] for i in positions)
        else:
            assert ('转写中没有' if quote else '输入一段') in row['status']
        assert f"[0, {c['frames'][1]})" in row['window']
    files = {p:digest(work/p) for p in data['files']}
    assert files.pop('evidence-transcripts.zip')==common.read(MANIFEST)['sha256']
    assert len(files)==2 and all(common.read(HERE/'part16-lab114-install.json')['web_files'][k]==v for k,v in files.items())
    return dict(width=width,test_height=900,capture_height=1550,previous_checks=data['checks'],quotes=18,
                edited_and_empty=True, keyboard=True,reset=True,downloads=data['files'],errors=data['errors'],
                images={k:digest(SHOTS/f'transcript-{k}-{width}.png') for k in cases})


def offline(archive):
    with TemporaryDirectory(prefix='evidence-text-') as name:
        root=Path(name)
        meta=common.unpack(archive,MANIFEST,root)
        cmd=[sys.executable,'-B','-S','-X','utf8',LAB/'check_transcript.py']
        def check(*args):
            return [json.loads(line) for line in subprocess.check_output(cmd+list(args),cwd=root,timeout=25).splitlines()]
        rows=check()
        assert [r['matches'] for r in rows]==[[[23,29]],[],[[3,7]],[]]
        short,=check('--clip','B5','--quote','6除以9')
        both,=check('--clip','B5','--quote','6除以')
        assert short['matches']==[[23,27]] and len(both['matches'])==2
        assert all(row['word_timestamps'] is None for row in [short,both,*rows])
        changed=root/'research/first-edition-review/part16-lab114-speech/B6-response.json'
        changed.write_bytes(changed.read_bytes().replace('改為期'.encode(),'改為七'.encode()))
        bad=subprocess.run(cmd,cwd=root,capture_output=True,timeout=25)
        assert bad.returncode and b'response SHA mismatch B6' in bad.stderr
        return dict(package=meta,checks=rows,short=short,both=both,tampering_rejected=True)


if __name__=='__main__':
    dest=Path(sys.argv[2])
    install=common.read(HERE/'part16-lab114-install.json')
    assert all(digest(DIST/n)==h for n,h in install['web_files'].items())
    values=dict(views=[browser(sys.argv[1],dest,w) for w in (360,1280)],
                offline=offline(dest/'360/evidence-transcripts.zip'),
                script_sha256=digest(Path(__file__)),existing_widgets_sha256=digest(LEGACY),
                install_payload_all_files_identical=True)
    (HERE/'part16-lab114-reader.json').write_bytes((json.dumps(values,indent=2,ensure_ascii=False)+'\n').encode())
    print(values['views'])
