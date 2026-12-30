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
          const cmds=["python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py --group foundations --case 1"]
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
          const near=(a,b)=>Math.abs(a-b)<1e-11
          const section=k=>main.locator('.dit-lab[data-dit-mode="'+k+'"]')
          const choose=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const move=(box,i,v)=>box.locator('input[type=range]').nth(i).fill(String(v))
          const flip=(box,i,v)=>box.locator('input[type=checkbox]').nth(i).setChecked(v)
          const read=async box=>JSON.parse(await box.locator('.raw-record pre').textContent())
          for(const k of ['patch','attention','modulation','gradient','budget','guidance']){
            const box=section(k)
            await press(box.locator('footer button').first())
            await press(box.locator('footer button').last())
            const raw=await p.evaluate(()=>window.copied.at(-1)),r=JSON.parse(raw)
            check(raw===await box.locator('.raw-record pre').textContent()&&r.mode===k&&same(r.sources,d.sources)&&r.model_runs===0,k)
            record('copy',k)
          }
          const a=section('patch')
          for(const n of [1,2,4]){
            await choose(a,0,n)
            for(let j=0;j<16/(n*n);j++){
              await choose(a,1,j)
              for(const wrong of [false,true]){
                await flip(a,0,wrong)
                for(const ch of [0,1]){
                  await choose(a,2,ch)
                  const {input,result:r}=await read(a)
                  const size=n*n
                  check(input.visible_channel===ch&&input.selected===j&&r.tokens*size===16&&r.mismatches===(wrong?32-32/size:0),[n,j,ch,wrong,r.mismatches])
                  check(await a.locator('.matrix .selected').count()===size*2,j)
                  record('patch',n,j,wrong,ch,r.mismatches)
                }
              }
            }
          }
          const b=section('attention')
          for(const on of [true,false]){
            await flip(b,0,on)
            let baseline
            for(const order of ['none','paired','reassign']){
              await choose(b,1,order)
              for(const q of [0,1,2,3]){
                await choose(b,0,q)
                const {input,result:r}=await read(b)
                if(order==='none')baseline=r.outputs_by_original_id
                const equal=baseline.flat().every((v,i)=>near(v,r.outputs_by_original_id.flat()[i]))
                check(equal===!(on&&order==='reassign')&&input.selected_query_original_id===q&&r.weights.every(row=>near(row.reduce((x,y)=>x+y),1)),[on,order,q])
                check((await b.locator('tr.active th').textContent()).endsWith(String(q)),q)
                record('attention',on,order,q)
              }
            }
          }
          const m=section('modulation')
          for(const eps of [.000001,0]){
            await choose(m,0,eps)
            for(const g of [-1,0,.5,1]){
              await move(m,2,g)
              const r=(await read(m)).result
              check(r.rows.every((row,i)=>near(row.output[0],i+1+g*(.25-2*(i+1)/Math.sqrt((i+1)**2+eps)))&&row.output[1]===row.hidden[1]),[g,r])
              record('modulation',eps,g)
            }
          }
          const g=section('gradient')
          await choose(g,3,6)
          for(const head of [0,.25])for(const gate of [0,.25]){
            await choose(g,0,head);await choose(g,1,gate)
            for(let i=0;i<6;i++){
              await press(g.locator('.steps button').nth(i))
              const {input,result:r}=await read(g),v=r.trace[i]
              const [h,z,x]=v.parameters,err=h*(1+z*x)-1
              check(input.displayed_step===i+1&&near(v.loss,err**2/2)&&v.gradients.every((n,k)=>near(n,err*[1+z*x,h*x,h*z][k])),v)
              record('gradient',head,gate,i+1)
            }
          }
          const budget=section('budget')
          for(const v of d.models){
            await choose(budget,0,v.id)
            for(const unit of [1,2]){
              await choose(budget,1,unit)
              const {input,result:r}=await read(budget)
              check((input.displayed_unit==='MAC')===(unit===1)&&r.parameters===v.parameters&&r.MACs===v.MACs&&r.equal_principal_budget_updates===Math.floor(4000*d.models[0].MACs/v.MACs),v.id)
              record('budget',v.id,unit)
            }
          }
          const cfg=section('guidance')
          for(const [i,v] of [50000,4,16,250].entries())await choose(cfg,i+2,v)
          for(const entry of ['author-ddp','always-two']){
            await choose(cfg,1,entry)
            for(const n of [3,4]){
              await choose(cfg,0,n)
              for(let j=0;j<=20;j++){
                const scale=j/4
                await move(cfg,0,scale)
                const r=(await read(cfg)).result,author=entry==='author-ddp'
                const active=author?(scale<1?null:scale===1?0:3):n
                const last=active===null?null:active===4?-2+6*scale:4
                check(r.guided_channels===active&&(r.effective_noise?.[3]??null)===last&&r.algebraic_mix[3]===(n===4?-2+6*scale:4),[entry,n,j,r])
                check(r.branch_sample_evaluations===(active===null?null:50048*250*(active===0?1:2)),[active,r.actual_images])
                const shown=await cfg.locator('td.result').last().textContent()
                check(shown===(last===null?'不执行':String(last)),shown)
                if(j===6&&n===4&&author&&px===22)await capture(cfg,'cfg')
                record('guidance',entry,n,scale,active,last)
              }
            }
          }
          const probe=main.locator('.dit-probe')
          await press(probe.locator('.reset'))
          const source=await p.evaluate(async base=>(await(await fetch(base+'labs/dit-gradients/gradients.json')).json()).records,base)
          for(const [model,seed,round,nonzero] of s.steps){
            await choose(probe,0,seed)
            await flip(probe,0,/head|both/.test(model));await flip(probe,1,/mod|both/.test(model))
            await press(probe.locator('.rows button').nth(round-1))
            const step=source.find(v=>v.seed===seed&&v.model===model).steps[round-1]
            const view=await probe.evaluate(e=>[e.querySelector('button[aria-pressed=true] .count').textContent,[...e.querySelectorAll('li')].map(el=>el.textContent),[...e.querySelectorAll('dd')].map(el=>[el.dataset.name,el.textContent])])
            check(view[0]===nonzero+' / 54'&&same(view[1],step.nonzero_names)&&view[2].length===6&&view[2].every(([key,val])=>val===(step.gradients[key]===0?'0':step.gradients[key].toExponential(4))),[model,round,view[0]])
            if(seed===101&&model==='D64-L4-P2'&&round===2&&px===17)await capture(probe,'probe')
            record('probe',model,seed,round,nonzero)
          }
          const resume=main.locator('.dit-resume')
          await press(resume.locator('.reset'))
          for(const [name,rows] of Object.entries(s.timeline)){
            await choose(resume,0,name)
            for(const [i,v] of rows.entries()){
              await move(resume,0,i+8)
              const view=await resume.evaluate(e=>[[...e.querySelectorAll('i.selected')].map(el=>el.classList.contains('different')),[...e.querySelectorAll('.numbers strong')].map(el=>el.textContent)])
              check(same(view[0],v.diff)&&same(view[1],[s.timeline.restore[i].loss.toFixed(9),v.loss.toFixed(9)]),[name,i,view])
              if(name==='fresh_adam'&&i===0&&px===22)await capture(resume,'resume')
              record('resume',name,i+8,v.diff)
            }
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP '+({'dit-gradients.zip':'388.9 KB','dit-resume.zip':'15.1 MB','dit-profile.zip':'2.7 MB','dit-padding.zip':'10.1 MB'})[url.split('/').at(-1)]),[url,label])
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
