async page => {
 await page.reload();await page.locator('[data-mode-boundary]').waitFor();const checks=[]
 const s=page.locator('[data-mode-boundary] input[type=range]'),c=page.getByRole('combobox',{name:'输出夹具',exact:true})
 for(const expected of ['valid','wrong','cut']){
  await c.focus();await c.press('Home');if(expected==='wrong'||expected==='cut')await c.press('ArrowDown');if(expected==='cut')await c.press('ArrowDown');await c.press('Enter');await page.waitForFunction(v=>document.querySelector('[data-mode-boundary] select[data-control=scenario]').value===v,expected)
  await s.focus();await s.press('Home');await page.waitForFunction(()=>document.querySelector('[data-mode-boundary] [data-value=reason]').textContent==='incomplete_answer_open');await s.press('End');await page.waitForFunction(v=>document.querySelector('[data-mode-boundary] [data-value=reason]').textContent===(v==='cut'?'incomplete_answer':'parseable'),expected)
  checks.push({scenario:expected,result:await page.locator('[data-mode-boundary] .mode-result').innerText()});await page.getByRole('button',{name:'恢复完整正确的 fast 夹具',exact:true}).click();await page.waitForFunction(()=>document.querySelector('[data-mode-boundary] [data-value=correct]').textContent==='1')
 }
 return {passed:true,checks,native_keyboard_scenarios:3,reset_after_each:true,product_source_changed:false}
}
