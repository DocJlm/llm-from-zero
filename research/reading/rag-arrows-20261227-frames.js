async page => {
  const {folder,figures}=__CONFIG__
  // Serve a blank local page entirely within the browser for the secure-context decoder.
  await page.route('**/*',route=>route.fulfill({contentType:'text/html',body:'<!doctype html><body></body>'}))
  await page.goto('http://127.0.0.1/frames')
  const views=[]
  for(const [index,[data,expected,width,height]] of figures.entries()){
    const cols=10
    await page.setViewportSize({width:cols*width,height:height*Math.ceil(expected/cols)})
    const result=await page.evaluate(async ({data,expected,width,height,cols})=>{
      const bytes=Uint8Array.from(atob(data),ch=>ch.charCodeAt(0))
      const decoder=new ImageDecoder({type:'image/gif',data:bytes})
      await decoder.tracks.ready
      const count=decoder.tracks.selectedTrack.frameCount
      if(count!==expected)throw Error('Frame count '+count)
      document.body.replaceChildren()
      document.body.style.margin='0'
      const grid=document.createElement('canvas')
      grid.width=cols*width
      grid.height=height*Math.ceil(count/cols)
      grid.style.display='block'
      document.body.append(grid)
      const draw=grid.getContext('2d')
      let duration=0
      for(let frameIndex=0;frameIndex<count;frameIndex++){
        const {image,complete}=await decoder.decode({frameIndex})
        if(!complete)throw Error('Incomplete frame')
        duration+=image.duration
        const ratio=Math.min(width/image.displayWidth,height/image.displayHeight)
        draw.drawImage(image,(frameIndex%cols)*width,Math.floor(frameIndex/cols)*height,
                       ratio*image.displayWidth,ratio*image.displayHeight)
        image.close()
      }
      decoder.close()
      return {count,ms:duration/1000,cols,width,height}
    },{data,expected,width,height,cols})
    await page.screenshot({path:folder+'/frames-'+index+'.png',timeout:50000})
    views.push(result)
  }
  return {views}
}
