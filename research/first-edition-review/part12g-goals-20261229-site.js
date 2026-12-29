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
          const cuts=main.locator('.cuts')
          const inputs=cuts.locator('input')
          check(await inputs.count()===4,'cut count')
          for(const [key,expected] of Object.entries(cases.scores)){
            for(const [i,digit] of [...key.replace('/','')].entries()){
              const input=inputs.nth(i)
              if(await input.isChecked()!==(digit==='1')){
                if(touch)await press(cuts.locator('label').nth(i))
                else await input.press('Space')
              }
              check(await input.isChecked()===(digit==='1'),[key,i])
            }
            const got=await cuts.evaluate(e=>[...Array.from(e.querySelectorAll('.amount b'),x=>parseInt(x.innerText)),
               Number(e.querySelector('.totals strong').innerText.match(/\d+/)[0]),
               Number(e.querySelector('.totals span').innerText.match(/(\d+) MB$/)[1])])
            check(JSON.stringify(expected)===JSON.stringify(got),[got,expected])
            record(key,got)
          }
          const board=main.locator('.tile-owner')
          for(const [key,[row,col,items]] of Object.entries(cases.variants)){
            await press(board.locator('.programs button').nth(Number(key.slice(1))))
            const heading=await board.locator('.kv span').first().innerText()
            check(heading==='输出块 ('+row+', '+col+')',[key,heading])
            for(const [l,[i,j,a,b,terms,write,sum,wrong]] of items.entries()){
              await press(board.locator('.lanes button').nth(l))
              const got=await board.evaluate(el=>{
                const val=s=>el.querySelector(s).innerText
                return [val('.programs [aria-pressed=true]'),val('.lanes [aria-pressed=true] span'),val('.lanes [aria-pressed=true] b'),
                  val('.read'),...Array.from(el.querySelectorAll('.kv b'),e=>e.innerText),val('.result').replace(/\s/g,'')]
              })
              const expect=[key.slice(1),'('+i+','+j+')',write?String(sum):'不写',
                '读 A 第 '+a+' 行，B 第 '+b+' 列',terms[0]+' 和 '+terms[1],terms[2]+' 和 '+terms[3],String(sum)]
              check(JSON.stringify(got.slice(0,-1))===JSON.stringify(expect),[key,l,got,expect])
              check(write?got[7].includes('结果会是'+wrong+'。')&&got[7].includes('第一项恰好为零')===(wrong===sum):
                got[7].startsWith('不写入。坐标('+i+','+j+')'),[key,l,got])
              check(await board.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.result')).every(x=>x.scrollWidth<=x.clientWidth+1)),[width,px,key,l])
              record(key,l,got)
              if(key==='p5'&&l===(px===17?2:7))await capture(board,'tile'+px)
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
          check(label.includes(url.includes('numeric-steps')?'14.7 KB':'2.7 MB'),[url,label])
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
