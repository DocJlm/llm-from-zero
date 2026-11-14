async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/09-modern-architectures/'
  const pages=['architecture-budgets','scaling-laws','shared-key-values','rotary-and-long-context','latent-attention',
               'hybrid-attention','mixture-of-experts','multi-token-prediction','linear-attention-and-state',
               'selective-state-spaces','diffusion-language-models']
  const links=[]
  for (const [index,route] of pages.entries()) {
    await page.goto(base+route)
    await page.waitForFunction(n=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===n,901+index)
    const link=page.locator('.vp-doc').getByRole('link',{name:'第九编 CPU 实验包'})
    if (await link.count()!==1) throw Error(route+' missing reader archive')
    const target=await link.getAttribute('href')
    if (!target.endsWith('/architecture-experiments/architecture-experiments.zip')) throw Error(route+' wrong download')
    links.push({route,target})
    if (index===0) {
      const [download]=await Promise.all([page.waitForEvent('download'),link.click()])
      if (download.suggestedFilename()!=='architecture-experiments.zip') throw Error('Unexpected filename')
      await download.saveAs(ARTIFACT_DIR+'/'+download.suggestedFilename())
    }
  }
  return {links}
}
