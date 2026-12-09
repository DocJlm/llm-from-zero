async page=>{
  const {root,out,width,theme,cases,merge}=__CONFIG__
  const sizes=[]
  const errors=[],shots=[],seen=[],hits=[]
  const need=(good,why)=>{if(!good)throw Error(why)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(root+'/')
  const start=root+'/course/02-computer-python/'
  async function search(phrase,slug){
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(phrase)
    const a=box.locator('a.result[href*="/'+slug+'#"]').first()
    await a.waitFor({timeout:60000})
    const href=await a.getAttribute('href')
    await a.click()
    await page.waitForURL(new URL(href,root).href)
    await box.waitFor({state:'detached'})
    hits.push({phrase,href})
  }
  await search('明明改回了原样','git-and-reading-projects')
  const desk=page.locator('main .git-versions')
  await desk.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const snapshot=async name=>{
    const file=name+'-'+width+'.png'
    await page.setViewportSize({width,height:1600})
    await desk.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await desk.screenshot({path:out+'/'+file,animations:'disabled'})
    shots.push(file)
    await page.setViewportSize({width,height:900})
  }
  const inspect=async n=>{
    const row=cases[n]
    const data=await desk.evaluate(el=>({
      numbers:[...el.querySelectorAll('[data-copy] b')].map(b=>Number(b.textContent)),
      status:[...el.querySelectorAll('.short i')].map(i=>i.textContent.replace('·',' ')).join(''),
      diffs:[...el.querySelectorAll('[data-diff]')].map(d=>[d.dataset.diff,d.lastElementChild.innerText]),
      ratios:[...el.querySelectorAll('.reading strong')].map(s=>s.textContent),
      disabled:[...el.querySelectorAll('.actions button')].map(b=>b.disabled),
      ink:getComputedStyle(el).getPropertyValue('--ink').trim(),
      overflow:document.documentElement.scrollWidth>innerWidth||el.scrollWidth>el.clientWidth+1||
        [...el.querySelectorAll('button,.copies>div,.reading,.compare>div')].some(e=>e.scrollWidth>e.clientWidth+1)
    }))
    const why=n+' '+JSON.stringify(data)
    need(data.numbers.join()===row.values.join()&&!data.overflow,why)
    need(data.status===row.status&&data.ink===(theme==='dark'?'#a7e6d4':'#184c4a'),why)
    need(data.diffs.length===3&&data.diffs.every(([k,v])=>v===(row.diffs[k].join(' → ')||'无输出')),why)
    need(data.ratios.join()===['24 / '+(30+row.values[2]),'24 / '+(30+row.values[1])].join(),why)
    need(data.disabled.join()===[false,row.values[1]===row.values[2],!!row.commit_exit,!!row.commit_exit].join(),why)
    seen.push(n)
  }
  const font=async px=>{
    const size=await desk.evaluate(el=>parseFloat(getComputedStyle(el).fontSize))
    need(size===px,'expected font size '+px+' got '+size)
    sizes.push(size)
  }
  await inspect(2)
  if(merge)await font(17)
  const palette=await desk.evaluate(el=>{
    const rgb=text=>text.match(/[\d.]+/g).map(Number)
    const luminance=arr=>{
      const [r,g,b]=arr.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
      return .2126*r+.7152*g+.0722*b
    }
    return ['.head b','.staged b','.save','.feedback','.compare strong','footer'].map(selector=>{
      const node=el.querySelector(selector)
      const fg=rgb(getComputedStyle(node).color)
      let bg
      for(let p=node;p;p=p.parentElement){
        const c=rgb(getComputedStyle(p).backgroundColor)
        if(c.length===3||c[3]===1){bg=c;break}
        if(c[3]!==0)throw Error('non-solid '+selector)
      }
      if(!bg||fg.length!==3)throw Error('unexpected color '+selector)
      const [a,b]=[luminance(fg),luminance(bg)].sort((a,b)=>b-a)
      return {selector,fg,bg,contrast:(a+.05)/(b+.05)}
    })
  })
  await snapshot('puzzle')
  for(const [label,n] of [['提交暂存内容',6],['暂存',4],['撤回暂存',6],['改成 12 题',7],
    ['改成 10 题',6],['暂存',4],['改成 12 题',5],['提交暂存内容',1],['从头试',0],
    ['改成 12 题',1],['暂存',3],['改成 10 题',2],['撤回暂存',0],['回到难题',2]]){
    const action=desk.getByRole('button',{name:label,exact:true})
    if(seen.length%2)await action.click()
    else await action.press('Enter')
    await inspect(n)
  }
  const settings=page.getByRole('button',{name:'阅读设置',exact:true})
  await settings.click()
  await page.locator('#reading-preferences input').first().press('End')
  await settings.click()
  await desk.getByRole('button',{name:'提交暂存内容',exact:true}).press('Space')
  await inspect(6)
  if(merge)await font(22)
  await snapshot('committed')
  await search('改查询结果影响了原备注','classes-and-objects')
  const qa=page.locator('main details').filter({hasText:'check_book_find.py'})
  if(!await qa.evaluate(el=>el.open))await qa.locator('summary').press('Enter')
  await qa.getByText('改查询结果影响了原备注',{exact:false}).first().waitFor()
  need(!await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),'207 overflow')
  await page.goto(start+'git-and-reading-projects')
  await desk.waitFor()
  await inspect(2)
  let entry
  if(merge){
    await font(22)
    await settings.click()
    await page.locator('#reading-preferences input').first().press('Home')
    await settings.click()
    await font(16)
    await inspect(2)
    await settings.click()
    await page.locator('#reading-preferences').getByRole('button',{name:'恢复默认'}).click()
    await settings.click()
    await font(17)
    await inspect(2)
    const lab=page.getByRole('link',{name:'Lab02 参数计数',exact:true})
    await lab.click()
    await page.waitForURL(root+'/labs/count-model-parameters')
    const back=page.getByRole('link',{name:'Git 合并练习',exact:true})
    await back.click()
    await page.waitForURL(url=>url.pathname.endsWith('/git-and-reading-projects')&&url.hash!=='')
    entry=decodeURIComponent(new URL(page.url()).hash.slice(1))
    const target=page.locator('[id="'+entry+'"]')
    await target.waitFor()
    need((await target.innerText()).includes('两边都能数参数'),'bad return target')
    need((await page.locator('main').innerText()).includes('git merge --no-ff --no-commit wider'),'merge command missing')
    need(!await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),'merge overflow')
  }
  return {width,theme,hits,shots,seen,errors,entry,sizes,palette}
}
