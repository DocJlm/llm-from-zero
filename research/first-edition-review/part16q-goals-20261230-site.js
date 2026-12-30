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
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["python -X utf8 labs/113-unified-multimodal/data_eval_v1.py build --output labs/113-unified-multimodal/results/my-data","python -X utf8 labs/113-unified-multimodal/data_eval_v1.py evaluate --data labs/113-unified-multimodal/results/my-data --predictions observed/val-0200/predictions.jsonl --split validation --output labs/113-unified-multimodal/results/my-evaluation","python -X utf8 labs/113-unified-multimodal/read_selection_curve.py","python -B -X utf8 labs/113-unified-multimodal/check_outputs.py","python -X utf8 labs/113-unified-multimodal/c_plan_eval_v1.py plan --output labs/113-unified-multimodal/results/my-c-plan"]
          const blocks=main.locator('div.language-powershell')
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


          const d=cases.variants,s=cases.scores
          const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
          const near=(a,b)=>Math.abs(a-b)<1e-10
          const section=k=>main.locator('.um-lab[data-unified-mode="'+k+'"]')
          const choose=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const move=(box,i,v)=>box.locator('input[type=range]').nth(i).fill(String(v))
          const flip=(box,i,v)=>box.locator('input[type=checkbox]').nth(i).setChecked(v)
          const read=async box=>JSON.parse(await box.locator('.raw pre').textContent()).result
          for(const k of ['representation','vocabulary','attention','sampling','reduction','evaluation']){
            const box=section(k)
            await press(box.locator('footer button').first())
            await press(box.locator('footer button').last())
            const raw=await p.evaluate(()=>window.copied.at(-1)),r=JSON.parse(raw)
            check(raw===await box.locator('.raw pre').textContent()&&r.mode===k&&same(r.sources,d.sources),k)
            record('copy',k)
          }
          const rep=section('representation')
          for(const policy of ['mean','map','distribution'])for(const label of (policy==='distribution'?['A','B']:['A'])){
            await choose(rep,0,policy)
            if(await rep.locator('select').count()===2&&await rep.locator('select').nth(1).isEnabled())await choose(rep,1,label)
            for(const prob of [0,.25,.5,.75,1]){
              await move(rep,0,prob)
              const r=await read(rep)
              const expected=policy==='mean'?4*prob*(1-prob):policy==='map'?4*Math.min(prob,1-prob):8*prob*(1-prob)
              check(near(r.expected_MSE,expected)&&r.question_success===1,[policy,label,prob,r.expected_MSE])
              record('representation',policy,label,prob,expected)
            }
          }
          const vocab=section('vocabulary')
          for(const i of [0,1,2]){
            await choose(vocab,0,i)
            for(const e of [-3,0,3])for(const local of [false,true]){
              await move(vocab,0,e);await flip(vocab,0,local)
              const r=await read(vocab)
              check(near(r.joint_CE,r.type_CE+r.image_CE)&&r.joint_target===[3,4,2][i]&&near(r.active_CE,local?r.image_CE:r.joint_CE),r)
              record('vocab',i,e,local,r.joint_target)
            }
          }
          const att=section('attention')
          for(const rule of ['block','causal','merged']){
            await choose(att,0,rule)
            for(let i=0;i<13;i++){
              await choose(att,1,i)
              const r=await read(att)
              check(r.allowed===({block:93,causal:91,merged:97})[rule]&&r.query===i&&r.future_to_A0_two_layers===(rule==='merged')&&r.selected_keys.length===r.mask[i].filter(Boolean).length,[i,rule])
              record('attention',rule,i,r.allowed)
            }
          }
          const sam=section('sampling')
          for(const z of [0,.25,1])for(const remask of ['strict','stable']){
            await move(sam,0,z);await choose(sam,2,remask)
            for(const q of [0,1])for(const tie of [false,true]){
              await choose(sam,1,q);await flip(sam,0,tie)
              const r=await read(sam)
              check(near(r.mask_probability,z+(1-z)*q)&&(r.posterior===null)===(z+q===0)&&r.masked_positions.length===(tie&&remask==='strict'?0:1),[z,remask,q,tie,r])
              record('sampling',z,remask,q,tie)
            }
          }
          const red=section('reduction')
          for(const how of ['global','rank','micro','naive']){
            await choose(red,0,how)
            for(const n of [1,2,3]){
              await red.locator('input[id$="-count"]').fill(String(n))
              const r=await read(red)
              check(near(r.active_gradient,how==='naive'?3-3/n:1.5)&&near(r.global_gradient,1.5),[how,n,r])
              record('reduction',how,n,r.active_gradient)
            }
          }
          const ev=section('evaluation')
          for(const n of [96,80,12,0]){
            await move(ev,0,n)
            const r=await read(ev)
            check(r.missing===96-n&&r.accuracy_all===Math.min(64,n)/96&&(r.accuracy_parseable===null)===(n===0)&&r.joint===0&&r.product_of_marginals===.25,r)
            record('evaluation',n)
          }
          const results=main.locator('.uni-results')
          await press(results.locator('button').first())
          const source=await p.evaluate(async url=>(await fetch(url)).json(),base+'labs/unified-results/index.json')
          for(const [key,values] of Object.entries(s.runs)){
            const run=source.runs[key]
            for(const [i,v] of key.split('|').entries())await choose(results,i,v)
            const pane=results.locator('.record[data-key="'+key+'"]')
            await pane.waitFor()
            const result=await pane.evaluate(async(el,inputs)=>{
              await new Promise(r=>requestAnimationFrame(r))
              const raws=inputs.map(atobText=>atob(atobText))
              const matches=Array.from(el.querySelectorAll('canvas'),(c,j)=>{
                const img=c.getContext('2d').getImageData(0,0,16,16).data
                return img.every((x,i)=>x===(i%4===3?255:raws[j].charCodeAt(Math.floor(i/4)*3+i%4)))
              })
              const labels=q=>[...el.querySelectorAll(q)].map(el=>el.textContent)
              return [matches,labels('.bar b').map(x=>parseInt(x)),labels('.area').map(x=>parseInt(x)),labels('.answer'),labels('.step')[0]]
            },[...source.originals,...run.outputs.map(v=>v.rgb)])
            const words={dim:'暗',bright:'亮',red:'红',green:'绿',blue:'蓝',solid:'纯色',checker:'格纹',top_left:'左上',top_right:'右上',bottom_left:'左下',bottom_right:'右下'}
            check(result[0].length===5&&result[0].every(Boolean)&&same(result[1],['color','brightness','position','pattern'].map(k=>run.scores[k]))&&same(result[2],values[3])&&same(result[3],values[2].map(a=>'答「'+words[a]+'」'))&&result[4].includes('第 '+values[0]+' 步'),[key,result,values])
            if(key===(px===22?'shared|brightness_blind|11|full':'shared|full|11|full'))await capture(results,'pair'+px)
            record('pair',key,result[1],result[2])
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP '+(url.includes('multimodal-plan-inputs')?'161.8 KB':url.includes('checkpoint-selection')?'24.1 MB':'42.3 MB')),[url,label])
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
