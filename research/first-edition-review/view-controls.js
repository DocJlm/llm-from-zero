async page=>{
  const {base,work}=__CONFIG__
  const main=page.locator("main .vp-doc")
  const counts=[],layouts=[],errors=[],downloads=[],routes=[],returns=[]
  const points='labs/card-points',views='labs/smolvlm-views'
  const expected=[
    ['models/molmo-grounding',['向右 82','应该填写 20']],
    ['papers/molmo-pixmo',['8.7 个百分点','61、59']],
    [points,['140','8% 是第 16 列','154']],
    ['models/smolvlm',['512×256']],
    ['papers/smolvlm',['1116','238']],
    [views,['20,898','右下有卡']]
  ]
  const check=(ok,what)=>{if(!ok)throw Error(JSON.stringify(what))}
  page.on('pageerror',e=>errors.push(String(e.message)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const columns=[]
  async function seeTable(table,name,width){
    for(const size of [16,19,22]){
      const result=await table.evaluate((e,size)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        window.scrollBy({top:e.getBoundingClientRect().top-160,behavior:'instant'})
        const cells=[...e.querySelectorAll('thead th')]
        const areas=[]
        for(let n=e;n&&n!==document.body;n=n.parentElement){
          if(n.scrollWidth>n.clientWidth&&/auto|scroll/.test(getComputedStyle(n).overflowX))areas.push(n)
        }
        const entries=cells.map(cell=>{
          for(const n of areas){
            const d=cell.getBoundingClientRect().left-n.getBoundingClientRect().left
            n.scrollBy({left:d-2,behavior:'instant'})
          }
          const box=cell.getBoundingClientRect()
          const visible=document.elementFromPoint(box.left+box.width/2,box.top+box.height/2)
          return [cell.textContent,cell.contains(visible)&&box.left>=-1&&box.right<=innerWidth+1&&
            areas.every(n=>box.left>=n.getBoundingClientRect().left-1&&box.right<=n.getBoundingClientRect().right+1)]
        })
        for(const n of areas)n.scrollTo({left:0,behavior:'instant'})
        return entries
      },size)
      check(result.length===(name==='points'?3:5)&&result.every(a=>a[1]),[name,width,size,result])
      columns.push([name,width,size,result.length])
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await table.evaluate(e=>{
      window.scrollBy({top:e.getBoundingClientRect().top-160,behavior:'instant'})
    })
    if(name==='panorama'){
      await table.screenshot({path:work+'/panorama-'+width+'.png'})
    }
    await table.evaluate(e=>{
      for(let n=e;n&&n!==document.body;n=n.parentElement){
        if(n.scrollWidth>n.clientWidth&&/auto|scroll/.test(getComputedStyle(n).overflowX))
          n.scrollTo({left:n.scrollWidth,behavior:'instant'})
      }
    })
    await table.screenshot({path:work+'/'+name+'-end-'+width+'.png'})
  }
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:960})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const [slug,answers] of expected){
      await visit(slug)
      const all=main.locator('details.check-question')
      check(await all.count()===answers.length,slug)
      for(const [i,target] of answers.entries()){
        const panel=all.nth(i),button=panel.locator('summary')
        await button.press('Enter')
        check(await panel.evaluate(e=>e.open)&&(await panel.textContent()).includes(target),[slug,i,target])
        for(const size of [16,19,22]){
          const data=await panel.evaluate((el,size)=>{
            document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
            const r=el.getBoundingClientRect()
            const overflow=[el,...el.querySelectorAll('p,summary,td,th')].filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+1)
            return [document.documentElement.scrollWidth,r.left,r.right,overflow.map(n=>n.tagName)]
          },size)
          check(data[0]===width&&data[1]>=-1&&data[2]<=width+1&&!data[3].length,[slug,i,size,data])
          layouts.push([width,slug,i,size])
        }
        await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
        if(slug===points&&i===0){
          const table=panel.locator('table')
          check((await table.locator('td').allTextContents()).join('|').includes('140|14 配 A，62 配 B|26 和 70|96'),'match values')
          await page.setViewportSize({width,height:1560})
          await panel.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-148,behavior:'instant'}))
          await panel.screenshot({path:work+'/points-'+width+'.png'})
          await seeTable(table,'points',width)
          await page.setViewportSize({width,height:960})
        }
        await button.press('Space')
        check(!await panel.evaluate(e=>e.open),[slug,i,'close'])
      }
      counts.push([width,slug,answers.length])
      if(slug===views){
        const table=main.locator('table').filter({hasText:'长边和切块设置'})
        const entries=await table.locator('tbody tr').evaluateAll(rows=>rows.map(r=>[...r.cells].slice(1).map(e=>e.textContent).join('')))
        check(entries.join('/')==='4111/4111/4111/4140/4140',entries)
        await seeTable(table,'panorama',width)
      }
      if(width===390&&(slug===views||slug===points)){
        const a=main.locator('a[href$="/view-controls.zip"]')
        const [file]=await Promise.all([page.waitForEvent('download'),a.click()])
        check(!await file.failure()&&file.suggestedFilename()==='view-controls.zip',slug)
        await file.saveAs(work+(downloads.length?'/second.zip':'/view-controls.zip'))
        downloads.push(slug)
      }
    }
    for(const [from,to,title] of [
      ['models/smolvlm',views+'#same-panorama','四种组合的生成记录'],
      [views,points+'#one-more-point','多交一个点为什么会少一次命中'],
      [points,views+'#same-panorama','把同一幅全景送进去三次'],
      [points,'papers/molmo-pixmo#match-before-mask','从作者的两步规则读起']
    ]){
      await visit(from)
      const link=main.getByRole('link',{name:title,exact:true,includeHidden:true})
      await link.evaluate(e=>{const block=e.closest('details');if(block)block.open=true})
      await link.click()
      await page.waitForURL(base+to)
      await main.locator('#'+to.split('#')[1]).waitFor()
      routes.push([width,from,to])
    }
    await visit('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('把同一幅全景送进去三次')
    const hit=search.locator('a.result').filter({hasText:'把同一幅全景送进去三次'}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+views+'#same-panorama')
    const p=main.locator('p').filter({hasText:'第五行是额外做的对照'}).first()
    await p.waitFor()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await p.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-106,behavior:'instant'}))
    await page.waitForFunction(()=>{
      const s=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return s?.position?.heading==='same-panorama'&&s.position.tag==='P'&&Math.abs(s.scrollY-scrollY)<2
    })
    const before=(await p.boundingBox()).y
    await visit('reading')
    await page.locator('.reading-library ol a').filter({hasText:'把一张桌面切成两块'}).click()
    await page.waitForFunction(y=>{
      const el=[...document.querySelectorAll('main p')].find(e=>e.textContent.includes('第五行是额外做的对照'))
      return el&&Math.abs(el.getBoundingClientRect().y-y)<16
    },before)
    const after=(await p.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    returns.push({width,before,after})
  }
  check(!errors.length,errors)
  return {counts,layouts,errors,downloads,routes,returns,columns}
}
