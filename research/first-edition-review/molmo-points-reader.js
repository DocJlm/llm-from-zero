async page => {
  const {work,cases,scores}=__CONFIG__
  const root='http://127.0.0.1:4270/llm-from-zero/zh-cn/'
  const lab='labs/card-points', paper='papers/molmo-pixmo', model='models/molmo-grounding'
  const main=page.locator('main .vp-doc')
  const widget=page.getByRole('region',{name:'卡片与预测点'})
  const errors=[], checked=[], images={}
  const assert=(v,message)=>{if(!v)throw Error(message)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function search(q,route){
    await page.goto(root)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(q)
    await box.locator('a.result').filter({hasText:q}).first().click()
    await page.waitForURL(root+route)
  }
  async function layout(width){
    for(const size of [16,19,22]){
      const actual=await page.evaluate(s=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      assert(actual[0]===width && actual[1]===size+'px','width '+JSON.stringify(actual))
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await search('还是刚才那张卡吗',model+'#same-card-next-frame')
    await layout(width)
    await main.getByRole('link',{name:'带读原论文的计数消融'}).click()
    await page.waitForURL(root+paper+'#why-point-first')
    await layout(width)
    await main.getByRole('link',{name:'卡片指点实验',exact:true}).click()
    await page.waitForURL(root+lab+'#inspect-three-points')
    await layout(width)
    const select=widget.getByRole('combobox')
    for(const c of cases){
      await select.selectOption(c.id)
      const s=scores[c.id]
      const expected=[s.points.length+' / '+s.reference_count,...['precision','recall','f1'].map(k=>(s[k]*100).toFixed(1)+'%')]
      assert(JSON.stringify(await widget.locator('dd').allInnerTexts())===JSON.stringify(expected),'scores '+c.id)
      const geometry=await widget.evaluate(async el=>{
        const img=el.querySelector('img')
        await img.decode()
        const box=img.getBoundingClientRect()
        const vals=[...el.querySelectorAll('.point')].map(p=>{
          const r=p.getBoundingClientRect()
          return [100*(r.left+r.width/2-box.left)/box.width,100*(r.top+r.height/2-box.top)/box.height]
        })
        const raw=await (await fetch(img.currentSrc)).arrayBuffer()
        const buffer=await crypto.subtle.digest('SHA-256',raw)
        const hash=Array.from(new Uint8Array(buffer),b=>b.toString(16).padStart(2,'0')).join('')
        return {hash,vals,size:[img.naturalWidth,img.naturalHeight],ratio:box.width/box.height}
      })
      assert(JSON.stringify(geometry.size)==='[200,100]' && Math.abs(geometry.ratio-2)<0.01,'source image')
      assert(geometry.vals.length===c.percent.length,'visible points')
      c.percent.forEach(([x,y],i)=>{
        assert(Math.abs(geometry.vals[i][0]-x)<0.05 && Math.abs(geometry.vals[i][1]-y)<0.05,'point placement')
      })
      assert(!images[c.scene] || images[c.scene]===geometry.hash,'image changed')
      images[c.scene]=geometry.hash
    }
    await select.selectOption('repeated')
    await widget.evaluate(el=>window.scrollBy(0,el.getBoundingClientRect().top-140))
    await widget.screenshot({path:work+'/points-'+width+'.png'})
    if(width===390){
      const [file]=await Promise.all([page.waitForEvent('download'),main.locator('a[href$="/card-points.zip"]').click()])
      assert(file.suggestedFilename()==='card-points.zip' && !await file.failure(),'download')
      await file.saveAs(work+'/card-points.zip')
    }
    await main.getByRole('link',{name:'论文中两种任务的区别'}).click()
    await page.waitForURL(root+paper+'#match-before-mask')
    checked.push({width,cases:cases.length})
  }
  assert(!errors.length,JSON.stringify(errors))
  return {checked,images,errors}
}
