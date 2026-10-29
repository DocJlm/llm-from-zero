async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4234/llm-from-zero/zh-cn/',checks=[];
 await page.goto(base+'labs/revision-ledger');await page.locator('[data-revision-ledger]').waitFor();
 const answer=async text=>{await page.waitForFunction(text=>document.querySelector('[data-ledger-answer]').textContent===text,text)};
 await answer('V6 · 引用 R3');checks.push('default_cancel_highest');
 await page.locator('[data-ledger-order]').selectOption('late-low');await answer('V6 · 引用 R3');
 assert((await page.locator('[data-ledger-rule="last"]').innerText()).includes('值对，引用错'),'late lower citation');checks.push('same_value_wrong_reference');
 await page.locator('[data-ledger-cancel="3"]').check();await answer('V6 · 引用 R1');
 await page.locator('[data-ledger-cancel="1"]').check();await answer('UNKNOWN · 引用 NONE');
 assert((await page.locator('[data-ledger-rule="reference"]').innerText()).includes('搭配非法'),'unknown mismatch retained');checks.push('all_cancelled_format');
 await page.locator('[data-ledger-step]').focus();await page.keyboard.press('Home');await answer('UNKNOWN · 引用 NONE');
 await page.keyboard.press('ArrowRight');await answer('V2 · 引用 R5');checks.push('keyboard_prefix');
 await page.locator('[data-ledger-reset]').click();await answer('V6 · 引用 R3');
 assert(await page.locator('[data-ledger-order]').inputValue()==='revision','reset order');assert(await page.locator('[data-ledger-step]').inputValue()==='4','reset prefix');
 assert(!(await page.locator('[data-ledger-cancel="1"]').isChecked())&&!(await page.locator('[data-ledger-cancel="3"]').isChecked())&&await page.locator('[data-ledger-cancel="5"]').isChecked(),'reset flags');checks.push('ledger_reset');
 await page.goto(base+'models/mistral-general-models');await page.locator('[data-mistral-resource]').waitFor();
 const total=async text=>{await page.waitForFunction(text=>document.querySelector('[data-resource-total]').textContent===text,text)};
 await total('5.625 GiB');await page.locator('[data-resource-draft]').check();await total('5.9375 GiB');checks.push('small_draft');
 assert((await page.locator('[data-resource-parameters]').innerText()).includes('391,666,176'),'draft parameter separation');
 await page.locator('[data-resource-model]').selectOption('medium35');await total('90 GiB');
 await page.locator('[data-resource-model]').selectOption('large3');await total('17.4375 GiB');checks.push('both_other_models');
 await page.locator('[data-resource-batch]').selectOption('4');await page.locator('[data-resource-bytes]').selectOption('4');await total('139.5 GiB');
 await page.locator('[data-resource-tokens]').selectOption('8192');await total('4.35938 GiB');checks.push('batch_precision_length');
 await page.locator('[data-resource-reset]').click();await total('5.625 GiB');assert(!(await page.locator('[data-resource-draft]').isChecked()),'draft reset');
 assert(await page.locator('[data-resource-model]').inputValue()==='small4','model reset');assert(await page.locator('[data-resource-tokens]').inputValue()==='262144','length reset');checks.push('resource_reset');
 for(const selector of ['[data-resource-model]','[data-resource-tokens]','[data-resource-batch]','[data-resource-bytes]','[data-resource-draft]','[data-resource-reset]']){
  await page.locator(selector).focus();assert(await page.locator(selector).evaluate(e=>e===document.activeElement),'focus '+selector);
 }
 return {passed:true,checks,keyboard_and_reset_verified:true,audit:page.__mistralGeneralAudit};
}
