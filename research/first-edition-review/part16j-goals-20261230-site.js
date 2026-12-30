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
          const cmds=["import json\nfrom pathlib import Path\n\nfolder = Path(\"research/first-edition-review/part16-voice-record\")\nrows = json.loads((folder / \"trials.json\").read_bytes())[\"trials\"]\ndone = [r for r in rows if r[\"status\"] == \"generated\"]\ntarget = next(r for r in done if r[\"id\"] == \"D03-0011\")\nprint(len(rows), len(done), len({r[\"wav_sha256\"] for r in done}))\nfor row in done:\n    if row[\"wav_sha256\"] == target[\"wav_sha256\"]:\n        print(row[\"id\"], round(row[\"pcm_ready_seconds\"], 3))"]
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


          const d=cases.variants,{lesson,lookup,pipe}=cases.scores
          const panel=k=>main.locator('.generation-lab[data-generation-mode="'+k+'"]')
          const select=async(box,n,value)=>box.locator('select').nth(n).selectOption(String(value))
          const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
          const near=(x,y)=>Math.abs(x-y)<1e-10
          const row=async box=>JSON.parse(await box.locator('.raw-record pre').textContent()).computed
          for(const name of ['condition','history','duration','codec','playback','cancel','quality','training']){
            const box=panel(name)
            await press(box.locator('footer button'))
            const raw=await box.locator('.raw-record pre').textContent()
            check(JSON.parse(raw).kind==='author_teaching_record'&&await p.evaluate(()=>window.copied.at(-1))===raw,name)
            record('copy',name)
          }
          const cond=panel('condition')
          for(let n=0;n<=100;n+=5){
            await cond.locator('input').fill(String(n))
            const c=await row(cond),a=n/100
            check(near(c.weights[0],a)&&near(c.prediction[0],2*a-1)&&near(c.meanMSE,4*a*(1-a))&&near(c.independentDrawMSE,2*c.meanMSE),c)
            record('mean',n,c.meanMSE)
          }
          const history=panel('history')
          for(const stop of ['probabilities','truncated_probabilities']){
            await select(history,0,stop)
            for(let i=0;i<=12;i++){
              const a=i/10
              await history.locator('input').fill(String(a))
              const h=await row(history)
              check(near(h.free[2].output,3*a)&&near(h.teacher[2].output,2+a)&&near(h.teacherMSE,(1-a)**2)&&near(h.freeMSE,(1-a)**2*14/3)&&h.stopping.index===(stop==='probabilities'?2:null),h)
              record('history',stop,i,h.freeMSE)
            }
          }
          const duration=panel('duration')
          const testFrames=async(counts,second)=>{
            const r=await row(duration),frames=counts.reduce((a,b)=>a+b,0)
            const num=counts.reduce((s,n,i)=>s+n*d.duration.features[i].reduce((a,b)=>a+b*b,0),0)+(second?7:0)
            const den=(frames+(second?3:0))*2
            check(r.includeSecond===second&&equal(r.durations,counts)&&r.batch.denominator===den&&r.batch.numerator===num&&
              (den?near(r.batch.pooled,num/den):r.batch.pooled===null),r)
            record('duration',counts.slice(),den,num)
          }
          const counts=[0,0,0,0]
          for(const [i,v] of [d.duration.counts,d.duration.alternative_same_length,counts].entries()){
            await press(duration.locator('.button-row button').nth(i))
            await testFrames(v,i!==2)
          }
          await duration.locator('input[type=checkbox]').check()
          for(let i=0;i<4;i++){
            counts[i]=i+1
            await select(duration,i,i+1)
            await testFrames(counts,true)
          }
          const codec=panel('codec')
          for(const {id:key,delays} of d.codec.patterns){
            await select(codec,0,key)
            const lag=Math.max(...delays)
            for(let n=0;n<=4+lag;n++){
              await select(codec,1,n)
              const v=await row(codec)
              check(v.completedRows===n&&v.valid===12&&v.completeFrames.length===Math.max(0,n-lag)&&
                v.missing.length===delays.reduce((s,l)=>s+4-Math.min(4,Math.max(0,n-l)),0),v)
              record('codec',key,n,v.completeFrames.length)
            }
          }
          for(let n=0;n<12;n++){
            await press(codec.locator('button[aria-label^="选择原坐标"]').nth(n))
            const {target}=await row(codec)
            check(target.t===Math.floor(n/3)&&target.q===n%3&&target.s===target.t+target.q&&target.value===d.codec.table[target.t][target.q],target)
            record('target',n,target.order)
          }
          for(const [key,sc] of Object.entries(d.playback)){
            const cancel=['P05','P06'].includes(key)
            const box=panel(cancel?'cancel':'playback')
            await select(box,0,key)
            for(const t of [0,100,110,sc.config.horizon_ms]){
              await box.locator('input[type=range]').fill(String(t))
              const r=await row(box)
              const nums=sc.actual.map(a=>a.content_spans_ms.reduce((s,[b,e])=>s+24*Math.max(0,Math.min(e,t)-b),0))
              check(r.scenario===key&&r.cursor_ms===t&&equal(r.played_by_cursor.map(v=>v.playedSamples),nums),[key,t,r])
              if(cancel){
                const c=r.cancellation_parts
                check(c.planned===c.before+c.residual+c.discarded+c.notAccepted,c)
              }
              record('played',key,t,nums)
            }
          }
          const quality=panel('quality')
          for(const unit of ['row','item','planned'])for(const retry of ['first','retry']){
            await select(quality,0,unit)
            await select(quality,1,retry)
            const r=await row(quality)
            check(r.weightPolicy===unit&&r.retryPolicy===retry&&r.ratings.systems.A.bounds.length===2,r)
            record('quality',unit,retry)
          }
          const train=panel('training')
          await select(train,0,'labels')
          for(const shift of [false,true]){
            await train.locator('input[type=checkbox]').setChecked(shift)
            for(let i=0;i<4;i++){
              await select(train,1,i)
              const r=await row(train)
              check(r.displayed_frame===i&&r.double_shift===shift,r)
              record('frame',shift,i)
            }
          }
          await select(train,0,'denominator')
          for(const a of [0,2,8])for(const b of [0,6,8]){
            await select(train,1,a)
            await select(train,2,b)
            const r=await row(train)
            check(r.total===a+b&&r.skipUpdate===(a+b===0)&&(a+b?near(r.pooled,(2*a+4*b)/(a+b)):r.pooled===null),r)
            record('rank',a,b,r.pooled)
          }

          const windows=main.locator('.pipe-window')
          for(const [i,item] of pipe.windows.entries()){
            const tab=windows.locator('.tabs button').nth(i)
            await press(tab)
            const lines=await windows.locator('.worker,.global').allInnerTexts()
            check(await tab.getAttribute('aria-pressed')==='true'&&lines.length===3,lines)
            const action=['两项都计，更新一次','只计主损失，仍更新','跳过本窗'][i]
            for(const [j,[a,b]] of [...item.local_counts,item.global_counts].entries()){
              check(lines[j].includes('主目标 '+a+' · 残差目标 '+b)&&lines[j].includes(j===2?action:item.skipped?'一起跳过':a+b?'参与计算':'送出零梯度'),[i,j,lines])
            }
            if(i===1)await capture(windows,'pipe'+px)
            record('pipe',i,action)
          }
          const link=windows.locator('a[download]')
          const hash=await link.evaluate(async a=>{
            const b=await (await fetch(a.href)).arrayBuffer()
            return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),n=>n.toString(16).padStart(2,'0')).join('')
          })
          check(await link.getAttribute('download')==='training_pipe.py'&&hash===pipe.identity.driver,hash)
          record('script',hash)
          const lookupBox=main.locator('.wave-lookup')
          for(const [i,[key,v]] of Object.entries(lookup).entries()){
            await press(lookupBox.locator('.presets button').nth(i))
            const runs=await lookupBox.locator('.runs > div').allInnerTexts()
            const times=await lookupBox.locator('.runs .ready').allInnerTexts()
            check(runs.length===v.runs.length&&v.runs.every(([name,t],j)=>runs[j].includes(name)&&times[j]===t.toFixed(3)+' 秒')&&await lookupBox.locator('code').first().textContent()===v.hash,[key,runs,times])
            if(i===0)await capture(lookupBox,'lookup'+px)
            record('lookup',key,times)
          }
          const player=main.locator('.kokoro-playback')
          const pos=player.locator('.position')
          for(const sample of lesson){
            await select(player,0,sample.id)
            for(const v of sample.variants){
              await select(player,1,v.speed)
              if(v.status==='blocked'){
                check(await pos.count()===0&&(await player.innerText()).includes('这项没有音频'),v.id)
              }else{
                const label=await player.locator('.mode').innerText()
                check(label.includes('无声演示')&&label.includes(v.id)&&label.includes(v.chunk_samples.length+' 块')&&
                  Number(await pos.getAttribute('max'))===v.samples&&await player.locator('.track > div').count()===v.chunk_samples.length,[v.id,label])
              }
              record('variant',v.id,v.status)
            }
          }
          await select(player,0,'T11')
          const test=lesson.find(s=>s.id==='T11').variants[0]
          await select(player,1,test.speed)
          let start=0
          for(const [j,count] of test.chunk_samples.entries()){
            await press(player.locator('.jumps button').nth(j))
            check(+await pos.inputValue()===start,[j,start])
            record('chunk',j,start)
            start+=count
          }
          const act=player.locator('.actions button')
          await press(act.nth(2))
          let last=0
          for(let i=0;i<2;i++){
            await press(act.nth(0))
            await p.waitForFunction(n=>Number(document.querySelector('.kokoro-playback .position').value)>n+2400,last)
            await press(act.nth(1))
            const current=+await pos.inputValue()
            await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)))))
            check(current>last&&current<test.samples&&+await pos.inputValue()===current&&await pos.isEnabled(),[last,current])
            last=current
          }
          await capture(player,'trial'+px)
          await press(act.nth(2))
          check(+await pos.inputValue()===0&&(await player.locator('audio').count())===0,'reset')
          record('interrupt',test.id,2)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('speech-generation')?'ZIP 800.5 KB':'ZIP 32.7 KB'),[url,label])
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
