async page => {
  const {base,work,trial,styles}=__CONFIG__
  const report=[],errors=[]
  page.on('pageerror',error=>errors.push(error.message))
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
    if(trial)await page.addStyleTag({content:styles})
  }
  for (const width of [320,390,1280]){
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await page.setViewportSize({width,height:900})
    for(const name of ['forecast','swap']){
      await visit(name==='forecast'?'papers/gpt4-scaling#predict-before-reveal':'models/gpt5-routing#swap-two')
      const panel=page.locator('main .study')
      await panel.locator('button.main').press('Enter')
      for (const size of [16,19,22]){
        const out=await panel.evaluate((node,{size,name})=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
          const bounds=node.getBoundingClientRect(), gap=[]
          const test={bad:[],width:document.documentElement.scrollWidth,font:getComputedStyle(node).fontSize}
          if(name==='forecast'){
            const plot=node.querySelector('.plot').getBoundingClientRect()
            const tags=[...node.querySelectorAll('.tick,.plot b')]
            const rects=tags.map(el=>el.getBoundingClientRect())
            test.labels=tags.map(el=>el.textContent)
            test.lines=tags.map(el=>{
              const range=document.createRange()
              range.selectNodeContents(el)
              return new Set([...range.getClientRects()].map(r=>Math.round(r.top))).size
            })
            test.centers=rects.slice(0,4).map(r=>Math.round(100*((r.bottom+r.top)/2-plot.top)/plot.height))
            for (const [i,rect] of rects.entries()){
              if(rect.left<bounds.left-1||rect.right>bounds.right+1) test.bad.push('outside '+i)
              for(let j=0;j<i;j++){
                const b=rects[j]
                if(Math.min(rect.right,b.right)>Math.max(rect.left,b.left)&&Math.min(rect.bottom,b.bottom)>Math.max(rect.top,b.top))
                  test.bad.push('overlap '+i+' '+j)
              }
            }
          } else {
            for (const r of node.querySelectorAll('.tally')){
              const [a,b]=r.querySelectorAll('.counts')
              const x=a.querySelector('b').getBoundingClientRect(),y=b.querySelector('span').getBoundingClientRect()
              if(Math.min(x.bottom,y.bottom)>Math.max(x.top,y.top)){
                gap.push(y.left-x.right)
                if(y.left-x.right<size*.85)test.bad.push('tight scores')
              }
            }
            test.gap=gap
          }
          return test
        },{size,name})
        if(out.bad.length||out.font!==size+'px'||out.width!==width||name==='forecast'&&(
          out.labels.join()!=='5.7,5.5,5.3,5.2,16 步,64,128'||out.lines.some(n=>n!==1)||out.centers.join()!=='0,40,80,100'))
          throw Error(JSON.stringify({width,size,name,out}))
        report.push({width,size,name,out})
        if(size!==19){
          await page.setViewportSize({width,height:1740})
          await panel.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-140,behavior:'instant'}))
          await panel.screenshot({path:work+'/'+name+'-'+width+'-'+size+'.png'})
          await page.setViewportSize({width,height:900})
        }
      }
    }
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {report,errors,trial}
}
