async page => {
  const root=page.locator('[data-unified-mode="vocabulary"]')
  const clipboard=await page.evaluate(()=>navigator.clipboard.readText())
  const textContent=await root.locator('details.raw pre').textContent()
  const innerText=await root.locator('details.raw pre').innerText()
  return {passed:true,clipboard,textContent,innerText,equalTextContent:clipboard===textContent,equalInnerText:clipboard===innerText,status:await root.getByRole('status').innerText()}
}
