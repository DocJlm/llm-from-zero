async page => {
  const {base,folder,plots}=__CONFIG__
  const errors=[], rows=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,160)))
  page.on('response',r=>{ if(r.status()>=400)errors.push([r.status(),r.url().split('/').pop()]) })
  const check=(condition,msg)=>{if(!condition)throw Error(JSON.stringify(msg))}
  async function draw(file,width,old) {
    await page.goto(base+(old?'before/':'')+file)
    const svg=page.locator('svg')
    await svg.waitFor()
    const h=await svg.evaluate((el,width)=>{
      const tree=el.viewBox.baseVal
      const height=Math.ceil(width*tree.height/tree.width)
      el.style.width=width+'px'
      el.style.height=height+'px'
      return height
    },width)
    await page.setViewportSize({width,height:h})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const result=await svg.evaluate((root,old)=>{
      const r=root.getBoundingClientRect()
      const zoom=root.getScreenCTM().a
      const labels=[...root.querySelectorAll('text')].map(el=>{
        const {left,right,top,bottom}=el.getBoundingClientRect()
        const name=el.getAttribute('aria-label')||el.textContent
        const size=Number(el.getAttribute('font-size'))
        return {name,left,right,top,bottom,size}
      })
      const outside=[],overlap=[]
      for (let i=0;i<labels.length;i++){
        const a=labels[i]
        const d=Math.max(r.left-a.left,r.top-a.top,a.right-r.right,a.bottom-r.bottom)/zoom
        if (d>0.5)outside.push([a.name,Math.round(d*100)/100])
        for(const b of labels.slice(0,i)){
          const dx=(Math.min(a.right,b.right)-Math.max(a.left,b.left))/zoom
          const dy=(Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top))/zoom
          if(dx>1.6 && dy>0.28*Math.min(a.size,b.size))overlap.push([a.name,b.name,+dx.toFixed(2),+dy.toFixed(2)])
        }
      }
      const range=document.createRange()
      if(!old) {
        range.selectNodeContents(root.querySelector('text'))
        getSelection().removeAllRanges()
        getSelection().addRange(range)
      }
      const selected=getSelection().toString()
      getSelection().removeAllRanges()
      return {outside,overlap,labels:labels.length,selected,first:root.querySelector('text')?.textContent,
        title:root.querySelector('title')?.textContent,desc:root.querySelector('desc')?.textContent}
    },old)
    if(!old){
      const fileName=file.split('/').pop().replace('.svg','')+'-'+width+'.png'
      await page.screenshot({path:folder+'/'+fileName})
      result.picture=fileName
    }
    await svg.evaluate(root=>{
      for(const label of root.querySelectorAll('g[id^="text_"]'))label.style.visibility='hidden'
    })
    return {result,image:await page.screenshot()}
  }
  for(const [file,info] of Object.entries(plots)){
    for(const width of [960,320]){
      const prev=await draw(file,width,true)
      const now=await draw(file,width,false)
      const checkMarks=prev.image.length===now.image.length && now.image.every((x,i)=>x===prev.image[i])
      check(checkMarks,[file,width,'graphics changed'])
      const {labels,selected,first,title,desc,overlap,outside,picture}=now.result
      check(prev.result.labels===0 && labels===info.labels && selected===first && selected && title && desc,[file,width,now.result])
      rows.push({file,width,labels,selected,overlap,outside,checkMarks,picture})
    }
  }
  return {rows,errors}
}
