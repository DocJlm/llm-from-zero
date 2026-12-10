async page => {
  const {rows,work} = __CONFIG__
  const root = 'http://127.0.0.1:4270/llm-from-zero/zh-cn/'
  const main=page.locator('main .vp-doc')
  const widget=page.getByRole('region',{name:'归还册数读图练习'})
  const checked=[], errors=[]
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function search(q,slug,heading) {
    await page.goto(root)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(q)
    await box.locator('a.result').filter({hasText:q}).first().click()
    await page.waitForURL(root+slug+'#'+heading)
    await main.locator('#'+heading).waitFor()
  }
  async function sizes(width) {
    for(const size of [16,19,22]){
      const pair=await page.evaluate(s=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      need(pair[0]===width && pair[1]===size+'px','layout '+pair)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await search('十个百分点是哪一行','models/claude-vision','june-chart-score')
    await sizes(width)
    await main.getByRole('link',{name:'归还册数图练习'}).click()
    await page.waitForURL(root+'labs/shelf-chart#change-one-bar')
    await widget.waitFor()
    await sizes(width)
    let states=0, images=0
    for(const row of rows){
      await widget.getByLabel('图中册数').selectOption(row.edit)
      await widget.getByLabel('条形顺序').selectOption(row.order)
      await widget.getByLabel('图例配色').selectOption(row.palette)
      const digest = await widget.locator('img').evaluate(async img=>{
        await img.decode()
        const data=await (await fetch(img.currentSrc)).arrayBuffer()
        const hash=await crypto.subtle.digest('SHA-256',data)
        return Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')
      })
      need(digest===row.sha256,'image '+row.file)
      images++
      for(const [rule,a] of Object.entries(row.answers)){
        await widget.getByLabel('取数方法').selectOption(rule)
        const words=await widget.locator('[aria-live]').innerText()
        need(words.includes('读得 '+a.value+' 册') && words.includes('晚班实际为 '+row.target+' 册') &&
             words.includes(a.exact?'数字完全相同':'数字有差异') &&
             words.includes(a.within_five_percent?'在 5% 误差内':'超出 5% 误差') &&
             words.includes(a.located?'在晚班条形内':'在早班条形内'),'display '+row.file+' '+rule)
        const point=await widget.evaluate(el=>{
          const img=el.querySelector('img').getBoundingClientRect()
          const marker=el.querySelector('.marker').getBoundingClientRect()
          return [(marker.x+marker.width/2-img.x)*356/img.width-.5,(marker.y+marker.height/2-img.y)*204/img.height-.5, (marker.right + 1 - img.x)*356/img.width]
        })
        need(a.point.every((value,i)=>Math.abs(point[i]-value)<.15),'marker '+point)
        need(point[2] < a.point[0]+7,'marker overlaps value '+row.file+' '+point)
        states++
      }
    }
    await widget.screenshot({path:work+'/shelf-'+width+'.png'})
    if(width===390){
      const link=main.locator('a[href$="/shelf-chart.zip"]')
      const [file]=await Promise.all([page.waitForEvent('download'),link.click()])
      need(file.suggestedFilename()==='shelf-chart.zip' && !await file.failure(),'download')
      await file.saveAs(work+'/shelf-chart.zip')
    }
    await search('对应多少图文件','papers/chartqa','questions-and-images')
    await sizes(width)
    need((await main.innerText()).includes('987'),'paper count')
    await page.goto(root+'course/16-multimodal/visual-evidence-evaluation')
    await main.getByRole('link',{name:'归还册数实验',exact:true}).click()
    await page.waitForURL(root+'labs/shelf-chart#change-one-bar')
    await widget.waitFor()
    checked.push({width,images,states})
  }
  need(!errors.length,JSON.stringify(errors))
  return {checked,errors}
}
