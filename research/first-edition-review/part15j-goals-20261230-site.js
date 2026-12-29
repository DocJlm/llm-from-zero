async page=>{
  const {base,slugs,cases,folder}=__CONFIG__
  const visits=[],errors=[],states=[],links=[]
  const check=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg).slice(0,420))}
  for (const width of [320,1280]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({viewport:{width,height:touch?780:920},
      hasTouch:touch,reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(8000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if (r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      const press=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      const main=p.locator('main')
      for(const [key,slug] of Object.entries(slugs)){
        const id=Number(key)
        await p.emulateMedia({colorScheme:'light'})
        check((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        for(const px of [17,22]){
          await p.emulateMedia({colorScheme:px===22?'dark':'light'})
          await p.waitForFunction(n=>document.documentElement.classList.contains('dark')===(n===22),px)
          await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),px)
          const capture=async (box,flag)=>{
            const original=p.viewportSize()
            const height=Math.ceil((await box.boundingBox()).height)+300
            if(height>original.height)await p.setViewportSize({width,height})
            await box.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            await box.screenshot({path:folder+'/'+id+'-'+width+'-'+flag+'.png',animations:'disabled'})
            if(height>original.height)await p.setViewportSize(original)
          }
          const record=(...values)=>states.push([width,px,id,...values])
          const question=main.locator('details summary').last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          const box=main.locator('.retrieval-audit')
          const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
          const fit=el=>el.scrollWidth<=el.clientWidth+1
          const data=cases.scores
          const select=box.locator('select')
          for(const [key,expected] of Object.entries(cases.variants)){
            const [cid,deep]=key.split('/')
            await select.selectOption(cid)
            if(+deep)await press(box.locator('button').nth([1,3,6].indexOf(+deep)))
            const actual=await box.evaluate(el=>Array.from(el.querySelectorAll('.stage'),s=>[
              Array.from(s.querySelectorAll('.ids span'),i=>i.textContent),s.querySelector('.scores').textContent]))
            const row=data.rows[cid]
            const wanted=Object.keys(row.order).map(k=>{
              const a=expected[k]
              return [a.ids.length?a.ids:['空榜'],'精度 '+a.precision+' · 召回 '+(a.recall??'无定义')+' · RR '+a.rr]
            })
            check(equal(actual,wanted),[key,actual,wanted])
            const text=await box.textContent()
            check(text.includes(row.query||'空白提问')&&text.includes(row.target?row.target.join('、')||'无':'未评定')&&text.includes('计入主平均。')===row.macro,key)
            const answers=await box.locator('.answer').allTextContents()
            check(Object.keys(row.answers).length===answers.length&&answers.every(line=>Object.entries(row.answers).some(([id,[state,ok]])=>line.startsWith(id)&&line.includes(ok===null?state:ok?'作者接受':'作者未接受'))),[key,answers])
            const packet=await box.locator('.set').last().locator('.ids span').allTextContents()
            check(equal(packet,row.groups.packet_registry||[])&&await box.evaluate(fit),[key,packet])
            record('case',key,actual,packet,answers.length)
            if(key===(px===17?'C01/3':'C09/6'))await capture(box,'audit'+px)
          }
          const paired=main.locator('.paired-hits')
          for(const [key,vector] of Object.entries(data.pairs)){
            const [k,shared]=key.split('/').map(Number)
            await press(paired.locator('.choices button').nth([1,3,5,10].indexOf(k)))
            const slider=paired.locator('input')
            const low=Number(await slider.getAttribute('min'))
            const high=Number(await slider.getAttribute('max'))
            await press(paired.locator('button').nth(shared===high?5:4))
            if(shared!==low&&shared!==high)await slider.press('ArrowRight')
            const nums=(await paired.locator('.legend b').allTextContents()).map(Number)
            check(equal(nums,vector)&&await paired.locator('.dots i').count()===110&&await paired.evaluate(fit),[key,nums,vector])
            record('overlap',key,nums)
          }
          const slots=main.locator('.study.slots')
          for(const [key,values] of Object.entries(data.slots)){
            await press(slots.locator('button').nth(+(key==='B')))
            const actual=await slots.locator('.row b').allTextContents()
            check(equal(actual,values.map(v=>'找回 '+v))&&await slots.evaluate(fit),[key,actual])
            record('slots',key,values)
          }
          const recall=main.locator('.study.recall')
          await press(recall.locator('.reset'))
          for(const [key,value] of Object.entries(data.means)){
            const [mask,mode]=key.split('/')
            for(let i=0;i<4;i++){
              const input=recall.locator('input').nth(i)
              if(await input.isChecked()!==!!(Number(mask)&(1<<i))){
                if(touch)await press(input)
                else await input.press('Space')
              }
            }
            await press(recall.locator('.rules button').nth(['defined','truth','zero','text'].indexOf(mode)))
            const actual=await recall.locator('.answer').textContent()
            check(actual==='宏平均 '+value&&await recall.evaluate(fit),[key,actual])
            record('mean',key,value)
          }
          await press(recall.locator('.reset'))
          const ap=main.locator('.study.precision')
          for(const [key,expected] of Object.entries(data.steps)){
            const [pos,k]=key.split('/').map(Number)
            await press(ap.locator('.switches button').nth(pos-1))
            await press(ap.locator('.switches button').nth(k+3))
            const values=await ap.locator('.totals strong,.totals b').allTextContents()
            const txt=await ap.textContent()
            check(values.includes('= '+expected[0])&&values.includes(expected[2])&&values.includes(expected[3])&&txt.includes('÷ 2 = '+expected[1])&&await ap.evaluate(fit),[key,values,expected])
            record('steps',key,expected)
          }
          await press(ap.locator('.reset'))
          const gains=main.locator('.study.compare-gains')
          for(const [key,expected] of Object.entries(data.boards)){
            const [mode,k]=key.split('/').map(Number)
            const btn=gains.locator('button[aria-pressed]')
            await press(btn.nth(mode))
            await press(btn.nth(k+2))
            const vals=await gains.locator('.results .total b').allTextContents()
            check(equal(vals,expected)&&await gains.evaluate(fit),[key,vals,expected])
            record('gains',key,vals)
            if(key===(px===17?'0/3':'1/3'))await capture(gains,'gain'+px)
          }
          await press(gains.locator('.reset'))
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["from math import log2\n\ndef compare(gain, order):\n    def dcg(ids):\n        return sum(gain[key] / log2(i + 2) for i, key in enumerate(ids[:3]))\n    ideal = sorted(gain, key=gain.get, reverse=True)\n    return dcg(order) / dcg(ideal)\n\nfor values in ([3, 2, 1, 0], [7, 3, 1, 0]):\n    gain = dict(zip(\"ABCD\", values))\n    print(*(round(compare(gain, order), 6) for order in (\"CDAB\", \"DACB\")))","python -X utf8 -B -m unittest discover -s labs/92-rag-evaluation -p test_evaluate.py -v\npython -X utf8 -B labs/92-rag-evaluation/evaluate.py --output results/my-run","import json\nfrom pathlib import Path\n\npath = Path(\"labs/92-rag-evaluation/results/reference-v1/report.json\")\nreport = json.loads(path.read_text(encoding=\"utf-8\"))\ncase = next(item for item in report[\"case_results\"]\n            if item[\"case_id\"] == \"C01\")\nrow = next(item for item in case[\"ordered_stages\"][\"final\"]\n           if item[\"k\"] == 3)\nprint(row[\"ranking_prefix\"])\nprint(row[\"precision\"][\"fraction\"])\nprint(row[\"recall\"][\"fraction\"])\nprint(row[\"rr\"][\"fraction\"])","import json\nfrom fractions import Fraction\nfrom pathlib import Path\n\npath = Path(\"labs/92-rag-evaluation/results/reference-v1/report.json\")\nreport = json.loads(path.read_text(encoding=\"utf-8\"))\ncases = {case[\"case_id\"]: case for case in report[\"math_cases\"]}\nscores = []\n\nfor key in [\"H01\", \"H02\", \"H03\", \"H04\"]:\n    rows = cases[key][\"results\"]\n    row = next(item for item in rows if item[\"k\"] == 3)\n    recall = row[\"recall\"]\n    value = recall[\"float\"]\n    text = recall[\"fraction\"]\n    print(key, repr(value), repr(text))\n    if value is not None:\n        scores.append(Fraction(text))\n\nprint(len(scores), sum(scores) / len(scores) if scores else None)"]
          const blocks=main.locator('div.language-powershell,div.language-python')
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            if(!await block.isVisible())await press(block.locator('xpath=ancestor::details[1]').locator('summary').first())
            await block.hover()
            await press(block.locator('button.copy'))
            await p.waitForFunction(n=>window.copied.length===n,i+1)
            const value=await p.evaluate(n=>window.copied[n],i)
            check(value.trimEnd()===expected,[i,value.slice(0,120),expected.slice(0,120)])
            record('command',i,value.trimEnd())
          }

          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP 6.2 MB'),[url,label])
          const result=await p.evaluate(async path=>{
            const res=await fetch(path,{cache:'no-store'})
            if(!res.ok)throw Error(path)
            const blob=await res.arrayBuffer()
            const hash=await crypto.subtle.digest('SHA-256',blob)
            return [blob.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
          },url)
          check(result[1]===cases.packages[url.slice(base.length)].sha256,result)
          links.push([width,id,url.slice(base.length),...result])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
