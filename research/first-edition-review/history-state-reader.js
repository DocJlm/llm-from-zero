async page=>{
  const {base,work}=__CONFIG__
  const main=page.locator('main .vp-doc')
  const ds='models/deepseek-shared-history', qwen='models/qwen-hybrid-state'
  const layouts=[],cases=[],errors=[]
  page.on('pageerror',error=>errors.push(error.message))
  page.on('console',msg=>{if(/hydration.*mismatch/i.test(msg.text()))errors.push(msg.text())})
  async function visit(path){
    await page.goto(base+path)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  async function follow(path,name,destination){
    await visit(path)
    await main.getByRole('link',{name,exact:true}).click()
    await page.waitForURL(base+destination)
    await main.locator('#'+destination.split('#')[1]).waitFor()
  }
  async function download(label,name){
    const [d]=await Promise.all([page.waitForEvent('download'),main.getByRole('link',{name:label,exact:true}).click()])
    if(await d.failure()||d.suggestedFilename()!==name)throw Error('download '+name)
    await d.saveAs(work+'/'+name)
  }
  async function layout(width){
    for(const size of [16,19,22]){
      const fits=await page.evaluate(({width,size})=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        return getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===size+'px' &&
          document.documentElement.scrollWidth===width
      },{width,size})
      if(!fits)throw Error('layout '+width+' '+size+' '+page.url())
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await follow('course/13-inference-deployment/kv-cache','第 25 层借的是哪一层的键值和位置',ds+'#two-owners')
    const rows=await main.locator('table').filter({hasText:'当前全局键值由哪层写入'}).locator('tbody tr').evaluateAll(
      rs=>rs.map(r=>Array.from(r.cells,c=>Number(c.textContent))))
    if(JSON.stringify(rows)!=='[[20,20,20],[23,20,20],[24,20,24],[25,20,24]]')throw Error('layer table '+JSON.stringify(rows))
    await layout(width)
    await follow('models/deepseek-v3','四个写入层的字节账',ds+'#bytes-per-token')
    const demo=main.getByRole('region',{name:'候选块与可见位置实验'})
    await demo.scrollIntoViewIfNeeded()
    const read=()=>demo.locator('dd').evaluateAll(nodes=>Object.fromEntries(nodes.map(n=>[n.dataset.field,n.textContent.split('、').map(Number)])))
    const defaults=await read()
    await demo.screenshot({path:work+'/blocks-'+width+'.png'})
    if(width===390){
      for(let visible=1;visible<=7;visible++){
        await demo.getByLabel('已看见的位置数').selectOption(String(visible))
        for(let budget=1;budget<=3;budget++){
          await demo.getByLabel('可选块数').selectOption(String(budget))
          for(const pin of [true,false]){
            await demo.getByLabel('保留最新位置所在块').setChecked(pin)
            cases.push({visible,budget,pin,result:await read()})
          }
        }
      }
      await download('下载选块与字节复算包','shared-history.zip')
    }else{
      const checkbox=demo.getByLabel('保留最新位置所在块')
      await checkbox.focus()
      await checkbox.press('Space')
      if((await read()).picked.join(',')!=='2,3')throw Error('keyboard comparison')
    }
    await follow('models/qwen3','七份开放权重的第四类槽位',qwen+'#fourth-slot')
    const releases=main.locator('table').filter({hasText:'3.8-Flash-Next'})
    await releases.waitFor()
    const counts=await releases.locator('tbody tr td:nth-child(2)').allTextContents()
    if(counts.join(';')!=='18 / 6;30 / 10;45 / 15;30 / 10;48 / 16;36 / 12;69 / 23')throw Error('release table')
    await layout(width)
    await follow('course/09-modern-architectures/linear-attention-and-state','Qwen 门控状态的三步手算',qwen+'#carry-one-number')
    const hand=main.locator('table').filter({hasText:'补回的修正量'})
    await hand.waitFor()
    const values=(await hand.locator('tbody tr td:last-child').allTextContents()).map(Number)
    if(width===390)await download('下载续算实验','delta-carry.zip')
    await visit('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('只取四份门参数')
    const hit=box.locator('a.result').filter({hasText:'只取四份门参数'}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+qwen+'#four-gate-tensors')
    const para=main.locator('p').filter({hasText:'实验包解压后，先运行'}).first()
    await para.waitFor()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await para.evaluate(el=>{const r=el.getBoundingClientRect();window.scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})})
    await page.waitForFunction(()=>{
      const s=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return s?.position?.heading==='four-gate-tensors' && s.position.tag==='P' && Math.abs(s.scrollY-scrollY)<2
    })
    const before=(await para.boundingBox()).y
    await visit('reading')
    const library=page.locator('.reading-library')
    await library.locator('.saved-item').filter({hasText:'停在半句时要带走什么'}).waitFor()
    await library.locator('ol a').filter({hasText:'停在半句时要带走什么'}).click()
    await page.waitForFunction(y=>{
      const p=[...document.querySelectorAll('main p')].find(el=>el.textContent.includes('实验包解压后，先运行'))
      return p && Math.abs(p.getBoundingClientRect().y-y)<16
    },before)
    const after=(await para.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    layouts.push({width,defaults,counts,values,before,after})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {layouts,cases,errors}
}
