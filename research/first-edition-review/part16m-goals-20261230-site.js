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
          const cmds=["python -X utf8 labs/109-latent-image-generation/a_read_evidence.py --group evaluation --case 1"]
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
          const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
          const near=(x,y)=>Math.abs(x-y)<1e-10
          const section=k=>main.locator('.latent-lab[data-latent-mode="'+k+'"]')
          const choose=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const move=(box,i,v)=>box.locator('input[type=range]').nth(i).fill(String(v))
          const result=async box=>JSON.parse(await box.locator('.raw-record pre').textContent()).result
          for(const k of ['size','collision','scale','attention','guidance','cost']){
            const box=section(k)
            await press(box.locator('footer button').first())
            await press(box.locator('footer button').last())
            const raw=await p.evaluate(()=>window.copied.at(-1)),r=JSON.parse(raw)
            check(raw===await box.locator('.raw-record pre').textContent()&&r.mode===k&&same(r.sources,d.sources),k)
            record('copy',k)
          }
          const size=section('size')
          for(const [n,f,c,a,b] of [[512,8,4,1,4],[32,4,4,4,4],[128,2,16,1,4],[768,16,3,4,2]]){
            for(const [j,value] of [n,f,c,a,b].entries())await choose(size,j,value)
            const r=await result(size)
            check(r.position_ratio===f*f&&near(r.scalar_ratio,3*f*f/c)&&r.latent_bytes===(n/f)**2*c*b&&r.pixel_bytes===3*n*n*a&&r.measured_speedup===null,r)
            record('size',n,f,c,a,b,r.pixel_bytes,r.latent_bytes)
          }
          const collision=section('collision')
          for(const prob of [0,.25,.5,.75,1]){
            await move(collision,0,prob)
            for(const guess of [-1,0,1]){
              await move(collision,1,guess)
              const r=await result(collision),mean=2*prob-1
              check(near(r.minimum_risk,1-mean**2)&&near(r.deterministic_risk,r.minimum_risk+(guess-mean)**2)&&
                near(r.independent_correct_sampler_risk,2*r.minimum_risk),r)
              record('collision',prob,guess,r.deterministic_risk)
            }
          }
          const scale=section('scale')
          for(const f of [.25,1,2,4]){
            await move(scale,0,f)
            for(const a of [.01,.64,.99]){
              await move(scale,1,a)
              const r=await result(scale)
              check(near(r.variance_SNR,a*f*f/(1-a))&&near(r.second_moment_SNR,2*r.variance_SNR)&&
                near(r.recovered_u,2)&&near(r.wrong_unscaled_decoder_input,2*f),r)
              record('scale',f,a,r.variance_SNR)
            }
          }
          const attention=section('attention')
          for(const focus of [.25,1,4]){
            await move(attention,0,focus)
            for(const [index,mask] of ['all','first-two','first','none'].entries()){
              await choose(attention,0,mask)
              for(const swapped of [false,true]){
                await attention.locator('input[type=checkbox]').setChecked(swapped)
                const a=await result(attention)
                const m=2**focus
                const expected=[[[ (m-1)/(m+2),2/(m+2)],[0,(m+1)/(m+2)]],
                  [[m/(m+1),1/(m+1)],[1/(m+1),m/(m+1)]],[[1,0],[1,0]],null][index]
                check((expected?a.output.flat().every((x,i)=>near(x,expected.flat()[i])):a.weights===null&&a.output===null)&&
                  same(a.order,swapped?[2,0,1]:[0,1,2]),[a,expected])
                record('attention',focus,mask,swapped,a.output)
              }
            }
          }
          const guidance=section('guidance')
          for(let j=0;j<=20;j++){
            const f=j/4
            await move(guidance,0,f)
            const r=await result(guidance)
            check(r.scale_w===f-1&&near(r.mixed[0],.8-.6*f)&&near(r.mixed[1],.1-.5*f)&&r.quality===null&&r.diversity===null,r)
            record('guidance',f,r.mixed)
          }
          const cost=section('cost')
          for(const route of ['PIX','AE','KL','VQ']){
            await choose(cost,0,route)
            for(const [steps,cfg,batch,world,micro] of [[16,1,4,1,1],[20,3,6,4,3],[64,3,10,4,8],[64,1,8,2,4]]){
              for(const [j,x] of [steps,cfg,batch,world,micro].entries())await choose(cost,j+1,x)
              const r=await result(cost),acc=24/(world*micro)
              check(r.branch_sample_evaluations===24*steps*(cfg===1?1:2)&&r.batch_network_calls===Math.ceil(24/batch)*steps&&
                r.per_image_decodes===(route==='PIX'?0:24)&&r.accumulation===(Number.isInteger(acc)?acc:null)&&
                r.per_rank_specified_state_bytes===20*d.parameters[route==='PIX'?'PIX-denoiser':'LAT-denoiser']+4*(d.parameters[route]||0)&&r.measured_quality===null,r)
              record('cost',route,steps,cfg,batch,world,micro,r.accumulation)
            }
          }
          const vq=main.locator('.vq-positions')
          const cells=vq.locator('.cells button')
          for(const code of [0,1,43,55,63]){
            await choose(vq,0,code)
            const numbers=(await vq.locator('dd').allInnerTexts()).map(Number)
            const flags=await cells.evaluateAll(btns=>btns.map(b=>+b.dataset.mark))
            check(same(numbers,s.frequencies[code])&&flags.length===64&&flags.every((value,i)=>
              value===Number(s.vq.grids[0].flat()[i]===code)+2*Number(s.vq.grids[1].flat()[i]===code)),[code,numbers])
            record('code',code,numbers)
          }
          await press(vq.locator('.reset'))
          await press(cells.nth(19))
          for(const [key,n] of [['ArrowRight',20],['ArrowDown',28],['ArrowUp',20],['ArrowLeft',19]]){
            await vq.locator('.cells button[aria-pressed=true]').press(key)
            const msg=await vq.locator('.detail').innerText()
            const [a,b]=s.vq.grids.map(g=>g.flat()[n])
            check(await cells.nth(n).evaluate(el=>el===document.activeElement)&&msg.includes('甲图是 '+a+'，乙图是 '+b),[n,msg])
            record('cursor',key,n,a,b)
          }
          for(const [i,row] of s.vq.trials.entries()){
            await press(vq.locator('.swaps button').nth(i))
            const line=await vq.locator('.result').innerText()
            check(line.includes(row.mae.toFixed(6))&&line.includes(row.maximum.toFixed(6)),line)
            record('swap',i,row.changes,row.mae)
          }
          await capture(vq,'codes'+px)
          const readFile=async (box,filename,expected)=>{
            const summary=box.locator('details summary').first()
            if(!await box.locator('a[download]').isVisible())await press(summary)
            const [name,hash]=await box.locator('a[download]').evaluate(async el=>{
              const b=await (await fetch(el.href)).arrayBuffer()
              return [el.download,Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('')]
            })
            check(name===filename&&hash===expected,[name,hash])
            record('script',filename,hash)
            await press(summary)
          }
          await readFile(vq,'b_vq_positions.py',s.supplement)
          await readFile(main.locator('.denoising-diagnostics'),'b_saved_diagnostics.py',s.diagnostics)

          const first=main.locator('.first-reconstruction')
          await choose(first,0,'dev')
          await choose(first,1,'draw1')
          await move(first,0,71)
          await p.waitForFunction(()=>document.querySelector('.first-reconstruction .pictures')?.dataset.rendered==='dev-71-draw1')
          await capture(first,'recon'+px)
          const pageChecks=await p.evaluate(async base=>{
            const ok=(value,id)=>{if(!value)throw Error(JSON.stringify(id).slice(0,202))}
            const $=name=>document.querySelector('main .'+name)
            const get=async path=>(await fetch(base+'labs/'+path+'.json')).json()
            const [rows,stats,lesson,steps]=await Promise.all(['first-reconstruction/lesson','training-repeats/denoising',
              'conditional-ddim/lesson','conditional-ddim/steps'].map(get))
            const log=[]
            const save=(...parts)=>log.push(parts)
            const input=(node,x)=>{
              node.value=String(x)
              if(node.value!==String(x))throw Error('missing option '+x)
              node.dispatchEvent(new Event(node.tagName==='SELECT'?'change':'input',{bubbles:true}))
            }
            const set=async(root,values)=>{
              const selections=root.querySelectorAll('select')
              values.forEach((v,i)=>{if(selections[i].value!==String(v))input(selections[i],v)})
              await Promise.resolve()
            }
            const eq=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
            const digest=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('')
            const cells=tr=>Array.from(tr.querySelectorAll('td'),c=>c.textContent.trim())
            const canvasHash=el=>{
              const rgba=el.getContext('2d',{willReadFrequently:true}).getImageData(0,0,el.width,el.height).data
              return digest(rgba.filter((v,i)=>i%4!==3))
            }
            const a=$('first-reconstruction')
            const pictures=a.querySelector('.pictures')
            const range=a.querySelector('input')
            const figures=Array.from(a.querySelectorAll('figure'))
            for(const [split,group] of Object.entries(rows)){
              for(const variant of ['mode','draw0','draw1','draw2','draw3']){
                const keys=['input','AE-mode','KL-'+variant,'VQ-mode']
                await set(a,[split,variant])
                const last=group.rows.length-1
                for(const j of [...new Set([0,1,Math.floor(last/2),last-1,last])]){
                  input(range,j)
                  const flag=split+'-'+j+'-'+variant
                  for(let m=0;m<10;m++){
                    await Promise.resolve()
                    if(pictures.dataset.rendered===flag)break
                  }
                  if(pictures.dataset.rendered!==flag){
                    for(let m=0;m<80&&pictures.dataset.rendered!==flag;m++)await new Promise(resolve=>setTimeout(resolve,12))
                  }
                  ok(pictures.dataset.rendered===flag&&a.querySelector('code').textContent===group.rows[j],flag)
                  for(const [i,f] of figures.entries()){
                    const source=group.images[keys[i]]
                    ok(await canvasHash(f.querySelector('canvas'))===source.slot_sha256[j],[flag,i])
                    if(!i)continue
                    const score=source.scores[j]
                    ok(f.textContent.includes(score.full.toFixed(6))&&f.textContent.includes(score.stripe.toFixed(6))&&
                       f.textContent.includes(score.accepted?'模板通过':'模板未通过'),[flag,i,score])
                  }
                  save('reconstruction',split,variant,j,group.rows[j])
                }
              }
            }
            const repeat=$('denoising-repeats')
            for(const [route,blocks] of Object.entries(stats.results)){
              for(const [split,block] of Object.entries(blocks)){
                for(const [t,row] of Object.entries(block))for(const weights of ['ema','raw']){
                  await set(repeat,[route,split,weights,t])
                  const expected=['null','given','gain','wins'].map(field=>row[weights+'_'+field])
                  const body=Array.from(repeat.querySelectorAll('tbody tr'),cells)
                  const footer=Array.from(repeat.querySelectorAll('tfoot tr'),cells)
                  ok(eq(body,stats.seeds.map((_,i)=>expected.map((v,j)=>v.values[i].toFixed(j===3?0:6))))&&
                    eq(footer,['mean','sample_sd'].map(key=>expected.map((v,j)=>v[key].toFixed(j===3?2:6)))),[route,split,t,weights,body])
                  save('repeat',route,split,t,weights,footer[0][2])
                }
              }
            }
            const diag=$('denoising-diagnostics')
            for(const [route,blocks] of Object.entries(stats.results))for(const [split,block] of Object.entries(blocks)){
              for(const t of stats.times){
                await set(diag,[split,route,t])
                const row=block[t]
                const text=diag.querySelector('.arithmetic b').textContent
                ok(Math.abs(Number(text)-row.ema_gain.values[0])<5.001e-8,[route,split,t,text])
                save('diagnostic',route,split,t,text)
              }
            }
            const dd=$('conditional-ddim')
            for(const [route,methods] of Object.entries(lesson.routes))for(const seed of ['11','22']){
              const names=seed==='11'?['untrained','long','short','guided']:['short22','guided22']
              const totals=Array.from(names,k=>['nearest_match','accepted','matched'].map(col=>String(methods[k][col])))
              for(const condition of lesson.conditions){
                const cid=condition.id
                await set(dd,[route,seed,cid])
                const pics=Array.from(dd.querySelectorAll('img'))
                const namesOfFiles=[cid+'-target.png',...names.map(k=>methods[k].job+'-'+cid+'.png')]
                ok(eq(pics.map(im=>im.src.split('/').at(-1)),namesOfFiles),[route,seed,cid])
                await Promise.all(pics.map(im=>im.decode()))
                ok(pics.every(im=>im.naturalWidth===128&&im.naturalHeight===32),[route,cid])
                const expected=names.map(k=>{
                  const v=methods[k].cells[cid]
                  return [v.nearest_match,v.accepted,v.matched,v.coverage+' / '+v.support,v.tv.toFixed(4)].map(String)
                })
                const observed=Array.from(dd.querySelector('table').querySelectorAll('tbody tr'),cells)
                ok(eq(observed,expected)&&eq(Array.from(dd.querySelectorAll('details tbody tr'),cells),totals),[route,seed,cid,observed,expected])
                save('condition',route,seed,cid,observed.map(r=>Number(r[2])))
              }
            }
            const pair=$('ddim-steps')
            for(const v of steps.pairs){
              const args=[v.route,v.guidance,v.sampling_seed]
              for(const [idx,cond] of steps.conditions.entries()){
                const cid=cond.id
                for(const scope of idx===0?['all','seen','holdout','condition']:['condition']){
                  await set(pair,[...args,cid,scope])
                  const group=scope==='condition'?v.conditions[cid].transitions:scope==='all'?v.transitions:v.split_totals[scope]
                  const target=['nearest_condition','accepted','matched'].map(key=>['neither','lost','gained','both'].map(tag=>String(group[key][tag])))
                  const n=target[2].reduce((a,b)=>a+Number(b),0)
                  const observed=Array.from(pair.querySelectorAll('tbody tr'),cells)
                  ok(eq(observed,target)&&pair.querySelector('caption').textContent.includes(n.toLocaleString('zh-CN')),[args,cid,scope,target,observed])
                  if(scope==='condition'){
                    const pics=Array.from(pair.querySelectorAll('.pictures img'))
                    ok(pics.length===2&&pics.every((im,i)=>im.src.endsWith('/'+v.jobs[i]+'-'+cid+'.png')),[args,cid])
                    await Promise.all(pics.map(im=>im.decode()))
                    ok(pics.every(im=>im.naturalWidth===128&&im.naturalHeight===32),[args,cid])
                  }
                  save('transition',...args,cid,scope,n,target[2].map(Number))
                }
              }
            }
            return log
          },base)
          for(const item of pageChecks)record(...item)
          const view=main.locator('.diffusion-read')
          for(const [j,test] of s.selectors.entries()){
            await press(view.locator('.examples button').nth(j))
            for(let i=0;i<4;i++){
              await press(view.locator('.tiles button').nth(i))
              const img=view.locator('.tiles img').nth(i)
              const vals=await view.locator('.reading span.digits').allTextContents()
              check((await img.getAttribute('src')).endsWith(test.file)&&
                (await view.locator('.comparison').innerText()).includes('第 '+(test.start+i)+' 槽')&&
                same(vals,test.rows[i].map(r=>r[1].toFixed(8))),[j,i,vals,test.rows[i]])
              record('tile',j,i,vals)
            }
          }
          await capture(view,'tile'+px)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP '+(cases.packages[url.slice(base.length)].bytes/1000000).toFixed(1)+' MB'),[url,label])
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
