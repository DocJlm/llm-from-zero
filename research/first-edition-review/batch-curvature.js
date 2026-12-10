async page => {
  const root='http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const target=root+'course/03-math-ml/linear-regression-gradient-descent#batch-curvature'
  const errors=[],runs=[]
  const check=(ok,msg)=>{if(!ok) throw new Error(msg)}
  page.on('pageerror',e=>errors.push(e.message))
  for(const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.goto(root,{waitUntil:'networkidle'})
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('用两条记录走一步')
    await page.waitForFunction(url=>document.querySelector('.VPLocalSearchBox a.result')?.href===url,target)
    await box.locator('a.result').first().click()
    await page.waitForURL(target)
    await box.waitFor({state:'detached'})
    const h=page.locator('main #batch-curvature')
    await h.waitFor()
    const table=h.locator('xpath=following::table[1]')
    const second=await table.locator('tbody > tr').nth(1).innerText()
    check(second.includes('后两条'),'second batch')
    const code=await h.locator('xpath=following::pre[1]').innerText()
    check(code.includes('w -= 0.05 * dw'),'reader code')
    const details=page.locator('main details').filter({has:page.locator('summary').filter({hasText:'另一个方向已经来回跳'})})
    const summary=details.locator('summary')
    await summary.focus()
    await summary.press('Enter')
    const answer=await details.innerText()
    check(await details.getAttribute('open')!==null && ['60.48','0.05','1.05'].every(s=>answer.includes(s)),'condition')
    const sizes=[]
    for(const n of [16,19,22]) {
      const value=await h.evaluate((head,n)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
        const nodes=[]
        for(let el=head.nextElementSibling;el&&el.tagName!=='H2';el=el.nextElementSibling) nodes.push(el)
        const equations=nodes.flatMap(el=>[...el.querySelectorAll('.katex')])
        return {extent:document.documentElement.scrollWidth,font:getComputedStyle(nodes[0]).fontSize,
                clipped:equations.filter(el=>!el.closest('.katex-display')&&el.getBoundingClientRect().right>innerWidth+1)
                                 .map(el=>el.querySelector('annotation')?.textContent)}
      },n)
      check(value.extent===width&&value.font===n+'px'&&!value.clipped.length,JSON.stringify({width,n,value}))
      sizes.push(value)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await details.getByRole('link',{name:'第 303 节的主方向与特征值'}).click()
    await page.waitForURL(root+'course/03-math-ml/dot-products-linear-maps#one-projection')
    await page.locator('main #one-projection').waitFor()
    const graph=page.getByRole('group',{name:'四张卡的投影方向'})
    const slider=graph.getByRole('slider',{name:'投影轴角度'})
    const angles=[]
    async function inspectAngle(degrees, keep=true) {
      check(await slider.inputValue()===String(degrees),'angle')
      const observed=await graph.locator('dd').allTextContents()
      const radians=Math.PI*degrees/180
      const predicted=2.5+1.5*Math.sin(2*radians)
      check(observed[0]===predicted.toFixed(2)&&observed[1]===(5-predicted).toFixed(2),'variance '+degrees)
      const coords=await graph.locator('g:has(> circle.original)').evaluateAll(groups=>groups.map(g=>{
        const a=g.querySelector('circle'), b=g.querySelector('rect')
        return ['cx','cy'].map(k=>Number(a.getAttribute(k))).concat(['x','y'].map(k=>Number(b.getAttribute(k))+5))
      }))
      check(coords.length===4,'card count')
      for(const [x,y,px,py] of coords) {
        const score=(x-138)*Math.cos(radians)+(122-y)*Math.sin(radians)
        check(Math.abs(px-138-score*Math.cos(radians))<1e-7 && Math.abs(122-py-score*Math.sin(radians))<1e-7,'projection')
      }
      if (keep) angles.push({degrees,variance:observed[0],error:observed[1]})
    }
    await graph.scrollIntoViewIfNeeded()
    await inspectAngle(45)
    await graph.getByRole('button',{name:'把投影轴转到 135 度'}).click()
    await inspectAngle(135)
    const style=await graph.evaluate(el=>{
      const svg=el.querySelector('svg')
      const box=el.getBoundingClientRect()
      return {width:box.width,extent:el.scrollWidth,client:el.clientWidth,
              axis:getComputedStyle(el.querySelector('.direction')).stroke,
              point:getComputedStyle(el.querySelector('.original')).fill,paper:getComputedStyle(svg).backgroundColor}
    })
    check(style.extent===style.client && style.width<=width,'plot width')
    const capture=root.includes(':4267/')?'ordinary':'staged'
    await graph.screenshot({path:'.references/batch-curvature/'+capture+'-projection-'+width+'.png'})
    await graph.getByRole('button',{name:'把投影轴转到 0 度'}).click()
    await inspectAngle(0)
    await slider.focus()
    await slider.press('ArrowRight')
    await inspectAngle(1)
    await slider.press('End')
    await inspectAngle(180)
    let checkedAngles=0
    if(width===390) {
      await slider.press('Home')
      for(let i=0;i<=180;i++) {
        if(i) await slider.press('ArrowRight')
        await inspectAngle(i,false)
        checkedAngles++
      }
    }
    await page.goBack()
    await h.waitFor()
    await page.reload({waitUntil:'networkidle'})
    await h.waitFor()
    check(page.url()===target,'restore exercise')
    runs.push({width,theme,sizes,angles,checkedAngles,style,returned:page.url().slice(root.length)})
  }
  check(!errors.length,JSON.stringify(errors))
  return {runs,errors}
}
