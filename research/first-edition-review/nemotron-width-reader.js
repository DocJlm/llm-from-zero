async page=>{
  const {base,work}=__CONFIG__
  const slug='models/nemotron-latent-width'
  const main=page.locator('main .vp-doc'), layouts=[],errors=[]
  page.on('pageerror',err=>errors.push(err.message))
  page.on('console',msg=>{if(/hydration.*mismatch/i.test(msg.text()))errors.push(msg.text())})
  async function visit(path){
    await page.goto(base+path)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await visit('course/09-modern-architectures/mixture-of-experts')
    await main.getByRole('link',{name:'Nemotron 的四维例子',exact:true}).click()
    await page.waitForURL(base+slug+'#who-routes')
    const toy=main.locator('table').filter({hasText:'选中的专家'})
    await toy.waitFor()
    const examples=await toy.locator('tbody tr td:last-child').allTextContents()
    if(examples.join('/')!=='(4, 1, 3, 0)/(1, 1, 0, 4)/(1, 1, 0, 5)')throw Error('toy table '+JSON.stringify(examples))
    if(width===390){
      const [zip]=await Promise.all([page.waitForEvent('download'),main.getByRole('link',{name:'下载四维路由实验'}).click()])
      if(await zip.failure()||zip.suggestedFilename()!=='latent-width.zip')throw Error('reader download')
      await zip.saveAs(work+'/latent-width.zip')
    }
    await visit('models/nemotron-h')
    await main.getByRole('link',{name:'五个发布版本的层序与专家宽度'}).click()
    await page.waitForURL(base+slug+'#five-releases')
    const table=main.locator('table').filter({hasText:'3.5 Super VL 的语言主干'})
    await table.waitFor()
    const widths=await table.locator('tbody tr td:last-child').allTextContents()
    if(widths.join('/')!=='2,688 → 2,688/4,096 → 1,024/8,192 → 2,048/2,688 → 2,688/4,096 → 1,024')throw Error('release widths')
    for(const size of [16,19,22]){
      const ok=await page.evaluate(({width,size})=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        return getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===size+'px' && document.documentElement.scrollWidth===width
      },{width,size})
      if(!ok)throw Error('layout '+width+' '+size)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    const overflow=await table.evaluate(t=>t.scrollWidth-t.clientWidth)
    if(overflow){
      await table.focus()
      for(let step=0;step<Math.ceil(overflow/15)+4;step++)await table.press('ArrowRight')
      await page.waitForFunction(()=>{const t=document.querySelectorAll('main .vp-doc table')[1];return t.scrollWidth-t.clientWidth-t.scrollLeft<2})
    }
    await table.screenshot({path:work+'/releases-'+width+'.png'})
    await visit('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('一百万个位置要留多少键和值')
    const hit=box.locator('a.result').filter({hasText:'一百万个位置要留多少键和值'}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+slug+'#attention-bytes')
    const para=main.locator('p').filter({hasText:'先为一个序列的一个位置算账'}).first()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await para.evaluate(el=>{const r=el.getBoundingClientRect();window.scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})})
    await page.waitForFunction(()=>{
      const s=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return s?.position?.heading==='attention-bytes' && s.position.tag==='P' && Math.abs(s.scrollY-scrollY)<2
    })
    const before=(await para.boundingBox()).y
    await visit('reading')
    const library=page.locator('.reading-library')
    await library.locator('.saved-item').filter({hasText:'谁看完整的向量'}).waitFor()
    await library.locator('ol a').filter({hasText:'谁看完整的向量'}).click()
    await page.waitForFunction(y=>{
      const p=[...document.querySelectorAll('main p')].find(el=>el.textContent.includes('先为一个序列的一个位置算账'))
      return p && Math.abs(p.getBoundingClientRect().y-y)<16
    },before)
    const after=(await para.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    layouts.push({width,examples,widths,overflow,before,after})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {layouts,errors}
}
