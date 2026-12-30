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
          const cmds=["from fractions import Fraction\n\npts = 1120\norigin = 1000\ntime_base = Fraction(1, 1000)\nrelative = (pts - origin) * time_base\nprint(relative, relative * 1000)","ffprobe -v error -select_streams v:0 -show_streams -show_frames -show_entries \"stream=index,time_base,start_pts,avg_frame_rate,r_frame_rate:frame=pts,pkt_dts,best_effort_timestamp,duration\" -of json clip.mp4"]
          const blocks=main.locator('div.language-python,div.language-sh')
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
          const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
          const q=v=>{const [n,b=1]=String(v).split('/').map(Number);return n/b}
          const near=(x,y)=>x!==null&&Math.abs(q(x)-y)<1e-9
          const section=k=>main.locator('.video-lab[data-video-mode="'+k+'"]')
          const read=async box=>JSON.parse(await box.locator('.raw-record pre').textContent())
          const choose=async(box,i,x)=>box.locator('select').nth(i).selectOption(String(x))
          const move=async(box,i,x)=>box.locator('input[type=range]').nth(i).fill(String(x))
          const preset=async(box,i)=>press(box.locator('.button-row button').nth(i))
          for(const name of ['sampling','alignment','layout','budget','denominator','metrics','training']){
            const box=section(name)
            await press(box.locator('footer button'))
            const value=await p.evaluate(()=>window.copied.at(-1)),obj=JSON.parse(value)
            check(value===await box.locator('.raw-record pre').textContent()&&obj.kind===name&&equal(obj.sources,d.sources),name)
            record('copy',name)
          }
          const frame=main.locator('.video-frame-evidence')
          const picture=frame.locator('figure img')
          const frames=s.lesson.frames
          const images=new Set()
          for(const [i,v] of s.lesson.views.entries()){
            await choose(frame,0,i)
            for(const [j,n] of v.indices.entries()){
              await move(frame,0,j)
              const g=s.pairs[v.id][Math.floor(j/2)]
              const detail=await frame.evaluate(async root=>{
                const img=root.querySelector('figure img')
                await img.decode()
                const text=sel=>root.querySelector(sel).innerText
                return [text('figcaption'),text('.pair strong'),text('.pair code'),text('.tokens'),
                  text('tbody td'),text('tbody td:last-child'),img.src,img.naturalWidth,img.naturalHeight,
                  [...root.querySelectorAll('.members button')].map(b=>[b.innerText,b.disabled,b.getAttribute('aria-pressed')])]
              })
              const [caption,head,tag,tokens,ref,answer,url,iw,ih,members]=detail
              check(caption.includes('源帧 '+n+' · '+frames[n].ms+' 毫秒')&&url.endsWith('/'+frames[n].content_id+'.png')&&
                iw===96&&ih===64&&tag===g.tag&&head.includes('中心 '+g.center+' 毫秒')&&
                tokens.includes(v.input_length+' 个 token')&&tokens.includes(v.visual_positions+' 个是视频占位')&&ref.startsWith(v.reference+' ·')&&answer===v.raw,[j,n,detail])
              check(members.every(([t,disabled,pressed],b)=>t.includes(String(g.frames[b]))&&t.includes(g.ms[b]+' 毫秒')&&
                disabled===(g.padded&&b===1)&&pressed===String(b===j%2)),members)
              images.add(url)
              record('frame',i,j,n,g.center,tag,ref[0],answer)
            }
          }
          check(images.size===4,[...images])
          await choose(frame,0,0)
          await move(frame,0,6)
          for(const i of [1,0]){
            await press(frame.locator('.matches button').nth(i))
            check(+await frame.locator('input').inputValue()===6+2*i&&(await frame.locator('figcaption').innerText()).includes(i?'框右':'框内'),i)
            record('jump',i,6+2*i)
          }
          await press(frame.locator('.members button').nth(1))
          check(await frame.locator('input').inputValue()==='7','member')
          await capture(frame,'paired'+px)
          await press(frame.locator('details summary'))
          const movie=frame.locator('video')
          const media=await movie.evaluate(async el=>{
            if(el.readyState<1) await new Promise((ok,fail)=>{el.addEventListener('loadedmetadata',ok,{once:true});el.addEventListener('error',()=>fail(Error('codec')),{once:true})})
            el.muted=true
            const b=await (await fetch(el.src)).arrayBuffer()
            const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),n=>n.toString(16).padStart(2,'0')).join('')
            const ended=new Promise((ok,fail)=>{el.addEventListener('ended',ok,{once:true});setTimeout(()=>fail(Error('no playback')),4500)})
            el.currentTime=0
            await el.play()
            await ended
            return [el.duration,el.videoWidth,el.videoHeight,hash,el.ended]
          })
          check(near(media[0],.52)&&media[1]===384&&media[2]===256&&media[3]===s.clip.sha256&&media[4],media)
          record('clip',...media)
          await press(frame.locator('details summary'))
          const sampler=section('sampling')
          for(let i=0;i<3;i++){
            await preset(sampler,i)
            const r=(await read(sampler)).result.batch
            check(equal(r.frames,d.timeline.baselines[i].result.frames),r.frames)
            record('preset',i,r.successes,r.unique_frames,r.unique_contents)
          }
          const responses=await sampler.evaluate(async(root,settings)=>{
            const [policy,profile,tol]=root.querySelectorAll('select')
            const [slots,query]=root.querySelectorAll('input[type=range]')
            const out=[]
            async function set(el,value) {
              if(el.value!==String(value)){
                el.value=String(value)
                el.dispatchEvent(new Event(el.tagName==='SELECT'?'change':'input',{bubbles:true}))
                await Promise.resolve()
              }
            }
            const read=()=>JSON.parse(root.querySelector('.raw-record pre').textContent).result
            for(const [p,t,n] of settings){
              await set(policy,p)
              if(!tol.disabled)await set(tol,t)
              await set(slots,n)
              const r=read().batch
              out.push([r.policy,r.max_error,r.query_count,r.frames,r.statuses,r.signed_errors,r.successes,r.success_fraction,r.unique_frames,r.unique_contents,r.lamp_evidence])
            }
            return out
          },s.samples.map(r=>r.slice(0,3)))
          for(const [i,[policy,tol,n,x]] of s.samples.entries()){
            const r=responses[i]
            check(r[0]===policy&&r[2]===n&&(tol==='none'?r[1]===null:near(r[1],+tol/1000))&&equal(r.slice(3),[x.frames,x.statuses,x.signed_errors,x.successes,x.success_fraction,x.unique_frames,x.unique_contents,x.lamp_evidence]),[i,r,x])
            record('slots',policy,tol,n,r[6],r[8],r[9],r[10])
          }
          for(const [profile,ms,f,status] of s.probes){
            await choose(sampler,1,profile)
            await move(sampler,1,ms)
            const r=(await read(sampler)).result.single
            check(r.frame_id===f&&r.status===status,[profile,ms,r])
            record('interval',profile,ms,f,status)
          }
          const empty=sampler.locator('input[type=checkbox]')
          await empty.check()
          check((await read(sampler)).result.batch.success_fraction===null,'zero requests')
          record('empty',true)
          await empty.uncheck()
          const clock=section('alignment')
          for(let i=0;i<3;i++){
            await preset(clock,i)
            const r=(await read(clock)).result
            check(near(r.video,[.12,.12,.02][i])&&near(r.difference,i===1?.05:0),r)
            record('origin',i,r.video,r.difference)
          }
          for(const mode of ['shared','independent']){
            await choose(clock,0,mode)
            for(const ms of [900,950,1000,1050]){
              await move(clock,0,ms)
              const v=(await read(clock)).result
              check(near(v.original_difference,(ms-950)/1000)&&near(v.difference,mode==='shared'?(ms-950)/1000:.05),v)
              record('clock',mode,ms,v.difference)
            }
          }
          const layout=section('layout')
          for(const kind of ['timesformer','videomae','qwen']){
            await choose(layout,0,kind)
            for(const n of [2,4,8,16]){
              await choose(layout,1,n)
              const r=(await read(layout)).result
              const groups=kind==='timesformer'?n:n/2
              check(r.raw_tokens===groups*24&&r.language_visual_tokens===(kind==='qwen'?6*groups:null)&&r.packing.every(({t,h,w},j)=>j===(kind==='timesformer'?(h*6+w)*n+t:kind==='videomae'?t*24+h*6+w:t*24+12*Math.floor(h/2)+4*Math.floor(w/2)+2*(h%2)+w%2)),[kind,n])
              record('grid',kind,n,r.raw_tokens)
            }
            if(kind==='videomae')for(const m of [50,75,90,95,100]){
              await choose(layout,2,m)
              const r=(await read(layout)).result
              check(r.masked_tokens===8*Math.floor(24*m/100)&&r.visible_tokens+r.masked_tokens===192,m)
              record('mask',m,r.masked_tokens)
            }
          }
          await choose(layout,1,4)
          for(let j=0;j<24;j++){
            const button=layout.locator('.patch-grid button').nth(j)
            await press(button)
            const related=await layout.locator('.patch-grid .related').allInnerTexts()
            const k=Math.floor(j/12)*12+2*Math.floor((j%6)/2)
            check(await button.getAttribute('aria-pressed')==='true'&&equal(related.map(Number),[k,k+1,k+6,k+7]),[j,related])
            record('patch',j,k)
          }
          const budget=section('budget')
          for(const batch of [1,4]){
            await choose(budget,2,batch)
            for(const side of [224,448,896]){
              await choose(budget,1,side)
              for(const n of [7,8,32,128,512,2048,7200]){
                await choose(budget,0,n)
                const r=(await read(budget)).result
                const visual=Math.ceil(n/2)*(side/32)**2,total=visual+2560
                check(r.visual_tokens===visual&&r.planned_sequence===total&&r.fits_budget===(total<=262144)&&BigInt(r.KV_bytes)===114688n*BigInt(total*batch),r)
                record('budget',batch,side,n,total,r.KV_bytes)
              }
            }
          }
          const score=section('denominator')
          for(const [i,expected] of s.counts.entries()){
            await preset(score,i)
            const r=(await read(score)).result.score
            check(equal([r.total,r.parsed,r.correct],expected)&&(r.parsed?near(r.conditional_accuracy,r.correct/r.parsed):r.conditional_accuracy===null),r)
            record('score',i,r.conditional_accuracy)
          }
          for(const example of d.parser_observations){
            await score.locator('textarea').fill(example.response)
            const r=(await read(score)).result
            check(r.saved_legacy_observation.id===example.id&&r.strict_answer===(/^[ABCD]$/.test(example.response.trim())?example.response.trim():null),r)
            record('parser',example.id,r.strict_answer)
          }
          const metric=section('metrics')
          for(const [a,b] of [[3000,7000],[1000,3000],[7000,9000],[2000,2000],[6000,2000],[2000,6000]]){
            await move(metric,0,a);await move(metric,1,b)
            const m=(await read(metric)).result.interval
            const inter=Math.max(0,Math.min(6000,b)-Math.max(2000,a))
            check(a>=b?m.iou===null:near(m.iou,inter/(b-a+4000-inter)),m)
            record('iou',a,b,m.iou)
          }
          for(const coupled of [false,true]){
            await metric.locator('input[type=checkbox]').nth(1).setChecked(coupled)
            for(const strict of [true,false]){
              await metric.locator('input[type=checkbox]').nth(0).setChecked(strict)
              for(const k of [1,2]){
                await choose(metric,0,k)
                for(const threshold of [40,45,50,60,70]){
                  await move(metric,2,threshold)
                  const {recall,nms}= (await read(metric)).result
                  const hit=n=>strict?n>threshold:n>=threshold
                  const n=Number(hit(50))+Number(k===2&&hit(60))
                  check(recall.correct===n&&recall.total===3&&nms.selected.length===(coupled&&threshold>=45?2:1)&&nms.hit===(coupled&&threshold>=45),[k,threshold,strict,coupled,recall,nms])
                  record('metric',coupled,strict,k,threshold,n,nms.hit)
                }
              }
            }
          }
          const training=section('training')
          const trial=async ns=>{
            const r=(await read(training)).result
            const total=ns.reduce((a,b)=>a+b,0),sum=2*total-3*ns[2]
            check(r.valid_count===total&&q(r.gradient_sum)===sum&&
              (total?near(r.global_mean,sum/total)&&near(r.weight_after,-sum/(10*total)):r.global_mean===null&&r.action==='skip_empty_window'),r)
            record('training',ns.slice(),r.global_mean,r.weight_after)
          }
          for(const [i,ns] of [[1,3,2,4],[2,2,2,2],[0,0,0,0]].entries()){
            await preset(training,i);await trial(ns)
          }
          const ns=[0,0,0,0]
          for(let j=0;j<4;j++){
            await choose(training,j,8);ns[j]=8
            await trial(ns)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP 5.2 MB'),[url,label])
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
