async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},close=(a,b)=>assert(Math.abs(a-b)<1e-10,a+' != '+b)
  const root=mode=>page.locator('[data-unified-mode="'+mode+'"]')
  const capture=async name=>{const path='output/playwright/unified1617-formal/'+name+'.png';await page.screenshot({path});shots.push(path)}
  async function dark(value){
    await page.setViewportSize({width:1440,height:1000})
    const now=await page.locator('html').evaluate(e=>e.classList.contains('dark'))
    if(now!==value)await page.getByRole('switch',{name:value?'切换为深色':'切换为浅色',exact:true}).click()
    await page.locator(value?'html.dark':'html:not(.dark)').waitFor()
  }
  try{
    await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));await capture('desktop-top')
    const defaults={}
    for(const mode of ['vocabulary','representation','sampling','attention','reduction','evaluation']){
      const raw=root(mode).locator('details.raw');await raw.locator('summary').click()
      defaults[mode]=JSON.parse(await raw.locator('pre').innerText()).result
      await raw.locator('summary').click()
    }
    close(defaults.vocabulary.logits[0],Math.log(3));close(defaults.representation.expected_MSE,.75)
    assert(defaults.attention.allowed===93,'mask default');close(defaults.evaluation.joint,0)
    checks.push({defaults})
    const identifiers=await page.evaluate(()=>{const ids=Array.from(document.querySelectorAll('[id]')).map(e=>e.id);return {count:ids.length,unique:new Set(ids).size,unlabelled:Array.from(document.querySelectorAll('.um-lab input,.um-lab select')).filter(e=>!e.labels?.length).length}})
    assert(identifiers.count===identifiers.unique&&identifiers.unlabelled===0,'unique IDs and labels');checks.push({identifiers})
    await root('vocabulary').getByRole('checkbox',{name:'只在图码内归一化，排除文字',exact:true}).check()
    const raw=root('vocabulary').locator('details.raw');await raw.locator('summary').click()
    close(JSON.parse(await raw.locator('pre').innerText()).result.target_probability,.5)
    const slider=root('vocabulary').getByRole('slider',{name:/所有图像logit加/});await slider.focus();await slider.press('ArrowRight')
    assert(await slider.inputValue()==='0.25','hydrated keyboard action')
    const focus=await slider.evaluate(e=>({visible:e.matches(':focus-visible'),outline:getComputedStyle(e).outlineWidth}))
    assert(focus.visible,'visible keyboard focus');checks.push({hydratedInteraction:true,focus})
    await page.context().grantPermissions(['clipboard-read','clipboard-write'])
    await root('vocabulary').getByRole('button',{name:'复制当前记录',exact:true}).click()
    const clipboard=await page.evaluate(()=>navigator.clipboard.readText())
    assert(clipboard===await raw.locator('pre').innerText(),'copy matches full browser precision')
    await raw.locator('summary').click();await root('vocabulary').getByRole('button',{name:'复位本例',exact:true}).click()
    await page.setViewportSize({width:1440,height:1000})
    await root('vocabulary').evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-100,behavior:'instant'}));await capture('desktop-vocabulary')
    const layouts=[]
    for(const [width,height,isDark] of [[390,1000,false],[320,1000,true]]){
      await dark(isDark);await page.setViewportSize({width,height})
      const layout=await page.evaluate(()=>({viewport:innerWidth,width:document.documentElement.scrollWidth,widgets:Array.from(document.querySelectorAll('.um-lab')).map(e=>({mode:e.dataset.unifiedMode,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right})),mathErrors:document.querySelectorAll('.katex-error').length}))
      assert(layout.width<=width&&layout.mathErrors===0,'mobile overflow/math');assert(layout.widgets.every(e=>e.left>=0&&e.right<=width+1),'component bounds')
      layouts.push({...layout,dark:isDark})
      const target=width===390?'representation':'attention'
      await root(target).evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));await capture(width===390?'mobile390-representation':'mobile320-dark-attention')
    }
    checks.push({layouts})
    const answers=page.getByText('展开完整解答',{exact:true});assert(await answers.count()===6,'six answers')
    for(const answer of await answers.all())await answer.click()
    const math=await page.locator('.vp-doc details').evaluateAll(es=>{
      const answers=es.filter(e=>e.querySelector(':scope > summary')?.textContent==='展开完整解答')
      return {open:answers.filter(e=>e.open).length,math:answers.reduce((n,e)=>n+e.querySelectorAll('.katex').length,0),errors:answers.reduce((n,e)=>n+e.querySelectorAll('.katex-error').length,0)}
    })
    assert(math.open===6&&math.math===80&&math.errors===0,'all six solutions math')
    checks.push({solutions:math})
    await answers.last().evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));await capture('mobile320-dark-answer6')
    for(const answer of await answers.all())await answer.click()
    await dark(false);await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    assert(Object.values(page.unifiedFormalQA).every(a=>!a.length),'diagnostics')
    return {passed:true,checks,shots,diagnostics:page.unifiedFormalQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.unifiedFormalQA}}
}
