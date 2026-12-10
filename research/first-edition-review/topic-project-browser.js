async page => {
  const root='http://127.0.0.1:4267/llm-from-zero/'
  const course=root+'zh-cn/course/04-neural-networks/'
  const err=[],runs=[]
  page.on('pageerror',e=>err.push(e.message))
  const need=(ok,n)=>{ if (!ok) throw Error(n) }
  for (const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.goto(root+'zh-cn/',{waitUntil:'networkidle'})
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('留哪一步评测')
    await box.locator('a.result').filter({hasText:'留哪一步评测'}).first().click()
    await page.waitForURL(course+'checkpoints-and-resume#choose-and-resume')
    const widget=page.getByRole('region',{name:'分类器的验证与续训记录'})
    const slider=widget.getByRole('slider')
    await slider.waitFor()
    const snapshots=[]
    async function capture() {
      snapshots.push({step:Number(await slider.inputValue()),rows:await widget.locator('dd').allInnerTexts(),
                      bars:await widget.locator('.series .visible').count(),
                      selectedBar:await widget.locator('.series span').evaluateAll(b=>b.findIndex(x=>x.classList.contains('chosen'))+1)})
    }
    await capture()
    await widget.screenshot({path:'tmp/topic-checkpoint-'+width+'.png'})
    await slider.focus()
    await slider.press('Home')
    await capture()
    if(width===390) {
      for(let i=2;i<=48;i++) { await slider.press('ArrowRight'); await capture() }
    } else { await slider.press('End'); await capture() }
    const measures=[]
    async function measure(section) {
      for(const size of [16,19,22]) {
        const value=await page.evaluate(n=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
          return {extent:document.documentElement.scrollWidth,font:getComputedStyle(document.querySelector('main .vp-doc p')).fontSize}
        },size)
        need(value.extent===width && value.font===size+'px',JSON.stringify({width,size,section,value}))
        measures.push({section,size,...value})
      }
      await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    }
    await measure('choose-and-resume')
    const zip=page.locator('main').getByRole('link',{name:'下载第四编实验包',exact:true})
    const waiting=page.waitForEvent('download')
    await zip.focus()
    await zip.press('Enter')
    const dl=await waiting
    need(await dl.failure()===null && dl.suggestedFilename()==='neural-networks-v1.zip','download')
    const bytes=[]
    for await (const chunk of await dl.createReadStream()) bytes.push(...chunk)
    const hash=await page.evaluate(async raw=>{
      const sum=await crypto.subtle.digest('SHA-256',new Uint8Array(raw))
      return Array.from(new Uint8Array(sum),v=>v.toString(16).padStart(2,'0')).join('')
    },bytes)
    const links=[]
    for(const [slug,id,question,link] of [
      ['cpu-to-gpu','count-training-bytes','为什么 257','第十二编的数值精度'],
      ['validation-modes-and-regularization','change-neighbor','为什么不能跳过第二个投影','第六编的逐位置前馈网络']]) {
      await page.goto(course+slug+'#'+id,{waitUntil:'networkidle'})
      const main=page.locator('main')
      const toggle=main.locator('summary').filter({hasText:question})
      await toggle.focus()
      await toggle.press('Enter')
      need(await toggle.locator('..').getAttribute('open')!==null,'open '+id)
      await measure(id)
      await main.getByRole('link',{name:link,exact:true}).click()
      await page.waitForURL(id==='count-training-bytes' ? root+'zh-cn/course/12-training-systems/training-precision' : root+'zh-cn/course/06-transformer/residual-normalization-ffn')
      links.push(page.url().slice(root.length))
    }
    runs.push({width,theme,snapshots,measures,links,download:{bytes:bytes.length,sha256:hash}})
  }
  need(!err.length,JSON.stringify(err))
  return {runs,errors:err}
}
