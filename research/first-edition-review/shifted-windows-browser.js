async page => {
  const root='http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const course=root+'course/05-text-language/'
  const errors=[],runs=[]
  const need=(v,s)=>{if(!v)throw Error(s)}
  page.on('pageerror',e=>errors.push(e.message))
  for (const [viewport,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width:viewport,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    async function search(query,url){
      await page.goto(root,{waitUntil:'networkidle'})
      await page.getByRole('button',{name:'搜索教程'}).click()
      const box=page.locator('.VPLocalSearchBox')
      await box.locator('input[type=search]').fill(query)
      const hit=box.locator('a.result').filter({hasText:query}).first()
      await hit.click()
      await page.waitForURL(course+url)
    }
    async function measure(){
      const result=[]
      for(const size of [16,19,22]){
        const v=await page.evaluate(n=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
          return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
        },size)
        need(v[0]===viewport&&v[1]===size+'px',JSON.stringify([viewport,size,v]))
        result.push(v)
      }
      await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
      return result
    }
    await search('还原不出原来的重音','tokenizers-and-bpe#roundtrip-bytes')
    const main=page.locator('main')
    const table=page.locator('#roundtrip-bytes').locator('xpath=following::table[1]')
    need((await table.innerText()).includes('<|unk|>'),'unknown marker in rendered table')
    const question=main.locator('summary').filter({hasText:'两个 tokenizer.json'})
    await question.focus();await question.press('Enter')
    need((await question.locator('..').innerText()).includes('50,074'),'source equivalence')
    const sizes502=await measure()
    const link=main.getByRole('link',{name:'下载第五编实验包',exact:true})
    const pending=page.waitForEvent('download')
    await link.focus();await link.press('Enter')
    const download=await pending
    need(await download.failure()===null && download.suggestedFilename()==='text-language.zip','download')
    const bytes=[]
    for await(const chunk of await download.createReadStream())bytes.push(...chunk)
    const sha256=await page.evaluate(async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new Uint8Array(a))),n=>n.toString(16).padStart(2,'0')).join(''),bytes)
    await search('每一道看到的前文','next-token-objective#shifted-windows')
    const lab=page.getByRole('region',{name:'逐位置查看右移目标'})
    const slider=lab.getByRole('slider'),tail=lab.getByRole('checkbox')
    const spans=lab.locator('.flow > div')
    const settings=[],positions=[]
    async function snap(){
      const v=await lab.evaluate(el=>({
        values:Array.from(el.querySelectorAll('dd'),n=>n.textContent),
        visible:[...el.querySelectorAll('.flow > div')].map((n,i)=>n.classList.contains('visible')?i:-1).filter(n=>n>=0),
        focus:[...el.querySelectorAll('.flow > div')].findIndex(n=>n.classList.contains('here')),
        target:[...el.querySelectorAll('.flow > div')].findIndex(n=>n.classList.contains('target'))
      }))
      return v
    }
    await slider.waitFor({state:'visible'})
    const stream=await spans.locator('b').allInnerTexts()
    await lab.screenshot({path:'tmp/shifted-windows-'+viewport+'.png'})
    const sizes504=await measure()
    const choices=viewport===390 ? [1,4,5,15,16] : [4,16]
    for(const width of choices){
      await lab.getByLabel('每块新位置数').selectOption(String(width))
      for(const look of viewport===390?[0,1,2,7,16]:[0,2]){
        await lab.getByLabel('向前多带的位置数').selectOption(String(look))
        for(const keep of [false,true]){
          await tail.setChecked(keep)
          settings.push({width,look,keep,...await snap()})
          if(viewport===390 && width===4 && [0,2].includes(look)){
            await slider.focus();await slider.press('Home')
            for(let i=0;i<15;i++){
              if(i)await slider.press('ArrowRight')
              positions.push({width,look,keep,...await snap()})
            }
          }
        }
      }
    }
    const last=main.locator('summary').filter({hasText:'最后一个满块'})
    await last.focus();await last.press('Enter')
    need((await last.locator('..').innerText()).includes('3,441,536'),'last block')
    await main.getByRole('link',{name:'第 506 节',exact:true}).click()
    await page.waitForURL(course+'perplexity')
    runs.push({viewport,theme,stream,sizes502,sizes504,settings,positions,download:{sha256,bytes:bytes.length}})
  }
  need(!errors.length,JSON.stringify(errors))
  return {runs,errors}
}
