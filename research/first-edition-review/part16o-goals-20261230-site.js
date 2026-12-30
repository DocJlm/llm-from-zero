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
          const cmds=["python -X utf8 labs/111-flow-matching/a_playground.py pair","python -X utf8 labs/111-flow-matching/a_playground.py gaussian --nfe 1","python -X utf8 labs/111-flow-matching/a_playground.py budget --nfe 16","python -X utf8 labs/111-flow-matching/a_playground.py gaussian --method rk4 --nfe 64 --bias 0.2","python -B -X utf8 labs/111-flow-matching/a_cancellation.py","python -X utf8 labs/111-flow-matching/a_read_evidence.py\npython -X utf8 labs/111-flow-matching/a_read_evidence.py --group solvers --failures-only\npython -X utf8 labs/111-flow-matching/a_read_evidence.py --group likelihood-fp32 --case 1","python -B -S -X utf8 labs/111-flow-matching/b_read_points.py --slot 63\npython -B -S -X utf8 labs/111-flow-matching/b_read_points.py --slot 63 --method rk4_3_8","python -B -S -X utf8 labs/111-flow-matching/b_read_points.py --slot 63 --nfe 64\npython -B -S -X utf8 labs/111-flow-matching/b_read_points.py --slot 63 --method rk4_3_8 --nfe 64\npython -B -S -X utf8 labs/111-flow-matching/b_read_points.py --slot 2427 --method rk4_3_8 --nfe 64","python -X utf8 labs/111-flow-matching/a_playground.py budget --nfe 16 --output labs/111-flow-matching/results/my-flow-01.json"]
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
          const section=k=>main.locator('.flow-lab[data-flow-mode="'+k+'"]')
          const choose=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const move=(box,i,v)=>box.locator('input[type=range]').nth(i).fill(String(v))
          const read=async box=>JSON.parse(await box.locator('.raw-record pre').textContent()).result
          for(const k of ['path','average','convert','coupling','solver','denominator']){
            const box=section(k)
            await press(box.locator('footer button').first())
            await press(box.locator('footer button').last())
            const raw=await p.evaluate(()=>window.copied.at(-1)),r=JSON.parse(raw)
            check(raw===await box.locator('.raw-record pre').textContent()&&r.mode===k&&same(r.sources,d.sources)&&r.model_runs===0,k)
            record('copy',k)
          }
          const a=section('path')
          for(const path of ['linear','cosine'])for(const clock of ['forward','reverse','square']){
            await choose(a,0,path);await choose(a,1,clock)
            for(const t of [0,.25,.95,1]){
              await move(a,0,t)
              const r=await read(a)
              const rate=clock==='square'?2*t:clock==='reverse'?-1:1
              check(r.dt_ds===rate&&r.clock_velocity.every((v,i)=>near(v,rate*r.physical_velocity[i])&&near(r.euler_next[i],r.current[i]+v*Math.min(1-t,.1))),r)
              record('path',path,clock,t,rate)
            }
          }
          const avg=section('average')
          for(let j=0;j<=20;j++){
            const prob=j/20
            await move(avg,0,prob)
            const r=await read(avg)
            check(near(r.conditional_mean,4*prob-2)&&near(r.irreducible_loss,16*prob*(1-prob))&&near(r.expected_loss,4),[j,r])
            record('average',j)
          }
          const conv=section('convert')
          for(const path of ['linear','cosine'])for(const out of ['noise','data','velocity']){
            await choose(conv,0,path);await choose(conv,1,out)
            for(const t of [0,.01,.5,.99,1]){
              await move(conv,0,t)
              const r=await read(conv)
              const valid=!((out==='noise'&&t===0)||(out==='data'&&t===1))
              check(r.valid===valid&&(valid?near(r.velocity_squared_error,r.weighted_native_error):r.converted_velocity===null),[path,t,out,r])
              record('convert',path,out,t,valid)
            }
          }
          const cou=section('coupling')
          for(const [kind,cost] of Object.entries({fixed:68,optimal:36,teacher:49})){
            await choose(cou,0,kind)
            const r=await read(cou)
            check(r.total_squared_cost===cost&&r.exhaustive_pairings===24&&r.conditional_acceleration===0,r)
            record('coupling',kind,cost)
          }
          const solver=section('solver')
          for(const n of [4,8,16,32,64,128]){
            await choose(solver,0,n)
            for(const bias of [-.2,0,.2]){
              await move(solver,0,bias)
              const r=await read(solver)
              check(r.per_method_nfe===n&&r.total_field_calls===3*n&&r.rows.every(v=>v.steps*({euler:1,midpoint:2,rk4:4})[v.method]===n&&v.nfe===n&&v.bias===bias),[n,bias,r.per_method_nfe])
              record('solver',n,bias)
            }
          }
          const den=section('denominator')
          for(const world of [1,2,4,8])for(const micro of [4,8,16]){
            await choose(den,0,world);await choose(den,1,micro)
            for(const valid of [1,53,64]){
              await move(den,0,valid)
              const r=await read(den)
              check(r.masked_slots===Math.ceil(valid/(world*micro))*world*micro-valid&&near(r.global_gradient,r.averaged_rank_gradient)&&r.planned_success_rate===20/32, [world,micro,valid])
              record('denominator',world,micro,valid,r.masked_slots)
            }
          }
          const cancel=main.locator('.flow-cancel')
          await press(cancel.locator('button'))
          const signed=v=>(v<0?'−':'+')+Math.abs(v).toFixed(6)
          for(const v of s.cancel){
            await choose(cancel,0,v.start);await choose(cancel,1,v.steps)
            const texts=await cancel.locator('.term b,.reading b').allTextContents()
            check(same(texts,[v.field,v.solver,v.total].map(signed).concat([v.target,v.biased_target,v.numerical].map(q=>q.toFixed(6)))),[v,texts])
            if(v.start===1&&v.steps===5&&px===17)await capture(cancel,'cancel')
            record('cancel',v.start,v.steps,v.total)
          }
          const points=main.locator('.flow-points')
          await press(points.locator('header button'))
          let last=''
          for(const [route,part,n,method,worst] of s.views){
            const key=route+'|'+part
            if(key!==last){
              await choose(points,0,route);await choose(points,1,part)
              await points.locator('.plots[data-key^="'+key+'|"]').waitFor()
              last=key
            }
            const data=await points.evaluate(async(el,args)=>{
              const [base,route,part,n,method]=args
              const url=base+'labs/flow-points/'+route.replaceAll('/','--')+'--'+part+'.json'
              const cache=window.pointCache??=new Map()
              if(!cache.has(url))cache.set(url,await(await fetch(url)).json())
              const doc=cache.get(url),v=doc.rows.find(x=>x.method===method&&x.nfe===n)
              const one=q=>el.querySelector(q),many=q=>Array.from(el.querySelectorAll(q))
              const press=async button=>{button.click();await Promise.resolve()}
              await press(many('.budget button').find(btn=>Number(btn.textContent)===n))
              await press(many('.methods button')[['euler','midpoint','rk4_3_8'].indexOf(method)])
              const failures=[]
              const eq=(val,expected,id)=>{if(JSON.stringify(val)!==JSON.stringify(expected))failures.push([id,String(val).slice(0,62),String(expected).slice(0,62)])}
              eq(one('.plots').dataset.key,[route,part,n,method].join('|'),'route')
              eq(many('.methods button').map(el=>el.disabled),[false,n===1,n===1],'disabled')
              const fmt=v=>v>0&&v<1e-6?v.toExponential(3):v.toFixed(6)
              eq(many('.scores b').map(el=>el.textContent),[v.mean,v.maximum,v.sliced].map(fmt),'scores')
              const xy=([x,y])=>[100+87*x/doc.extent,100-87*y/doc.extent]
              const draw=pts=>pts.map(xy).map(([x,y])=>'M'+x.toFixed(3)+' '+y.toFixed(3)+'h0.01').join('')
              eq(many('.plots .dots').map(el=>el.getAttribute('d')),[draw(v.dots),draw(doc.baseline)],'geometry')
              const states=[]
              for(const [j,k] of [v.worst,63].entries()){
                await press(many('input[type=radio]')[j])
                const raw=j?[v.dots[k],doc.baseline[k]]:[v.actual,v.fine]
                const dist=j?Math.hypot(...raw[0].map((u,i)=>u-raw[1][i])):v.maximum
                eq(one('.focus-readout strong').textContent,fmt(dist),'focus')
                eq(one('.focus-readout').textContent.includes('出 '+k+' 号点'),true,'id')
                eq(many('circle.ring').map(el=>['cx','cy'].map(a=>Number(el.getAttribute(a)))),raw.map(xy),'circle')
                states.push([j,k,dist])
              }
              return {states,failures,worst:v.worst}
            },[base,route,part,n,method])
            check(data.worst===worst&&data.failures.length===0,[key,n,method,data.failures])
            for(const vals of data.states)record('points',route,part,n,method,...vals)
            if(route==='M8/linear/full'&&part==='test'&&n===64&&method==='midpoint'&&px===22)await capture(points,'points')
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('flow-errors')?'ZIP 11.1 KB':'ZIP 10.9 MB'),[url,label])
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
