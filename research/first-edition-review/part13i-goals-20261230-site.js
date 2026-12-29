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
          const box=main.locator('.deployment-budget')
          for(const [k,r] of Object.entries(cases.variants)){
            const [cap,j]=k.split('-').map(Number)
            if(!j)await press(box.locator('.caps button').nth(cap===2048?0:1))
            await press(box.locator('.phases button').nth(j))
            const got=await box.evaluate(el=>[
              ...Array.from(el.querySelectorAll('[aria-pressed=true]'),v=>v.innerText),
              ...Array.from(el.querySelectorAll('.kv b'),v=>v.textContent),
              el.querySelector('.formula').innerText])
            const expect=[String(cap),['读完提示','释放前','假设填满'][j],r.perToken+' B',r.positions+' / '+cap,r.bytes+' B',r.mib+' MiB',r.maximum+' MiB',
              ['52 枚提示','52 + 186 − 1 = 237','假定已处理 '+cap+' 枚'][j]]
            check(JSON.stringify(got)===JSON.stringify(expect),[k,got,expect])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.quiet')).every(v=>v.scrollWidth<=v.clientWidth+1)),[width,px,k])
            record(k,got)
            if(k===(px===17?'2048-1':'4096-1'))await capture(box,'bytes'+px)
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["./build-cpu/bin/llama-cli --verbosity 3 --log-file records/cpu-info.log -o records/cpu-answer.txt -m models/Qwen3-0.6B-Q8_0.gguf --device none -c 2048 -n 256 -t 4 -st --reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5 --repeat-penalty 1.0 -sys \"你是一位中文学习助手。说明依据，不确定时直接说明。\" -p \"梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。\"",".\\build-cpu\\bin\\Release\\llama-cli.exe --verbosity 3 --log-file records/cpu-info.log -o records/cpu-answer.txt -m models/Qwen3-0.6B-Q8_0.gguf --device none -c 2048 -n 256 -t 4 -st --reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5 --repeat-penalty 1.0 -sys \"你是一位中文学习助手。说明依据，不确定时直接说明。\" -p \"梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。\""]
          const blocks=main.locator('div[class*="language-"]').filter({hasText:'-o records/cpu-answer.txt'})
          check(await blocks.count()===2,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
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
          check(label.includes(url.includes('inference-cpu-record')?'175.8 KB':'222.7 KB'),[url,label])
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
