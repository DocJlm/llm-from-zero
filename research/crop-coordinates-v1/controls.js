async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/crop-coordinates')
  await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root = page.getByRole('region',{name:'平面图裁切实验'})
  for(const [dark,expected] of [[false,'#184f50'],[true,'#a1dad0']]){
    await page.evaluate(on=>document.documentElement.classList.toggle('dark',on),dark)
    const ink=await root.evaluate(el=>getComputedStyle(el).getPropertyValue('--ink').trim())
    if(ink!==expected) throw Error('Unreadable legend palette '+ink)
  }
  const list = key => root.getByRole('combobox',{name:key,exact:true})
  const states = []
  for (let p=0; p<4; p++) {
    await list('平面图').selectOption({value:String(p)})
    for (let a=0; a<4; a++) {
      await list('查看提交').selectOption({value:String(a)})
      const steps=root.getByRole('group',{name:'查看裁切步骤'}).getByRole('button')
      if (await steps.first().getAttribute('aria-pressed')!=='true') throw Error('Stale crop step')
      for (const rule of ['half','closed']) {
        await list('目标框边界').selectOption({value:rule})
        for(let i=0;i<await steps.count();i++){
          await steps.nth(i).click()
          states.push(await root.evaluate((el,args)=>{
            const panels=[...el.querySelectorAll('.crop-board')].map(panel=>{
              const pos=panel.querySelector('.crop-point').style
              const outline=panel.querySelector('.crop-outline')?.style
              const target=panel.querySelector('.crop-target').style
              const box=s=>s ? [s.left,s.top,s.width,s.height].map(parseFloat) : null
              return {point:[pos.left,pos.top].map(parseFloat),outline:box(outline),target:box(target)}
            })
            return {...args,panels,frame:el.querySelector('.crop-readout p').innerText,
              active:el.querySelector('.crop-steps button[aria-pressed=true]').innerText,
              answer:el.querySelector('.crop-answer').innerText,summary:el.querySelector('.crop-summary').innerText}
          },{p,a,rule,step:i}))
        }
      }
    }
  }
  return states
}
