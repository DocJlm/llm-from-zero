async page=>{
  const {entry,width,work,shots,routes}=__CFG__
  const errors=[],states=[],screens=[]
  const check=(v,why)=>{if(!v)throw Error(width+' '+why)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text())})
  await page.setViewportSize({width,height:960})
  await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
  await page.goto(entry)
  const box=page.locator('.flow-points')
  const select=name=>box.getByRole('combobox',{name,exact:true})
  const button=name=>box.getByRole('button',{name,exact:true})
  const radio=name=>box.getByRole('radio',{name,exact:true})
  const route=select('分布与路径'), split=select('集合'), slot=select('点编号')
  const fixed=radio('固定编号'), max=radio('最大偏差')
  await box.locator('.plots').waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  async function snap(tag){
    const file=tag+'-'+width+'.png'
    await page.setViewportSize({width,height:1650})
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+file,animations:'disabled'})
    screens.push(file)
    await page.setViewportSize({width,height:960})
  }
  const capture=async expected=>{
    const s=await box.evaluate(el=>{
      const list=sel=>[...el.querySelectorAll(sel)]
      const texts=sel=>list(sel).map(t=>t.innerText.trim())
      const plot=el.querySelector('.plots')
      const fp=list('.dots').map(p=>{
        const path=p.getAttribute('d')
        let h=2166136261
        for(let i=0;i<path.length;i++)h=Math.imul(h^path.charCodeAt(i),16777619)>>>0
        return [h,path.split('M').length-1]
      })
      return {
        id:plot.dataset.key,slot:el.querySelector('.focus select')?.value??null,
        selected:texts('.focus label:has(input:checked)'),point:el.querySelector('.focus-readout').innerText,
        worst:texts('.worst b')[0],scores:texts('.scores b'),coords:texts('.coords'),
        titles:texts('.name'),aria:list('svg').map(n=>n.getAttribute('aria-label')),
        pressed:texts('[aria-pressed=true]'),fp,
        centers:list('.ring').map(p=>[+p.getAttribute('cx'),+p.getAttribute('cy')]),
        overflow:document.documentElement.scrollWidth>innerWidth+1||[el,...list('.scores,.coords,.focus,.budget,.methods,.worst,.name')].some(n=>n.scrollWidth>n.clientWidth+1),
        targets:list('.focus label,select,button').every(n=>n.getBoundingClientRect().height>=43.9)
      }
    })
    check(s.id===expected&&!s.overflow&&s.targets,'bad state '+JSON.stringify(s))
    return s
  }
  for(const key of routes){
    await route.selectOption(key)
    for(const part of ['test','dev']){
      await split.selectOption(part)
      await box.locator('.plots[data-key^="'+key+'|'+part+'|"]').waitFor()
      check(await max.isChecked()&&await slot.count()===0,'split reset')
      for(const n of [1,4,16,64]){
        await button(String(n)).click()
        for(const [method,label] of Object.entries({euler:'Euler',midpoint:'中点法',rk4_3_8:'RK4'})){
          if(n===1&&method!=='euler'){
            check(await button(label).isDisabled(),'invalid budget')
            continue
          }
          await button(label).click()
          const id=[key,part,n,method].join('|')
          if(await fixed.isChecked()) await max.check()
          const high=await capture(id)
          await fixed.check()
          const pick=await capture(id)
          states.push({high,pick})
        }
      }
    }
  }
  await button('复位').click()
  const initial='M8/linear/full|test|16|midpoint'
  await box.locator('.plots[data-key="'+initial+'"]').waitFor()
  check(await max.isChecked(),'reset')
  await max.press('ArrowRight')
  await slot.waitFor()
  check(await slot.locator('option').count()===256,'slot options')
  const audit=[await capture(initial)]
  await button('64').click()
  audit.push(await capture('M8/linear/full|test|64|midpoint'))
  await snap('fixed')
  await button('RK4').click()
  const rk='M8/linear/full|test|64|rk4_3_8'
  audit.push(await capture(rk))
  await slot.press('Home')
  audit.push(await capture(rk))
  await slot.press('End')
  audit.push(await capture(rk))
  await fixed.press('ArrowLeft')
  audit.push(await capture(rk))
  await snap('maximum')
  await fixed.check()
  await split.selectOption('dev')
  await box.locator('.plots[data-key="M8/linear/full|dev|64|rk4_3_8"]').waitFor()
  check(await max.isChecked(),'dev reset')
  await fixed.check()
  audit.push(await capture('M8/linear/full|dev|64|rk4_3_8'))
  await button('复位').click()
  await box.locator('.plots[data-key="'+initial+'"]').waitFor()
  const q=page.locator('.check-question').filter({hasText:'为什么看不到 2427'})
  await q.locator('summary').press('Enter')
  check((await q.innerText()).includes('单独保存'),'answer')
  const table=page.locator('main table').filter({hasText:'63 号点的距离'})
  const examples=await table.locator('tbody tr').evaluateAll(tr=>tr.map(r=>[...r.querySelectorAll('td')].map(c=>c.textContent)))
  const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载二维终点和复算脚本',exact:true}).click()])
  await d.saveAs(work+'/flow-points.zip')
  await page.getByRole('link',{name:'一步 Euler 的推导',exact:true}).click()
  await page.waitForURL('**#flow-one-step')
  await page.goBack()
  await page.waitForURL(entry)
  return {width,states,screens,audit,examples,errors,browser:await page.evaluate(()=>navigator.userAgent)}
}
