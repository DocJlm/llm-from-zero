async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/code-file-retrieval')
  await page.getByRole('button',{name:'搜索教程',exact:true}).click()
  await page.getByRole('searchbox').fill('零基础入门大模型')
  const link = page.locator('[role="option"] a[href="/llm-from-zero/zh-cn/#home-title"]')
  await link.waitFor({timeout:20000})
  const title = await link.innerText()
  await link.click()
  await page.waitForURL('**/zh-cn/#home-title')
  const heading = page.locator('h1#home-title')
  await heading.waitFor()
  return {query:'零基础入门大模型', title, path:new URL(page.url()).pathname, hash:new URL(page.url()).hash,
          heading:await heading.innerText(), visible:await heading.isVisible()}
}
