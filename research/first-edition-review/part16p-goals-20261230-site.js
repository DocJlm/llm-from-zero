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
          const cmds=["python -X utf8 labs/112-video-generation/a_mechanisms.py --output labs/112-video-generation/results/my-a-run","python -B -S -X utf8 labs/112-video-generation/b_read_splits.py\npython -B -S -X utf8 labs/112-video-generation/b_read_motion.py","python -B run.py --out outputs/my-run\npython -B verify_saved.py outputs/my-run"]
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
          const section=k=>main.locator('.vg-lab[data-video-generation-mode="'+k+'"]')
          const choose=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const move=(box,i,v)=>box.locator('input[type=range]').nth(i).fill(String(v))
          const flip=(box,i,v)=>box.locator('input[type=checkbox]').nth(i).setChecked(v)
          const read=async box=>JSON.parse(await box.locator('.raw pre').textContent()).result
          for(const k of ['joint','clocks','cost','latent','condition','denominator']){
            const box=section(k)
            await press(box.locator('footer button').first())
            await press(box.locator('footer button').last())
            const raw=await p.evaluate(()=>window.copied.at(-1)),r=JSON.parse(raw)
            check(raw===await box.locator('.raw pre').textContent()&&r.mode===k&&same(r.sources,d.sources),k)
            record('copy',k)
          }
          const a=section('joint')
          for(const way of ['independent','shared']){
            await choose(a,0,way)
            for(const prob of [0,.25,.5,.75,1]){
              await move(a,0,prob)
              const r=await read(a)
              check(r.rows.length===16&&r.marginals.every(v=>near(v.high_probability,prob))&&near(r.valid_probability,way==='shared'?1:prob**4+(1-prob)**4),[way,prob,r.valid_probability])
              record('joint',way,prob,r.valid_probability)
            }
          }
          const clocks=section('clocks')
          for(const level of [0,1])for(const fps of [4,8]){
            await choose(clocks,0,level);await choose(clocks,1,fps)
            for(const rho of [0,.5,1]){
              await move(clocks,0,rho)
              const r=await read(clocks)
              check(r.observation_span_seconds===3/fps&&r.constant_fps_duration_seconds===4/fps&&r.adjacent_difference_variance===2-2*rho&&r.state.every((v,i)=>near(v,r.clean[i]*r.alpha+r.epsilon[i]*r.sigma)),r)
              record('clocks',level,fps,rho)
            }
          }
          const cost=section('cost')
          for(const f of [2,4,16])for(const n of [2,6,64]){
            await move(cost,0,f);await move(cost,1,n)
            const r=await read(cost)
            check(r.full_slots===(f*n)**2&&r.factorized_slots_sum===f*n*(f+n)&&r.allowed===11,r)
            record('cost',f,n,r.full_slots,r.factorized_slots_sum)
          }
          const lat=section('latent')
          for(const n of [9,11,13]){
            await choose(lat,0,n)
            for(const a of [true,false])for(const b of [true,false])for(const c of [true,false]){
              await flip(lat,0,a);await flip(lat,1,b);await flip(lat,2,c)
              const r=await read(lat)
              check(r.network_batch===(b?2:1)&&r.input_channels===(a?32:16)&&r.output_frames===9+(n-3)/2*(c?5:8)&&r.joint_tokens===n*1350+226,r)
              record('latent',n,a,b,c,r.output_frames)
            }
          }
          const cond=section('condition')
          for(const rho of [-.6,0,.6])for(const detach of [false,true]){
            await move(cond,0,rho);await flip(cond,0,detach)
            const r=await read(cond)
            check(near(r.exact_conditional_mean,r.score_identity_mean)&&(!detach||r.reconstruction_mean===0),r)
            record('condition',rho,detach)
          }
          const den=section('denominator')
          for(const agg of ['videos','pairs']){
            await choose(den,0,agg)
            for(const count of [96,80,1,0]){
              await move(den,2,count)
              if(count)await move(den,3,Math.min(60,count))
              const r=await read(den),wins=Math.min(60,count)
              check(near(r.subject_score,agg==='pairs'?3/8:7/12)&&r.planned_success===wins/96&&r.returned_success===(count?wins/count:null),r)
              record('denominator',agg,count)
            }
          }
          const split=main.locator('.clip-split')
          await press(split.locator('button'))
          await flip(split,0,false)
          for(let i=0;i<9;i++){
            await move(split,0,i)
            for(let j=0;j<9;j++){
              await move(split,1,j)
              const eq=i+j===8
              const stats=await split.evaluate(el=>[el.querySelector('.check b').textContent,...Array.from(el.querySelectorAll('code'),e=>e.textContent)])
              check(same(stats,[eq?'两帧像素完全相同':'两帧像素不同',s.example[0].frame_sha256[i].slice(0,10),s.example[1].frame_sha256[j].slice(0,10)]),[i,j,stats])
              if(i===2&&j===6&&px===17)await capture(split,'split')
              record('split',i,j,eq)
            }
          }
          const motion=main.locator('.motion-results')
          await press(motion.locator('header button'))
          const root=base+'labs/video-motion/'
          const ms=['left_s1','right_s1','left_s2','right_s2','left_s3','right_s3']
          for(const key of ms)for(const train of [11,29,47])for(const noise of [101,103,107,109]){
            const token=[key,train,noise].join('|')
            await motion.evaluate((el,args)=>{
              for(const [i,v] of args.entries()){
                const node=el.querySelectorAll('select')[i]
                node.value=String(v)
                node.dispatchEvent(new Event('change',{bubbles:true}))
              }
            },[key,train,noise])
            await motion.locator('.strip[data-selection="'+token+'"]').waitFor()
            const rows=await motion.evaluate(async(el,args)=>{
              const [root,key,train,noise]=args
              const manifest=window.videoIndex??=await(await fetch(root+'index.json')).json()
              const target=manifest.group+'_'+key
              const keys=[target,...['independent','coupled'].map(s=>[s,train,noise,target].join('-'))]
              const arrays=await Promise.all(keys.map(async id=>{
                const raw=await(await fetch(root+id+'.rgb')).arrayBuffer()
                const sum=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),b=>b.toString(16).padStart(2,'0')).join('')
                if(sum!==(id===target?manifest.targets[id]:manifest.clips[id].sha256))throw Error(id)
                return new Uint8Array(raw)
              }))
              const nodes=Array.from(el.querySelectorAll('canvas'))
              if(nodes.length!==3)throw Error('canvas count')
              const input=el.querySelector('input[type=range]')
              const rows=[]
              for(let f=0;f<9;f++){
                input.value=String(f)
                input.dispatchEvent(new Event('input',{bubbles:true}))
                await Promise.resolve()
                const counts=[]
                for(const [j,node] of nodes.entries()){
                  const image=node.getContext('2d').getImageData(0,0,64,64).data
                  let area=0
                  for(let k=0;k<4096;k++){
                    if(image[4*k+3]!==255)throw Error('alpha')
                    let ok=true
                    for(let h=0;h<3;h++){
                      const v=image[4*k+h]
                      if(v!==arrays[j][f*12288+3*k+h])throw Error([keys[j],f,k,h])
                      if(Math.abs(v-[32,160,128][h])>24)ok=false
                    }
                    if(ok)area++
                  }
                  if(area!==(j&&f?manifest.clips[keys[j]].frames[f-1].area:60))throw Error('pixel count')
                  counts.push(area)
                }
                const labels=Array.from(el.querySelectorAll('.outcome'),n=>n.textContent)
                if(!labels.slice(1).every(v=>v===(f?'未检出':'已知首帧')))throw Error(labels.join(','))
                rows.push([f,...counts])
              }
              return rows
            },[root,key,train,noise])
            for(const args of rows)record('motion',key,train,noise,...args)
          }
          await press(motion.locator('header button'))
          await motion.locator('.strip[data-selection="left_s1|11|101"]').waitFor()
          await press(motion.locator('.play'))
          await p.waitForFunction(()=>document.querySelector('.motion-results input').value==='8'&&document.querySelector('.motion-results .play').textContent==='从头播放')
          await press(motion.locator('header button'))
          check(await motion.locator('input').inputValue()==='1','reset')
          if(px===22)await capture(motion,'motion')
          record('play',8,1)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('video-motion')?'ZIP 14.5 MB':'ZIP 40 KB'),[url,label])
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
