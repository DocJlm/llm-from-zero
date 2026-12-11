async page=>{
  const {base,allPairs}=__CONFIG__
  const logs=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  for(const width of [320,390,1280]) {
    await page.setViewportSize({width,height:900})
    await page.goto('about:blank')
    await page.goto(base+'papers/chartqa#one-chart-one-vote')
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
    const section=page.getByRole('region',{name:'同一份答卷的三种平均'})
    const controls=section.locator('input')
    const column=()=>section.evaluate(node=>({
      mask:[...node.querySelectorAll('input')].reduce((s,e,i)=>s+((e.checked?1:0)<<i),0),
      raw:node.querySelector('[data-unit="questions"] .figures span').textContent
    }))
    const first=await column()
    await controls.nth(0).click()
    await controls.nth(1).click()
    const individual=await column()
    await section.getByRole('button',{name:'仅一行'}).click()
    await section.evaluate(node=>{
      const boxes=node.querySelectorAll('input')
      boxes[0].click()
      boxes[1].click()
    })
    const consecutive=await column()
    let count=0
    if(allPairs){
      count=await section.evaluate(async node=>{
        const inputs=[...node.querySelectorAll('input')]
        const report=[...node.querySelectorAll('.figures span')]
        const components=[[687,1374,324,80,35],[687,687,108,20,7],[687,1371,321,80,31]]
        const base=[2500,1509,2490]
        async function set(mask){
          inputs.forEach((el,i)=>{if(el.checked!==Boolean(mask&(1<<i)))el.click()})
          await Promise.resolve()
          if(inputs.some((el,i)=>el.checked!==Boolean(mask&(1<<i))))throw Error('checked '+mask)
          for(let j=0;j<3;j++){
            const hits=components[j].reduce((tot,num,i)=>tot+((mask>>i)&1)*num,0)
            if(report[j].textContent.replaceAll(',','')!==hits+' / '+base[j])
              throw Error('wrong total '+j+' for '+mask)
          }
        }
        let checked=0
        for(let a=0;a<32;a++)for(let b=0;b<32;b++){
          await set(a)
          await set(b)
          checked++
        }
        return checked
      })
    }
    logs.push({width,first,individual,consecutive,count})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {allPairs,logs}
}
