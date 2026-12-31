async page=>{
 const {base,folder,style,slug,states}=__CONFIG__
 const ctx=await page.context().browser().newContext({viewport:{width:1280,height:880},reducedMotion:'reduce',locale:'zh-CN'})
 const results=[],errors=[]
 try{
  const p=await ctx.newPage()
  p.on('pageerror',e=>errors.push(String(e).slice(0,140)))
  await ctx.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort())
  await p.goto(base+'zh-cn/course/17-independent-research/'+slug,{waitUntil:'networkidle',timeout:35000})
  await p.evaluate(()=>window.scrollTo(0,document.body.scrollHeight*.86))
  await p.locator('.reading-progress:visible').waitFor()
  for(const k of states){
   if(k==='probe')await p.addStyleTag({content:style})
   for(const [width,height] of [[960,720],[1024,768],[1152,864],[1279,720],[1280,880],[1366,768],[1440,900],[1536,864],[1920,1080],[1280,480],[1440,320]]){
     await p.setViewportSize({width,height})
     await p.evaluate(()=>window.scrollTo({top:document.body.scrollHeight*.69,behavior:'instant'}))
     await p.waitForTimeout(250)
     const result=await p.evaluate(async()=>{
       const aside=document.querySelector('.VPDoc .VPDocAsideOutline')
       const ring=document.querySelector('.reading-progress')
       const main=document.querySelector('main')
       const rect=e=>e.getBoundingClientRect()
       const links=[...aside.querySelectorAll('a[href]')]
       const step=()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(f)))
       const r=rect(ring), box=rect(aside)
       const collision=b=>Math.min(b.bottom,r.bottom,box.bottom)>Math.max(b.top,r.top,box.top)&&
                        Math.min(b.right,r.right,box.right)>Math.max(b.left,r.left,box.left)
       let overlap=0,obscured=0,total=0
       for(const top of [0,Math.floor((aside.scrollHeight-aside.clientHeight)/2),aside.scrollHeight]){
         aside.scrollTo({top,behavior:'instant'})
         await step()
         for(const a of links){
          const l=rect(a)
          if(l.width&&l.bottom>box.top&&l.top<box.bottom){
           total++
           if(collision(l)){
            overlap++
            const x=(Math.min(l.right,r.right)+Math.max(l.left,r.left))/2
            const y=(Math.min(l.bottom,r.bottom,box.bottom)+Math.max(l.top,r.top))/2
            if(ring.contains(document.elementFromPoint(x,y)))obscured++
           }
          }
         }
       }
       const l=rect(links.at(-1)),click=links.at(-1)
       const last=box.width>0?{pos:[l.top,l.bottom,aside.scrollTop,aside.scrollHeight],inside:l.bottom<=box.bottom+.5,hit:click.contains(document.elementFromPoint(l.left+4,l.top+l.height/2))}:null
       aside.scrollTo({top:0,behavior:'instant'}); await step()
       return {rightGap:r.left-rect(main).right,bottomGap:r.top-box.bottom,overlap,obscured,total,last,ring:[r.left,r.top,r.width],aside:[box.left,box.bottom,box.width],horizontal:document.documentElement.scrollWidth-innerWidth}
     })
     if(width===1280&&height===880)await p.screenshot({path:folder+'/'+k+'.png'})
     if(width>=1280&&k!=='original'){
       const lastLink=p.locator('.VPDocAsideOutline a[href]').last()
       const href=await lastLink.getAttribute('href')
       await lastLink.evaluate(el=>el.scrollIntoView({block:'nearest',behavior:'instant'}))
       await lastLink.focus()
       if(width===1280&&height===880)await p.screenshot({path:folder+'/'+k+'-end.png'})
       if(width===1280)await lastLink.click({timeout:5000})
       else await lastLink.press('Enter')
       await p.waitForFunction(h=>decodeURIComponent(location.hash)===decodeURIComponent(h),href,{timeout:6500})
       result.end=await p.evaluate(h=>({
         found:!!document.getElementById(decodeURIComponent(h.substring(1))),
         hash:decodeURIComponent(location.hash)===decodeURIComponent(h)
       }),href)
     }
     results.push({k,width,height,...result})
   }
  }
 }finally{await ctx.close()}
 return {results,errors}
}
