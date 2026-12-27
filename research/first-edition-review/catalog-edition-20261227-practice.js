async page=>{
  const {base,folder,probes}=__CONFIG__
  const errors=[], visits=[], pictures=[]
  const ensure=(v,reason)=>{if(!v) throw Error(JSON.stringify(reason))}
  for(const [width,touch] of [[320,true],[1280,false]]){
    const context=await page.context().browser().newContext({viewport:{width,height:910},hasTouch:touch,
      colorScheme:touch?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await context.newPage()
      p.setDefaultTimeout(20000)
      p.on('pageerror',e=>errors.push(String(e).slice(0,180)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      for(const [slug,title,answer] of probes){
        const part=slug.split('/')[1].slice(0,2)
        await p.goto(base+slug,{waitUntil:'networkidle'})
        const summary=p.locator('main .vp-doc details > summary').filter({hasText:title}).first()
        await summary.waitFor({state:'visible'})
        await p.evaluate(()=>document.fonts.ready)
        const sample=()=>summary.evaluate(el=>{
          const d=el.parentElement
          const plain=s=>s.replace(/\s+/g,' ').trim()
          const heading=el.getBoundingClientRect()
          // A Range can supply geometry for hidden details content. Check that the
          // browser actually paints and hit-tests an answer child below the summary.
          const visible=[...d.children].filter(c=>c!==el).some(child=>{
            const r=child.getBoundingClientRect()
            const top=Math.max(heading.bottom,r.top,0)
            const bottom=Math.min(innerHeight,r.bottom)
            if(bottom-top<2||r.width<=0)return false
            const point=document.elementFromPoint((r.left+r.right)/2,top+Math.min(12,(bottom-top)/2))
            return child===point||child.contains(point)
          })
          const clone=d.cloneNode(true)
          clone.querySelector('summary').remove()
          return {heading:plain(el.textContent),chars:plain(clone.textContent).length,
            open:d.open,visible,hasFocus:el===document.activeElement,
            width:document.documentElement.scrollWidth,top:Math.round(heading.top),bottom:Math.round(heading.bottom),
            answer:plain(clone.textContent).slice(0,120)}
        })
        const position=()=>summary.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        const activate=async()=>touch?await summary.tap():await summary.press('Enter')
        await position()
        const closed=await sample()
        ensure(!closed.open&&!closed.visible&&closed.heading===title,[part,'initial',closed])
        await activate()
        await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))))
        await position()
        const revealed=await sample()
        ensure(revealed.open&&revealed.visible&&revealed.answer.includes(answer),[part,'answer',revealed])
        ensure(touch||revealed.hasFocus,[part,'keyboard focus'])
        ensure(revealed.top>=0&&revealed.bottom<=910,[part,'heading edge',revealed])
        if(['01','09','16'].includes(part)){
          const file='answer-'+part+'-'+width+'.png'
          await p.screenshot({path:folder+'/'+file,animations:'disabled'})
          pictures.push({file,width,part})
        }
        await activate()
        const after=await sample()
        ensure(!after.open&&!after.visible&&after.chars===revealed.chars,[part,'close',after])
        ensure(touch||after.hasFocus,[part,'lost focus'])
        const overflow=Math.max(closed.width,revealed.width,after.width)-width
        ensure(overflow<=1,[part,width,overflow])
        visits.push({slug,width,part,touch,chars:revealed.chars,overflow,opened:revealed.open,
          visible:revealed.visible,closed:!after.open,keyboardFocus:touch?null:after.hasFocus})
      }
    }finally{await context.close()}
  }
  return {visits,pictures,errors}
}
