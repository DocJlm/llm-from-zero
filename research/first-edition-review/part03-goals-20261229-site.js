async page=>{
  const {base,slugs,cases,folder}=__CONFIG__
  const visits=[],errors=[],states=[],links=[],images=[]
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
      const hit=(box,name)=>press(box.getByRole('button',{name,exact:true}))
      const main=p.locator('main')
      for(const [key,slug] of Object.entries(slugs)){
        const id=Number(key)
        await p.emulateMedia({colorScheme:'light'})
        check((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        for(const img of await main.locator('img[src*="/images/math/"]').all()){
          const src=await img.evaluate(async el=>{el.loading='eager';await el.decode();return el.currentSrc})
          check(src.startsWith(base),src)
          images.push([width,src.slice(base.length)])
        }
        for(const px of [17,22]){
          const oldId=id===308?await main.locator('.diagram-scroll svg').first().getAttribute('id'):null
          await p.emulateMedia({colorScheme:px===22?'dark':'light'})
          await p.waitForFunction(n=>document.documentElement.classList.contains('dark')===(n===22),px)
          if(oldId&&px===22)await p.waitForFunction(id=>document.querySelector('.diagram-scroll svg')?.id!==id,oldId)
          await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),px)
          const capture=async box=>{
            const original=p.viewportSize()
            const height=Math.ceil((await box.boundingBox()).height)+300
            if(height>original.height)await p.setViewportSize({width,height})
            await box.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            await box.screenshot({path:folder+'/'+id+'-'+width+'.png',animations:'disabled'})
            if(height>original.height)await p.setViewportSize(original)
          }
          if(id===302){
            const box=main.locator('.record-pairs')
            for(const c of cases){
              const order=c.swap?'交换前两条':'保持原顺序'
              const name={broadcast:'每人减三次',position:'按位置减',id:'按编号减'}[c.mode]
              await hit(box,order)
              await hit(box,name)
              for(const label of [order,name])check(await box.getByRole('button',{name:label}).getAttribute('aria-pressed')==='true',label)
              const table=box.getByRole('table')
              const values=(await table.getByRole('cell').locator('strong').allTextContents()).map(Number)
              const mismatch=c.mode==='broadcast'?6:c.mode==='position'&&c.swap?2:0
              const out=box.getByRole('status')
              const fields=await out.locator('b').allTextContents()
              check(values.join()===c.differences.flat().join()&&await table.locator('.mixed').count()===mismatch,[values,c])
              check(fields.join('|')===[values.length===9?'(3, 3)':'(3,)',values.length,mismatch].join('|'),fields)
              check((await out.locator('.arithmetic').innerText()).endsWith('= '+c.sumSquares),c)
              states.push([width,px,id,c.swap,c.mode,c.sumSquares,mismatch])
              if(c.swap&&c.mode==='position'&&px===(touch?22:17))await capture(box)
            }
          }
          if(id===303){
            const box=main.locator('.card-projection')
            for(const [angle,v,e] of [[135,1,4],[0,2.5,2.5],[45,4,1]]){
              await hit(box,'把投影轴转到 '+angle+' 度')
              const result=(await box.locator('dd').allTextContents()).map(Number)
              check(result.join()===[v,e].join(),[angle,result])
              states.push([width,px,id,angle,...result])
            }
            if(px===(touch?22:17))await capture(box)
          }
          if(id===308){
            const box=main.locator('.diagram-scroll')
            await box.locator('svg').first().waitFor()
            const count=await box.locator('svg .node').count()
            check(count===5,count)
            const scroll=await box.evaluate(el=>{
              const max=el.scrollWidth-el.clientWidth
              el.scrollLeft=max
              const reached=el.scrollLeft
              el.scrollLeft=0
              return [max,reached,el.tabIndex]
            })
            check(scroll[0]===scroll[1]&&scroll[2]===0&&(!touch||scroll[0]>0),scroll)
            states.push([width,px,id,count,...scroll])
            if(px===(touch?22:17))await capture(box)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const response=await ctx.request.get(url)
          check(response.ok(),url)
          links.push([width,id,url.slice(base.length),(await response.body()).length])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states,images}
}
