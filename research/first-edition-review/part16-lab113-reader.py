"""Visit all 36 paired views, read the canvas pixels, download and replay the actual ZIP."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

common = import_module('part16-lab109-step-reader')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ENTRY = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/unified-multimodal'
MANIFEST = HERE/'part16-lab113-bundle.json'
SHOTS = ROOT/'output/playwright/part16-unified'
LAB = Path('labs/113-unified-multimodal')
EXPECTED = ROOT/'docs/public/labs/unified-results/index.json'


def visit(cli, base, w):
    cmd = ['node',cli,'-s=uni'+str(w)]
    target = base/str(w)/'unified-results.zip'
    target.parent.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    js = """async page=>{
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.setViewportSize({width:WIDTH,height:970});
      await page.goto(ENTRY+'#unified-observed');
      const box=page.locator('.uni-results');
      await box.locator('.record').waitFor();
      await page.setViewportSize({width:WIDTH,height:1480});
      await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}));
      await box.screenshot({path:SHOT,animations:'disabled'});
      await page.setViewportSize({width:WIDTH,height:970});
      const pickRep=box.getByRole('combobox',{name:'输入表示',exact:true});
      await pickRep.press('Home');
      await box.locator('.record[data-key="shared|full|11|full"]').waitFor();
      await pickRep.press('End');
      await box.locator('.record[data-key="shared|brightness_blind|11|full"]').waitFor();
      for(const sel of ['.top','.choices','.pair','.triplet','.note']){
        const visible=await box.locator(sel).evaluate(async el=>{
          el.scrollIntoView({block:'center',behavior:'instant'});
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
          const rect=el.getBoundingClientRect();
          return [0.1,0.5,0.9].every(y=>[0.1,0.5,0.9].every(x=>
            el.contains(document.elementFromPoint(rect.left+x*rect.width,rect.top+y*rect.height))));
        });
        if(!visible)throw Error('covered when centered: '+sel);
      }
      const pick=(label,v)=>box.getByRole('combobox',{name:label,exact:true}).selectOption(v);
      const actual=await page.evaluate(async url=>(await fetch(url)).json(),'/llm-from-zero/labs/unified-results/index.json');
      const names={red:'红',green:'绿',blue:'蓝',dim:'暗',bright:'亮',solid:'纯色',checker:'格纹',
                   top_left:'左上',top_right:'右上',bottom_left:'左下',bottom_right:'右下'};
      const checked=[];
      for (const [key,run] of Object.entries(actual.runs)){
        const [core,rep,seed,mode]=key.split('|');
        await pick('主干',core);await pick('输入表示',rep);await pick('训练种子',seed);await pick('推理条件',mode);
        await box.locator('.record[data-key="'+key+'"]').waitFor();
        const data=await box.evaluate(el=>{
          if(el.scrollWidth>el.clientWidth+1||document.documentElement.scrollWidth>innerWidth+1)throw Error('horizontal overflow');
          const get=s=>[...el.querySelectorAll(s)].map(v=>v.innerText);
          const rgb=[...el.querySelectorAll('canvas')].map(canvas=>{
            const pixels=canvas.getContext('2d').getImageData(0,0,16,16).data;
            const bytes=[];
            for(let i=0;i<pixels.length;i+=4){
              if(pixels[i+3]!==255)throw Error('alpha');
              bytes.push(...pixels.slice(i,i+3));
            }
            return btoa(String.fromCharCode(...bytes));
          });
          return {rgb,answers:get('.answer'),areas:get('.area'),numbers:get('.bar b'),step:get('.step')[0]};
        });
        const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
        if(!equal(data.rgb,[...actual.originals,...run.outputs.map(o=>o.rgb)]))throw Error('pixels '+key);
        if(!equal(data.answers,run.answers.map(a=>'答「'+names[a]+'」')))throw Error('answers '+key);
        if(!equal(data.areas,run.outputs.map(o=>o.area+' 像素')))throw Error('area '+key);
        if(!equal(data.numbers,['color','brightness','position','pattern'].map(k=>run.scores[k]+' / 96')))throw Error('scores '+key);
        if(!data.step.includes('第 '+run.step+' 步'))throw Error('step '+key);
        checked.push(key);
      }
      await box.getByRole('button',{name:'复位',exact:true}).click();
      await box.locator('.record[data-key="shared|brightness_blind|11|full"]').waitFor();
      await page.getByRole('link',{name:'亮暗配对实验手册',exact:true}).click();
      await page.waitForURL('**/labs/unified-multimodal#unified-reader');
      const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载四任务实测包',exact:true}).click()]);
      await download.saveAs(DEST);
      await page.getByRole('link',{name:'亮暗图实测对照',exact:true}).click();
      await page.waitForURL('**/course/16-multimodal/unified-multimodal#unified-observed');
      return {checked,errors};
    }""".replace('WIDTH',str(w)).replace('ENTRY',json.dumps(ENTRY)).replace(
        'SHOT', json.dumps((SHOTS/f'unified-{w}.png').as_posix())).replace('DEST',json.dumps(target.resolve().as_posix()))
    try:
        subprocess.run(cmd+['open',ENTRY], check=True, capture_output=True, timeout=120)
        p = subprocess.run(cmd+['run-code',js], capture_output=True, timeout=300)
        out = p.stdout.decode('utf-8','replace').replace('\r\n','\n')
        if p.returncode or '### Error' in out or '### Result\n' not in out:
            raise RuntimeError((out+p.stderr.decode('utf-8','replace'))[-2200:])
        data = json.JSONDecoder().raw_decode(out.split('### Result\n',1)[1].lstrip())[0]
    finally:
        subprocess.run(cmd+['close'], capture_output=True, timeout=70)
    assert not data['errors'] and len(data['checked']) == 36
    assert set(data['checked']) == set(common.read(EXPECTED)['runs'])
    assert sha256(target.read_bytes()).hexdigest() == common.read(MANIFEST)['sha256']
    return dict(width=w, test_height=970, capture_height=1480, keyboard=True, centered_sections=5,
                configurations=36, canvases=180, answers=72, scores=144, areas=108,
                reset=True, links=True, errors=data['errors'], screenshot=sha256((SHOTS/f'unified-{w}.png').read_bytes()).hexdigest())


def offline(archive):
    with TemporaryDirectory(prefix='unified-reader-') as tmp:
        root = Path(tmp)
        meta = common.unpack(archive, MANIFEST, root)
        cmd = [sys.executable,'-B','-X','utf8']
        check = cmd+['-S',str(LAB/'check_outputs.py')]
        p = subprocess.run(check+['--write','recomputed.json'], cwd=root, capture_output=True, check=True, timeout=180)
        assert (root/'recomputed.json').read_bytes() == (HERE/'part16-lab113/test-audit.json').read_bytes()
        assert len(p.stdout.splitlines()) == 12
        rows = subprocess.check_output(cmd+[str(LAB/'replay_pair.py')], cwd=root, timeout=120).decode().splitlines()
        assert len(rows) == 6 and all(s.endswith('3 RGB matches') for s in rows)
        raw = root/'research/first-edition-review/part16-lab113/test/shared-full-seed11/full/raw.f32le'
        with raw.open('r+b') as stream:
            first = stream.read(1)[0]
            stream.seek(0)
            stream.write(bytes([first^1]))
        failed = subprocess.run(check, cwd=root, capture_output=True, timeout=90)
        assert failed.returncode and b'raw.f32le' in failed.stderr
        return dict(package=meta, test_rows=24192, equal_test_audit=True, changed_raw_rejected=True,
                    replay_answers=12, replay_raw_rgb=18, replay=rows)


if __name__ == '__main__':
    folder = Path(sys.argv[2])
    report = dict(views=[visit(sys.argv[1],folder,w) for w in (360,1280)],
                  reader=offline(folder/'360/unified-results.zip'))
    (HERE/'part16-lab113-reader.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print(report)
