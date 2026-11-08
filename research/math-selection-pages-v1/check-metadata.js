async page => {
  const checks = __EXPECTED_FRONTMATTER__
  const base='http://127.0.0.1:4264/llm-from-zero/zh-cn/'
  const verified=[]
  for(const {slug,add} of checks) {
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
    const seen=await page.evaluate(keys=>{
      const fm=document.querySelector('#app').__vue_app__.config.globalProperties.$frontmatter
      return Object.fromEntries(keys.map(k=>[k,fm[k]]))
    },Object.keys(add))
    if(JSON.stringify(seen)!==JSON.stringify(add)) throw new Error('Unmatched production metadata '+slug+' '+JSON.stringify(seen))
    verified.push({slug,fields:Object.keys(add)})
  }
  return {verified}
}
