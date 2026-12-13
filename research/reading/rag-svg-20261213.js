async page => {
  const {base,dir,inputs} = __CONFIG__
  const seen = [], errors = [], visits = []
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{ if(m.type()==='error') errors.push(m.text().slice(0,120)) })
  await page.route('**/*',route=>{
    const u = route.request().url()
    if (u.startsWith('data:')) return route.continue()
    if (!u.startsWith(base)) {
      errors.push('offsite request')
      return route.abort()
    }
    return route.continue()
  })
  for (const {name,width,height} of inputs) {
    const url = base+name+'.svg'
    await page.setViewportSize({width,height})
    const response = await page.goto(url,{waitUntil:'load'})
    if (!response.ok() || response.headers()['content-type']!=='image/svg+xml') throw Error(name)
    seen.push(response.url().slice(base.length))
    const detail = await page.evaluate(async ()=>{
      await document.fonts.ready
      const root = document.documentElement
      if (root.nodeName !== 'svg') throw Error('expected SVG document')
      const labels = [...root.querySelectorAll('foreignObject')].map(el=>{
        const item = el.querySelector('div')
        const range = document.createRange()
        range.selectNodeContents(item)
        const r = range.getBoundingClientRect()
        return {text:item.textContent.trim(),rect:[r.x,r.y,r.width,r.height].map(Math.round)}
      })
      const images=[...root.querySelectorAll('image')]
      const resources = await Promise.all(images.map(async img=>{
        const src=img.href.baseVal
        const box=img.getBoundingClientRect()
        const data=new Image()
        if(!src.startsWith('data:image/')) throw Error('unexpected image data')
        data.src=src
        try { await data.decode() } catch { return {decoded:false} }
        return {decoded:true,size:[data.naturalWidth,data.naturalHeight],visibleBox:box.width>0&&box.height>0}
      }))
      const counts = {}
      for (const key of ['g.relationship','g.node','text','switch','foreignObject','image'])
        counts[key] = root.querySelectorAll(key).length
      return {labels,resources,counts}
    })
    await page.screenshot({path:dir+'/'+name+'.png',timeout:45000})
    if (name==='1_1_1') {
      const gifs = await page.evaluate(()=>[...document.querySelectorAll('image')].map(i=>i.href.baseVal).filter(s=>s.startsWith('data:image/gif;')))
      // Decode each original frame in a clean page, without playing or exporting the source.
      const sheet = await page.context().newPage()
      try {
        await sheet.goto(base+'blank')
        detail.motion=[]
        for (const [i,src] of gifs.entries()) {
          const count = [120,50,130][i]
          const w = [160,170,126][i], h = [160,111,126][i]
          const per = i === 0 ? 60 : (i === 1 ? 50 : 70)
          const frames=[]
          for (let offset=0;offset<count;offset+=per) {
            const stop = Math.min(offset+per,count)
            await sheet.setViewportSize({width:10*w,height:Math.ceil((stop-offset)/10)*h})
            const info = await sheet.evaluate(async ({src,count,offset,stop,w,h})=>{
              const data = Uint8Array.from(atob(src.split(',')[1]),c=>c.charCodeAt(0))
              const decoder = new ImageDecoder({data,type:'image/gif'})
              await decoder.tracks.ready
              await decoder.completed
              if (decoder.tracks.selectedTrack.frameCount!==count) throw Error('frame count')
              const canvas=document.createElement('canvas')
              canvas.width=innerWidth
              canvas.height=innerHeight
              document.body.style.cssText='padding:0;margin:0;overflow:hidden'
              document.body.replaceChildren(canvas)
              const ctx=canvas.getContext('2d')
              ctx.fillStyle='#e7f5e7'
              ctx.fillRect(0,0,canvas.width,canvas.height)
              const info=[]
              for(let j=offset;j<stop;j++){
                const {image,complete}=await decoder.decode({frameIndex:j})
                if(!complete) throw Error('incomplete frame')
                ctx.drawImage(image,((j-offset)%10)*w, Math.floor((j-offset)/10)*h,w,h)
                info.push([j,image.displayWidth,image.displayHeight,image.duration])
                image.close()
              }
              decoder.close()
              return info
            },{src,count,offset,stop,w,h})
            frames.push(...info)
            await sheet.screenshot({path:dir+'/motion-'+i+'-'+offset+'.png'})
          }
          detail.motion.push(frames)
        }
      } finally {await sheet.close()}
    }
    visits.push({name,width,height,...detail})
  }
  return {seen,visits,errors}
}
