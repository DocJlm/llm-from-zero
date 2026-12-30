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
          const cmds=["import json\nfrom hashlib import sha256\nfrom pathlib import Path\n\nimport numpy as np\n\nbase = Path(\"research/first-edition-review/part16-c-native/samples\")\nfolder = base / \"C02-ddim100\" / \"slot-00\"\nrows = json.loads((folder / \"trace.json\").read_bytes())\nwith np.load(folder / \"states.npz\", allow_pickle=False) as arrays:\n    digest = sha256(arrays[\"state_799\"].tobytes()).hexdigest()\n\nfor row in rows:\n    if 799 in (row[\"t\"], row[\"target\"]):\n        print(row[\"t\"], row[\"target\"], row[\"state_sha256\"] == digest)"]
          const blocks=main.locator('div.language-python')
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
          const near=(a,b,e=1e-9)=>Math.abs(a-b)<e
          const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
          const section=k=>main.locator('.diffusion-lab[data-diffusion-mode="'+k+'"]')
          const get=async box=>JSON.parse(await box.locator('.raw-record pre').textContent())
          const choose=async(box,i,x)=>box.locator('select').nth(i).selectOption(String(x))
          const move=async(box,i,x)=>box.locator('input[type=range]').nth(i).fill(String(x))
          for(const k of ['forward','posterior','decoder','unet','sampler','evaluation','resources']){
            const box=section(k)
            await press(box.locator('footer button').first())
            await press(box.locator('footer button').last())
            const value=await p.evaluate(()=>window.copied.at(-1)),obj=JSON.parse(value)
            check(value===await box.locator('.raw-record pre').textContent()&&obj.mode===k&&same(obj.sources,d.sources),k)
            record('copy',k)
          }
          const forward=section('forward')
          for(const beta of [.05,.36,.75])for(const noise of [-2,0,2]){
            await move(forward,0,beta);await move(forward,2,noise)
            const r=(await get(forward)).result
            const a=1-beta,x=Math.sqrt(a)+Math.sqrt(beta)*noise,y=Math.sqrt(a)*x+Math.sqrt(beta)*.5
            check(near(r.x1,x)&&near(r.x2,y)&&near(r.variance2,1-a*a)&&near(r.covariance.markov,Math.sqrt(a)*beta),r)
            record('chain',beta,noise,r.x2)
          }
          const posterior=section('posterior')
          for(const x of [-1.5,-.45,0,.45,1.5]){
            await move(posterior,0,x)
            const g=mean=>Math.exp(-.5*((x-mean)/.6)**2)
            const prob=g(.8)/(g(.8)+g(-.8)),noise=(x-.8*(2*prob-1))/.6
            for(const y of [-1,0,1]){
              await move(posterior,1,y)
              const r=(await get(posterior)).result
              check(near(r.p_plus,prob)&&near(r.mean_noise,noise)&&near(r.MSE-r.minimum_MSE,(noise-y)**2),r)
              record('risk',x,y,r.MSE)
            }
          }
          const decoder=section('decoder')
          const bins=await decoder.evaluate(async el=>{
            const slider=el.querySelector('input[type=range]')
            const out=[]
            for(let j=0;j<256;j++){
              slider.value=String(j)
              slider.dispatchEvent(new Event('input',{bubbles:true}))
              await Promise.resolve()
              const r=JSON.parse(el.querySelector('.raw-record pre').textContent).result
              out.push([r.pixel,r.probability])
            }
            return out
          })
          for(const [j,[pixel,mass]] of bins.entries()){
            check(pixel===j&&near(mass,d.decoder_reference[j].probability,1e-10),[j,pixel,mass])
            record('bin',j,mass)
          }
          const unet=section('unet')
          for(const batch of [1,16]){
            await move(unet,0,batch)
            for(let j=0;j<9;j++){
              await press(unet.locator('.stages button').nth(j))
              const r=(await get(unet)).result
              check(same(r.display_shape,[batch,...d.unet.trace[j].shape.slice(1)])&&r.conditional_skip_bytes===batch*4*618496,r)
              record('shape',batch,j,r.display_shape)
            }
          }
          const sampler=section('sampler')
          await move(sampler,0,1);await move(sampler,1,-1)
          for(const clip of ['none','keep','recompute']){
            await choose(sampler,0,clip)
            for(const eta of [0,.5,1]){
              await move(sampler,2,eta)
              const r=(await get(sampler)).result.given_arithmetic
              const clean=clip==='none'?3:1,eps=clip==='recompute'?.5:-1
              const variance=eta**2*.36/.64*(1-.36/.64)
              const y=.8*clean+Math.sqrt(.36-variance)*eps+.5*Math.sqrt(variance)
              check(near(r.x0_prediction,3)&&near(r.epsilon_used,eps)&&near(r.result,y),[r,clip,eta])
              record('sample',clip,eta,r.result)
            }
          }
          if(!await sampler.locator('select').nth(1).isVisible())await press(sampler.locator('details summary').first())
          for(const schedule of Object.keys(d.schedules)){
            await choose(sampler,1,schedule)
            const v=(await get(sampler)).result.separate_saved_library_observation
            check(same(v,d.schedules[schedule]),schedule)
            record('schedule',schedule,v.times.length,v.times.at(-1))
          }
          const evaluation=section('evaluation')
          for(const k of ['same','moments','collapse']){
            await choose(evaluation,0,k)
            for(const shift of [-2,0,2]){
              await move(evaluation,0,shift)
              const v=(await get(evaluation)).result
              const distance=k==='collapse'?(shift-1)**2+8/7:shift**2
              const empirical=k==='collapse'?(shift-1)**2+1:shift**2+Number(k==='moments')
              check(near(v.gaussian_distance,distance)&&near(v.empirical_W2_squared,empirical),v)
              record('distance',k,shift,v.gaussian_distance,v.empirical_W2_squared)
            }
          }
          const resources=section('resources')
          for(const model of ['B1','B2','C']){
            await choose(resources,0,model)
            for(const world of [1,2,4]){
              await choose(resources,1,world)
              for(const micro of [1,16,64]){
                await choose(resources,2,micro)
                const r=(await get(resources)).result.resource,a=d.models[model].global_batch/(micro*world)
                check(r.accumulation===(a>=1?a:null)&&r.states_per_rank_bytes===20*d.models[model].parameters&&r.actual_peak_bytes===null,r)
                record('resource',model,world,micro,r.accumulation)
              }
            }
          }
          if(!await resources.locator('input[type=checkbox]').isVisible())await press(resources.locator('details summary').first())
          for(const precision of ['fp32','fp16','bf16']){
            await choose(resources,3,precision)
            for(const yes of [true,false]){
              await resources.locator('input[type=checkbox]').setChecked(yes)
              const r=(await get(resources)).result
              check(r.resource.precision===precision&&same(r.separate_given_gradients.displayed,yes?[1,1,1]:[4.2,4.75,5.125]),r)
              record('precision',precision,yes)
            }
          }
          const panel=main.locator('.adam-comparison')
          for(const [i,k] of ['B2','B1'].entries()){
            await press(panel.locator('.tasks button').nth(i))
            for(const update of [0,1]){
              await press(panel.locator('.stages button').nth(update))
              const data=s.adam[k]
              const fields=update?['raw_sha256','ema_sha256','adam_sha256']:data.matching_fields
              const rows=await panel.locator('.measure').evaluateAll(els=>els.map(el=>[...el.querySelectorAll('.label span,dd')].map(e=>e.textContent)))
              const show=x=>typeof x==='number'?x.toFixed(6):x.slice(0,12)
              check(same(rows,fields.map(f=>[update?'不同':'相同',show(data.correct[f]),show(data.reset_adam[f])])),[k,update,rows])
              if(update)check((await panel.locator('.outcome').innerText()).includes(data.max_raw_parameter_difference.toFixed(8)),k)
              record('adam',k,update,rows)
              if(i===0&&update===1)await capture(panel,'adam'+px)
            }
          }
          const learned=main.locator('.denoise-lab')
          for(const test of s.samples){
            await choose(learned,0,test.task)
            await choose(learned,1,test.model)
            if(test.model!=='initial'){
              await choose(learned,2,test.sampler)
              await choose(learned,3,test.seed)
            }
            await p.waitForFunction(id=>document.querySelector('.denoise-lab canvas')?.dataset.job===id,test.id)
            check((await learned.locator('.totals').innerText()).includes(test.valid+' / '+test.total),test.id)
            check(+(await learned.locator('input[type=range]').getAttribute('max'))===test.slots-1,test.id)
            const hash=await p.evaluate(async url=>{
              const raw=await (await fetch(url)).arrayBuffer()
              window.slotValues=new Float32Array(raw)
              return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),v=>v.toString(16).padStart(2,'0')).join('')
            },base+'labs/learned-denoising/'+test.id+'.f32')
            check(hash===test.sha256,[test.id,hash])
            for(const j of [0,test.slots-1]){
              await move(learned,0,j)
              const ok=await learned.evaluate((root,j)=>{
                const canvas=root.querySelector('canvas')
                if(canvas.width===16){
                  const data=canvas.getContext('2d').getImageData(0,0,16,16).data
                  return data.every((v,i)=>i%4===3?v===255:v===Math.round(127.5*(1+Math.min(1,Math.max(-1,window.slotValues[j*256+Math.floor(i/4)])))))
                }
                const x=window.slotValues[j*2],y=window.slotValues[j*2+1]
                return canvas.width===320&&root.querySelector('.detail').innerText.includes('('+x.toFixed(4)+', '+y.toFixed(4)+')')
              },j)
              check(ok,[test.id,j])
              record('slot',test.id,j,test.valid,test.total)
            }
          }
          const chain=main.locator('.cifar-chains')
          const toggle=chain.locator('.source-toggle')
          if(await toggle.getAttribute('aria-expanded')==='false')await press(toggle)
          const visited=new Set()
          for(let j=0;j<4;j++){
            await choose(chain,0,j)
            for(let stage=0;stage<=6;stage++){
              await choose(chain,1,stage)
              for(const v of stage===6?['final']:['state','clean']){
                if(v!=='final')await choose(chain,2,v)
                const views=await chain.evaluate(async el=>{
                  const rows=[...el.querySelectorAll('.route-source')]
                  return Promise.all([...el.querySelectorAll('.images img')].map(async (img,i)=>{
                    await img.decode()
                    const c=document.createElement('canvas')
                    c.width=32;c.height=32
                    const ctx=c.getContext('2d')
                    ctx.drawImage(img,0,0)
                    const rgb=ctx.getImageData(0,0,32,32).data.filter((_,i)=>i%4!==3)
                    const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',rgb)),n=>n.toString(16).padStart(2,'0')).join('')
                    return [img.src.split('/').at(-1),rows[i].querySelector('code').innerText,rows[i].querySelector('.digest').innerText,hash]
                  }))
                })
                check(views.length===3&&views.every(([file,...r])=>file.includes('-'+j+'-')&&same(r,s.frames[file])&&r[0].startsWith(v)),[j,stage,v,views[0]])
                views.forEach(([f])=>visited.add(f))
                record('native',j,stage,v,views.map(([file])=>file))
                if(j===0&&stage===1&&v==='state')await capture(chain,'trace'+px)
              }
            }
          }
          check(visited.size===156,visited.size)
          await press(toggle)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP '+Object.entries({'diffusion-oracle':'932.7 KB','denoising-points':'19.5 MB','denoising-stripes':'34.8 MB','cifar-diffusion-assets':'2.8 MB','cifar-native-sampling':'2.2 MB'}).find(([path])=>url.includes('/'+path+'/'))[1]),[url,label])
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
