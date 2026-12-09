async page=>{
  const {root,out,width,theme,cases}=__CONFIG__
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
  await inspect(2)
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
  await snapshot('committed')
  await search('改查询结果影响了原备注','classes-and-objects')
  const qa=page.locator('main details').filter({hasText:'check_book_find.py'})
  if(!await qa.evaluate(el=>el.open))await qa.locator('summary').press('Enter')
  await qa.getByText('改查询结果影响了原备注',{exact:false}).first().waitFor()
  need(!await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),'207 overflow')
  await page.goto(start+'git-and-reading-projects')
  await desk.waitFor()
  await inspect(2)
  return {width,theme,hits,shots,seen,errors}
}
