async page => {
 await page.reload();await page.locator('[data-state-carry]').waitFor();const checks=[]
 const state=page.locator('[data-state-carry]'),budget=page.locator('[data-adaptive-budget]')
 await state.locator('[data-control=cut]').selectOption('3');await state.locator('[data-control=boundary]').selectOption('padding');await state.locator('[data-control=recovery]').selectOption('ssm');await page.waitForFunction(()=>document.querySelector('[data-state-carry] [data-value=match]').textContent.includes('碰巧相同'));checks.push('hidden-state warning')
 await state.locator('[data-control=recovery]').selectOption('both');await page.waitForFunction(()=>document.querySelector('[data-state-carry] [data-value=match]').dataset.number==='1');checks.push('complete snapshot')
 await page.getByRole('button',{name:'回到只恢复摘要的例子',exact:true}).click();if(await state.locator('[data-control=cut]').inputValue()!=='2')throw Error('state reset');checks.push('state reset')
 const slider=budget.locator('input[type=range]')
 for(const scenario of ['right','wrong','no_eos']){
  await budget.locator('[data-control=scenario]').selectOption(scenario);await slider.focus();await slider.press('Home');await page.waitForFunction(()=>document.querySelector('[data-adaptive-budget] [data-value=consumed]').textContent.startsWith('0 /'))
  await slider.press('End');const expected=scenario==='no_eos'?'incomplete_eos':'parseable';await page.waitForFunction(x=>document.querySelector('[data-adaptive-budget] [data-value=reason]').textContent===x,expected)
  if(await budget.locator('[data-value=correct]').textContent()!==String(Number(scenario==='right')))throw Error('score');checks.push(scenario+' Home/End')
  await page.getByRole('button',{name:'恢复完整正确的自主短答片段',exact:true}).click();await page.waitForFunction(()=>document.querySelector('[data-adaptive-budget] [data-value=correct]').textContent==='1')
 }
 await budget.locator('[data-control=choice]').selectOption('trace');await budget.locator('[data-control=maxNew]').selectOption('8');await page.waitForFunction(()=>document.querySelector('[data-adaptive-budget] [data-value=correct]').textContent==='0');checks.push('trace budget truncation')
 await page.getByRole('button',{name:'恢复完整正确的自主短答片段',exact:true}).click();return {passed:true,checks,errors:page.__hunyuanAudit.errors}
}
