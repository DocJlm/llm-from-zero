async page=>{
  const {url,out}=__DATA__
  const ok=(test,key)=>{if(!test)throw Error(JSON.stringify(key))}
  const checks=[],errors=[],fallback=[]
  for(const width of [320,1280]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:860},colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(48000)
      const favicon=new URL('/favicon.ico',url).href
      p.on('console',m=>{
        if(m.location().url===favicon&&m.text().includes('404'))fallback.push(width)
        else if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,160))
      })
      p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
      p.on('response',r=>{if(r.status()>=400&&r.url()!==favicon)errors.push([r.status(),r.url().slice(-135)])})
      await p.goto(url+'labs/unified-multimodal',{timeout:90000})
      const first=p.locator('a[href$="/unified-results.zip"]').first()
      await first.waitFor({state:'attached'})
      if(width===320){
        const settings=p.getByRole('button',{name:'阅读设置',exact:true})
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
      }
      const measure=async a=>a.evaluate(link=>{
        const mark=link.nextElementSibling,r=mark.getBoundingClientRect()
        return {name:link.innerText,data:mark.innerText.trim(),title:mark.title,left:r.left,right:r.right,
          width:innerWidth,overflow:document.documentElement.scrollWidth-innerWidth,
          old:link.parentElement.innerText.includes('约 42 MB')||link.parentElement.innerText.includes('785 KiB')}
      })
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      const one=await measure(first)
      ok(!one.old&&one.title.startsWith('下载 42325771 字节')&&one.data.includes('42.3 MB'),one)
      await p.goto(url+'resources/#check-lab-zip')
      const summary=p.locator('main details summary').filter({hasText:/785\sKiB/})
      await summary.press('Enter')
      const explanation=await summary.evaluate(s=>{
        s.parentElement.scrollIntoView({block:'center',behavior:'instant'})
        return s.parentElement.innerText
      })
      ok(explanation.includes('803,812')&&/784\.97\sKiB/.test(explanation),explanation)
      const units=await summary.evaluate(s=>{
        const it=document.createTreeWalker(s.parentElement,NodeFilter.SHOW_TEXT)
        const result=[]
        for(let el=it.nextNode();el;el=it.nextNode()){
          for(const m of el.textContent.matchAll(/(803\.8(?:12)?|78[45](?:\.97)?)\sKi?B/g)){
            const range=new Range()
            range.setStart(el,m.index)
            range.setEnd(el,m.index+m[0].length)
            result.push([m[0],range.getClientRects().length])
          }
        }
        return result
      })
      ok(units.length===4&&units.every(v=>v[1]===1),units)
      const userLink=p.getByRole('link',{name:'工序卡实验',exact:true})
      await p.waitForTimeout(420)
      const file='unit-'+width+'.png'
      await summary.locator('..').screenshot({path:out+'/'+file,animations:'disabled'})
      await userLink.press('Enter')
      await p.waitForURL(u=>u.pathname.endsWith('/labs/operation-order')&&decodeURIComponent(u.hash)==='#下载后复算')
      const heading=p.locator('[id="下载后复算"]')
      await heading.waitFor()
      await p.waitForTimeout(1150)
      const top=(await heading.boundingBox()).y
      const second=p.locator('a[href$="/operation-order-v1.zip"]').first()
      const two=await measure(second)
      ok(top>=46&&top<435,{top,width})
      ok(two.title==='下载 803812 字节，解压后 24 个文件合计 24841463 字节'&&!two.old&&two.data.includes('803.8 KB')&&two.data.includes('24.8 MB'),two)
      ok([one,two].every(v=>v.overflow<=1&&v.left>=-1&&v.right<=width+1),[one,two])
      checks.push({width,one,two,top,file,units})
    }finally{await ctx.close()}
  }
  return {checks,errors,fallback}
}
