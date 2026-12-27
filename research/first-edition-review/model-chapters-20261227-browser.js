async page=>{
  const {base,folder}=__CONFIG__
  const errors=[],visits=[],pictures=[]
  const requireTrue=(v,r)=>{if(!v)throw Error(JSON.stringify(r))}
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const context=await page.context().browser().newContext({
      viewport:{width,height:980},hasTouch:touch,colorScheme:font===22?'dark':'light',reducedMotion:'reduce'
    })
    try{
      const p=await context.newPage()
      p.setDefaultTimeout(22000)
      const visit={width,font,touch,headings:[],tables:[]}
      p.on('pageerror',e=>errors.push(e.message.slice(0,141)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,125))})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      const main=p.locator('main .vp-doc')
      const activate=async el=>touch?await el.tap():await el.press('Enter')
      const position=async el=>el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
      async function open(path,id,linked=false){
        const end=path+'#'+id
        if(!linked) await p.goto(base+end,{waitUntil:'networkidle'})
        else {
          const link=main.locator('a[href$="'+end+'"]').filter({hasText:'三列记录'})
          requireTrue(await link.count()===1,[width,end])
          await position(link)
          await activate(link)
          await p.waitForURL('**/'+end)
          await p.waitForLoadState('networkidle')
        }
        const el=main.locator('#'+id)
        await el.waitFor()
        await main.evaluate((e,size)=>{e.style.fontSize=size+'px'},font)
        await p.evaluate(()=>document.fonts.ready)
        await position(el)
        const info=await el.evaluate(e=>{
          const r=e.getBoundingClientRect()
          return {id:e.id,title:e.textContent.trim(),top:r.top,bottom:r.bottom,viewport:innerHeight,
            overflow:document.documentElement.scrollWidth-innerWidth}
        })
        requireTrue(info.overflow<=1&&info.top>55&&info.bottom<info.viewport,[width,id,info])
        visit.headings.push(info)
        return el
      }
      async function shot(tag,el){
        await position(el)
        const file='chapter-'+tag+'-'+width+'.png'
        await p.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
      }
      async function table(term,expected){
        const t=main.locator('table').filter({hasText:term})
        requireTrue(await t.count()===1,['not unique',term])
        await position(t)
        const info=await t.evaluate(t=>{
          const last=t.querySelector('tbody tr:last-child td:last-child')
          let scroller=t
          while(scroller&&!['auto','scroll'].includes(getComputedStyle(scroller).overflowX))scroller=scroller.parentElement
          const edge=()=>last.getBoundingClientRect().right
          const initial=edge()
          if(scroller)scroller.scrollLeft=scroller.scrollWidth
          const right=edge()
          const delta=scroller?.scrollLeft||0
          const available=scroller?Math.min(innerWidth,scroller.getBoundingClientRect().right):innerWidth
          if(scroller)scroller.scrollLeft=0
          return {rows:t.querySelectorAll('tbody tr').length,last:last.textContent.trim(),delta,initial,right,
            available,restored:Math.abs(initial-edge())<1,x:window.scrollX}
        })
        requireTrue(info.last===expected&&info.restored&&!info.x&&info.right<=info.available+1,[width,term,info])
        visit.tables.push(info)
        return t
      }
      const code=async token=>{
        const c=main.locator('pre code').filter({hasText:token})
        requireTrue(await c.count()===1,[token,await c.count()])
        return await c.textContent()
      }
      await open('models/mimo-7b','four-headers')
      const totals=await table('10,768','51,864')
      const q=main.locator('summary').filter({hasText:'如果 SFT 的四份文件头'})
      await position(q)
      await activate(q)
      const opened=main.locator('details[open]').filter({hasText:'格子数'})
      await opened.waitFor()
      visit.opened=(await opened.innerText()).includes('第二格')
      await shot('headers',totals)
      await open('papers/hunyuan3d21','read-back-material')
      visit.triangle=await code('check(folder, metal, rough)')
      await shot('material',await table('255、204、51','0.2、0.8'))
      await open('papers/hunyuan3d21','one-new-texel')
      await table('约 99.01%','整张跳过')
      await open('models/minimax-h3','logits-and-rows')
      const hidden=main.locator('p').filter({hasText:'30,720'})
      requireTrue((await hidden.innerText()).includes('5,120'),width)
      await shot('rows',hidden)
      await open('models/minimax-music3','handoff-interval')
      visit.timing=await code('for length in (172')
      await shot('interval',main.locator('pre').filter({hasText:'for length in (172'}))
      const hit=await open('models/minimax-h3','joint-step-counts',true)
      visit.followed=(await hit.innerText()).includes('分两路更新')
      visits.push(visit)
    }finally{await context.close()}
  }
  return {visits,pictures,errors}
}
