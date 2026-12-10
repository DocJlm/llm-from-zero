async page => {
  const {base,work}=__CONFIG__
  const errors=[],widths=[]
  let code
  const main=page.locator('main .vp-doc')
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function search(query,slug,anchor,width){
    await page.goto(base)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(query)
    const hit=box.locator('a.result').filter({hasText:query}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+'course/10-finetuning/'+slug+'#'+anchor)
    await main.locator('#'+anchor).waitFor()
    for(const size of [16,19,22]){
      const fits=await page.evaluate(({size,width})=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        return getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===size+'px' &&
          document.documentElement.scrollWidth===width
      },{size,width})
      if(!fits)throw Error('layout '+slug+' '+width+' '+size)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await search('师生答得一样','learning-from-a-teacher','same-answer-gradient',width)
    const block=main.locator('pre code').filter({hasText:'for first in (0.75, 0.90)'})
    const content=await block.innerText()
    if(code && content!==code)throw Error('code changed across viewports')
    code=content
    await search('两条旧回答的梯度抵消','checking-retained-abilities','square-before-averaging',width)
    const table=main.locator('table').filter({hasText:'每条样本的梯度先平方'})
    const values=await table.locator('tbody tr td:last-child').allTextContents()
    if(values.join('/')!=='0.25/0')throw Error('sensitivity '+values)
    const distance=await table.evaluate(el=>el.scrollWidth-el.clientWidth)
    if(distance>0){
      await table.focus()
      for(let i=0;i<Math.ceil(distance/15)+3;i++)await table.press('ArrowRight')
      await page.waitForFunction(()=>{
        const t=[...document.querySelectorAll('main table')].find(el=>el.textContent.includes('每条样本的梯度先平方'))
        return t && t.scrollLeft+t.clientWidth+1>=t.scrollWidth
      })
    }
    await table.screenshot({path:work+'/squares-'+width+'.png'})
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    const paragraph=main.locator('p').filter({hasText:'设词表只有甲、乙'}).first()
    await paragraph.evaluate(el=>{const r=el.getBoundingClientRect();window.scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})})
    await page.waitForFunction(()=>{
      const entry=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return entry?.position?.heading==='square-before-averaging' && entry.scrollY>0
    })
    const before=(await paragraph.boundingBox()).y
    await page.goto(base+'reading',{waitUntil:'networkidle'})
    const library=page.locator('.reading-library'), title='适配以后，原来的能力还在吗'
    await library.locator('.saved-item').filter({hasText:title}).waitFor()
    await library.locator('ol a').filter({hasText:title}).click()
    await page.waitForFunction(y=>{
      const p=[...document.querySelectorAll('main p')].find(el=>el.textContent.includes('设词表只有甲、乙'))
      return p && Math.abs(p.getBoundingClientRect().y-y)<15
    },before)
    const after=(await paragraph.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    widths.push({width,values,horizontal_scroll_px:distance,paragraph_top_before:before,paragraph_top_after:after})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {widths,code,errors}
}
