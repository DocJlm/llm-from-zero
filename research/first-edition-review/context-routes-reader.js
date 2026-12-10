async page => {
  const {base:site,titles}=__CONFIG__
  const base=site+'zh-cn/'
  const paths=[
    ['course/14-evaluation-reliability/test-contamination','Gemini 的长材料实验','gemini','第二条变化-把更多材料放到同一次计算里','gemini-1-5'],
    ['models/gemma-3n','Gemma 4 E2B 的逐层嵌入账本','gemma-4','_2-e2b-为什么要存二十多亿个-ple-参数','gemma-4'],
    ['models/kimi-linear','K2 的矩阵更新例子','kimi-k2','被整理的是更新方向','kimi-k2'],
    ['models/kimi-linear','K3 的有界遗忘门','kimi-k3','有界门改变了哪一段计算','kimi-k3']
  ]
  const main=page.locator('main .vp-doc')
  const errors=[],visits=[]
  page.on('pageerror',e=>errors.push(e.message))
  async function arrival(path){
    await page.waitForFunction(u=>decodeURIComponent(location.href)===u,base+path)
    const expected=titles[path.split('#')[0]]
    await page.waitForFunction(title=>document.querySelector('main .vp-doc h1')?.textContent.replace(/\u200b/g,'').trim()===title,expected)
    const viewport=await page.evaluate(()=>[innerWidth,document.documentElement.scrollWidth])
    if(viewport[0]!==viewport[1])throw Error('Overflow '+path+' '+viewport)
  }
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:900})
    for(const [source,label,model,anchor,paper] of paths){
      await page.goto(base+source)
      await main.getByRole('link',{name:label,exact:true}).click()
      await arrival('models/'+model+'#'+anchor)
      await main.locator('[id="'+anchor+'"]').waitFor()
      // Use only the selected model's contextual links to reach its paper and lab.
      for(const target of ['papers/'+paper,'labs/'+model]){
        const related=page.locator('nav.related-reading')
        const href=new URL(base+target).pathname
        await related.locator('a[href="'+href+'"]').first().click()
        await arrival(target)
        await page.goBack()
        await arrival('models/'+model+'#'+anchor)
      }
      visits.push({width,source,model,paper,lab:model})
    }
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {visits,errors}
}
